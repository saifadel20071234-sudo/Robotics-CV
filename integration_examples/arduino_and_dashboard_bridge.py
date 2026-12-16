"""
Example Integration Bridge: Raspberry Pi 5 <-> Arduino (Section 5) & SQLite Dashboard (Section 8).

Shows the exact minimal glue code needed to connect:
1. IR sensor trigger from Arduino -> `DualCameraManager.capture_inspection_bundle(rotate_fn=...)`
2. `PharmaSortInspector.inspect_bundle(bundle)` -> `ROUTE_VALID_BIN` / `ROUTE_EXPIRED_BIN` / `ROUTE_REVIEW_BIN`
3. Send 1-byte sorting command back to Arduino (`V`, `E`, `R`) + insert JSON/thumbnails into SQLite!
"""

from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path

from pharmasort_ai.dashboard_client import DEFAULT_DASHBOARD_URL, push_inspection_to_dashboard
from pharmasort_ai.pipeline import InspectionResult, PharmaSortInspector, StreamingBoxInspector
from pharmasort_cam.camera_manager import DualCameraManager
from pharmasort_cam.config import CameraConfig
from pharmasort_cam.contracts import VALID_ANGLES, AngleDeg, InspectionBundle
from pharmasort_cam.preprocessor import is_turntable_occupied

# On PharmaSort v3.0's 2-way Y-Chute diverter gate:
# - 'V' routes Left (Valid / Not Expired, confidence >= 70%)
# - 'E' and 'R' both route Right (Expired OR Manual Review / confidence < 70%)
HARDWARE_CMD_MAP: dict[str, bytes] = {
    "ROUTE_VALID_BIN": b"V\n",      # Left chute: Valid Medicine bin
    "ROUTE_EXPIRED_BIN": b"E\n",    # Right chute: Expired Medicine bin
    "ROUTE_REVIEW_BIN": b"R\n",     # Right chute: Manual Review (unreadable or < 70% confidence)
}


def init_dashboard_db(db_path: Path) -> sqlite3.Connection:
    """Create the Section 8 SQLite table storing inspection results and ~640px JPEG thumbnails."""
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS inspections (
            box_id TEXT PRIMARY KEY,
            captured_at TEXT NOT NULL,
            drug_class_id TEXT NOT NULL,
            english_name TEXT NOT NULL,
            arabic_name TEXT NOT NULL,
            confidence REAL NOT NULL,
            expiry_date TEXT,
            status TEXT NOT NULL,
            hardware_action TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            top_thumbnail_jpeg BLOB
        )
        """
    )
    conn.commit()
    return conn


def save_to_dashboard(conn: sqlite3.Connection, bundle: InspectionBundle, result: InspectionResult) -> None:
    payload = result.to_dashboard_payload()
    conn.execute(
        """
        INSERT OR REPLACE INTO inspections (
            box_id, captured_at, drug_class_id, english_name, arabic_name,
            confidence, expiry_date, status, hardware_action, payload_json, top_thumbnail_jpeg
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            result.box_id,
            result.captured_at_iso,
            result.drug.class_id,
            result.drug.english_name,
            result.drug.arabic_name,
            result.drug.confidence,
            result.expiry.expiry_date_iso,
            result.expiry.status,
            result.expiry.hardware_action,
            json.dumps(payload, ensure_ascii=False),
            bundle.thumbnails_jpeg.get("top"),
        ),
    )
    conn.commit()


def run_production_loop_example(
    serial_port: str = "/dev/ttyACM0",
    baudrate: int = 115200,
    rotate_timeout_s: float = 10.0,
    post_360_delay_s: float = 1.0,
    camera_auto_trigger: bool = True,
    dashboard_url: str = DEFAULT_DASHBOARD_URL,
    edge_api_key: str | None = None,
) -> None:
    """
    100% Autonomous Standalone Pipelined Production Loop on Raspberry Pi 5:
    1. Everything stays IDLE until Ultrasonic 1 (< 14 cm) starts Motor 1.
    2. Ultrasonic 2 (< 14 cm) stops Motor 1 and Servo 1 (~200°) pushes carton onto turntable.
    3. Camera pixel-presence detection (`is_turntable_occupied`, or Arduino `BOX_READY`)
       automatically triggers 360° inspection (`0° -> 90° -> 180° -> 270°`):
       each frame is processed immediately in a background thread (`StreamingBoxInspector`)
       while the turntable rotates to the next 90° stop.
    4. After 360° finishes + `post_360_delay_s` (1.0s), Pi sends `PUSH_EXIT` (Servo 2 ~180°)
       and sends the sorting verdict (`V` / `E` / `R`) for Servo 3 (Y-Chute) while Ultrasonic 3
       (< 14 cm) drives Motor 2 to deliver the box to Left (Valid) or Right (Expired/Review).
    5. Pushes inspection data + images live over Wi-Fi to the FastAPI Command Center.
    """
    import serial  # pip install pyserial

    conn = init_dashboard_db(Path("pharmasort_dashboard.db"))
    inspector = PharmaSortInspector(artifacts_dir=Path("artifacts"), enable_batch_db_fallback=False)
    # Generic USB webcams mode (`usb_dual`): works on RPi 5 with budget 480p/720p USB webcams
    # (3-frame burst noise reduction + relaxed blur threshold + automatic 2.5x OCR upscaling)
    cfg = CameraConfig(
        mode="usb_dual",
        top_device_path=0,
        side_usb_device=1,
        usb_burst_frames=3,
        side_blur_threshold=25.0,
        top_blur_threshold=25.0,
    )

    with serial.Serial(serial_port, baudrate=baudrate, timeout=0.3) as ser, DualCameraManager(cfg) as cam:

        def rotate_turntable(angle_deg: AngleDeg) -> None:
            ser.write(f"ROTATE:{angle_deg}\n".encode())
            deadline = time.monotonic() + rotate_timeout_s
            while time.monotonic() < deadline:
                line = ser.readline().decode("utf-8", errors="ignore").strip()
                if line in ("ROTATE_DONE", f"EVT:TURNTABLE_AT:{angle_deg}"):
                    return
            raise TimeoutError(
                f"Arduino did not acknowledge ROTATE:{angle_deg} within {rotate_timeout_s:.1f}s."
            )

        print(f"PharmaSort v3.0 pipelined autonomous loop ready on {serial_port} -> {dashboard_url}")
        while True:
            triggered = False
            if ser.in_waiting:
                trigger = ser.readline().decode("utf-8", errors="ignore").strip()
                if trigger in ("BOX_READY", "EVT:START_INSPECT", "EVT:US2_DETECTED"):
                    triggered = True

            # Visual pixel-presence trigger: start as soon as the camera sees a carton on the turntable
            if not triggered and camera_auto_trigger:
                preview = cam._backend.capture_top()
                occupied, _ = is_turntable_occupied(preview)
                if occupied:
                    triggered = True

            if not triggered:
                time.sleep(0.15)
                continue

            box_id = cam.start_session()
            streamer = StreamingBoxInspector(inspector, box_id=box_id)
            try:
                for idx, angle in enumerate(VALID_ANGLES):
                    if idx > 0:
                        rotate_turntable(angle)
                    cam.capture_angle(angle)
                    assert cam._session is not None
                    if angle == 0 and cam._session.top_image is not None:
                        streamer.submit_top(cam._session.top_image)
                    streamer.submit_side(angle, cam._session.side_images[angle])
                bundle = cam.finalize_bundle()
            except TimeoutError as exc:
                print(f"[WARN] Turntable timeout: {exc} -> routing box to review chute ('R')")
                ser.write(HARDWARE_CMD_MAP["ROUTE_REVIEW_BIN"])
                continue

            # Join overlapped background AI threads (frames already processed during 90° rotations!)
            result = streamer.finalize(has_blur_warnings=bundle.has_blur_warnings)

            # 1s pause after 360°, then position Servo 3 (Y-Chute) and command Servo 2 (Exit Push)
            if post_360_delay_s > 0:
                time.sleep(post_360_delay_s)
            cmd = HARDWARE_CMD_MAP[result.expiry.hardware_action]
            ser.write(cmd)
            ser.write(b"PUSH_EXIT\n")

            # Push live over Wi-Fi to FastAPI Command Center (WebSocket broadcast to phones/laptops)
            try:
                ack = push_inspection_to_dashboard(
                    result,
                    bundle=bundle,
                    dashboard_url=dashboard_url,
                    edge_api_key=edge_api_key,
                )
                uid = ack.get("inspection_uid", result.box_id)
            except Exception as exc:
                print(f"[WARN] Live Dashboard push failed ({exc}); saved to local SQLite backup.")
                save_to_dashboard(conn, bundle, result)
                uid = result.box_id

            print(
                f"[{uid}] {result.drug.english_name} ({result.drug.arabic_name}) | "
                f"EXP={result.expiry.expiry_date_iso} -> {result.expiry.status} ({cmd.decode().strip()})"
            )

            # Wait briefly until box leaves the turntable so camera_auto_trigger doesn't double-scan it
            if camera_auto_trigger:
                time.sleep(2.0)
