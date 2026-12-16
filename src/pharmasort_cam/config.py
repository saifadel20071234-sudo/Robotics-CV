"""Validated configuration for PharmaSort v3.0 dual-camera hardware and preprocessing."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast

from pharmasort_cam.contracts import CameraMode, SideSensorProfile


@dataclass(frozen=True, slots=True)
class CameraConfig:
    """
    Configuration for Section 6 cameras, turntable settling, blur gating, and thumbnails.

    Hardware constraints enforced automatically:
    - Sony IMX708 on-sensor HDR (`hdr_glossy`) runs strictly at binned `2304x1296`.
    - Full 12MP (`full_12mp`) runs at `4608x2592` with on-sensor HDR disabled.
    """

    mode: CameraMode = "rpi5"

    # Side camera: Raspberry Pi Camera Module 3 (IMX708 via Picamera2)
    side_camera_num: int = 0
    side_profile: SideSensorProfile = "hdr_glossy"
    side_lens_position_dioptres: float = 5.71  # ~17.5 cm working distance (1 / 0.175m)
    side_exposure_limit_us: int | None = 8000  # <= 8ms freezes subtle mechanical vibration
    mains_flicker_hz: Literal[50, 60] = 50     # Egypt AC mains frequency (50 Hz)

    # Top camera: Logitech C920 / C922 Pro (USB 3.0 via OpenCV V4L2 MJPG)
    top_device_path: str | int | None = None
    top_resolution: tuple[int, int] = (1920, 1080)
    top_fps: int = 30
    top_v4l2_flush_frames: int = 4
    top_lock_autofocus: bool = True
    top_manual_focus: int = 0
    top_lock_auto_exposure: bool = False
    top_manual_exposure: int = 150

    # Turntable synchronization & Laplacian quality gate
    settling_delay_ms: int = 120
    retry_extra_delay_ms: int = 60
    max_capture_attempts: int = 3
    blur_roi_fraction: float = 0.60
    side_blur_threshold: float = 110.0
    top_blur_threshold: float = 85.0
    side_use_top_patch_blur: bool = True

    # Section 8 dashboard thumbnails
    thumbnail_max_dim: int = 640
    thumbnail_jpeg_quality: int = 80

    # Generic USB webcam mode (`mode="usb_dual"` — works with cheap 480p/720p USB2.0 webcams on RPi5 & Windows)
    side_usb_device: str | int = 1
    usb_burst_frames: int = 3

    # Simulation settings (Windows dev / CI testing)
    sim_folder_path: Path | None = None
    sim_webcam_index: int = 0

    def __post_init__(self) -> None:
        if self.mode not in ("rpi5", "usb_dual", "webcam_sim", "folder_sim"):
            raise ValueError(f"Invalid CameraMode: {self.mode!r}")
        if self.side_profile not in ("hdr_glossy", "full_12mp"):
            raise ValueError(f"Invalid SideSensorProfile: {self.side_profile!r}")
        if not (0.0 <= self.side_lens_position_dioptres <= 15.0):
            raise ValueError("side_lens_position_dioptres must be between 0.0 and 15.0 dioptres.")
        if self.settling_delay_ms < 0 or self.retry_extra_delay_ms < 0:
            raise ValueError("Settling and retry delays must be non-negative.")
        if self.max_capture_attempts < 1:
            raise ValueError("max_capture_attempts must be >= 1.")
        if not (0.1 <= self.blur_roi_fraction <= 1.0):
            raise ValueError("blur_roi_fraction must be within [0.1, 1.0].")
        if self.side_blur_threshold < 0.0 or self.top_blur_threshold < 0.0:
            raise ValueError("Blur thresholds must be non-negative.")
        if self.thumbnail_max_dim < 64:
            raise ValueError("thumbnail_max_dim must be >= 64 pixels.")
        if not (10 <= self.thumbnail_jpeg_quality <= 100):
            raise ValueError("thumbnail_jpeg_quality must be within [10, 100].")
        if self.top_v4l2_flush_frames < 0:
            raise ValueError("top_v4l2_flush_frames must be >= 0.")

    @property
    def side_resolution(self) -> tuple[int, int]:
        """Return IMX708 sensor resolution matching the active HDR profile."""
        if self.side_profile == "hdr_glossy":
            return (2304, 1296)
        return (4608, 2592)

    @property
    def side_hdr_enabled(self) -> bool:
        """True when on-sensor IMX708 Wide Dynamic Range should be enabled."""
        return self.side_profile == "hdr_glossy"

    @classmethod
    def from_env(cls) -> CameraConfig:
        """Load configuration from PHARMASORT_* environment variables with safe defaults."""
        default_mode = "rpi5" if os.name != "nt" else "folder_sim"
        raw_mode = os.getenv("PHARMASORT_CAM_MODE", default_mode).strip().lower()
        if raw_mode not in ("rpi5", "usb_dual", "webcam_sim", "folder_sim"):
            raise ValueError(f"Unsupported PHARMASORT_CAM_MODE={raw_mode!r}")

        raw_profile = os.getenv("PHARMASORT_SIDE_PROFILE", "hdr_glossy").strip().lower()
        if raw_profile not in ("hdr_glossy", "full_12mp"):
            raise ValueError(f"Unsupported PHARMASORT_SIDE_PROFILE={raw_profile!r}")

        top_dev_env = os.getenv("PHARMASORT_TOP_CAM_DEV")
        top_dev: str | int | None = None
        if top_dev_env is not None and top_dev_env.strip():
            stripped = top_dev_env.strip()
            top_dev = int(stripped) if stripped.isdigit() else stripped

        sim_dir_env = os.getenv("PHARMASORT_SIM_DIR")
        sim_dir = Path(sim_dir_env) if sim_dir_env else None

        return cls(
            mode=cast(CameraMode, raw_mode),
            side_profile=cast(SideSensorProfile, raw_profile),
            side_lens_position_dioptres=float(os.getenv("PHARMASORT_LENS_DIOPTRES", "5.71")),
            top_device_path=top_dev,
            settling_delay_ms=int(os.getenv("PHARMASORT_SETTLE_MS", "120")),
            side_blur_threshold=float(os.getenv("PHARMASORT_SIDE_BLUR_MIN", "110.0")),
            top_blur_threshold=float(os.getenv("PHARMASORT_TOP_BLUR_MIN", "85.0")),
            sim_folder_path=sim_dir,
        )
