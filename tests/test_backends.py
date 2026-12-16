"""Unit tests for RPi 5 hardware invariants, V4L2 device discovery, and Windows simulation backends."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import cv2
import numpy as np
import pytest

from pharmasort_cam.backends.rpi5_backend import RPi5DualCameraBackend, discover_top_v4l2_device
from pharmasort_cam.backends.sim_backend import (
    FolderSimCameraBackend,
    WindowsWebcamSimBackend,
    build_synthetic_carton_frame,
)
from pharmasort_cam.config import CameraConfig
from pharmasort_cam.exceptions import CameraHardwareError


def test_camera_config_enforces_imx708_hdr_resolution_profiles() -> None:
    hdr_cfg = CameraConfig(side_profile="hdr_glossy")
    assert hdr_cfg.side_resolution == (2304, 1296)
    assert hdr_cfg.side_hdr_enabled is True

    full_cfg = CameraConfig(side_profile="full_12mp")
    assert full_cfg.side_resolution == (4608, 2592)
    assert full_cfg.side_hdr_enabled is False

    with pytest.raises(ValueError):
        CameraConfig(side_lens_position_dioptres=25.0)


def test_discover_top_v4l2_device_selects_logitech_c920_and_skips_pisp(tmp_path: Path) -> None:
    (tmp_path / "platform-pispbe-video-index0").write_text("", encoding="utf-8")
    c920_node = tmp_path / "usb-046d_HD_Pro_Webcam_C920_9182A-video-index0"
    c920_node.write_text("", encoding="utf-8")
    (tmp_path / "usb-046d_HD_Pro_Webcam_C920_9182A-video-index1").write_text("", encoding="utf-8")

    selected = discover_top_v4l2_device(None, by_id_dir=str(tmp_path))
    assert selected == str(c920_node)
    assert discover_top_v4l2_device("/dev/video4", by_id_dir=str(tmp_path)) == "/dev/video4"


def test_rpi5_backend_enforces_hdr_order_rgb888_and_v4l2_buffer_flush(tmp_path: Path) -> None:
    events: list[str] = []
    fake_side_frame = build_synthetic_carton_frame(
        2304, 1296, title="SIDE IMX708", subtitle="EXP 11/2028"
    )
    fake_top_frame = build_synthetic_carton_frame(
        1920, 1080, title="TOP C920", subtitle="AUGMENTIN 1G"
    )

    class FakeIMX708:
        def __init__(self, cam_num: int) -> None:
            self.cam_num = cam_num

        def __enter__(self) -> FakeIMX708:
            return self

        def __exit__(self, *_: object) -> None:
            return None

        def set_sensor_hdr_mode(self, enable: bool) -> None:
            events.append(f"imx708_hdr:{enable}")

    class FakePicamera2:
        def __init__(self, cam_num: int) -> None:
            events.append(f"picam2_init:{cam_num}")
            self.configured_format: str | None = None
            self.configured_size: tuple[int, int] | None = None
            self.controls_history: list[dict[str, Any]] = []

        def create_still_configuration(
            self, main: dict[str, Any], buffer_count: int = 2
        ) -> dict[str, Any]:
            return {"main": main, "buffer_count": buffer_count}

        def configure(self, cfg: dict[str, Any]) -> None:
            self.configured_format = cfg["main"]["format"]
            self.configured_size = cfg["main"]["size"]

        def start(self) -> None:
            events.append("picam2_start")

        def set_controls(self, ctrls: dict[str, Any]) -> None:
            self.controls_history.append(dict(ctrls))

        def capture_array(self, stream: str = "main") -> np.ndarray:
            assert stream == "main"
            return fake_side_frame.copy()

        def autofocus_cycle(self) -> bool:
            events.append("picam2_af_cycle")
            return True

        def capture_metadata(self) -> dict[str, Any]:
            return {"LensPosition": 6.25}

        def stop(self) -> None:
            events.append("picam2_stop")

        def close(self) -> None:
            events.append("picam2_close")

    class FakeV4L2Capture:
        def __init__(self, device: Any, api: int) -> None:
            self.device = device
            self.api = api
            self.props_order: list[tuple[int, float]] = []
            self.grab_calls = 0

        def isOpened(self) -> bool:
            return True

        def set(self, prop_id: int, value: float) -> bool:
            self.props_order.append((prop_id, value))
            return True

        def read(self) -> tuple[bool, np.ndarray]:
            return True, fake_top_frame.copy()

        def grab(self) -> bool:
            self.grab_calls += 1
            return True

        def retrieve(self) -> tuple[bool, np.ndarray]:
            return True, fake_top_frame.copy()

        def release(self) -> None:
            events.append("v4l2_release")

    fake_controls = SimpleNamespace(
        AfModeEnum=SimpleNamespace(Manual="MANUAL", Auto="AUTO"),
        AfRangeEnum=SimpleNamespace(Macro="MACRO"),
        AeExposureModeEnum=SimpleNamespace(Short="SHORT"),
        AeFlickerModeEnum=SimpleNamespace(Manual="FLICKER_MANUAL"),
    )

    c920_node = tmp_path / "usb-046d_HD_Pro_Webcam_C920-video-index0"
    c920_node.write_text("", encoding="utf-8")

    created_caps: list[FakeV4L2Capture] = []

    def cap_factory(dev: Any, api: int = 0) -> FakeV4L2Capture:
        cap = FakeV4L2Capture(dev, api)
        created_caps.append(cap)
        return cap

    cfg = CameraConfig(
        mode="rpi5",
        side_profile="hdr_glossy",
        side_lens_position_dioptres=5.71,
        top_v4l2_flush_frames=4,
    )
    backend = RPi5DualCameraBackend(
        cfg,
        picamera2_cls=FakePicamera2,
        imx708_cls=FakeIMX708,
        libcamera_controls=fake_controls,
        videocapture_factory=cap_factory,
        v4l2_by_id_dir=str(tmp_path),
    )

    backend.open()
    assert backend.is_open is True

    # Invariant 1: IMX708 HDR subdevice toggled BEFORE Picamera2 initialization
    assert events.index("imx708_hdr:True") < events.index("picam2_init:0")

    # Invariant 2: Picamera2 configured with "RGB888" (OpenCV BGR order) and 2304x1296
    assert backend._picam2 is not None
    assert backend._picam2.configured_format == "RGB888"
    assert backend._picam2.configured_size == (2304, 1296)
    assert backend._picam2.controls_history[0]["LensPosition"] == pytest.approx(5.71)

    # Invariant 3 & 4: V4L2 MJPG set BEFORE 1920x1080 dimensions
    v4l2_cap = created_caps[0]
    prop_ids = [p[0] for p in v4l2_cap.props_order]
    assert prop_ids.index(cv2.CAP_PROP_FOURCC) < prop_ids.index(cv2.CAP_PROP_FRAME_WIDTH)

    # Invariant 5: capture_top flushes 4 stale frames via grab() before retrieve()
    top_img = backend.capture_top()
    assert v4l2_cap.grab_calls == 4
    assert top_img.shape == (1080, 1920, 3)

    side_img = backend.capture_side(90)
    assert side_img.shape == (1296, 2304, 3)

    # Macro AF recovery relocks manual focus at converged 6.25 dioptres
    assert backend.trigger_side_macro_autofocus() is True
    assert backend._picam2.controls_history[-1] == {
        "AfMode": "MANUAL",
        "LensPosition": 6.25,
    }

    backend.close()
    assert backend.is_open is False


def test_folder_sim_backend_loads_disk_directory_and_raises_on_missing_files(
    tmp_path: Path,
) -> None:
    bad_cfg = CameraConfig(mode="folder_sim", sim_folder_path=tmp_path)
    bad_backend = FolderSimCameraBackend(bad_cfg)
    with pytest.raises(CameraHardwareError):
        bad_backend.open()

    sample_frame = build_synthetic_carton_frame(800, 600, title="DISK", subtitle="EXP 01/2029")
    for stem in ("top", "side_0", "side_90", "side_180", "side_270"):
        cv2.imwrite(str(tmp_path / f"{stem}.jpg"), sample_frame)

    good_backend = FolderSimCameraBackend(bad_cfg)
    good_backend.open()
    assert good_backend.capture_top().shape == (600, 800, 3)
    assert good_backend.capture_side(180).shape == (600, 800, 3)
    good_backend.close()


def test_windows_webcam_sim_backend_with_injected_capture() -> None:
    sample = build_synthetic_carton_frame(1280, 720, title="WEBCAM", subtitle="TEST")

    class FakeWebcam:
        def isOpened(self) -> bool:
            return True

        def set(self, *_: object) -> bool:
            return True

        def read(self) -> tuple[bool, np.ndarray]:
            return True, sample.copy()

        def grab(self) -> bool:
            return True

        def retrieve(self) -> tuple[bool, np.ndarray]:
            return True, sample.copy()

        def release(self) -> None:
            return None

    cfg = CameraConfig(mode="webcam_sim")
    backend = WindowsWebcamSimBackend(cfg, videocapture_factory=lambda *_: FakeWebcam())
    backend.open()
    assert backend.capture_top().shape == (720, 1280, 3)
    assert backend.capture_side(90).shape == (720, 1280, 3)
    backend.close()
