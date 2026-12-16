"""Pharmaceutical Fail-Safe decision engine and inspection persistence service."""

from __future__ import annotations

import base64
import binascii
import json
import sqlite3
from datetime import UTC, date, datetime
from pathlib import Path

from app.core.config import settings
from app.db.models import (
    DecisionType,
    EdgeInspectionIngest,
    FailureReason,
    InspectionOut,
    ReviewStatus,
    SortLane,
)


def get_config_value(conn: sqlite3.Connection, key: str, default: str) -> str:
    row = conn.execute("SELECT value FROM system_config WHERE key = ?", (key,)).fetchone()
    return str(row["value"]) if row else default


def evaluate_pharmaceutical_decision(
    *,
    ocr_confidence: float,
    parsed_expiry_date: str | None,
    confidence_threshold: float,
    matched_medicine: bool = True,
    requested_failure_reason: FailureReason | None = None,
    reference_date: date | None = None,
) -> tuple[DecisionType, SortLane, bool, ReviewStatus, date | None, FailureReason, str]:
    """
    Evaluate sorting decision according to PharmaSort v3.0 Safety & Fail-Safe Spec:
      - Any box whose OCR confidence does NOT strictly exceed threshold (default 70%)
        or has an unparseable/missing expiry date is routed RIGHT (Expired/Review).
      - Any box whose expiry date is <= today is routed RIGHT (EXPIRED).
      - Only boxes with confidence > threshold AND expiry date > today route LEFT (VALID).
    """
    today = reference_date or date.today()
    parsed_date: date | None = None

    if parsed_expiry_date:
        try:
            parsed_date = date.fromisoformat(parsed_expiry_date)
        except ValueError:
            parsed_date = None

    if parsed_date is None:
        reason: FailureReason = requested_failure_reason or "UNREADABLE_DATE"
        return (
            "REVIEW_LOW_CONFIDENCE",
            "RIGHT",
            True,
            "PENDING_REVIEW",
            None,
            reason,
            f"تعذر قراءة تاريخ صلاحية صالح (ثقة {ocr_confidence:.1f}%) — تحويل تلقائي لمسار المراجعة.",
        )

    if ocr_confidence <= confidence_threshold:
        reason = requested_failure_reason or (
            "BLURRY_IMAGE" if ocr_confidence < 62.0 else "LOW_CONFIDENCE"
        )
        return (
            "REVIEW_LOW_CONFIDENCE",
            "RIGHT",
            True,
            "PENDING_REVIEW",
            parsed_date,
            reason,
            f"ثقة القراءة {ocr_confidence:.1f}% لم تتجاوز حد الأمان ({confidence_threshold:.0f}%) — تحويل تلقائي للمراجعة.",
        )

    if not matched_medicine and requested_failure_reason == "NAME_MISMATCH":
        return (
            "REVIEW_LOW_CONFIDENCE",
            "RIGHT",
            True,
            "PENDING_REVIEW",
            parsed_date,
            "NAME_MISMATCH",
            "اسم الدواء غير مطابق لقائمة الأدوية المعروفة — تحويل للمراجعة.",
        )

    if parsed_date <= today:
        return (
            "EXPIRED",
            "RIGHT",
            False,
            "PENDING_REVIEW",
            parsed_date,
            "EXPIRED_DATE",
            f"تاريخ الصلاحية منتهي ({parsed_date.strftime('%m/%Y')}) — فرز تلقائي إلى مسار المنتهي.",
        )

    return "VALID", "LEFT", False, "AUTO_APPROVED", parsed_date, "NONE", ""


def _safe_save_base64_image(b64_data: str | None, filename: str) -> str | None:
    """Decode and save a base64 JPEG/PNG image strictly inside captures_dir."""
    if not b64_data:
        return None
    raw = b64_data.split(",", 1)[-1]
    try:
        img_bytes = base64.b64decode(raw, validate=True)
    except (binascii.Error, ValueError):
        return None

    settings.captures_dir.mkdir(parents=True, exist_ok=True)
    safe_name = Path(filename).name
    dest = (settings.captures_dir / safe_name).resolve()
    if dest.parent != settings.captures_dir.resolve():
        return None
    dest.write_bytes(img_bytes)
    return safe_name


def _match_medicine_id(conn: sqlite3.Connection, detected_name: str) -> int | None:
    """Match detected name against trade_name, generic_name, or configured Arabic/English aliases."""
    needle = detected_name.strip().lower()
    if not needle:
        return None
    rows = conn.execute("SELECT id, trade_name, aliases_json FROM medicines").fetchall()
    for row in rows:
        if row["trade_name"].strip().lower() == needle:
            return int(row["id"])
        try:
            aliases = json.loads(row["aliases_json"] or "[]")
        except json.JSONDecodeError:
            aliases = []
        for alias in aliases:
            if str(alias).strip().lower() == needle:
                return int(row["id"])
    for row in rows:
        if needle in row["trade_name"].strip().lower() or row["trade_name"].strip().lower() in needle:
            return int(row["id"])
    return None


def row_to_inspection_out(row: sqlite3.Row) -> InspectionOut:
    """Convert a SQLite inspection row into the public API response model."""
    top_name = row["top_image_path"]
    side_name = row["side_image_path"]
    top_roi = row["top_roi_path"]
    side_roi = row["side_roi_path"]
    try:
        angle_scores = json.loads(row["angle_scores_json"] or "{}")
    except json.JSONDecodeError:
        angle_scores = {}

    return InspectionOut(
        id=row["id"],
        inspection_uid=row["inspection_uid"],
        medicine_id=row["medicine_id"],
        detected_name=row["detected_name"],
        raw_ocr_text=row["raw_ocr_text"],
        parsed_expiry_date=row["parsed_expiry_date"],
        expiry_year_month=row["expiry_year_month"],
        print_type=row["print_type"],
        ocr_confidence=round(float(row["ocr_confidence"]), 2),
        yolo_confidence=round(float(row["yolo_confidence"]), 2),
        best_angle_deg=int(row["best_angle_deg"]),
        retry_count=int(row["retry_count"]),
        decision=row["decision"],
        sort_lane=row["sort_lane"],
        fail_safe_triggered=bool(row["fail_safe_triggered"]),
        failure_reason=row["failure_reason"],
        review_reason_text=row["review_reason_text"] or "",
        review_status=row["review_status"],
        reviewed_by=row["reviewed_by"],
        reviewed_at=row["reviewed_at"],
        review_note=row["review_note"],
        manually_corrected=bool(row["manually_corrected"]),
        cycle_time_ms=int(row["cycle_time_ms"]),
        top_image_url=f"/api/v1/captures/{top_name}" if top_name else None,
        side_image_url=f"/api/v1/captures/{side_name}" if side_name else None,
        top_roi_url=f"/api/v1/captures/{top_roi}" if top_roi else None,
        side_roi_url=f"/api/v1/captures/{side_roi}" if side_roi else None,
        angle_scores={str(k): float(v) for k, v in angle_scores.items()},
        batch_code=row["batch_code"] or "",
        supplier_name=row["supplier_name"] if "supplier_name" in row.keys() else "المتحدة للصيادلة",
        source_mode=row["source_mode"],
        created_at=row["created_at"],
    )


def attach_medicine_metadata(
    conn: sqlite3.Connection,
    items: list[InspectionOut],
) -> list[InspectionOut]:
    """Populate full medicine details (generic, manufacturer, dosage, storage, aliases) on InspectionOut items."""
    if not items:
        return items
    meds = conn.execute(
        "SELECT id, trade_name, generic_name, manufacturer, dosage_form, storage_temp, aliases_json FROM medicines"
    ).fetchall()
    by_id: dict[int, sqlite3.Row] = {}
    by_name: dict[str, sqlite3.Row] = {}
    for m in meds:
        by_id[int(m["id"])] = m
        by_name[m["trade_name"].strip().lower()] = m

    for item in items:
        med = by_id.get(item.medicine_id) if item.medicine_id is not None else None
        if med is None:
            key = item.detected_name.strip().lower()
            med = by_name.get(key)
            if med is None:
                for tname, row in by_name.items():
                    if tname in key or key in tname:
                        med = row
                        break
        if med is not None:
            item.generic_name = med["generic_name"] or ""
            item.manufacturer = med["manufacturer"] or ""
            item.dosage_form = med["dosage_form"] or ""
            item.storage_temp = med["storage_temp"] or "15-25°C"
            try:
                item.aliases = json.loads(med["aliases_json"] or "[]")
            except json.JSONDecodeError:
                item.aliases = []
    return items


def record_inspection(
    conn: sqlite3.Connection,
    payload: EdgeInspectionIngest,
    *,
    source_mode: str = "hardware_edge",
    top_image_filename: str | None = None,
    side_image_filename: str | None = None,
    top_roi_filename: str | None = None,
    side_roi_filename: str | None = None,
) -> tuple[InspectionOut, bool]:
    """
    Idempotently persist an inspection from either the RPi edge AI pipeline or simulator.
    Returns (InspectionOut, created_new).
    """
    existing = conn.execute(
        "SELECT * FROM inspections WHERE inspection_uid = ?",
        (payload.idempotency_key,),
    ).fetchone()
    if existing:
        out = row_to_inspection_out(existing)
        attach_medicine_metadata(conn, [out])
        return out, False

    threshold = float(
        get_config_value(conn, "confidence_threshold", str(settings.default_confidence_threshold))
    )
    medicine_id = _match_medicine_id(conn, payload.detected_name)

    recalled_row = None
    if payload.batch_code.strip():
        recalled_row = conn.execute(
            "SELECT * FROM recalled_batches WHERE UPPER(batch_code) = UPPER(?)",
            (payload.batch_code.strip(),),
        ).fetchone()

    if recalled_row is not None:
        decision = "EXPIRED"
        sort_lane = "RIGHT"
        fail_safe = True
        review_status = "PENDING_REVIEW"
        parsed_date = date.fromisoformat(payload.parsed_expiry_date) if payload.parsed_expiry_date else None
        failure_reason = "EXPIRED_DATE"
        review_reason_text = f"تشغيلة مسحوبة بقرار ({recalled_row['issued_by']}): {recalled_row['reason']}"
    else:
        (
            decision,
            sort_lane,
            fail_safe,
            review_status,
            parsed_date,
            failure_reason,
            review_reason_text,
        ) = evaluate_pharmaceutical_decision(
            ocr_confidence=payload.ocr_confidence,
            parsed_expiry_date=payload.parsed_expiry_date,
            confidence_threshold=threshold,
            matched_medicine=medicine_id is not None,
            requested_failure_reason=payload.failure_reason,
        )

    saved_top = top_image_filename or _safe_save_base64_image(
        payload.top_image_base64, f"{payload.idempotency_key}_top.jpg"
    )
    saved_side = side_image_filename or _safe_save_base64_image(
        payload.side_image_base64, f"{payload.idempotency_key}_side.jpg"
    )

    now_iso = datetime.now(UTC).isoformat()
    expiry_ym = parsed_date.strftime("%Y-%m") if parsed_date else None
    parsed_iso = parsed_date.isoformat() if parsed_date else None

    cursor = conn.execute(
        """
        INSERT INTO inspections (
            inspection_uid, medicine_id, detected_name, raw_ocr_text,
            parsed_expiry_date, expiry_year_month, print_type,
            ocr_confidence, yolo_confidence, best_angle_deg, retry_count,
            decision, sort_lane, fail_safe_triggered, failure_reason, review_reason_text,
            review_status, manually_corrected, cycle_time_ms,
            top_image_path, side_image_path, top_roi_path, side_roi_path,
            angle_scores_json, batch_code, supplier_name, source_mode, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            payload.idempotency_key,
            medicine_id,
            payload.detected_name.strip(),
            payload.raw_ocr_text,
            parsed_iso,
            expiry_ym,
            payload.print_type,
            payload.ocr_confidence,
            payload.yolo_confidence,
            payload.best_angle_deg,
            payload.retry_count,
            decision,
            sort_lane,
            1 if fail_safe else 0,
            failure_reason,
            review_reason_text,
            review_status,
            payload.cycle_time_ms,
            saved_top,
            saved_side,
            top_roi_filename,
            side_roi_filename,
            json.dumps(payload.angle_scores),
            payload.batch_code,
            payload.supplier_name,
            source_mode,
            now_iso,
        ),
    )

    if medicine_id is not None:
        conn.execute(
            """
            UPDATE medicines
            SET total_scanned = total_scanned + 1,
                total_valid = total_valid + ?,
                total_expired = total_expired + ?
            WHERE id = ?
            """,
            (
                1 if decision == "VALID" else 0,
                1 if decision != "VALID" else 0,
                medicine_id,
            ),
        )

    if fail_safe:
        conn.execute(
            """
            INSERT INTO hardware_events (
                event_type, severity, component, message, before_context, after_context, payload_json, created_at
            ) VALUES ('FAIL_SAFE_TRIGGERED', 'WARNING', 'AI_OCR_ENGINE', ?, ?, ?, ?, ?)
            """,
            (
                f"تحويل تلقائي لـ {payload.detected_name} لمسار المراجعة (ثقة {payload.ocr_confidence:.1f}% <= {threshold:.0f}%).",
                f"تم فحص العلبة عبر الزوايا الـ4 (أفضل زاوية {payload.best_angle_deg}°، محاولات إعادة التصوير: {payload.retry_count}).",
                "توجيه بوابة الفرز لليمين (Expired / Review) وإدراج العلبة في طابور المراجعة الصيدلانية.",
                json.dumps({"inspection_uid": payload.idempotency_key, "ocr_confidence": payload.ocr_confidence}),
                now_iso,
            ),
        )

    inserted = conn.execute(
        "SELECT * FROM inspections WHERE id = ?",
        (cursor.lastrowid,),
    ).fetchone()
    assert inserted is not None
    out = row_to_inspection_out(inserted)
    attach_medicine_metadata(conn, [out])
    return out, True
