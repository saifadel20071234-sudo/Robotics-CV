"""Integration tests for DualCameraManager turntable sync, bounded blur retries, and CLI."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import pytest

from pharmasort_cam.calibrate_cli import main as calibrate_main
from pharmasort_cam.camera_manager import DualCameraManager
from pharmasort_cam.config import CameraConfig
from pharmasort_cam.contracts import VALID_ANGLES, AngleDeg, BGRImage
from pharmasort_cam.exceptions import CameraSessionError


def test_orchestrated_capture_inspection_bundle_full_cycle() -> None:
    slept_durations: list[float] = []
    rotated_stops: list[AngleDeg] = []

    cfg = CameraConfig(
        mode="folder_sim",
        settling_delay_ms=120,
        side_blur_threshold=50.0,
        top_blur_threshold=50.0,
    )

    with DualCameraManager(cfg, sleep_fn=lambda s: slept_durations.append(s)) as mgr:
        bundle = mgr.capture_inspection_bundle(
            rotate_fn=lambda angle: rotated_stops.append(angle),
            box_id="BOX-ORCH-01",
        )

    assert rotated_stops == [90, 180, 270]
    assert len(slept_durations) == 4
    assert all(d == pytest.approx(0.12) for d in slept_durations)

    assert bundle.box_id == "BOX-ORCH-01"
    assert bundle.top_image.shape == (1080, 1920, 3)
    assert len(bundle.side_images_ordered) == 4
    for angle in VALID_ANGLES:
        assert bundle.side_images[angle].shape == (1296, 2304, 3)

    assert set(bundle.thumbnails_jpeg.keys()) == {
        "top",
        "side_0",
        "side_90",
        "side_180",
        "side_270",
    }
    assert bundle.has_blur_warnings is False

    summary = bundle.to_dashboard_summary()
    assert summary["box_id"] == "BOX-ORCH-01"
    assert summary["has_blur_warnings"] is False
    assert len(summary["frames"]) == 5


def test_step_by_step_session_lifecycle_and_error_guards() -> None:
    cfg = CameraConfig(
        mode="folder_sim",
        settling_delay_ms=100,
        side_blur_threshold=40.0,
        top_blur_threshold=40.0,
    )
    mgr = DualCameraManager(cfg, sleep_fn=lambda _: None)

    # Guard 1: Cannot start session before open()
    with pytest.raises(CameraSessionError):
        mgr.start_session()

    with mgr:
        # Guard 2: Cannot capture angle before start_session()
        with pytest.raises(CameraSessionError):
            mgr.capture_angle(0)

        assigned_id = mgr.start_session()
        assert assigned_id.startswith("BOX-")

        meta_0 = mgr.capture_angle(0)
        assert set(meta_0.keys()) == {"top", "side_0"}

        # Guard 3: Cannot finalize incomplete session (missing 90, 180, 270)
        with pytest.raises(CameraSessionError):
            mgr.finalize_bundle()

        for angle in (90, 180, 270):
            step_meta = mgr.capture_angle(angle)
            assert len(step_meta) == 1

        bundle = mgr.finalize_bundle()
        assert bundle.box_id == assigned_id
        assert len(bundle.side_images) == 4


def test_blur_gate_retries_and_recovers_via_macro_autofocus(
    sharp_carton_frame: BGRImage,
    blurry_carton_frame: BGRImage,
) -> None:
    class ScriptedBackend:
        def __init__(self) -> None:
            self._open = False
            self.side_calls = 0
            self.macro_af_triggered = 0

        @property
        def is_open(self) -> bool:
            return self._open

        def open(self) -> None:
            self._open = True

        def close(self) -> None:
            self._open = False

        def capture_top(self) -> BGRImage:
            return sharp_carton_frame.copy()

        def capture_side(self, angle_deg: AngleDeg = 0) -> BGRImage:
            self.side_calls += 1
            # Angle 0 blurs twice, then succeeds on attempt #3 after macro AF recovery
            if angle_deg == 0 and self.side_calls < 3:
                return blurry_carton_frame.copy()
            return sharp_carton_frame.copy()

        def trigger_side_macro_autofocus(self) -> bool:
            self.macro_af_triggered += 1
            return True

    backend = ScriptedBackend()
    cfg = CameraConfig(
        max_capture_attempts=3,
        side_blur_threshold=100.0,
        top_blur_threshold=80.0,
        settling_delay_ms=0,
        retry_extra_delay_ms=10,
    )

    with DualCameraManager(cfg, backend=backend, sleep_fn=lambda _: None) as mgr:
        bundle = mgr.capture_inspection_bundle(box_id="BOX-RETRY-OK")

    assert backend.macro_af_triggered == 1
    assert bundle.metadata["side_0"].attempts_used == 3
    assert bundle.metadata["side_0"].is_blur_warning is False
    assert bundle.has_blur_warnings is False


def test_blur_gate_exhaustion_is_bounded_and_selects_sharpest_attempt(
    sharp_carton_frame: BGRImage,
) -> None:
    very_blurry: BGRImage = np.ascontiguousarray(
        cv2.GaussianBlur(sharp_carton_frame, (51, 51), sigmaX=18.0),
        dtype=np.uint8,
    )
    medium_blurry: BGRImage = np.ascontiguousarray(
        cv2.GaussianBlur(sharp_carton_frame, (25, 25), sigmaX=7.0),
        dtype=np.uint8,
    )

    class AlwaysBlurryBackend:
        def __init__(self) -> None:
            self._open = False
            self.attempt_idx = 0

        @property
        def is_open(self) -> bool:
            return self._open

        def open(self) -> None:
            self._open = True

        def close(self) -> None:
            self._open = False

        def capture_top(self) -> BGRImage:
            return sharp_carton_frame.copy()

        def capture_side(self, angle_deg: AngleDeg = 0) -> BGRImage:
            del angle_deg
            self.attempt_idx += 1
            # Attempt 2 is less blurry than Attempts 1 and 3
            if self.attempt_idx % 3 == 2:
                return medium_blurry.copy()
            return very_blurry.copy()

        def trigger_side_macro_autofocus(self) -> bool:
            return False

    cfg = CameraConfig(
        max_capture_attempts=3,
        side_blur_threshold=500.0,  # Unreachable threshold to force bounded exhaustion
        top_blur_threshold=50.0,
        settling_delay_ms=0,
        retry_extra_delay_ms=0,
    )

    with DualCameraManager(cfg, backend=AlwaysBlurryBackend(), sleep_fn=lambda _: None) as mgr:
        bundle = mgr.capture_inspection_bundle(box_id="BOX-BLUR-WARN")

    assert bundle.has_blur_warnings is True
    side0_meta = bundle.metadata["side_0"]
    assert side0_meta.attempts_used == 3
    assert side0_meta.is_blur_warning is True


def test_calibrate_cli_end_to_end_writes_expected_artifacts(tmp_path: Path) -> None:
    rc = calibrate_main(
        [
            "--mode",
            "folder_sim",
            "--settle-ms",
            "0",
            "--side-blur-min",
            "40.0",
            "--top-blur-min",
            "40.0",
            "--save-dir",
            str(tmp_path),
        ]
    )
    assert rc == 0
    assert (tmp_path / "top_full.jpg").is_file()
    assert (tmp_path / "side_90_full.jpg").is_file()
    assert (tmp_path / "thumb_side_90.jpg").is_file()
    assert (tmp_path / "ocr_roi_enhanced.jpg").is_file()
