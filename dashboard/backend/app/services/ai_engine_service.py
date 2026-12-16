"""
Embedded PharmaSort v3.0 AI & OpenCV Vision Service for the Command Center Backend.

Loads `PharmaSortInspector` (EfficientNet-B0 ONNX + Bilingual RapidOCR EN/AR + OpenCV
Auto-Crop/Deskew/Glare/Scharr Debossed + 70% Safety Gate + Batch/Price/Near-Expiry/Recall)
directly inside the FastAPI server so the Dashboard UI can run real live camera and photo scans.
"""

from __future__ import annotations

import threading
import time
import uuid
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from app.core.config import PROJECT_ROOT
from app.db.models import EdgeInspectionIngest

_LOCK = threading.Lock()
_INSPECTOR: Any | None = None
_ARTIFACTS_DIR: Path = PROJECT_ROOT.parent / "artifacts"


def _resolve_artifacts_dir() -> Path:
    candidates = [
        _ARTIFACTS_DIR,
        PROJECT_ROOT / "artifacts",
        Path("artifacts").resolve(),
    ]
    for path in candidates:
        if (path / "drug_classifier.onnx").is_file():
            return path
    return _ARTIFACTS_DIR


def get_inspector() -> Any:
    """Return the thread-safe singleton `PharmaSortInspector` (reusing loaded ONNX/OCR sessions)."""
    global _INSPECTOR
    with _LOCK:
        if _INSPECTOR is None:
            from pharmasort_ai.pipeline import PharmaSortInspector

            artifacts = _resolve_artifacts_dir()
            _INSPECTOR = PharmaSortInspector(
                artifacts_dir=artifacts,
                enable_batch_db_fallback=False,
                review_dump_dir=PROJECT_ROOT / "data" / "review_dump",
            )
        return _INSPECTOR


def get_ai_engine_status() -> dict[str, Any]:
    """Report model readiness and active OpenCV/OCR features to the Dashboard UI."""
    artifacts = _resolve_artifacts_dir()
    onnx_ok = (artifacts / "drug_classifier.onnx").is_file()
    ar_ocr_ok = (artifacts / "ocr_arabic" / "arabic_rec.onnx").is_file()
    return {
        "ready": onnx_ok,
        "artifacts_dir": str(artifacts),
        "onnx_model_present": onnx_ok,
        "arabic_ocr_present": ar_ocr_ok,
        "features": [
            "EfficientNet-B0 ONNX (44 Egyptian Drugs + Open-Set)",
            "Bilingual RapidOCR (EN + AR PP-OCRv4/v3)",
            "OpenCV Auto-Crop & Deskew + Specular Glare Suppression",
            "Debossed Relief + TopHat/BlackHat + Scharr Gradient Fusion",
            "70% Confidence Fail-Safe Gate + Near-Expiry + Batch/Price + Recall Alert",
        ],
    }


def _decode_bgr_bytes(raw_bytes: bytes, label: str) -> np.ndarray:
    if not raw_bytes:
        raise ValueError(f"الصورة الفارغة غير صالحة ({label}).")
    arr = np.frombuffer(raw_bytes, dtype=np.uint8)
    decoded = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if decoded is None:
        raise ValueError(f"تعذر فك تشفير الصورة ({label}) — تأكد أنها بصيغة JPG أو PNG.")
    return np.ascontiguousarray(decoded, dtype=np.uint8)


def inspect_uploaded_images(
    top_bytes: bytes,
    side_bytes: bytes | None = None,
    *,
    allow_batch_fallback: bool = False,
    recalled_batches: set[str] | None = None,
    near_expiry_days: int = 90,
) -> tuple[EdgeInspectionIngest, dict[str, Any]]:
    """
    Run the full PharmaSort v3.0 AI + OpenCV + Bilingual OCR pipeline on uploaded/webcam frames.
    Returns `(EdgeInspectionIngest_for_DB, rich_ai_details_dict)`.
    """
    from pharmasort_ai.dashboard_client import build_edge_ingest_payload
    from pharmasort_cam.contracts import AngleDeg, FrameMetadata, InspectionBundle
    from pharmasort_cam.preprocessor import (
        compute_top_patch_sharpness,
        encode_dashboard_thumbnail,
    )

    t0 = time.perf_counter()
    top_img = _decode_bgr_bytes(top_bytes, "top_image")
    side_img = _decode_bgr_bytes(side_bytes, "side_image") if side_bytes else top_img

    top_sharp = compute_top_patch_sharpness(top_img)
    side_sharp = compute_top_patch_sharpness(side_img)

    box_id = f"LIVE-AI-{datetime.now(UTC).strftime('%Y%m%dT%H%M%S')}-{uuid.uuid4().hex[:6].upper()}"
    now_iso = datetime.now(UTC).isoformat()

    side_map: dict[AngleDeg, np.ndarray] = {
        0: side_img,
        90: top_img,
        180: side_img,
        270: top_img,
    }
    thumbs: dict[str, bytes] = {
        "top": encode_dashboard_thumbnail(top_img),
        "side_0": encode_dashboard_thumbnail(side_img),
    }
    meta = {
        "top": FrameMetadata(
            "top", 0, top_img.shape[1], top_img.shape[0], top_sharp, 1, top_sharp < 35.0, 0.0
        ),
        "side_0": FrameMetadata(
            "side_0", 0, side_img.shape[1], side_img.shape[0], side_sharp, 1, side_sharp < 35.0, 0.0
        ),
    }

    bundle = InspectionBundle(
        box_id=box_id,
        captured_at_iso=now_iso,
        top_image=top_img,
        side_images=side_map,
        thumbnails_jpeg=thumbs,
        metadata=meta,
        total_cycle_ms=(time.perf_counter() - t0) * 1000.0,
    )

    inspector = get_inspector()
    with _LOCK:
        ai_result = inspector.inspect_bundle(
            bundle,
            reference_date=date.today(),
            enable_batch_db_fallback=allow_batch_fallback,
            near_expiry_days=near_expiry_days,
            recalled_batches=recalled_batches,
        )

    payload_dict = build_edge_ingest_payload(ai_result, bundle=bundle)
    ingest_model = EdgeInspectionIngest.model_validate(payload_dict)
    return ingest_model, ai_result.to_dashboard_payload()


def enroll_new_drug_prototype(
    *,
    english_name: str,
    arabic_name: str,
    top_bytes: bytes,
) -> dict[str, Any]:
    """Enroll a brand-new medicine into `artifacts/visual_prototypes.json` with ZERO retraining."""
    from pharmasort_ai.catalog import normalize_drug_slug

    frame = _decode_bgr_bytes(top_bytes, "top_image")
    slug = normalize_drug_slug(english_name or arabic_name) or "custom_drug"
    inspector = get_inspector()
    artifacts = _resolve_artifacts_dir()
    proto_path = artifacts / "visual_prototypes.json"

    with _LOCK:
        proto = inspector._prototype_store.enroll_from_frames(
            class_id=slug,
            english_name=english_name.strip() or arabic_name.strip(),
            arabic_name=arabic_name.strip() or english_name.strip(),
            frames_bgr=[frame],
        )
        inspector._prototype_store.save(proto_path)

    return {
        "class_id": proto.class_id,
        "english_name": proto.english_name,
        "arabic_name": proto.arabic_name,
        "total_prototypes": len(inspector._prototype_store),
    }
