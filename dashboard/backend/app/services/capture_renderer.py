"""Synthetic Dual-Camera (Logitech C920 Top + RPi Camera Module 3 Side) + ROI Crop Renderer."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from app.core.config import settings


def render_inspection_frames(
    *,
    inspection_uid: str,
    medicine_name: str,
    generic_name: str,
    raw_ocr_text: str,
    batch_code: str,
    print_type: str,
    ocr_confidence: float,
    yolo_confidence: float,
    best_angle_deg: int,
    decision: str,
) -> tuple[str, str, str, str]:
    """
    Generate realistic annotated Top Camera (C920), Side Macro Camera (IMX708),
    and cropped ROI thumbnails for Drug Name & Expiry Date.
    Returns (top_filename, side_filename, top_roi_filename, side_roi_filename).
    """
    settings.captures_dir.mkdir(parents=True, exist_ok=True)
    top_name = f"{inspection_uid}_top.jpg"
    side_name = f"{inspection_uid}_side.jpg"
    top_roi_name = f"{inspection_uid}_top_roi.jpg"
    side_roi_name = f"{inspection_uid}_side_roi.jpg"

    _render_top_frame(
        dest=settings.captures_dir / top_name,
        roi_dest=settings.captures_dir / top_roi_name,
        medicine_name=medicine_name,
        generic_name=generic_name,
        yolo_confidence=yolo_confidence,
        decision=decision,
        best_angle_deg=best_angle_deg,
    )
    _render_side_frame(
        dest=settings.captures_dir / side_name,
        roi_dest=settings.captures_dir / side_roi_name,
        raw_ocr_text=raw_ocr_text,
        batch_code=batch_code,
        print_type=print_type,
        ocr_confidence=ocr_confidence,
        decision=decision,
        best_angle_deg=best_angle_deg,
    )
    return top_name, side_name, top_roi_name, side_roi_name


def _decision_color(decision: str) -> tuple[int, int, int]:
    if decision == "VALID":
        return (16, 185, 129)
    if decision == "EXPIRED":
        return (239, 68, 68)
    return (245, 158, 11)


def _render_top_frame(
    *,
    dest: Path,
    roi_dest: Path,
    medicine_name: str,
    generic_name: str,
    yolo_confidence: float,
    decision: str,
    best_angle_deg: int,
) -> None:
    w, h = 640, 380
    img = Image.new("RGB", (w, h), (15, 23, 36))
    draw = ImageDraw.Draw(img)

    draw.ellipse((140, 20, 500, 360), fill=(26, 36, 52), outline=(56, 189, 248), width=2)
    draw.ellipse((165, 45, 475, 335), outline=(45, 65, 92), width=1)

    bx1, by1, bx2, by2 = 215, 105, 425, 275
    draw.rounded_rectangle((bx1, by1, bx2, by2), radius=8, fill=(238, 244, 248), outline=(148, 163, 184), width=2)
    draw.rectangle((bx1, by1, bx2, by1 + 38), fill=(14, 116, 144))
    draw.text((bx1 + 14, by1 + 12), "PHARMA EGYPT", fill=(255, 255, 255))
    draw.text((bx1 + 14, by1 + 60), medicine_name[:22], fill=(15, 23, 42))
    draw.text((bx1 + 14, by1 + 85), generic_name[:28], fill=(71, 85, 105))
    draw.text((bx1 + 14, by1 + 132), "30 Tablets | Oral Use", fill=(100, 116, 139))

    # Save Drug Name ROI crop before drawing overlay boxes over it
    name_roi = img.crop((bx1 + 6, by1 + 48, bx2 - 6, by1 + 115))
    name_roi.save(roi_dest, format="JPEG", quality=90)

    accent = _decision_color(decision)
    draw.rectangle((bx1 - 10, by1 - 10, bx2 + 10, by2 + 10), outline=accent, width=3)
    draw.rectangle((bx1 - 10, by1 - 32, bx1 + 195, by1 - 10), fill=accent)
    draw.text((bx1 - 4, by1 - 26), f"BOX_TOP {yolo_confidence:.1f}%", fill=(10, 15, 24))

    draw.rectangle((10, 10, 290, 52), fill=(10, 16, 28))
    draw.text((18, 16), "CAM-1: LOGITECH C920 TOP", fill=(56, 189, 248))
    draw.text((18, 33), f"TURNTABLE ANGLE: {best_angle_deg} DEG", fill=(148, 163, 184))

    img.save(dest, format="JPEG", quality=88)


def _render_side_frame(
    *,
    dest: Path,
    roi_dest: Path,
    raw_ocr_text: str,
    batch_code: str,
    print_type: str,
    ocr_confidence: float,
    decision: str,
    best_angle_deg: int,
) -> None:
    w, h = 640, 380
    img = Image.new("RGB", (w, h), (18, 24, 34))
    draw = ImageDraw.Draw(img)

    fx1, fy1, fx2, fy2 = 90, 95, 550, 295
    flap_bg = (226, 232, 240) if print_type != "debossed" else (203, 213, 225)
    draw.rounded_rectangle((fx1, fy1, fx2, fy2), radius=6, fill=flap_bg, outline=(100, 116, 139), width=2)

    ink_color = (20, 26, 38) if print_type != "debossed" else (90, 102, 118)
    draw.text((fx1 + 36, fy1 + 35), f"LOT / BATCH: {batch_code}", fill=(71, 85, 105))
    draw.text((fx1 + 36, fy1 + 88), raw_ocr_text, fill=ink_color)
    draw.text((fx1 + 36, fy1 + 145), f"SURFACE: {print_type.upper()} PRINT", fill=(100, 116, 139))

    if ocr_confidence <= 70.0:
        img = img.filter(ImageFilter.GaussianBlur(radius=1.3))
        draw = ImageDraw.Draw(img)

    # Save cropped Expiry ROI
    rx1, ry1, rx2, ry2 = fx1 + 24, fy1 + 74, fx2 - 40, fy1 + 124
    expiry_roi = img.crop((rx1, ry1, rx2, ry2))
    expiry_roi.save(roi_dest, format="JPEG", quality=90)

    accent = _decision_color(decision)
    draw.rectangle((rx1, ry1, rx2, ry2), outline=accent, width=3)
    draw.rectangle((rx1, ry1 - 24, rx1 + 240, ry1), fill=accent)
    draw.text((rx1 + 6, ry1 - 18), f"PADDLE-OCR {ocr_confidence:.1f}%", fill=(10, 15, 24))

    draw.rectangle((10, 10, 345, 52), fill=(10, 16, 28))
    draw.text((18, 16), "CAM-2: RPi CAM 3 MACRO (IMX708)", fill=(56, 189, 248))
    draw.text((18, 33), f"BEST FLAP ANGLE: {best_angle_deg} DEG | HDR ON", fill=(148, 163, 184))

    img.save(dest, format="JPEG", quality=88)
