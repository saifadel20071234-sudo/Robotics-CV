"""
Cross-platform simulation backends for Windows development and automated CI testing:
- `FolderSimCameraBackend`: Serves real sample images from disk or synthesizes crisp drug-carton frames.
- `WindowsWebcamSimBackend`: Drives a local Windows webcam via OpenCV (`CAP_DSHOW` / `CAP_ANY`).
"""

from __future__ import annotations

import logging
import os
import threading
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from pharmasort_cam.backends.base import CameraBackend
from pharmasort_cam.backends.rpi5_backend import RPi5DualCameraBackend
from pharmasort_cam.config import CameraConfig
from pharmasort_cam.contracts import VALID_ANGLES, AngleDeg, BGRImage, FrameSource, angle_to_source
from pharmasort_cam.exceptions import CameraHardwareError
from pharmasort_cam.preprocessor import average_burst_frames, validate_bgr_image

logger = logging.getLogger(__name__)


def build_synthetic_carton_frame(
    width: int,
    height: int,
    *,
    title: str,
    subtitle: str,
) -> BGRImage:
    """
    Generate a realistic, sharp medicine-carton BGR frame with dot-matrix style text and high-frequency
    geometric edges so blur gates, ROI cropping, and OCR preprocessing can be tested deterministically.
    """
    canvas = np.full((height, width, 3), 236, dtype=np.uint8)

    # Carton body rectangle in the central active zone
    margin_x = int(width * 0.18)
    margin_y = int(height * 0.16)
    cv2.rectangle(
        canvas,
        (margin_x, margin_y),
        (width - margin_x, height - margin_y),
        (248, 248, 245),
        thickness=-1,
    )
    cv2.rectangle(
        canvas,
        (margin_x, margin_y),
        (width - margin_x, height - margin_y),
        (40, 85, 165),
        thickness=4,
    )

    # Brand accent stripe
    stripe_h = max(24, int(height * 0.08))
    cv2.rectangle(
        canvas,
        (margin_x + 4, margin_y + 4),
        (width - margin_x - 4, margin_y + stripe_h),
        (35, 95, 195),
        thickness=-1,
    )

    # Crisp fiducial grid inside carton center so Laplacian sharpness is realistically high (> 200)
    cx0 = int(width * 0.25)
    cy0 = int(height * 0.34)
    scale = max(1.0, min(width, height) / 720.0)
    cv2.putText(
        canvas,
        title,
        (cx0, cy0),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.1 * scale,
        (25, 25, 25),
        max(2, int(2 * scale)),
        cv2.LINE_AA,
    )
    cv2.putText(
        canvas,
        subtitle,
        (cx0, cy0 + int(65 * scale)),
        cv2.FONT_HERSHEY_PLAIN,
        2.0 * scale,
        (15, 15, 15),
        max(2, int(2 * scale)),
        cv2.LINE_8,
    )

    # Fine batch/expiry box border mimicking inkjet stamp zone
    stamp_y = cy0 + int(105 * scale)
    for idx in range(0, 180, 12):
        cv2.line(
            canvas,
            (cx0 + idx * 2, stamp_y),
            (cx0 + idx * 2 + 6, stamp_y + 24),
            (50, 50, 50),
            2,
        )

    return canvas


class FolderSimCameraBackend:
    """
    Deterministic simulation backend reading sample images from `config.sim_folder_path`
    (looking for `top.jpg/.png` and `side_0`, `side_90`, `side_180`, `side_270`), or generating
    synthetic sharp drug-carton frames when `sim_folder_path` is omitted.
    """

    def __init__(self, config: CameraConfig) -> None:
        self._config = config
        self._frames: dict[FrameSource, BGRImage] = {}
        self._is_open = False

    @property
    def is_open(self) -> bool:
        return self._is_open

    def _find_image_file(self, folder: Path, stem: str) -> Path | None:
        for ext in (".jpg", ".jpeg", ".png", ".bmp"):
            candidate = folder / f"{stem}{ext}"
            if candidate.is_file():
                return candidate
        return None

    def open(self) -> None:
        if self._is_open:
            return

        if self._config.sim_folder_path is not None:
            folder = Path(self._config.sim_folder_path)
            if not folder.is_dir():
                raise CameraHardwareError(f"Simulation image folder does not exist: {folder}")

            required_sources: tuple[FrameSource, ...] = (
                "top",
                "side_0",
                "side_90",
                "side_180",
                "side_270",
            )
            named_paths = {src: self._find_image_file(folder, src) for src in required_sources}
            if all(p is not None for p in named_paths.values()):
                for src, img_path in named_paths.items():
                    assert img_path is not None
                    loaded = cv2.imread(str(img_path), cv2.IMREAD_COLOR)
                    if loaded is None:
                        raise CameraHardwareError(f"Failed to decode simulation image: {img_path}")
                    self._frames[src] = validate_bgr_image(loaded, name=src)
            else:
                # Auto-map real drug folders (e.g., d:\medicine\adwiflam or d:\expiard\alphintern)
                all_imgs = sorted(
                    p
                    for p in folder.iterdir()
                    if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png", ".bmp")
                )
                if not all_imgs:
                    raise CameraHardwareError(
                        f"No readable images found inside simulation folder: {folder}"
                    )
                decoded: list[BGRImage] = []
                for img_path in all_imgs:
                    loaded = cv2.imread(str(img_path), cv2.IMREAD_COLOR)
                    if loaded is None:
                        raise CameraHardwareError(f"Failed to decode simulation image: {img_path}")
                    decoded.append(validate_bgr_image(loaded, name=img_path.name))

                # First photo serves as top/front view; ensure last photo (expiry flap) is always included
                self._frames["top"] = decoded[0]
                side_pool = decoded[1:] if len(decoded) > 1 else decoded
                if len(side_pool) > 4:
                    # Pick 3 evenly spaced earlier sides + always include the final photo (expiry flap)
                    step = (len(side_pool) - 1) / 3.0
                    selected_sides = [
                        side_pool[int(round(i * step))] for i in range(3)
                    ] + [side_pool[-1]]
                else:
                    selected_sides = [side_pool[idx % len(side_pool)] for idx in range(4)]

                for angle, side_img in zip(VALID_ANGLES, selected_sides, strict=True):
                    src = angle_to_source(angle)
                    self._frames[src] = side_img
        else:
            top_w, top_h = self._config.top_resolution
            side_w, side_h = self._config.side_resolution
            self._frames["top"] = build_synthetic_carton_frame(
                top_w,
                top_h,
                title="PHARMASORT AUGMENTIN 1g",
                subtitle="14 FILM COATED TABLETS",
            )
            side_labels: dict[AngleDeg, str] = {
                0: "FRONT PANEL - 8921004",
                90: "EXP 11/2028  LOT 4092A",
                180: "STORE BELOW 25C DRY",
                270: "MFG 11/2025  PRICE 145 LE",
            }
            for angle in VALID_ANGLES:
                src = angle_to_source(angle)
                self._frames[src] = build_synthetic_carton_frame(
                    side_w,
                    side_h,
                    title=f"SIDE {angle} DEG",
                    subtitle=side_labels[angle],
                )

        self._is_open = True

    def close(self) -> None:
        self._is_open = False
        self._frames.clear()

    def capture_top(self) -> BGRImage:
        if not self._is_open:
            raise CameraHardwareError("FolderSimCameraBackend is not open.")
        return self._frames["top"].copy()

    def capture_side(self, angle_deg: AngleDeg = 0) -> BGRImage:
        if not self._is_open:
            raise CameraHardwareError("FolderSimCameraBackend is not open.")
        src = angle_to_source(angle_deg)
        return self._frames[src].copy()

    def trigger_side_macro_autofocus(self) -> bool:
        return self._is_open


class WindowsWebcamSimBackend:
    """
    Live webcam simulation backend for Windows/macOS laptops (`mode='webcam_sim'`).

    Uses a single connected USB/integrated webcam to serve live frames for both `capture_top`
    and `capture_side` during local workflow testing and `calibrate_cli.py` trials.
    """

    def __init__(
        self,
        config: CameraConfig,
        *,
        videocapture_factory: Any | None = None,
    ) -> None:
        self._config = config
        self._videocapture_factory = videocapture_factory or cv2.VideoCapture
        self._cap: Any | None = None
        self._lock = threading.Lock()
        self._is_open = False

    @property
    def is_open(self) -> bool:
        return self._is_open

    def open(self) -> None:
        if self._is_open:
            return
        idx = (
            self._config.top_device_path
            if self._config.top_device_path is not None
            else self._config.sim_webcam_index
        )
        api_pref = cv2.CAP_DSHOW if os.name == "nt" else cv2.CAP_ANY
        cap = self._videocapture_factory(idx, api_pref)
        if (cap is None or not cap.isOpened()) and api_pref != cv2.CAP_ANY:
            if cap is not None:
                cap.release()
            cap = self._videocapture_factory(idx)

        if cap is None or not cap.isOpened():
            if cap is not None:
                cap.release()
            raise CameraHardwareError(f"Could not open simulation webcam at index/path {idx!r}.")

        width, height = self._config.top_resolution
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        cap.set(cv2.CAP_PROP_FOURCC, float(cv2.VideoWriter.fourcc(*"MJPG")))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, float(width))
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, float(height))

        ok, frame = cap.read()
        if not ok or frame is None:
            cap.release()
            raise CameraHardwareError(f"Webcam {idx!r} opened, but failed to deliver a frame.")

        self._cap = cap
        self._is_open = True

    def close(self) -> None:
        self._is_open = False
        with self._lock:
            if self._cap is not None:
                self._cap.release()
                self._cap = None

    def _read_fresh_frame(self) -> BGRImage:
        if not self._is_open or self._cap is None:
            raise CameraHardwareError("WindowsWebcamSimBackend is not open.")
        with self._lock:
            for _ in range(max(1, self._config.top_v4l2_flush_frames)):
                self._cap.grab()
            ok, frame = self._cap.retrieve()
            if not ok or frame is None:
                ok, frame = self._cap.read()
        if not ok or frame is None:
            raise CameraHardwareError("Webcam failed to capture frame.")
        return validate_bgr_image(frame, name="webcam_frame")

    def capture_top(self) -> BGRImage:
        return self._read_fresh_frame()

    def capture_side(self, angle_deg: AngleDeg = 0) -> BGRImage:
        del angle_deg
        return self._read_fresh_frame()

    def trigger_side_macro_autofocus(self) -> bool:
        return False


class DualUsbWebcamBackend:
    """
    Production backend for 1 or 2 generic USB 2.0 webcams (`mode='usb_dual'`) on Raspberry Pi 5
    (V4L2) or Windows (DirectShow) — requires ZERO `picamera2` / CSI hardware!

    Engineered specifically for budget 480p/720p USB webcams:
    - Uses native camera resolution (avoids 1080p rejection on 480p USB2.0 sensors).
    - Captures a stationary 3-frame burst (`average_burst_frames`) to cut cheap CMOS sensor noise.
    - Gracefully falls back to sharing the Top webcam if only 1 USB webcam is connected.
    """

    def __init__(
        self,
        config: CameraConfig,
        *,
        videocapture_factory: Any | None = None,
    ) -> None:
        self._config = config
        self._videocapture_factory = videocapture_factory or cv2.VideoCapture
        self._top_cap: Any | None = None
        self._side_cap: Any | None = None
        self._top_lock = threading.Lock()
        self._side_lock = threading.Lock()
        self._is_open = False

    @property
    def is_open(self) -> bool:
        return self._is_open

    def _open_usb_device(self, dev: str | int) -> Any | None:
        api_pref = cv2.CAP_DSHOW if os.name == "nt" else cv2.CAP_V4L2
        cap = self._videocapture_factory(dev, api_pref)
        if cap is None or not cap.isOpened():
            if cap is not None:
                cap.release()
            cap = self._videocapture_factory(dev)
        if cap is None or not cap.isOpened():
            if cap is not None:
                cap.release()
            return None
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        ok, frame = cap.read()
        if not ok or frame is None:
            cap.release()
            return None
        return cap

    def open(self) -> None:
        if self._is_open:
            return
        top_dev: str | int = (
            self._config.top_device_path if self._config.top_device_path is not None else 0
        )
        top_cap = self._open_usb_device(top_dev)
        if top_cap is None:
            raise CameraHardwareError(f"Could not open Top USB webcam at {top_dev!r}.")

        side_dev: str | int = self._config.side_usb_device
        side_cap = None if side_dev == top_dev else self._open_usb_device(side_dev)

        self._top_cap = top_cap
        self._side_cap = side_cap  # None means single-webcam shared fallback
        self._is_open = True

    def close(self) -> None:
        self._is_open = False
        with self._top_lock:
            if self._top_cap is not None:
                self._top_cap.release()
                self._top_cap = None
        with self._side_lock:
            if self._side_cap is not None:
                self._side_cap.release()
                self._side_cap = None

    def _grab_burst(self, cap: Any, lock: threading.Lock) -> BGRImage:
        burst_n = max(1, min(5, int(self._config.usb_burst_frames)))
        frames: list[BGRImage] = []
        with lock:
            for _ in range(max(1, self._config.top_v4l2_flush_frames)):
                cap.grab()
            for _ in range(burst_n):
                ok, frame = cap.read()
                if ok and frame is not None:
                    frames.append(validate_bgr_image(frame, name="usb_webcam_frame"))
        if not frames:
            raise CameraHardwareError("Generic USB webcam failed to deliver any frames.")
        return average_burst_frames(frames)

    def capture_top(self) -> BGRImage:
        if not self._is_open or self._top_cap is None:
            raise CameraHardwareError("DualUsbWebcamBackend is not open.")
        return self._grab_burst(self._top_cap, self._top_lock)

    def capture_side(self, angle_deg: AngleDeg = 0) -> BGRImage:
        del angle_deg
        if not self._is_open or self._top_cap is None:
            raise CameraHardwareError("DualUsbWebcamBackend is not open.")
        if self._side_cap is not None:
            return self._grab_burst(self._side_cap, self._side_lock)
        return self._grab_burst(self._top_cap, self._top_lock)

    def trigger_side_macro_autofocus(self) -> bool:
        return False


def create_backend(config: CameraConfig) -> CameraBackend:
    """Instantiate the appropriate CameraBackend implementation for `config.mode`."""
    if config.mode == "rpi5":
        return RPi5DualCameraBackend(config)
    if config.mode == "usb_dual":
        return DualUsbWebcamBackend(config)
    if config.mode == "webcam_sim":
        return WindowsWebcamSimBackend(config)
    if config.mode == "folder_sim":
        return FolderSimCameraBackend(config)
    raise ValueError(f"Unsupported camera mode: {config.mode!r}")
