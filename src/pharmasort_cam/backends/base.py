"""Hardware Abstraction Layer (HAL) protocol for dual-camera capture backends."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from pharmasort_cam.contracts import AngleDeg, BGRImage


@runtime_checkable
class CameraBackend(Protocol):
    """Protocol implemented by RPi5 hardware backend and Windows/CI simulation backends."""

    @property
    def is_open(self) -> bool:
        """Return True if both logical camera streams are initialized and ready."""
        ...

    def open(self) -> None:
        """Initialize camera hardware or simulation streams."""
        ...

    def close(self) -> None:
        """Idempotently release all camera resources."""
        ...

    def capture_top(self) -> BGRImage:
        """Capture one fresh BGR uint8 frame from the top camera (Logitech C920)."""
        ...

    def capture_side(self, angle_deg: AngleDeg = 0) -> BGRImage:
        """Capture one fresh BGR uint8 frame from the side camera (RPi Camera Module 3)."""
        ...

    def trigger_side_macro_autofocus(self) -> bool:
        """
        Run a one-shot macro autofocus recovery cycle on the side camera if supported.

        Returns True if an autofocus cycle executed successfully, False otherwise.
        """
        ...
