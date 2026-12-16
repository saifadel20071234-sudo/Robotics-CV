"""
Image quality gating and OCR preprocessing pipeline for PharmaSort v3.0 (Section 6).

Provides:
- Center-weighted Laplacian Variance blur detection (`compute_laplacian_sharpness`, `is_frame_sharp`)
- Full-frame gentle conditioning for YOLOv8n (`prepare_frame_for_yolo`)
- ROI enhancement for PaddleOCR (`preprocess_roi_for_ocr`) supporting Inkjet/Dot-Matrix & Debossed modes
- Lossless 90°/180°/270° crop rotation (`rotate_roi`)
- Compressed ~640px JPEG thumbnail generation for Section 8 Dashboard (`encode_dashboard_thumbnail`)
"""

from __future__ import annotations

import cv2
import numpy as np

from pharmasort_cam.contracts import VALID_ANGLES, AngleDeg, BGRImage, OcrEnhanceMode
from pharmasort_cam.exceptions import InvalidROIError


def validate_bgr_image(image: object, *, name: str = "image", min_side: int = 2) -> BGRImage:
    """Validate that an array is a non-empty 3-channel uint8 BGR image and return C-contiguous array."""
    if not isinstance(image, np.ndarray):
        raise InvalidROIError(f"{name} must be a numpy.ndarray, got {type(image).__name__}.")
    if image.ndim != 3 or image.shape[2] != 3:
        raise InvalidROIError(f"{name} must have shape (H, W, 3), got {image.shape}.")
    if image.dtype != np.uint8:
        raise InvalidROIError(f"{name} must have dtype uint8, got {image.dtype}.")
    height, width = image.shape[:2]
    if height < min_side or width < min_side:
        raise InvalidROIError(
            f"{name} dimensions ({width}x{height}) are smaller than minimum {min_side}x{min_side}."
        )
    return np.ascontiguousarray(image, dtype=np.uint8)


def extract_center_roi(frame_bgr: BGRImage, roi_fraction: float = 0.60) -> BGRImage:
    """
    Extract the central active region of the frame where the medicine carton sits.

    Evaluating sharpness on the center ROI prevents natural out-of-focus background bokeh
    behind the turntable from artificially depressing Laplacian variance scores.
    """
    valid = validate_bgr_image(frame_bgr, name="frame_bgr")
    if not (0.1 <= roi_fraction <= 1.0):
        raise ValueError(f"roi_fraction must be within [0.1, 1.0], got {roi_fraction}.")
    if roi_fraction >= 0.999:
        return valid

    height, width = valid.shape[:2]
    roi_h = max(2, int(round(height * roi_fraction)))
    roi_w = max(2, int(round(width * roi_fraction)))
    y0 = max(0, (height - roi_h) // 2)
    x0 = max(0, (width - roi_w) // 2)
    return np.ascontiguousarray(valid[y0 : y0 + roi_h, x0 : x0 + roi_w])


def compute_laplacian_sharpness(frame_bgr: BGRImage, roi_fraction: float = 0.60) -> float:
    """Compute 2D Laplacian Variance sharpness score on the central active ROI."""
    center_roi = extract_center_roi(frame_bgr, roi_fraction=roi_fraction)
    gray = cv2.cvtColor(center_roi, cv2.COLOR_BGR2GRAY)
    variance = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    return variance


def compute_top_patch_sharpness(
    frame_bgr: BGRImage,
    *,
    roi_fraction: float = 0.70,
    grid_size: int = 4,
    top_k: int = 3,
) -> float:
    """
    Compute sharpness on the top-k highest-detail tiles inside the central ROI.

    Specifically engineered for white-on-white debossed Egyptian medicine flaps where >85%
    of the carton face is smooth blank cardboard (Laplacian ~ 0) and only 2-3 small tiles
    contain the embossed expiry date or printed edge.
    """
    center_roi = extract_center_roi(frame_bgr, roi_fraction=roi_fraction)
    gray = cv2.cvtColor(center_roi, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape[:2]
    g = max(1, int(grid_size))
    tile_h = max(2, h // g)
    tile_w = max(2, w // g)

    scores: list[float] = []
    for r in range(g):
        y0 = r * tile_h
        y1 = h if r == g - 1 else (r + 1) * tile_h
        for c in range(g):
            x0 = c * tile_w
            x1 = w if c == g - 1 else (c + 1) * tile_w
            patch = gray[y0:y1, x0:x1]
            if patch.size >= 4:
                scores.append(float(cv2.Laplacian(patch, cv2.CV_64F).var()))

    if not scores:
        return 0.0
    scores.sort(reverse=True)
    k = max(1, min(int(top_k), len(scores)))
    return float(sum(scores[:k]) / k)


def is_frame_sharp(
    frame_bgr: BGRImage,
    threshold: float,
    roi_fraction: float = 0.60,
    *,
    use_top_patch: bool = False,
) -> tuple[bool, float]:
    """
    Return `(passed_gate, sharpness_score)` against the configured Laplacian threshold.

    When `use_top_patch=True`, evaluates `compute_top_patch_sharpness` so blank white
    debossed carton flaps with a small stamped date are not falsely rejected as blurry.
    """
    if threshold < 0.0:
        raise ValueError(f"Blur threshold must be non-negative, got {threshold}.")
    if use_top_patch:
        score = compute_top_patch_sharpness(frame_bgr, roi_fraction=roi_fraction)
    else:
        score = compute_laplacian_sharpness(frame_bgr, roi_fraction=roi_fraction)
    return (score >= threshold, score)


def prepare_frame_for_yolo(
    frame_bgr: BGRImage,
    *,
    low_light_mean_cutoff: float = 55.0,
) -> BGRImage:
    """
    Condition a full camera frame prior to YOLOv8n detection.

    Preserves natural BGR color distribution and carton surface textures without aggressive
    sharpening or thresholding. Applies a mild luminance lift only when severely underexposed.
    """
    valid = validate_bgr_image(frame_bgr, name="frame_bgr")
    lab = cv2.cvtColor(valid, cv2.COLOR_BGR2LAB)
    l_chan, a_chan, b_chan = cv2.split(lab)

    mean_lum = float(np.mean(l_chan))
    if mean_lum >= low_light_mean_cutoff or mean_lum <= 1.0:
        return valid.copy()

    # Gentle gamma < 1.0 lift on L channel only to preserve chromatic fidelity
    lut = np.array(
        [np.clip(((i / 255.0) ** 0.82) * 255.0, 0, 255) for i in range(256)],
        dtype=np.uint8,
    )
    l_lifted = cv2.LUT(l_chan, lut)
    merged_lab = cv2.merge((l_lifted, a_chan, b_chan))
    return np.ascontiguousarray(cv2.cvtColor(merged_lab, cv2.COLOR_LAB2BGR))


def clip_and_crop_bbox(
    frame_bgr: BGRImage,
    bbox_xyxy: tuple[int, int, int, int],
    *,
    pad_px: int = 4,
) -> BGRImage:
    """
    Safely clip a `(x1, y1, x2, y2)` bounding box to image boundaries and return the cropped ROI.

    Adds `pad_px` context border (clamped to image edges) so outer character strokes are not clipped.
    """
    valid = validate_bgr_image(frame_bgr, name="frame_bgr")
    if len(bbox_xyxy) != 4:
        raise InvalidROIError(f"bbox_xyxy must contain 4 integers (x1, y1, x2, y2), got {bbox_xyxy!r}.")

    x1, y1, x2, y2 = (int(v) for v in bbox_xyxy)
    if x2 <= x1 or y2 <= y1:
        raise InvalidROIError(f"Invalid bounding box ordering or zero area: {bbox_xyxy!r}.")

    pad = max(0, int(pad_px))
    height, width = valid.shape[:2]
    cx1 = max(0, x1 - pad)
    cy1 = max(0, y1 - pad)
    cx2 = min(width, x2 + pad)
    cy2 = min(height, y2 + pad)

    if (cx2 - cx1) < 2 or (cy2 - cy1) < 2:
        raise InvalidROIError(
            f"Bounding box {bbox_xyxy!r} falls outside frame ({width}x{height}) or is < 2x2 px."
        )
    return np.ascontiguousarray(valid[cy1:cy2, cx1:cx2])


def _resolve_ocr_mode(roi_bgr: BGRImage, mode: OcrEnhanceMode) -> tuple[float, float]:
    """
    Return `(clahe_clip_limit, unsharp_amount)` for the target print style.

    In `auto` mode, low grayscale standard deviation (< 24.0) indicates low-contrast
    inkless debossed stamping under grazing LED illumination, selecting stronger local contrast.
    """
    if mode not in ("inkjet", "debossed", "auto"):
        raise ValueError(f"Unsupported OcrEnhanceMode: {mode!r}.")

    effective_mode = mode
    if effective_mode == "auto":
        gray = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2GRAY)
        contrast_std = float(np.std(gray))
        effective_mode = "debossed" if contrast_std < 24.0 else "inkjet"

    if effective_mode == "debossed":
        return (3.5, 1.1)
    return (2.5, 0.6)


def preprocess_roi_for_ocr(
    crop_bgr: BGRImage,
    bboxes_xyxy: tuple[int, int, int, int] | None = None,
    mode: OcrEnhanceMode = "auto",
    min_height_px: int = 48,
) -> BGRImage:
    """
    Enhance an expiry-date ROI crop prior to PaddleOCR text recognition.

    Pipeline:
    1. Boundary validation & optional safe bbox slicing (`bboxes_xyxy`).
    2. Proportional BICUBIC upscaling when crop height < `min_height_px` (capped at 4x).
    3. Edge-preserving bilateral filtering to suppress CMOS sensor noise before sharpening.
    4. LAB color conversion + CLAHE on L channel (`tileGridSize=(8, 8)`).
    5. Unsharp Masking calibrated for either Dot-Matrix/Inkjet ink or inkless Debossed relief.
    """
    roi = (
        clip_and_crop_bbox(crop_bgr, bboxes_xyxy)
        if bboxes_xyxy is not None
        else validate_bgr_image(crop_bgr, name="crop_bgr")
    )

    if min_height_px < 8:
        raise ValueError(f"min_height_px must be >= 8, got {min_height_px}.")

    height, width = roi.shape[:2]
    if height < min_height_px:
        scale = min(4.0, float(min_height_px) / float(height))
        new_w = max(2, int(round(width * scale)))
        new_h = max(2, int(round(height * scale)))
        roi = np.ascontiguousarray(
            cv2.resize(roi, (new_w, new_h), interpolation=cv2.INTER_CUBIC),
            dtype=np.uint8,
        )

    # Mild edge-preserving denoise prevents CLAHE from amplifying sensor grain into false dots
    denoised: BGRImage = np.ascontiguousarray(
        cv2.bilateralFilter(roi, d=5, sigmaColor=35, sigmaSpace=35),
        dtype=np.uint8,
    )

    clip_limit, unsharp_amount = _resolve_ocr_mode(denoised, mode)

    lab = cv2.cvtColor(denoised, cv2.COLOR_BGR2LAB)
    l_chan, a_chan, b_chan = cv2.split(lab)

    # Adapt tile grid gracefully if crop dimensions are very small
    rh, rw = l_chan.shape[:2]
    grid_y = max(2, min(8, rh // 4))
    grid_x = max(2, min(8, rw // 4))
    clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=(grid_x, grid_y))
    l_enhanced = clahe.apply(l_chan)

    enhanced_bgr = cv2.cvtColor(cv2.merge((l_enhanced, a_chan, b_chan)), cv2.COLOR_LAB2BGR)

    gaussian = cv2.GaussianBlur(enhanced_bgr, (0, 0), sigmaX=1.0)
    sharpened = cv2.addWeighted(
        enhanced_bgr,
        1.0 + unsharp_amount,
        gaussian,
        -unsharp_amount,
        0,
    )
    return np.ascontiguousarray(sharpened)


def rotate_roi(crop_bgr: BGRImage, angle: AngleDeg) -> BGRImage:
    """
    Rotate an ROI crop by 0°, 90° (clockwise), 180°, or 270° (clockwise) without interpolation loss.

    Used by Section 7 when retrying OCR on vertically printed expiry dates or inverted cartons.
    """
    valid = validate_bgr_image(crop_bgr, name="crop_bgr")
    if angle not in VALID_ANGLES:
        raise ValueError(f"Unsupported rotation angle: {angle!r}. Expected one of {VALID_ANGLES}.")

    if angle == 0:
        return valid.copy()
    if angle == 90:
        return np.ascontiguousarray(cv2.rotate(valid, cv2.ROTATE_90_CLOCKWISE))
    if angle == 180:
        return np.ascontiguousarray(cv2.rotate(valid, cv2.ROTATE_180))
    return np.ascontiguousarray(cv2.rotate(valid, cv2.ROTATE_90_COUNTERCLOCKWISE))


def encode_dashboard_thumbnail(
    frame_bgr: BGRImage,
    *,
    max_dim: int = 640,
    jpeg_quality: int = 80,
) -> bytes:
    """
    Downsample a full-resolution frame to `<= max_dim` on its longest edge and encode as JPEG bytes.

    Uses `cv2.INTER_AREA` anti-aliased decimation to keep printed text legible at ~35-60 KB per image
    for Section 8 (Team Ziad — SQLite & Web Dashboard).
    """
    valid = validate_bgr_image(frame_bgr, name="frame_bgr")
    if max_dim < 64:
        raise ValueError(f"max_dim must be >= 64, got {max_dim}.")
    if not (10 <= jpeg_quality <= 100):
        raise ValueError(f"jpeg_quality must be within [10, 100], got {jpeg_quality}.")

    height, width = valid.shape[:2]
    longest = max(height, width)
    if longest > max_dim:
        scale = float(max_dim) / float(longest)
        target_w = max(2, int(round(width * scale)))
        target_h = max(2, int(round(height * scale)))
        resized = cv2.resize(valid, (target_w, target_h), interpolation=cv2.INTER_AREA)
    else:
        resized = valid

    ok, encoded = cv2.imencode(".jpg", resized, [int(cv2.IMWRITE_JPEG_QUALITY), int(jpeg_quality)])
    if not ok:
        raise InvalidROIError("OpenCV failed to JPEG-encode thumbnail.")
    return encoded.tobytes()


def suppress_specular_glare(
    frame_bgr: BGRImage,
    *,
    v_threshold: int = 242,
    s_threshold: int = 28,
    min_glare_ratio: float = 0.001,
    max_glare_ratio: float = 0.08,
) -> BGRImage:
    """
    Suppress localized LED specular glare spots on glossy/laminated Egyptian medicine cartons.

    Detects overexposed low-saturation glare spots in HSV space and inpaints them gently.
    Safely returns the original frame unchanged if glare is negligible (< 0.1%) or if the
    surface is a uniformly bright white debossed flap (> 15% high-V area).
    """
    valid = validate_bgr_image(frame_bgr, name="frame_bgr")
    hsv = cv2.cvtColor(valid, cv2.COLOR_BGR2HSV)
    _, s_chan, v_chan = cv2.split(hsv)
    glare_mask = ((v_chan >= v_threshold) & (s_chan <= s_threshold)).astype(np.uint8) * 255

    glare_ratio = float(np.count_nonzero(glare_mask)) / float(glare_mask.size)
    if glare_ratio < min_glare_ratio or glare_ratio > max_glare_ratio:
        return valid

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    dilated_mask = cv2.dilate(glare_mask, kernel, iterations=1)
    inpainted = cv2.inpaint(valid, dilated_mask, inpaintRadius=3, flags=cv2.INPAINT_TELEA)
    return np.ascontiguousarray(inpainted, dtype=np.uint8)


def auto_crop_and_deskew_carton(
    frame_bgr: BGRImage,
    *,
    min_area_ratio: float = 0.12,
    max_area_ratio: float = 0.95,
    max_skew_deg: float = 15.0,
    pad_px: int = 10,
) -> BGRImage:
    """
    Detect the primary medicine carton contour, correct minor rotational tilt (`<= max_skew_deg`),
    and crop away turntable background clutter.

    Falls back safely to the original frame when the carton already fills the frame or no
    clear outer contour is present.
    """
    valid = validate_bgr_image(frame_bgr, name="frame_bgr")
    h, w = valid.shape[:2]
    total_area = float(h * w)

    gray = cv2.cvtColor(valid, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blurred, 40, 130)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (7, 7))
    closed = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel)

    contours, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return valid

    largest = max(contours, key=cv2.contourArea)
    area_ratio = float(cv2.contourArea(largest)) / total_area
    if not (min_area_ratio <= area_ratio <= max_area_ratio):
        return valid

    rect = cv2.minAreaRect(largest)
    angle = float(rect[2])
    # OpenCV minAreaRect angle normalization to [-45, 45]
    if angle < -45.0:
        angle += 90.0
    elif angle > 45.0:
        angle -= 90.0

    working = valid
    if 0.8 <= abs(angle) <= max_skew_deg:
        rot_mat = cv2.getRotationMatrix2D((w * 0.5, h * 0.5), angle, 1.0)
        working = np.ascontiguousarray(
            cv2.warpAffine(
                valid,
                rot_mat,
                (w, h),
                flags=cv2.INTER_CUBIC,
                borderMode=cv2.BORDER_REPLICATE,
            ),
            dtype=np.uint8,
        )

    x, y, bw, bh = cv2.boundingRect(largest)
    x1 = max(0, x - pad_px)
    y1 = max(0, y - pad_px)
    x2 = min(w, x + bw + pad_px)
    y2 = min(h, y + bh + pad_px)
    if (x2 - x1) < 32 or (y2 - y1) < 32:
        return working
    return np.ascontiguousarray(working[y1:y2, x1:x2], dtype=np.uint8)


def compute_scharr_debossed_relief(frame_bgr: BGRImage, *, roi_fraction: float = 0.78) -> BGRImage:
    """
    Directional Scharr gradient fusion tailored for inkless debossed expiry stamps under
    15°-20° grazing LED illumination. Produces crisp dark-on-white strokes for RapidOCR.
    """
    crop = extract_center_roi(frame_bgr, roi_fraction=roi_fraction)
    h, w = crop.shape[:2]
    if max(h, w) < 640:
        scale = 640.0 / float(max(h, w))
        crop = np.ascontiguousarray(
            cv2.resize(
                crop,
                (max(2, int(w * scale)), max(2, int(h * scale))),
                interpolation=cv2.INTER_CUBIC,
            ),
            dtype=np.uint8,
        )

    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    den = cv2.bilateralFilter(gray, d=5, sigmaColor=25, sigmaSpace=25)
    gx = cv2.Scharr(den, cv2.CV_32F, 1, 0)
    gy = cv2.Scharr(den, cv2.CV_32F, 0, 1)
    mag = cv2.magnitude(gx, gy)

    p99 = float(np.percentile(mag, 99.0))
    if p99 > 5.0:
        norm = np.clip(mag * (255.0 / p99), 0, 255).astype(np.uint8)
    else:
        norm = np.clip(mag, 0, 255).astype(np.uint8)

    dark_on_light = cv2.bitwise_not(norm)
    return np.ascontiguousarray(cv2.cvtColor(dark_on_light, cv2.COLOR_GRAY2BGR), dtype=np.uint8)


def average_burst_frames(frames: list[BGRImage]) -> BGRImage:
    """
    Average 2-5 stationary burst frames from the turntable to suppress CMOS sensor noise
    prior to CLAHE/Debossed enhancement.
    """
    if not frames:
        raise InvalidROIError("average_burst_frames requires at least one BGR frame.")
    validated = [validate_bgr_image(f, name="burst_frame") for f in frames]
    if len(validated) == 1:
        return validated[0].copy()
    base_shape = validated[0].shape
    for f in validated[1:]:
        if f.shape != base_shape:
            raise InvalidROIError(
                f"All burst frames must share shape {base_shape}, got {f.shape}."
            )
    stacked = np.mean(np.stack(validated, axis=0).astype(np.float32), axis=0)
    return np.ascontiguousarray(np.clip(stacked, 0, 255).astype(np.uint8), dtype=np.uint8)


def is_turntable_occupied(
    frame_bgr: BGRImage,
    *,
    roi_fraction: float = 0.55,
    min_edge_density: float = 0.008,
    min_contrast_std: float = 10.0,
) -> tuple[bool, float]:
    """
    Visual guard verifying that a medicine carton is actually present on the turntable
    (protects against false E18-D80NK IR triggers). Returns `(occupied, edge_density)`.
    """
    center = extract_center_roi(frame_bgr, roi_fraction=roi_fraction)
    gray = cv2.cvtColor(center, cv2.COLOR_BGR2GRAY)
    contrast_std = float(np.std(gray))
    edges = cv2.Canny(gray, 45, 130)
    edge_density = float(np.count_nonzero(edges)) / float(edges.size)
    occupied = (edge_density >= min_edge_density) or (contrast_std >= min_contrast_std * 2.5)
    return (occupied, edge_density)


def compute_hsv_color_signature(
    frame_bgr: BGRImage,
    *,
    h_bins: int = 16,
    s_bins: int = 4,
    roi_fraction: float = 0.70,
) -> np.ndarray:
    """
    Extract an L2-normalized Hue-Saturation color signature from the carton center ROI.
    Helps distinguish strength variants of the same brand (e.g. blue 400mg vs red 600mg).
    """
    center = extract_center_roi(frame_bgr, roi_fraction=roi_fraction)
    hsv = cv2.cvtColor(center, cv2.COLOR_BGR2HSV)
    # Exclude dark shadows and blown-out white glare
    mask = cv2.inRange(hsv, np.array((0, 30, 35), dtype=np.uint8), np.array((180, 255, 245), dtype=np.uint8))
    hist = cv2.calcHist([hsv], [0, 1], mask, [h_bins, s_bins], [0, 180, 0, 256]).astype(np.float32)
    flat = hist.reshape(-1)
    norm = float(np.linalg.norm(flat))
    if norm > 1e-6:
        flat = flat / norm
    return np.asarray(flat, dtype=np.float32)


def compare_hsv_signatures(sig_a: np.ndarray, sig_b: np.ndarray) -> float:
    """Return cosine similarity in [0.0, 1.0] between two normalized HSV color signatures."""
    denom = float(np.linalg.norm(sig_a) * np.linalg.norm(sig_b))
    if denom <= 1e-8:
        return 0.0
    sim = float(np.dot(sig_a.reshape(-1), sig_b.reshape(-1)) / denom)
    return float(max(0.0, min(1.0, sim)))
