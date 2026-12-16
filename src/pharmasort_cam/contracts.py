"""Typed interface contracts shared between Section 5, Section 6, Section 7, and Section 8."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

import numpy as np
from numpy.typing import NDArray

AngleDeg = Literal[0, 90, 180, 270]
VALID_ANGLES: tuple[AngleDeg, ...] = (0, 90, 180, 270)

FrameSource = Literal["top", "side_0", "side_90", "side_180", "side_270"]
CameraMode = Literal["rpi5", "usb_dual", "webcam_sim", "folder_sim"]
SideSensorProfile = Literal["hdr_glossy", "full_12mp"]
OcrEnhanceMode = Literal["inkjet", "debossed", "auto"]

BGRImage = NDArray[np.uint8]


def angle_to_source(angle: AngleDeg) -> FrameSource:
    """Map a turntable angle (0, 90, 180, 270) to its canonical FrameSource key."""
    mapping: dict[AngleDeg, FrameSource] = {
        0: "side_0",
        90: "side_90",
        180: "side_180",
        270: "side_270",
    }
    if angle not in mapping:
        raise ValueError(f"Unsupported turntable angle: {angle!r}. Expected one of {VALID_ANGLES}.")
    return mapping[angle]


@dataclass(frozen=True, slots=True)
class FrameMetadata:
    """Per-frame quality and timing diagnostics captured during an inspection cycle."""

    source: FrameSource
    angle_deg: AngleDeg
    width: int
    height: int
    sharpness_score: float
    attempts_used: int
    is_blur_warning: bool
    capture_latency_ms: float


@dataclass(frozen=True, slots=True)
class InspectionBundle:
    """
    Complete multi-angle optical payload for one medicine carton.

    - Delivered to Section 7 (Team Kareem — YOLOv8n & PaddleOCR):
      `top_image`, `side_images`, and `side_images_ordered`.
    - Delivered to Section 8 (Team Ziad — Dashboard & SQLite):
      `thumbnails_jpeg`, `metadata`, and `to_dashboard_summary()`.
    """

    box_id: str
    captured_at_iso: str
    top_image: BGRImage
    side_images: dict[AngleDeg, BGRImage]
    thumbnails_jpeg: dict[FrameSource, bytes]
    metadata: dict[FrameSource, FrameMetadata]
    total_cycle_ms: float

    @property
    def side_images_ordered(self) -> list[BGRImage]:
        """Return the 4 side images strictly ordered as [0°, 90°, 180°, 270°]."""
        return [self.side_images[angle] for angle in VALID_ANGLES]

    @property
    def has_blur_warnings(self) -> bool:
        """True if any captured frame remained below its sharpness threshold after retries."""
        return any(meta.is_blur_warning for meta in self.metadata.values())

    def to_dashboard_summary(self) -> dict[str, Any]:
        """Return JSON-serializable metadata summary for Section 8 SQLite/Dashboard logging."""
        return {
            "box_id": self.box_id,
            "captured_at_iso": self.captured_at_iso,
            "total_cycle_ms": round(self.total_cycle_ms, 2),
            "has_blur_warnings": self.has_blur_warnings,
            "thumbnail_sizes_bytes": {k: len(v) for k, v in self.thumbnails_jpeg.items()},
            "frames": {
                src: {
                    "angle_deg": meta.angle_deg,
                    "resolution": f"{meta.width}x{meta.height}",
                    "sharpness_score": round(meta.sharpness_score, 2),
                    "attempts_used": meta.attempts_used,
                    "is_blur_warning": meta.is_blur_warning,
                    "capture_latency_ms": round(meta.capture_latency_ms, 2),
                }
                for src, meta in self.metadata.items()
            },
        }
