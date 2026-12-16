"""Shared synthetic fixtures for PharmaSort v3.0 Section 6 unit & integration tests."""

from __future__ import annotations

import cv2
import numpy as np
import pytest

from pharmasort_cam.backends.sim_backend import build_synthetic_carton_frame
from pharmasort_cam.contracts import BGRImage


@pytest.fixture()
def sharp_carton_frame() -> BGRImage:
    """High-contrast sharp synthetic carton frame (1280x720 for fast unit test execution)."""
    return build_synthetic_carton_frame(
        1280,
        720,
        title="AUGMENTIN 1000MG",
        subtitle="EXP 11/2028  LOT 4092A",
    )


@pytest.fixture()
def blurry_carton_frame(sharp_carton_frame: BGRImage) -> BGRImage:
    """Heavily defocused/motion-blurred carton frame."""
    return np.ascontiguousarray(
        cv2.GaussianBlur(sharp_carton_frame, (45, 45), sigmaX=15.0),
        dtype=np.uint8,
    )


@pytest.fixture()
def inkjet_expiry_crop() -> BGRImage:
    """Small (<48px tall) high-contrast inkjet expiry crop requiring bicubic upscaling."""
    crop = np.full((30, 170, 3), 235, dtype=np.uint8)
    cv2.putText(
        crop,
        "EXP 11/28",
        (8, 23),
        cv2.FONT_HERSHEY_PLAIN,
        1.4,
        (20, 20, 20),
        2,
        cv2.LINE_8,
    )
    return crop


@pytest.fixture()
def debossed_expiry_crop() -> BGRImage:
    """Low-contrast inkless debossed expiry stamp under grazing light (grayscale std < 24)."""
    crop = np.full((56, 220, 3), 192, dtype=np.uint8)
    # Subtle shadow/highlight relief (+/- 14 gray levels only)
    cv2.putText(
        crop,
        "EXP 06 2029",
        (13, 39),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (206, 206, 206),
        2,
        cv2.LINE_AA,
    )
    cv2.putText(
        crop,
        "EXP 06 2029",
        (11, 37),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (174, 174, 174),
        2,
        cv2.LINE_AA,
    )
    return crop
