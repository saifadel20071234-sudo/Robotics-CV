#!/usr/bin/env python3
"""
PharmaSort v3.0 — Production Raspberry Pi 5 Controller (`pharmasort_pi_controller.py`)
-------------------------------------------------------------------------------------
المخ الكامل على Raspberry Pi 5 — مطابق 100% لكود الأردوينو:
  `firmware/pharmasort_mega_ramps14/pharmasort_mega_ramps14.ino`

دورة التشغيل الأوتوماتيك الكاملة (Zero Human Intervention):
  1) الأردوينو يستقبل العلبة (US1 -> ماتور 1 -> US2 -> سيرفو 1 -> المنصة الدوارة) ويبعت `BOX_READY`.
  2) عند 0°: الكاميرا العلوية والجانبية (USB Webcams) تلقط بمتوسط 3 فريمات (`average_burst_frames`)
     وتبدأ معالجة صورة 0° فوراً في الخلفية (`StreamingBoxInspector`) أثناء دوران المنصة لـ 90°.
  3) `ROTATE:90` -> `ROTATE_DONE` -> التقاط ومعالجة متوازية أثناء الدوران لـ 180° ثم 270°.
  4) بعد 360° + انتظار 1.0 ثانية: الراسبيري يبعت قرار الفرز أولاً (`V` سليم شمال / `E` أو `R` يمين)
     عشان سيرفو 3 (البوابة) يضبط زاويته قبل ما العلبة تتحرك، ثم يبعت `PUSH_EXIT` (سيرفو 2 -> US3 -> ماتور 2).
  5) يبعت النتيجة الكاملة + الصور المصغرة لايف عبر الـ Wi-Fi للداشبورد (`/api/v1/edge/inspections`).

التشغيل على Raspberry Pi 5:
  python3 pharmasort_pi_controller.py                          # التشغيل الأوتوماتيك الكامل
  python3 pharmasort_pi_controller.py --ping                   # اختبار اتصال الأردوينو (PING -> PONG)
  python3 pharmasort_pi_controller.py --cams                   # اختبار كاميرات الويب وحفظ لقطة اختبار
  python3 pharmasort_pi_controller.py --port /dev/ttyACM0 --dashboard-url http://127.0.0.1:8005
"""

from __future__ import annotations

import argparse
import contextlib
import logging
import os
import sys
import time
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import serial

# Ensure `src/` is importable even if run directly via `python3 pharmasort_pi_controller.py`
_REPO_ROOT = Path(__file__).resolve().parent
_SRC_DIR = _REPO_ROOT / "src"
if _SRC_DIR.is_dir() and str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from pharmasort_ai.dashboard_client import (  # noqa: E402
    DEFAULT_DASHBOARD_URL,
    push_inspection_to_dashboard,
)
from pharmasort_ai.pipeline import (  # noqa: E402
    PharmaSortInspector,
    StreamingBoxInspector,
)
from pharmasort_cam.contracts import (  # noqa: E402
    VALID_ANGLES,
    AngleDeg,
    BGRImage,
    FrameMetadata,
    InspectionBundle,
)
from pharmasort_cam.preprocessor import (  # noqa: E402
    average_burst_frames,
    compute_top_patch_sharpness,
    encode_dashboard_thumbnail,
)

# ===========================================================================
#                           TUNABLE SETTINGS
# ===========================================================================
DEFAULT_SERIAL_PORT = "/dev/ttyACM0" if os.name != "nt" else "COM3"
BAUD_RATE = 115200
ARDUINO_BOOT_WAIT_S = 2.5

TOP_CAMERA_INDEX = 0
SIDE_CAMERA_INDEX = 1
CAMERA_FLUSH_FRAMES = 4
USB_BURST_FRAMES = 3          # دمج 3 فريمات لإزالة نويز كاميرات الويب العادية

SETTLE_AFTER_ROTATE_S = 0.50  # نص ثانية لاستقرار العلبة بعد لفة 90°
POST_360_WAIT_S = 1.0         # ثانية واحدة بعد تمام الـ 360° قبل زق سيرفو 2
ROTATE_TIMEOUT_S = 12.0
SORT_DONE_TIMEOUT_S = 25.0

SAVE_IMAGES = True
SAVE_DIR = _REPO_ROOT / "captures"

HARDWARE_CMD_MAP: dict[str, str] = {
    "ROUTE_VALID_BIN": "V",     # Left (Valid / Not Expired, conf > 70%)
    "ROUTE_EXPIRED_BIN": "E",   # Right (Expired / Recalled)
    "ROUTE_REVIEW_BIN": "R",    # Right (Manual Review <= 70%)
}


class ArduinoError(Exception):
    """Raised when Arduino Mega reports ERR: or times out."""


class ArduinoLink:
    """USB Serial link matching `firmware/pharmasort_mega_ramps14/pharmasort_mega_ramps14.ino`."""

    def __init__(self, port: str, baud: int = BAUD_RATE) -> None:
        self.ser = serial.Serial(port, baud, timeout=0.25)
        time.sleep(ARDUINO_BOOT_WAIT_S)
        self.ser.reset_input_buffer()

    def send(self, cmd: str) -> None:
        logging.info("-> Arduino: %s", cmd)
        self.ser.write((cmd + "\n").encode("utf-8"))

    def _readline(self) -> str | None:
        raw = self.ser.readline()
        if not raw:
            return None
        return raw.decode("utf-8", errors="ignore").strip()

    def wait_for(
        self,
        expected: str | tuple[str, ...],
        *,
        timeout: float | None = None,
        raise_on_err: bool = True,
    ) -> str:
        targets = (expected,) if isinstance(expected, str) else expected
        start = time.monotonic()
        while True:
            if timeout is not None and (time.monotonic() - start) > timeout:
                raise ArduinoError(f"Timeout waiting for {targets}")
            line = self._readline()
            if not line:
                continue
            logging.info("<- Arduino: %s", line)
            if line in targets:
                return line
            if line.startswith("ERR:") and raise_on_err:
                raise ArduinoError(line)

    def ping(self) -> None:
        self.send("PING")
        self.wait_for("PONG", timeout=3.0)

    def close(self) -> None:
        self.ser.close()


class UsbWebcam:
    """Budget-friendly USB 2.0/3.0 webcam wrapper with 3-frame burst noise reduction."""

    def __init__(self, index: int, name: str) -> None:
        self.name = name
        api = cv2.CAP_DSHOW if os.name == "nt" else cv2.CAP_V4L2
        cap = cv2.VideoCapture(index, api)
        if not cap.isOpened():
            cap = cv2.VideoCapture(index)
        if not cap.isOpened():
            raise RuntimeError(f"تعذر فتح الكاميرا '{name}' (index={index})")
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        ok, frame = cap.read()
        if not ok or frame is None:
            cap.release()
            raise RuntimeError(f"الكاميرا '{name}' (index={index}) فتحت لكن لم ترسل فريم")
        self.cap = cap
        logging.info("الكاميرا '%s' جاهزة (%dx%d)", name, frame.shape[1], frame.shape[0])

    def capture_burst(self) -> BGRImage:
        for _ in range(CAMERA_FLUSH_FRAMES):
            self.cap.grab()
        frames: list[BGRImage] = []
        for _ in range(USB_BURST_FRAMES):
            ok, frame = self.cap.read()
            if ok and frame is not None:
                frames.append(np.ascontiguousarray(frame, dtype=np.uint8))
        if not frames:
            raise RuntimeError(f"فشل التقاط فريم من الكاميرا '{self.name}'")
        return average_burst_frames(frames)

    def release(self) -> None:
        self.cap.release()


def _save_box_images(top_img: BGRImage, side_images: dict[AngleDeg, BGRImage], box_id: str) -> None:
    folder = SAVE_DIR / box_id
    folder.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(folder / "top.jpg"), top_img)
    for angle in VALID_ANGLES:
        if angle in side_images:
            cv2.imwrite(str(folder / f"side_{angle}.jpg"), side_images[angle])


def process_single_box(
    arduino: ArduinoLink,
    top_cam: UsbWebcam,
    side_cam: UsbWebcam,
    inspector: PharmaSortInspector,
    *,
    dashboard_url: str,
    edge_api_key: str | None = None,
) -> None:
    """
    Pipelined angle-by-angle box inspection after `BOX_READY`:
    Overlaps AI/OCR processing of angle N while the turntable stepper rotates to angle N+90°!
    """
    t0 = time.perf_counter()
    box_id = f"RPI5-{datetime.now(UTC).strftime('%Y%m%dT%H%M%S')}"
    streamer = StreamingBoxInspector(inspector, box_id=box_id, reference_date=date.today())

    side_images: dict[AngleDeg, BGRImage] = {}
    thumbs: dict[Any, bytes] = {}
    meta: dict[Any, FrameMetadata] = {}

    # 1. Angle 0°: Capture Top + Side(0°) and launch background AI immediately!
    time.sleep(SETTLE_AFTER_ROTATE_S)
    top_img = top_cam.capture_burst()
    streamer.submit_top(top_img)
    thumbs["top"] = encode_dashboard_thumbnail(top_img)
    top_sharp = compute_top_patch_sharpness(top_img)
    meta["top"] = FrameMetadata(
        "top", 0, top_img.shape[1], top_img.shape[0], top_sharp, 1, top_sharp < 25.0, 0.0
    )

    side0 = side_cam.capture_burst()
    side_images[0] = side0
    streamer.submit_side(0, side0)
    thumbs["side_0"] = encode_dashboard_thumbnail(side0)
    s0_sharp = compute_top_patch_sharpness(side0)
    meta["side_0"] = FrameMetadata(
        "side_0", 0, side0.shape[1], side0.shape[0], s0_sharp, 1, s0_sharp < 25.0, 0.0
    )

    # 2. Rotate 90° -> 180° -> 270°, overlapping AI processing of previous frames during rotation!
    for angle in (90, 180, 270):
        arduino.send(f"ROTATE:{angle}")
        arduino.wait_for("ROTATE_DONE", timeout=ROTATE_TIMEOUT_S)
        time.sleep(SETTLE_AFTER_ROTATE_S)
        frame = side_cam.capture_burst()
        side_images[angle] = frame
        streamer.submit_side(angle, frame)
        src_key = f"side_{angle}"
        thumbs[src_key] = encode_dashboard_thumbnail(frame)
        sharp = compute_top_patch_sharpness(frame)
        meta[src_key] = FrameMetadata(
            src_key, angle, frame.shape[1], frame.shape[0], sharp, 1, sharp < 25.0, 0.0  # type: ignore[arg-type]
        )

    # 3. Join overlapped AI threads -> final decision is ready right as 360° finishes!
    bundle = InspectionBundle(
        box_id=box_id,
        captured_at_iso=datetime.now(UTC).isoformat(),
        top_image=top_img,
        side_images=side_images,
        thumbnails_jpeg=thumbs,
        metadata=meta,
        total_cycle_ms=(time.perf_counter() - t0) * 1000.0,
    )
    result = streamer.finalize(has_blur_warnings=bundle.has_blur_warnings)

    # 4. Wait 1s settle, position Servo 3 (Gate) FIRST, then trigger Servo 2 (PUSH_EXIT -> US3 -> Motor 2)
    if POST_360_WAIT_S > 0:
        time.sleep(POST_360_WAIT_S)

    gate_cmd = HARDWARE_CMD_MAP[result.expiry.hardware_action]
    arduino.send(gate_cmd)
    arduino.wait_for(("OK:GATE_LEFT", "OK:GATE_RIGHT"), timeout=5.0)

    arduino.send("PUSH_EXIT")
    arduino.wait_for("OK:PUSH_EXIT", timeout=8.0)

    logging.info(
        "[%s] %s (%s) | EXP=%s | OCR=%.1f%% | -> %s (%s)",
        box_id,
        result.drug.english_name,
        result.drug.arabic_name,
        result.expiry.expiry_date_iso,
        result.expiry.ocr_confidence * 100.0,
        result.expiry.status,
        gate_cmd,
    )

    # 5. Save locally + push live over Wi-Fi to the Dashboard while Conveyor 2 delivers the box
    if SAVE_IMAGES:
        _save_box_images(top_img, side_images, box_id)

    try:
        ack = push_inspection_to_dashboard(
            result,
            bundle=bundle,
            dashboard_url=dashboard_url,
            edge_api_key=edge_api_key,
        )
        logging.info("✔ تم الإرسال لايف للداشبورد (UID=%s, lane=%s)", ack.get("inspection_uid"), ack.get("sort_lane"))
    except Exception as exc:
        logging.warning("تعذر الإرسال للداشبورد (%s) — الفرز الميكانيكي تم بأمان.", exc)

    # 6. Wait for Arduino confirmation that Conveyor 2 finished sorting the box
    try:
        arduino.wait_for("EVT:SORT_DONE", timeout=SORT_DONE_TIMEOUT_S, raise_on_err=False)
    except ArduinoError as exc:
        logging.warning("تجاوز مهلة EVT:SORT_DONE: %s", exc)


def run_autonomous(
    *,
    port: str,
    top_idx: int,
    side_idx: int,
    dashboard_url: str,
    edge_api_key: str | None,
    artifacts_dir: Path,
) -> None:
    logging.info("جاري تحميل موديلات الذكاء الاصطناعي (ONNX + RapidOCR + OpenCV)...")
    inspector = PharmaSortInspector(
        artifacts_dir=artifacts_dir,
        enable_batch_db_fallback=False,
        review_dump_dir=SAVE_DIR / "review_dump",
    )

    arduino = ArduinoLink(port, BAUD_RATE)
    arduino.ping()
    logging.info("✔ اتصال Arduino Mega شغال على %s", port)

    top_cam = UsbWebcam(top_idx, "top")
    try:
        side_cam = top_cam if side_idx == top_idx else UsbWebcam(side_idx, "side")
    except RuntimeError:
        logging.warning("كاميرا جانبية (index=%d) غير متصلة — سيتم العمل بالكاميرا العلوية مؤقتاً.", side_idx)
        side_cam = top_cam

    try:
        logging.info("🚀 PharmaSort v3.0 جاهز — في انتظار وصول علبة (BOX_READY)...")
        while True:
            try:
                arduino.wait_for("BOX_READY", timeout=None, raise_on_err=False)
                process_single_box(
                    arduino,
                    top_cam,
                    side_cam,
                    inspector,
                    dashboard_url=dashboard_url,
                    edge_api_key=edge_api_key,
                )
            except (ArduinoError, RuntimeError) as exc:
                logging.error("خطأ أثناء الدورة: %s — جاري استئناف الحالة الآمنة.", exc)
                arduino.send("RESUME")
                time.sleep(1.0)
                arduino.ser.reset_input_buffer()
    except KeyboardInterrupt:
        logging.info("إيقاف البرنامج بواسطة المستخدم.")
    finally:
        with contextlib.suppress(Exception):
            arduino.send("STOP")
        top_cam.release()
        if side_cam is not top_cam:
            side_cam.release()
        arduino.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="PharmaSort v3.0 — Raspberry Pi 5 Autonomous Controller")
    parser.add_argument("--port", default=DEFAULT_SERIAL_PORT, help="Arduino Mega serial port")
    parser.add_argument("--top-cam", type=int, default=TOP_CAMERA_INDEX, help="Top USB webcam index")
    parser.add_argument("--side-cam", type=int, default=SIDE_CAMERA_INDEX, help="Side USB webcam index")
    parser.add_argument("--dashboard-url", default=DEFAULT_DASHBOARD_URL, help="FastAPI Dashboard URL")
    parser.add_argument("--edge-api-key", default=None, help="Optional X-Edge-Key header")
    parser.add_argument("--artifacts-dir", type=Path, default=_REPO_ROOT / "artifacts")
    parser.add_argument("--ping", action="store_true", help="اختبار اتصال الأردوينو (PING -> PONG)")
    parser.add_argument("--cams", action="store_true", help="اختبار الكاميرتين وحفظ صور تجربة")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )

    if args.ping:
        link = ArduinoLink(args.port, BAUD_RATE)
        try:
            link.ping()
            print("PONG: الاتصال بالأردوينو شغال 100%!")
        finally:
            link.close()
        return 0

    if args.cams:
        SAVE_DIR.mkdir(parents=True, exist_ok=True)
        for idx, name in ((args.top_cam, "top"), (args.side_cam, "side")):
            try:
                cam = UsbWebcam(idx, name)
                frame = cam.capture_burst()
                out = SAVE_DIR / f"test_{name}.jpg"
                cv2.imwrite(str(out), frame)
                print(f"✔ اتحفظت صورة {name}: {out} ({frame.shape[1]}x{frame.shape[0]})")
                cam.release()
            except RuntimeError as exc:
                print(f"✖ {exc}")
        return 0

    run_autonomous(
        port=args.port,
        top_idx=args.top_cam,
        side_idx=args.side_cam,
        dashboard_url=args.dashboard_url,
        edge_api_key=args.edge_api_key,
        artifacts_dir=args.artifacts_dir,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
