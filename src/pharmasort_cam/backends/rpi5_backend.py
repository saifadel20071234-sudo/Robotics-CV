"""
Production Raspberry Pi 5 dual-camera backend:
- Side Camera: RPi Camera Module 3 (Sony IMX708) via `picamera2` + `libcamera`
- Top Camera:  Logitech C920 / C922 Pro via `OpenCV` (`CAP_V4L2` + `MJPG`)
"""

from __future__ import annotations

import contextlib
import glob
import logging
import threading
import time
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from pharmasort_cam.config import CameraConfig
from pharmasort_cam.contracts import AngleDeg, BGRImage
from pharmasort_cam.exceptions import CameraHardwareError
from pharmasort_cam.preprocessor import validate_bgr_image

logger = logging.getLogger(__name__)


def discover_top_v4l2_device(
    configured_device: str | int | None,
    *,
    by_id_dir: str = "/dev/v4l/by-id",
) -> str | int:
    """
    Resolve a deterministic V4L2 device path for the USB top camera on Raspberry Pi 5.

    On RPi 5 Bookworm, PiSP and RP1-CFE register numerous `/dev/video*` nodes whose numbers
    can shift across reboots. Scanning `/dev/v4l/by-id/*-video-index0` avoids CSI collisions.
    """
    if configured_device is not None:
        if isinstance(configured_device, str) and not configured_device.strip():
            raise CameraHardwareError("Configured top_device_path cannot be an empty string.")
        return configured_device

    base = Path(by_id_dir)
    if not base.is_dir():
        raise CameraHardwareError(
            f"V4L2 persistent directory {by_id_dir!r} not found. "
            "Set PHARMASORT_TOP_CAM_DEV explicitly or use mode='webcam_sim' / 'folder_sim' on Windows."
        )

    candidates = sorted(glob.glob(str(base / "*-video-index0")))
    if not candidates:
        all_entries = sorted(glob.glob(str(base / "*")))
        candidates = [p for p in all_entries if "pisp" not in p.lower() and "csi" not in p.lower()]

    if not candidates:
        raise CameraHardwareError(
            "No USB V4L2 camera found under /dev/v4l/by-id/. "
            "Verify connection with `v4l2-ctl --list-devices`."
        )

    # Prefer Logitech C920 / C922 explicitly when multiple USB cameras exist
    for pattern in ("c920", "c922", "046d", "logitech", "webcam"):
        for candidate in candidates:
            if pattern in Path(candidate).name.lower():
                return candidate

    return candidates[0]


class RPi5DualCameraBackend:
    """
    Hardware backend driving RPi Camera Module 3 (`picamera2`) and Logitech C920 (`CAP_V4L2`).

    Enforces all five RPi 5 hardware invariants:
    1. Toggles IMX708 hardware HDR (`2304x1296`) BEFORE instantiating `Picamera2`.
    2. Requests `"RGB888"` in `picamera2` so `libcamera` outputs native OpenCV `BGR` byte order.
    3. Discovers Logitech C920 via `/dev/v4l/by-id/*-video-index0`.
    4. Configures `MJPG` BEFORE setting `1920x1080` resolution on V4L2 to prevent USB bandwidth throttling.
    5. Sets `CAP_PROP_BUFFERSIZE=1` and flushes stale ring-buffer frames via `grab()` before `retrieve()`.
    """

    def __init__(
        self,
        config: CameraConfig,
        *,
        picamera2_cls: Any | None = None,
        imx708_cls: Any | None = None,
        libcamera_controls: Any | None = None,
        videocapture_factory: Any | None = None,
        v4l2_by_id_dir: str = "/dev/v4l/by-id",
    ) -> None:
        self._config = config
        self._picamera2_cls = picamera2_cls
        self._imx708_cls = imx708_cls
        self._libcamera_controls = libcamera_controls
        self._videocapture_factory = videocapture_factory or cv2.VideoCapture
        self._v4l2_by_id_dir = v4l2_by_id_dir

        self._picam2: Any | None = None
        self._top_cap: Any | None = None
        self._side_lock = threading.Lock()
        self._top_lock = threading.Lock()
        self._is_open = False

    @property
    def is_open(self) -> bool:
        return self._is_open

    def _load_picamera_dependencies(self) -> tuple[Any, Any, Any]:
        picam_cls = self._picamera2_cls
        imx_cls = self._imx708_cls
        controls_mod = self._libcamera_controls

        if picam_cls is None or controls_mod is None:
            try:
                from libcamera import controls as lc_controls
                from picamera2 import Picamera2

                picam_cls = picam_cls or Picamera2
                controls_mod = controls_mod or lc_controls
            except ImportError as exc:
                raise CameraHardwareError(
                    "Failed to import `picamera2` / `libcamera`. On Raspberry Pi OS Bookworm, "
                    "install `sudo apt install -y python3-picamera2` and create venv with "
                    "`python3 -m venv --system-site-packages .venv`."
                ) from exc

        if imx_cls is None:
            try:
                from picamera2.devices.imx708 import IMX708

                imx_cls = IMX708
            except ImportError:
                imx_cls = None

        return picam_cls, imx_cls, controls_mod

    def _open_side_camera(self) -> None:
        picam_cls, imx_cls, controls_mod = self._load_picamera_dependencies()
        self._libcamera_controls = controls_mod

        # Rule 1: Toggle IMX708 on-sensor Wide Dynamic Range BEFORE opening Picamera2
        if imx_cls is not None:
            try:
                with imx_cls(self._config.side_camera_num) as sensor_dev:
                    sensor_dev.set_sensor_hdr_mode(self._config.side_hdr_enabled)
                logger.info(
                    "Configured IMX708 on-sensor HDR=%s for camera %d",
                    self._config.side_hdr_enabled,
                    self._config.side_camera_num,
                )
            except Exception as exc:  # pragma: no cover - defensive hardware log
                logger.warning("Could not toggle IMX708 sensor HDR subdevice control: %s", exc)

        try:
            picam = picam_cls(self._config.side_camera_num)
            # Rule 2: "RGB888" in libcamera outputs BGR uint8 array directly compatible with OpenCV
            still_cfg = picam.create_still_configuration(
                main={
                    "size": self._config.side_resolution,
                    "format": "RGB888",
                },
                buffer_count=2,
            )
            picam.configure(still_cfg)
            picam.start()

            cam_controls: dict[str, Any] = {
                "AfMode": controls_mod.AfModeEnum.Manual,
                "LensPosition": float(self._config.side_lens_position_dioptres),
            }
            if (
                self._config.side_exposure_limit_us is not None
                and hasattr(controls_mod, "AeExposureModeEnum")
            ):
                cam_controls["AeExposureMode"] = controls_mod.AeExposureModeEnum.Short

            if hasattr(controls_mod, "AeFlickerModeEnum") and hasattr(
                controls_mod.AeFlickerModeEnum, "Manual"
            ):
                period_us = 10000 if self._config.mains_flicker_hz == 50 else 8333
                cam_controls["AeFlickerMode"] = controls_mod.AeFlickerModeEnum.Manual
                cam_controls["AeFlickerPeriod"] = period_us

            picam.set_controls(cam_controls)
            time.sleep(0.30)  # Allow VCM lens coil and ISP AE/AWB to settle
            self._picam2 = picam
        except Exception as exc:
            if self._picam2 is not None:
                with contextlib.suppress(Exception):
                    self._picam2.close()
                self._picam2 = None
            raise CameraHardwareError(
                f"Failed to initialize RPi Camera Module 3 (IMX708): {exc}"
            ) from exc

    def _open_top_camera(self) -> None:
        device = discover_top_v4l2_device(
            self._config.top_device_path,
            by_id_dir=self._v4l2_by_id_dir,
        )
        cap = self._videocapture_factory(device, cv2.CAP_V4L2)
        if cap is None or not cap.isOpened():
            if cap is not None:
                cap.release()
            raise CameraHardwareError(f"Failed to open top USB camera via V4L2 at {device!r}.")

        try:
            width, height = self._config.top_resolution
            # Rule 4 & 5: Buffer size = 1, set MJPG FOURCC BEFORE setting 1080p dimensions
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            cap.set(cv2.CAP_PROP_FOURCC, float(cv2.VideoWriter.fourcc(*"MJPG")))
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, float(width))
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, float(height))
            cap.set(cv2.CAP_PROP_FPS, float(self._config.top_fps))

            if self._config.top_lock_autofocus:
                cap.set(cv2.CAP_PROP_AUTOFOCUS, 0)
                cap.set(cv2.CAP_PROP_FOCUS, float(self._config.top_manual_focus))

            if self._config.top_lock_auto_exposure:
                # V4L2 UVC manual exposure mode = 1 (aperture priority = 3)
                cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 1)
                cap.set(cv2.CAP_PROP_EXPOSURE, float(self._config.top_manual_exposure))

            ok, warm_frame = cap.read()
            if not ok or warm_frame is None:
                raise CameraHardwareError(
                    f"Top USB camera at {device!r} opened, but warm-up frame read failed."
                )
            self._top_cap = cap
            logger.info("Opened top USB camera at %r (%dx%d MJPG)", device, width, height)
        except Exception as exc:
            cap.release()
            if isinstance(exc, CameraHardwareError):
                raise
            raise CameraHardwareError(f"Error configuring top USB camera {device!r}: {exc}") from exc

    def open(self) -> None:
        """Open both CSI side camera and USB top camera atomically (rolls back on partial failure)."""
        if self._is_open:
            return
        self._open_side_camera()
        try:
            self._open_top_camera()
        except Exception:
            self.close()
            raise
        self._is_open = True

    def close(self) -> None:
        """Idempotently stop and release both camera handles."""
        self._is_open = False
        with self._side_lock:
            if self._picam2 is not None:
                with contextlib.suppress(Exception):
                    self._picam2.stop()
                with contextlib.suppress(Exception):
                    self._picam2.close()
                self._picam2 = None

        with self._top_lock:
            if self._top_cap is not None:
                with contextlib.suppress(Exception):
                    self._top_cap.release()
                self._top_cap = None

    def capture_side(self, angle_deg: AngleDeg = 0) -> BGRImage:
        """Capture one high-resolution BGR frame from RPi Camera Module 3."""
        del angle_deg  # Physical turntable rotates the carton in front of the fixed side camera
        if not self._is_open or self._picam2 is None:
            raise CameraHardwareError("Side camera is not open. Call open() first.")

        with self._side_lock:
            try:
                frame = self._picam2.capture_array("main")
            except Exception as exc:
                raise CameraHardwareError(f"Picamera2 side frame capture failed: {exc}") from exc

        if isinstance(frame, np.ndarray) and frame.ndim == 3 and frame.shape[2] == 4:
            frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)

        return validate_bgr_image(frame, name="side_frame")

    def capture_top(self) -> BGRImage:
        """Flush stale V4L2 buffered frames and capture one fresh 1080p BGR frame from Logitech C920."""
        if not self._is_open or self._top_cap is None:
            raise CameraHardwareError("Top camera is not open. Call open() first.")

        with self._top_lock:
            flush_count = self._config.top_v4l2_flush_frames
            if flush_count > 0:
                for _ in range(flush_count):
                    self._top_cap.grab()
                ok, frame = self._top_cap.retrieve()
            else:
                ok, frame = self._top_cap.read()

        if not ok or frame is None:
            raise CameraHardwareError("Failed to read fresh frame from top USB camera (Logitech C920).")

        return validate_bgr_image(frame, name="top_frame")

    def trigger_side_macro_autofocus(self) -> bool:
        """Run a one-shot Macro PDAF cycle on IMX708 and relock manual focus at the converged distance."""
        if not self._is_open or self._picam2 is None or self._libcamera_controls is None:
            return False

        controls_mod = self._libcamera_controls
        with self._side_lock:
            try:
                af_controls: dict[str, Any] = {"AfMode": controls_mod.AfModeEnum.Auto}
                if hasattr(controls_mod, "AfRangeEnum"):
                    af_controls["AfRange"] = controls_mod.AfRangeEnum.Macro
                self._picam2.set_controls(af_controls)
                converged = bool(self._picam2.autofocus_cycle())

                locked_pos = float(self._config.side_lens_position_dioptres)
                if hasattr(self._picam2, "capture_metadata"):
                    meta = self._picam2.capture_metadata()
                    if isinstance(meta, dict) and meta.get("LensPosition") is not None:
                        locked_pos = float(meta["LensPosition"])

                self._picam2.set_controls(
                    {
                        "AfMode": controls_mod.AfModeEnum.Manual,
                        "LensPosition": locked_pos,
                    }
                )
                return converged
            except Exception as exc:
                logger.warning("Side macro autofocus recovery failed: %s", exc)
                return False
