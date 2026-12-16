"""Report exporter (CSV, Excel .xlsx, PDF) and storage image retention manager."""

from __future__ import annotations

import csv
import io
import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.core.config import settings
from app.services.decision_engine import get_config_value


def export_inspections_csv(rows: list[sqlite3.Row]) -> bytes:
    """Export filtered inspection records as UTF-8 BOM CSV for Excel compatibility."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "Operation UID",
            "Detected Medicine",
            "Batch Code",
            "Raw OCR Text",
            "Parsed Expiry Date",
            "Print Type",
            "OCR Confidence (%)",
            "YOLO Confidence (%)",
            "Best Angle (deg)",
            "Retries",
            "Decision",
            "Sort Lane",
            "Fail-Safe",
            "Failure Reason",
            "Review Status",
            "Reviewed By",
            "Review Note",
            "Cycle Time (ms)",
            "Timestamp (UTC)",
        ]
    )
    for r in rows:
        writer.writerow(
            [
                r["inspection_uid"],
                r["detected_name"],
                r["batch_code"],
                r["raw_ocr_text"],
                r["parsed_expiry_date"] or "",
                r["print_type"],
                f"{float(r['ocr_confidence']):.1f}",
                f"{float(r['yolo_confidence']):.1f}",
                r["best_angle_deg"],
                r["retry_count"],
                r["decision"],
                r["sort_lane"],
                "YES" if r["fail_safe_triggered"] else "NO",
                r["failure_reason"],
                r["review_status"],
                r["reviewed_by"] or "",
                r["review_note"] or "",
                r["cycle_time_ms"],
                r["created_at"],
            ]
        )
    return ("\ufeff" + buf.getvalue()).encode("utf-8")


def export_inspections_xlsx(rows: list[sqlite3.Row]) -> bytes:
    """Export filtered inspection records as a styled Excel workbook."""
    wb = Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "PharmaSort Audit"

    headers = [
        "Operation UID",
        "Medicine",
        "Batch",
        "Raw OCR",
        "Expiry Date",
        "Print",
        "OCR Conf %",
        "Decision",
        "Lane",
        "Review Status",
        "Reviewed By",
        "Cycle (ms)",
        "Created At",
    ]
    ws.append(headers)
    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font

    for r in rows:
        ws.append(
            [
                r["inspection_uid"],
                r["detected_name"],
                r["batch_code"],
                r["raw_ocr_text"],
                r["parsed_expiry_date"] or "-",
                r["print_type"],
                round(float(r["ocr_confidence"]), 1),
                r["decision"],
                r["sort_lane"],
                r["review_status"],
                r["reviewed_by"] or "-",
                int(r["cycle_time_ms"]),
                r["created_at"],
            ]
        )

    ws.freeze_panes = "A2"
    for col in ws.columns:
        max_len = max(len(str(c.value or "")) for c in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 34)

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def export_inspections_pdf(rows: list[sqlite3.Row]) -> bytes:
    """Generate a printable PDF shift audit report."""
    out = io.BytesIO()
    doc = SimpleDocTemplate(out, pagesize=landscape(A4), topMargin=28, bottomMargin=28)
    styles = getSampleStyleSheet()

    total = len(rows)
    valid_n = sum(1 for r in rows if r["decision"] == "VALID")
    expired_n = sum(1 for r in rows if r["decision"] == "EXPIRED")
    review_n = sum(1 for r in rows if r["decision"] == "REVIEW_LOW_CONFIDENCE")

    elements = [
        Paragraph("PharmaSort v3.0 — Pharmaceutical Inspection & Audit Report", styles["Title"]),
        Paragraph(
            f"Generated (UTC): {datetime.now(UTC).strftime('%Y-%m-%d %H:%M:%S')} | "
            f"Total: {total} | Valid: {valid_n} | Expired: {expired_n} | Fail-Safe Review: {review_n}",
            styles["Normal"],
        ),
        Spacer(1, 14),
    ]

    table_data = [
        ["UID", "Medicine", "Raw OCR", "Expiry", "OCR %", "Decision", "Lane", "Review Status", "Cycle ms"]
    ]
    for r in rows[:200]:
        table_data.append(
            [
                r["inspection_uid"],
                r["detected_name"][:24],
                r["raw_ocr_text"][:18],
                r["parsed_expiry_date"] or "N/A",
                f"{float(r['ocr_confidence']):.1f}%",
                r["decision"],
                r["sort_lane"],
                r["review_status"],
                str(r["cycle_time_ms"]),
            ]
        )

    table = Table(table_data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("PADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(table)
    doc.build(elements)
    return out.getvalue()


def export_supplier_return_pdf(supplier_name: str, rows: list[sqlite3.Row]) -> bytes:
    """Generate an official Distributor Return Note PDF for expired/recalled boxes."""
    out = io.BytesIO()
    doc = SimpleDocTemplate(out, pagesize=A4, topMargin=32, bottomMargin=32)
    styles = getSampleStyleSheet()

    elements = [
        Paragraph("PharmaSort v3.0 — Official Distributor Return Note", styles["Title"]),
        Paragraph(
            f"Supplier / Distributor: {supplier_name} | "
            f"Date (UTC): {datetime.now(UTC).strftime('%Y-%m-%d %H:%M')} | "
            f"Total Quarantined Items: {len(rows)}",
            styles["Normal"],
        ),
        Spacer(1, 14),
    ]

    table_data = [["UID", "Medicine Name", "Batch / Lot", "Expiry", "Status", "OCR %"]]
    for r in rows[:150]:
        table_data.append(
            [
                r["inspection_uid"],
                r["detected_name"][:28],
                r["batch_code"] or "-",
                r["parsed_expiry_date"] or "Unreadable",
                r["decision"],
                f"{float(r['ocr_confidence']):.1f}%",
            ]
        )

    table = Table(table_data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#991B1B")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#FEF2F2")]),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(table)
    doc.build(elements)
    return out.getvalue()


def get_storage_stats() -> dict[str, int | float]:
    """Compute disk footprint of saved inspection frames in captures_dir."""
    settings.captures_dir.mkdir(parents=True, exist_ok=True)
    files = list(settings.captures_dir.glob("*.jpg"))
    total_bytes = sum(f.stat().st_size for f in files if f.is_file())
    return {
        "image_count": len(files),
        "total_mb": round(total_bytes / (1024 * 1024), 2),
    }


def cleanup_expired_images(conn: sqlite3.Connection) -> dict[str, int]:
    """Delete aged capture JPEGs according to valid/review retention policy."""
    valid_days = int(get_config_value(conn, "image_retention_valid_days", "3"))
    review_days = int(get_config_value(conn, "image_retention_review_days", "30"))
    keep_review_only = get_config_value(conn, "keep_review_images_only", "false") == "true"

    now = datetime.now(UTC)
    valid_cutoff = (now - timedelta(days=valid_days)).isoformat()
    review_cutoff = (now - timedelta(days=review_days)).isoformat()

    deleted_files = 0
    cleaned_rows = 0

    rows = conn.execute(
        """
        SELECT id, decision, review_status, created_at,
               top_image_path, side_image_path, top_roi_path, side_roi_path
        FROM inspections
        WHERE top_image_path IS NOT NULL OR side_image_path IS NOT NULL
        """
    ).fetchall()

    for r in rows:
        is_valid_auto = r["decision"] == "VALID" and r["review_status"] == "AUTO_APPROVED"
        should_purge = (
            (is_valid_auto and (keep_review_only or r["created_at"] < valid_cutoff))
            or (not is_valid_auto and r["created_at"] < review_cutoff)
        )
        if not should_purge:
            continue

        for col in ("top_image_path", "side_image_path", "top_roi_path", "side_roi_path"):
            fname = r[col]
            if fname:
                target = (settings.captures_dir / Path(fname).name).resolve()
                if target.parent == settings.captures_dir.resolve() and target.exists():
                    target.unlink()
                    deleted_files += 1

        conn.execute(
            """
            UPDATE inspections
            SET top_image_path = NULL, side_image_path = NULL,
                top_roi_path = NULL, side_roi_path = NULL
            WHERE id = ?
            """,
            (r["id"],),
        )
        cleaned_rows += 1

    return {"deleted_files": deleted_files, "cleaned_inspections": cleaned_rows}
