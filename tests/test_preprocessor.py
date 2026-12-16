"""Unit tests for Section 6 blur gating, ROI clipping, LAB-CLAHE OCR enhancement, and thumbnails."""

from __future__ import annotations

import time

import cv2
import numpy as np
import pytest

from pharmasort_cam.contracts import BGRImage
from pharmasort_cam.exceptions import InvalidROIError
from pharmasort_cam.preprocessor import (
    auto_crop_and_deskew_carton,
    average_burst_frames,
    clip_and_crop_bbox,
    compare_hsv_signatures,
    compute_hsv_color_signature,
    compute_laplacian_sharpness,
    compute_scharr_debossed_relief,
    encode_dashboard_thumbnail,
    is_frame_sharp,
    is_turntable_occupied,
    prepare_frame_for_yolo,
    preprocess_roi_for_ocr,
    rotate_roi,
    suppress_specular_glare,
    validate_bgr_image,
)


def test_center_laplacian_sharpness_distinguishes_sharp_from_blurry(
    sharp_carton_frame: BGRImage,
    blurry_carton_frame: BGRImage,
) -> None:
    sharp_ok, sharp_score = is_frame_sharp(sharp_carton_frame, threshold=110.0)
    blur_ok, blur_score = is_frame_sharp(blurry_carton_frame, threshold=110.0)

    assert sharp_ok is True
    assert blur_ok is False
    assert sharp_score > 150.0
    assert blur_score < 35.0


def test_center_roi_prevents_blurred_outer_background_from_diluting_score(
    sharp_carton_frame: BGRImage,
    blurry_carton_frame: BGRImage,
) -> None:
    composite = blurry_carton_frame.copy()
    h, w = composite.shape[:2]
    y0, y1 = int(h * 0.25), int(h * 0.75)
    x0, x1 = int(w * 0.25), int(w * 0.75)
    composite[y0:y1, x0:x1] = sharp_carton_frame[y0:y1, x0:x1]

    center_score = compute_laplacian_sharpness(composite, roi_fraction=0.50)
    full_frame_score = compute_laplacian_sharpness(composite, roi_fraction=1.0)

    assert center_score > full_frame_score * 1.6


def test_prepare_frame_for_yolo_preserves_normal_and_lifts_underexposed(
    sharp_carton_frame: BGRImage,
) -> None:
    normal_out = prepare_frame_for_yolo(sharp_carton_frame)
    assert np.array_equal(normal_out, sharp_carton_frame)

    dark_in = (sharp_carton_frame.astype(np.float32) * 0.12).astype(np.uint8)
    lifted_out = prepare_frame_for_yolo(dark_in)
    assert lifted_out.shape == dark_in.shape
    assert lifted_out.dtype == np.uint8
    assert float(np.mean(lifted_out)) > float(np.mean(dark_in))


def test_clip_and_crop_bbox_clamps_edges_and_rejects_invalid_boxes(
    sharp_carton_frame: BGRImage,
) -> None:
    h, w = sharp_carton_frame.shape[:2]
    cropped = clip_and_crop_bbox(sharp_carton_frame, (-15, -10, 120, 80), pad_px=4)
    assert cropped.shape == (84, 124, 3)

    with pytest.raises(InvalidROIError):
        clip_and_crop_bbox(sharp_carton_frame, (200, 200, 100, 250))

    with pytest.raises(InvalidROIError):
        clip_and_crop_bbox(sharp_carton_frame, (w + 50, h + 50, w + 100, h + 100), pad_px=0)


def test_preprocess_roi_for_ocr_upscales_small_inkjet_crop_fast(
    inkjet_expiry_crop: BGRImage,
) -> None:
    t0 = time.perf_counter()
    enhanced = preprocess_roi_for_ocr(inkjet_expiry_crop, mode="inkjet", min_height_px=48)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    assert enhanced.shape[0] == 48
    assert enhanced.shape[1] > inkjet_expiry_crop.shape[1]
    assert enhanced.dtype == np.uint8
    assert enhanced.flags["C_CONTIGUOUS"]
    assert elapsed_ms < 50.0  # Typically < 3ms on desktop / < 8ms on RPi 5


def test_preprocess_roi_for_ocr_auto_boosts_low_contrast_debossed_stamp(
    debossed_expiry_crop: BGRImage,
) -> None:
    raw_std = float(np.std(cv2.cvtColor(debossed_expiry_crop, cv2.COLOR_BGR2GRAY)))
    assert raw_std < 24.0

    enhanced = preprocess_roi_for_ocr(debossed_expiry_crop, mode="auto")
    enhanced_std = float(np.std(cv2.cvtColor(enhanced, cv2.COLOR_BGR2GRAY)))

    assert enhanced_std > raw_std * 1.5


def test_preprocess_roi_for_ocr_supports_inline_bbox_slicing(
    sharp_carton_frame: BGRImage,
) -> None:
    enhanced = preprocess_roi_for_ocr(
        sharp_carton_frame,
        bboxes_xyxy=(300, 220, 620, 252),
        mode="auto",
        min_height_px=48,
    )
    assert enhanced.shape[0] >= 48
    assert enhanced.shape[2] == 3


def test_rotate_roi_lossless_roundtrip_all_angles(inkjet_expiry_crop: BGRImage) -> None:
    r0 = rotate_roi(inkjet_expiry_crop, 0)
    assert np.array_equal(r0, inkjet_expiry_crop)

    r90 = rotate_roi(inkjet_expiry_crop, 90)
    assert r90.shape == (inkjet_expiry_crop.shape[1], inkjet_expiry_crop.shape[0], 3)

    r180 = rotate_roi(r90, 90)
    assert np.array_equal(r180, rotate_roi(inkjet_expiry_crop, 180))

    r360 = rotate_roi(r90, 270)
    assert np.array_equal(r360, inkjet_expiry_crop)


def test_encode_dashboard_thumbnail_resizes_and_produces_compact_jpeg(
    sharp_carton_frame: BGRImage,
) -> None:
    jpeg_bytes = encode_dashboard_thumbnail(sharp_carton_frame, max_dim=640, jpeg_quality=80)
    assert 1_000 < len(jpeg_bytes) < 120_000

    decoded = cv2.imdecode(np.frombuffer(jpeg_bytes, dtype=np.uint8), cv2.IMREAD_COLOR)
    assert decoded is not None
    assert max(decoded.shape[:2]) == 640


def test_validate_bgr_image_rejects_malformed_inputs() -> None:
    with pytest.raises(InvalidROIError):
        validate_bgr_image(np.zeros((64, 64), dtype=np.uint8))  # 2D grayscale

    with pytest.raises(InvalidROIError):
        validate_bgr_image(np.zeros((64, 64, 3), dtype=np.float32))

    with pytest.raises(InvalidROIError):
        validate_bgr_image(np.zeros((1, 10, 3), dtype=np.uint8))  # Too small


def test_opencv_vision_utilities_glare_scharr_burst_occupancy_and_color(
    sharp_carton_frame: BGRImage,
) -> None:
    # 1. Glare suppression preserves shape and returns uint8 BGR
    glared = sharp_carton_frame.copy()
    glared[100:130, 100:130] = 255
    deglared = suppress_specular_glare(glared)
    assert deglared.shape == glared.shape and deglared.dtype == np.uint8

    # 2. Auto-crop & deskew safely returns valid uint8 BGR
    cropped = auto_crop_and_deskew_carton(sharp_carton_frame)
    assert cropped.ndim == 3 and cropped.shape[2] == 3 and cropped.dtype == np.uint8

    # 3. Scharr debossed relief returns upscaled/valid BGR
    scharr = compute_scharr_debossed_relief(sharp_carton_frame)
    assert scharr.ndim == 3 and scharr.shape[2] == 3 and max(scharr.shape[:2]) >= 640

    # 4. Burst averaging reduces noise and preserves shape
    noisy1 = np.clip(sharp_carton_frame.astype(np.int16) + 4, 0, 255).astype(np.uint8)
    noisy2 = np.clip(sharp_carton_frame.astype(np.int16) - 4, 0, 255).astype(np.uint8)
    avg = average_burst_frames([noisy1, noisy2])
    assert avg.shape == sharp_carton_frame.shape and avg.dtype == np.uint8

    # 5. Empty turntable guard distinguishes blank surface from carton
    empty = np.full((480, 640, 3), 40, dtype=np.uint8)
    occ_empty, _ = is_turntable_occupied(empty)
    occ_box, _ = is_turntable_occupied(sharp_carton_frame)
    assert occ_empty is False
    assert occ_box is True

    # 6. HSV color signature distinguishes red vs blue cartons
    red_box = np.full((200, 200, 3), (20, 20, 210), dtype=np.uint8)
    blue_box = np.full((200, 200, 3), (210, 20, 20), dtype=np.uint8)
    sig_red = compute_hsv_color_signature(red_box)
    sig_blue = compute_hsv_color_signature(blue_box)
    assert compare_hsv_signatures(sig_red, sig_red) > 0.99
    assert compare_hsv_signatures(sig_red, sig_blue) < 0.20
