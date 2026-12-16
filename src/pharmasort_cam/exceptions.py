"""Custom exception hierarchy for PharmaSort v3.0 Section 6 (Camera & Preprocessing)."""

from __future__ import annotations


class PharmaSortCameraError(Exception):
    """Base exception for all Section 6 camera and image preprocessing errors."""


class CameraHardwareError(PharmaSortCameraError):
    """Raised when a physical camera fails to open, configure, or return frames."""


class CameraSessionError(PharmaSortCameraError):
    """Raised when turntable session lifecycle methods are called out of order."""


class InvalidROIError(PharmaSortCameraError):
    """Raised when an empty, corrupted, or out-of-bounds image/ROI is provided."""
