"""Camera backends for Raspberry Pi 5 hardware and Windows/CI simulation."""

from pharmasort_cam.backends.base import CameraBackend
from pharmasort_cam.backends.rpi5_backend import RPi5DualCameraBackend, discover_top_v4l2_device
from pharmasort_cam.backends.sim_backend import (
    FolderSimCameraBackend,
    WindowsWebcamSimBackend,
    build_synthetic_carton_frame,
    create_backend,
)

__all__ = [
    "CameraBackend",
    "FolderSimCameraBackend",
    "RPi5DualCameraBackend",
    "WindowsWebcamSimBackend",
    "build_synthetic_carton_frame",
    "create_backend",
    "discover_top_v4l2_device",
]
