"""
Edge-to-Dashboard HTTP Client for PharmaSort v3.0 (`POST /api/v1/edge/inspections`).

Connects `PharmaSortInspector` (`pharmasort_ai`) + `DualCameraManager` (`pharmasort_cam`)
directly to the integrated FastAPI Command Center in `dashboard/backend/` using Python's
standard library (`urllib.request`) with zero extra dependencies.
"""

from __future__ import annotations

import base64
import json
import os
import urllib.error
import urllib.request
from typing import Any

from pharmasort_ai.pipeline import InspectionResult
from pharmasort_cam.contracts import InspectionBundle

DEFAULT_DASHBOARD_URL = "http://127.0.0.1:8000"
DEFAULT_EDGE_API_KEY = "pharmasort-local-edge-key"


def build_edge_ingest_payload(
    result: InspectionResult,
    *,
    bundle: InspectionBundle | None = None,
    print_type: str = "inkjet",
) -> dict[str, Any]:
    """
    Convert an `InspectionResult` (and optional `InspectionBundle`) into the exact JSON schema
    accepted by `dashboard/backend/app/api/routes.py` (`EdgeInspectionIngest`).
    """
    best_angle = (
        result.expiry.source_angle
        if result.expiry.source_angle in (0, 90, 180, 270)
        else 0
    )
    ocr_conf_pct = round(max(0.0, min(100.0, result.expiry.ocr_confidence * 100.0)), 2)
    drug_conf_pct = round(max(0.0, min(100.0, result.drug.confidence * 100.0)), 2)

    if result.expiry.status == "VALID":
        failure_reason = "NONE"
    elif result.expiry.status == "EXPIRED":
        failure_reason = "EXPIRED_DATE"
    elif result.has_blur_warnings:
        failure_reason = "BLURRY_IMAGE"
    elif result.expiry.expiry_date_iso is None:
        failure_reason = "UNREADABLE_DATE"
    else:
        failure_reason = "LOW_CONFIDENCE"

    retry_count = 0
    total_ms = result.ai_latency_ms
    top_b64: str | None = None
    side_b64: str | None = None
    angle_scores: dict[str, float] = {str(best_angle): ocr_conf_pct}

    if bundle is not None:
        total_ms += bundle.total_cycle_ms
        retry_count = min(
            10,
            sum(max(0, m.attempts_used - 1) for m in bundle.metadata.values()),
        )
        top_jpeg = bundle.thumbnails_jpeg.get("top")
        if top_jpeg:
            top_b64 = base64.b64encode(top_jpeg).decode("ascii")
        side_jpeg = bundle.thumbnails_jpeg.get(f"side_{best_angle}") or bundle.thumbnails_jpeg.get(
            "side_0"
        )
        if side_jpeg:
            side_b64 = base64.b64encode(side_jpeg).decode("ascii")

    valid_print = print_type if print_type in ("inkjet", "debossed", "laser", "unknown") else "inkjet"
    if result.expiry.expiry_date_iso is None and valid_print == "inkjet":
        valid_print = "unknown"

    box_key = result.box_id if len(result.box_id) >= 4 else f"BOX-{result.box_id}"

    return {
        "idempotency_key": box_key[:128],
        "detected_name": (result.drug.english_name or result.drug.class_id)[:150],
        "raw_ocr_text": (result.expiry.matched_text or "")[:200],
        "parsed_expiry_date": result.expiry.expiry_date_iso,
        "print_type": valid_print,
        "ocr_confidence": ocr_conf_pct,
        "yolo_confidence": drug_conf_pct,
        "best_angle_deg": best_angle,
        "retry_count": retry_count,
        "failure_reason": failure_reason,
        "cycle_time_ms": min(60_000, max(0, int(round(total_ms)))),
        "batch_code": (result.expiry.batch_number or "")[:64],
        "angle_scores": angle_scores,
        "top_image_base64": top_b64,
        "side_image_base64": side_b64,
    }


def push_inspection_to_dashboard(
    result: InspectionResult,
    *,
    bundle: InspectionBundle | None = None,
    dashboard_url: str | None = None,
    edge_api_key: str | None = None,
    timeout_s: float = 5.0,
) -> dict[str, Any]:
    """
    POST an inspection result to the PharmaSort v3.0 Command Center (`/api/v1/edge/inspections`).
    Returns the parsed JSON response containing the authoritative `sort_lane` (`LEFT` / `RIGHT`).
    """
    base = (dashboard_url or os.getenv("PHARMASORT_DASHBOARD_URL", DEFAULT_DASHBOARD_URL)).rstrip("/")
    api_key = edge_api_key or os.getenv("PHARMASORT_EDGE_INGEST_API_KEY", DEFAULT_EDGE_API_KEY)
    url = f"{base}/api/v1/edge/inspections"

    payload = build_edge_ingest_payload(result, bundle=bundle)
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "X-Edge-Key": api_key,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            raw = resp.read().decode("utf-8")
            return dict(json.loads(raw))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"Dashboard ingest failed (HTTP {exc.code}): {detail}") from exc
