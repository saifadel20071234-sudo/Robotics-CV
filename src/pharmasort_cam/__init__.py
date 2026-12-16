"""
PharmaSort v3.0 — Section 6: Dual-Camera Capture & OCR Preprocessing Package.

Public contract exported to:
- Section 5 (Team Amir — Orchestrator & Turntable): `DualCameraManager`, `CameraConfig`
- Section 7 (Team Kareem — YOLOv8n & PaddleOCR): `InspectionBundle`, `preprocess_roi_for_ocr`,
  `rotate_roi`, `prepare_frame_for_yolo`
- Section 8 (Team Ziad — SQLite & Dashboard): `InspectionBundle.thumbnails_jpeg`,
  `InspectionBundle.to_dashboard_summary`, `encode_dashboard_thumbnail`
"""

from pharmasort_cam.backends import (
    CameraBackend,
    FolderSimCameraBackend,
    RPi5DualCameraBackend,
    WindowsWebcamSimBackend,
    create_backend,
    discover_top_v4l2_device,
)
from pharmasort_cam.camera_manager import DualCameraManager
from pharmasort_cam.config import CameraConfig
from pharmasort_cam.contracts import (
    VALID_ANGLES,
    AngleDeg,
    BGRImage,
    CameraMode,
    FrameMetadata,
    FrameSource,
    InspectionBundle,
    OcrEnhanceMode,
    SideSensorProfile,
    angle_to_source,
)
from pharmasort_cam.exceptions import (
    CameraHardwareError,
    CameraSessionError,
    InvalidROIError,
    PharmaSortCameraError,
)
from pharmasort_cam.preprocessor import (
    auto_crop_and_deskew_carton,
    average_burst_frames,
    clip_and_crop_bbox,
    compare_hsv_signatures,
    compute_hsv_color_signature,
    compute_laplacian_sharpness,
    compute_scharr_debossed_relief,
    compute_top_patch_sharpness,
    encode_dashboard_thumbnail,
    extract_center_roi,
    is_frame_sharp,
    is_turntable_occupied,
    prepare_frame_for_yolo,
    preprocess_roi_for_ocr,
    rotate_roi,
    suppress_specular_glare,
    validate_bgr_image,
)

__version__ = "3.2.0"

__all__ = [
    "VALID_ANGLES",
    "AngleDeg",
    "BGRImage",
    "CameraBackend",
    "CameraConfig",
    "CameraHardwareError",
    "CameraMode",
    "CameraSessionError",
    "DualCameraManager",
    "FolderSimCameraBackend",
    "FrameMetadata",
    "FrameSource",
    "InspectionBundle",
    "InvalidROIError",
    "OcrEnhanceMode",
    "PharmaSortCameraError",
    "RPi5DualCameraBackend",
    "SideSensorProfile",
    "WindowsWebcamSimBackend",
    "__version__",
    "angle_to_source",
    "auto_crop_and_deskew_carton",
    "average_burst_frames",
    "clip_and_crop_bbox",
    "compare_hsv_signatures",
    "compute_hsv_color_signature",
    "compute_laplacian_sharpness",
    "compute_scharr_debossed_relief",
    "compute_top_patch_sharpness",
    "create_backend",
    "discover_top_v4l2_device",
    "encode_dashboard_thumbnail",
    "extract_center_roi",
    "is_frame_sharp",
    "is_turntable_occupied",
    "prepare_frame_for_yolo",
    "preprocess_roi_for_ocr",
    "rotate_roi",
    "suppress_specular_glare",
    "validate_bgr_image",
]
