"""SQLite database management, schema DDL, indexes, and initial data seeding."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from app.core.config import settings
from app.core.security import hash_password

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('admin', 'pharmacist')),
    password_hash TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS system_config (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    updated_by TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS medicines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    trade_name TEXT NOT NULL UNIQUE,
    generic_name TEXT NOT NULL,
    aliases_json TEXT NOT NULL DEFAULT '[]',
    manufacturer TEXT NOT NULL,
    dosage_form TEXT NOT NULL,
    print_type TEXT NOT NULL CHECK (print_type IN ('inkjet', 'debossed', 'laser')),
    storage_temp TEXT NOT NULL DEFAULT '15-25°C',
    total_scanned INTEGER NOT NULL DEFAULT 0 CHECK (total_scanned >= 0),
    total_valid INTEGER NOT NULL DEFAULT 0 CHECK (total_valid >= 0),
    total_expired INTEGER NOT NULL DEFAULT 0 CHECK (total_expired >= 0),
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS inspections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    inspection_uid TEXT NOT NULL UNIQUE,
    medicine_id INTEGER REFERENCES medicines(id) ON DELETE SET NULL,
    detected_name TEXT NOT NULL,
    raw_ocr_text TEXT NOT NULL,
    parsed_expiry_date TEXT,
    expiry_year_month TEXT,
    print_type TEXT NOT NULL CHECK (print_type IN ('inkjet', 'debossed', 'laser', 'unknown')),
    ocr_confidence REAL NOT NULL CHECK (ocr_confidence >= 0.0 AND ocr_confidence <= 100.0),
    yolo_confidence REAL NOT NULL CHECK (yolo_confidence >= 0.0 AND yolo_confidence <= 100.0),
    best_angle_deg INTEGER NOT NULL CHECK (best_angle_deg IN (0, 90, 180, 270)),
    retry_count INTEGER NOT NULL DEFAULT 0 CHECK (retry_count >= 0),
    decision TEXT NOT NULL CHECK (decision IN ('VALID', 'EXPIRED', 'REVIEW_LOW_CONFIDENCE')),
    sort_lane TEXT NOT NULL CHECK (sort_lane IN ('LEFT', 'RIGHT')),
    fail_safe_triggered INTEGER NOT NULL DEFAULT 0 CHECK (fail_safe_triggered IN (0, 1)),
    failure_reason TEXT NOT NULL DEFAULT 'NONE' CHECK (
        failure_reason IN ('NONE', 'BLURRY_IMAGE', 'UNREADABLE_DATE', 'NAME_MISMATCH', 'EXPIRED_DATE', 'LOW_CONFIDENCE')
    ),
    review_reason_text TEXT NOT NULL DEFAULT '',
    review_status TEXT NOT NULL DEFAULT 'AUTO_APPROVED' CHECK (
        review_status IN ('AUTO_APPROVED', 'PENDING_REVIEW', 'OVERRIDDEN_VALID', 'CONFIRMED_EXPIRED', 'QUARANTINED')
    ),
    reviewed_by TEXT,
    reviewed_at TEXT,
    review_note TEXT,
    manually_corrected INTEGER NOT NULL DEFAULT 0 CHECK (manually_corrected IN (0, 1)),
    cycle_time_ms INTEGER NOT NULL CHECK (cycle_time_ms >= 0),
    top_image_path TEXT,
    side_image_path TEXT,
    top_roi_path TEXT,
    side_roi_path TEXT,
    angle_scores_json TEXT NOT NULL DEFAULT '{}',
    batch_code TEXT NOT NULL DEFAULT '',
    supplier_name TEXT NOT NULL DEFAULT 'المتحدة للصيادلة',
    dispensed INTEGER NOT NULL DEFAULT 0 CHECK (dispensed IN (0, 1)),
    dispensed_by TEXT,
    dispensed_at TEXT,
    source_mode TEXT NOT NULL DEFAULT 'simulator' CHECK (source_mode IN ('simulator', 'hardware_edge')),
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS recalled_batches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_code TEXT NOT NULL UNIQUE,
    medicine_name TEXT NOT NULL,
    reason TEXT NOT NULL,
    issued_by TEXT NOT NULL DEFAULT 'هيئة الدواء المصرية',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_username TEXT NOT NULL,
    actor_role TEXT NOT NULL,
    action_type TEXT NOT NULL,
    target_type TEXT NOT NULL,
    target_id TEXT NOT NULL,
    summary TEXT NOT NULL,
    details_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS hardware_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('INFO', 'WARNING', 'CRITICAL')),
    component TEXT NOT NULL DEFAULT 'SYSTEM',
    message TEXT NOT NULL,
    before_context TEXT NOT NULL DEFAULT '',
    after_context TEXT NOT NULL DEFAULT '',
    payload_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_inspections_created_at
    ON inspections (created_at DESC);

CREATE INDEX IF NOT EXISTS idx_inspections_decision_created
    ON inspections (decision, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_inspections_review_pending
    ON inspections (review_status, created_at DESC)
    WHERE review_status = 'PENDING_REVIEW';

CREATE INDEX IF NOT EXISTS idx_inspections_medicine_created
    ON inspections (medicine_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_audit_logs_created_at
    ON audit_logs (created_at DESC);

CREATE INDEX IF NOT EXISTS idx_hardware_events_created_at
    ON hardware_events (created_at DESC);
"""

SEED_MEDICINES = [
    ("Panadol Extra", "Paracetamol 500mg + Caffeine 65mg", ["بانادول اكسترا", "Panadol", "PANADOL EXTRA"], "GSK Egypt", "Tablets", "inkjet"),
    ("Augmentin 1g", "Amoxicillin + Clavulanic Acid", ["أوجمنتين 1 جم", "Augmentin 1gm", "AUGMENTIN"], "GSK Egypt", "Film-Coated Tablets", "inkjet"),
    ("Cataflam 50mg", "Diclofenac Potassium", ["كتافلام 50", "Cataflam", "CATAFLAM 50"], "Novartis Pharma", "Sugar-Coated Tablets", "debossed"),
    ("Concor 5mg", "Bisoprolol Fumarate", ["كونكور 5", "Concor 5", "CONCOR"], "Merck", "Tablets", "debossed"),
    ("Antinal 200mg", "Nifuroxazide", ["أنتينال", "Antinal", "ANTINAL 200"], "Amoun Pharmaceutical", "Capsules", "inkjet"),
    ("Flagyl 500mg", "Metronidazole", ["فلاجيل 500", "Flagyl", "FLAGYL"], "Sanofi Egypt", "Tablets", "inkjet"),
    ("Controloc 40mg", "Pantoprazole", ["كونترولوك 40", "Controloc", "CONTROLOC"], "Takeda", "Gastro-Resistant Tablets", "laser"),
    ("Zyrtec 10mg", "Cetirizine Dihydrochloride", ["زيرتك 10", "Zyrtec", "ZYRTEC"], "UCB / GSK", "Tablets", "inkjet"),
    ("Brufen 600mg", "Ibuprofen", ["بروفين 600", "Brufen", "BRUFEN 600"], "Abbott", "Tablets", "debossed"),
    ("Nexium 40mg", "Esomeprazole", ["نيكسيوم 40", "Nexium", "NEXIUM"], "AstraZeneca", "Tablets", "laser"),
]


def _connect(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path), timeout=15.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def get_db(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    """Yield an active SQLite connection with automatic commit/rollback."""
    target = db_path or settings.db_path
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = _connect(target)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path | None = None) -> None:
    """Create schema, indexes, and seed initial users, config, and catalog."""
    target = db_path or settings.db_path
    target.parent.mkdir(parents=True, exist_ok=True)
    settings.captures_dir.mkdir(parents=True, exist_ok=True)

    now_iso = datetime.now(UTC).isoformat()
    with get_db(target) as conn:
        conn.executescript(SCHEMA_SQL)

        user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if user_count == 0:
            conn.executemany(
                """
                INSERT INTO users (username, full_name, role, password_hash, is_active, created_at)
                VALUES (?, ?, ?, ?, 1, ?)
                """,
                [
                    (
                        settings.seed_admin_username,
                        "زياد — مهندس النظام (Team 3)",
                        "admin",
                        hash_password(settings.seed_admin_password),
                        now_iso,
                    ),
                    (
                        settings.seed_pharmacist_username,
                        "د. سارة — صيدلي مسؤول المراجعة",
                        "pharmacist",
                        hash_password(settings.seed_pharmacist_password),
                        now_iso,
                    ),
                ],
            )

        defaults = {
            "confidence_threshold": str(settings.default_confidence_threshold),
            "near_expiry_warning_days": str(settings.near_expiry_warning_days),
            "lighting_pwm": "85",
            "camera_hdr_enabled": "true",
            "max_capture_retries": "2",
            "hardware_mode": settings.hardware_mode,
            "turntable_dwell_ms": "450",
            "conveyor_speed_pct": "75",
            "image_retention_valid_days": "3",
            "image_retention_review_days": "30",
            "keep_review_images_only": "false",
            "report_interval_hours": "8",
        }
        for key, value in defaults.items():
            conn.execute(
                """
                INSERT OR IGNORE INTO system_config (key, value, updated_at, updated_by)
                VALUES (?, ?, ?, 'system')
                """,
                (key, value, now_iso),
            )

        for trade_name, generic_name, aliases, manufacturer, dosage_form, print_type in SEED_MEDICINES:
            conn.execute(
                """
                INSERT OR IGNORE INTO medicines
                    (trade_name, generic_name, aliases_json, manufacturer, dosage_form, print_type, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (trade_name, generic_name, json.dumps(aliases, ensure_ascii=False), manufacturer, dosage_form, print_type, now_iso),
            )

        # Idempotent column migration for existing SQLite databases
        insp_cols = {r["name"] for r in conn.execute("PRAGMA table_info(inspections)").fetchall()}
        if "supplier_name" not in insp_cols:
            conn.execute(
                "ALTER TABLE inspections ADD COLUMN supplier_name TEXT NOT NULL DEFAULT 'المتحدة للصيادلة'"
            )
        if "dispensed" not in insp_cols:
            conn.execute(
                "ALTER TABLE inspections ADD COLUMN dispensed INTEGER NOT NULL DEFAULT 0"
            )
            conn.execute("ALTER TABLE inspections ADD COLUMN dispensed_by TEXT")
            conn.execute("ALTER TABLE inspections ADD COLUMN dispensed_at TEXT")

        recall_count = conn.execute("SELECT COUNT(*) FROM recalled_batches").fetchone()[0]
        if recall_count == 0:
            conn.executemany(
                """
                INSERT OR IGNORE INTO recalled_batches (batch_code, medicine_name, reason, issued_by, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                [
                    ("EG-2025-RECALL1", "Augmentin 1g", "سحب احترازي للتشغيلة بسبب عدم مطابقة مواصفات الذوبان", "هيئة الدواء المصرية", now_iso),
                    ("EG-2024-9988", "Cataflam 50mg", "منشور سحب دوري — عبوة غير مطابقة للترقيم", "هيئة الدواء المصرية", now_iso),
                ],
            )

        inspection_count = conn.execute("SELECT COUNT(*) FROM inspections").fetchone()[0]
        if inspection_count == 0:
            _seed_initial_inspections(conn)


def _seed_initial_inspections(conn: sqlite3.Connection) -> None:
    """Populate realistic initial shift history across valid, expired, and fail-safe items."""
    from app.services.capture_renderer import render_inspection_frames

    med_rows = conn.execute("SELECT id, trade_name, generic_name, print_type FROM medicines ORDER BY id").fetchall()
    today = date.today()
    now = datetime.now(UTC)

    samples = [
        (0, "EXP 08/2028", today + timedelta(days=600), 96.4, 98.1, 90, 0, "VALID", "LEFT", 0, "NONE", "", "AUTO_APPROVED", "EG-2026-8841", 1920),
        (1, "EXP: 11/2027", today + timedelta(days=340), 94.8, 97.2, 180, 0, "VALID", "LEFT", 0, "NONE", "", "AUTO_APPROVED", "EG-2026-4412", 2040),
        (2, "EXP 03/2026", today - timedelta(days=270), 91.2, 95.6, 270, 0, "EXPIRED", "RIGHT", 0, "EXPIRED_DATE", "تاريخ الصلاحية منتهي (03/2026)", "PENDING_REVIEW", "EG-2024-1102", 2180),
        (3, "E?P 0?/2027", today + timedelta(days=210), 61.5, 89.4, 90, 2, "REVIEW_LOW_CONFIDENCE", "RIGHT", 1, "BLURRY_IMAGE", "ثقة القراءة 61.5% أقل من حد الأمان (70%) — صورة غير واضحة على ختم بارز", "PENDING_REVIEW", "EG-2025-7721", 2680),
        (4, "EXP 01/2027", today + timedelta(days=38), 95.1, 97.9, 0, 0, "VALID", "LEFT", 0, "NONE", "", "AUTO_APPROVED", "EG-2025-9903", 1890),
        (5, "EXP 09/2025", today - timedelta(days=440), 88.7, 94.3, 180, 1, "EXPIRED", "RIGHT", 0, "EXPIRED_DATE", "تاريخ الصلاحية منتهي (09/2025)", "CONFIRMED_EXPIRED", "EG-2023-5501", 2150),
        (6, "EXP 12/2028", today + timedelta(days=730), 98.2, 99.1, 0, 0, "VALID", "LEFT", 0, "NONE", "", "AUTO_APPROVED", "EG-2026-3190", 1760),
        (7, "EXP 05/2027", today + timedelta(days=160), 93.4, 96.5, 90, 0, "VALID", "LEFT", 0, "NONE", "", "AUTO_APPROVED", "EG-2026-2218", 1950),
        (8, "EXP ??/202?", None, 54.8, 86.2, 270, 2, "REVIEW_LOW_CONFIDENCE", "RIGHT", 1, "UNREADABLE_DATE", "تعذر استخراج تاريخ صالح (ثقة 54.8% < 70%) — تحويل تلقائي للمراجعة", "PENDING_REVIEW", "EG-2025-6044", 2740),
        (9, "EXP 02/2027", today + timedelta(days=52), 97.5, 98.7, 90, 0, "VALID", "LEFT", 0, "NONE", "", "AUTO_APPROVED", "EG-2026-7315", 1840),
        (0, "EXP 07/2028", today + timedelta(days=570), 95.6, 98.0, 180, 0, "VALID", "LEFT", 0, "NONE", "", "AUTO_APPROVED", "EG-2026-8842", 1910),
        (2, "E?P 10/202?", today - timedelta(days=60), 66.2, 90.1, 90, 1, "REVIEW_LOW_CONFIDENCE", "RIGHT", 1, "LOW_CONFIDENCE", "ثقة القراءة 66.2% أقل من حد الأمان (70%)", "PENDING_REVIEW", "EG-2024-1109", 2380),
    ]

    for idx, (med_idx, raw_ocr, exp_date, ocr_conf, yolo_conf, angle, retries, decision, lane, fail_safe, fail_reason, rev_reason, rev_status, batch, cycle_ms) in enumerate(samples):
        med = med_rows[med_idx]
        created_at = (now - timedelta(minutes=(len(samples) - idx) * 7)).isoformat()
        uid = f"PS-SEED-{1000 + idx}"
        top_img, side_img, top_roi, side_roi = render_inspection_frames(
            inspection_uid=uid,
            medicine_name=med["trade_name"],
            generic_name=med["generic_name"],
            raw_ocr_text=raw_ocr,
            batch_code=batch,
            print_type=med["print_type"],
            ocr_confidence=ocr_conf,
            yolo_confidence=yolo_conf,
            best_angle_deg=angle,
            decision=decision,
        )
        angle_scores = json.dumps({
            "0": round(max(40.0, ocr_conf - 11.2), 1),
            "90": round(ocr_conf if angle == 90 else max(45.0, ocr_conf - 6.4), 1),
            "180": round(ocr_conf if angle == 180 else max(42.0, ocr_conf - 8.1), 1),
            "270": round(ocr_conf if angle == 270 else max(48.0, ocr_conf - 5.3), 1),
        })
        reviewed_by = "pharmacist" if rev_status == "CONFIRMED_EXPIRED" else None
        reviewed_at = created_at if rev_status == "CONFIRMED_EXPIRED" else None
        review_note = "تم تأكيد انتهاء الصلاحية من الختم الجانبي (09/2025)." if rev_status == "CONFIRMED_EXPIRED" else None

        conn.execute(
            """
            INSERT INTO inspections (
                inspection_uid, medicine_id, detected_name, raw_ocr_text,
                parsed_expiry_date, expiry_year_month, print_type,
                ocr_confidence, yolo_confidence, best_angle_deg, retry_count,
                decision, sort_lane, fail_safe_triggered, failure_reason, review_reason_text,
                review_status, reviewed_by, reviewed_at, review_note, manually_corrected,
                cycle_time_ms, top_image_path, side_image_path, top_roi_path, side_roi_path,
                angle_scores_json, batch_code, source_mode, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?, ?, ?, ?, 'simulator', ?)
            """,
            (
                uid,
                med["id"],
                med["trade_name"],
                raw_ocr,
                exp_date.isoformat() if exp_date else None,
                exp_date.strftime("%Y-%m") if exp_date else None,
                med["print_type"],
                ocr_conf,
                yolo_conf,
                angle,
                retries,
                decision,
                lane,
                fail_safe,
                fail_reason,
                rev_reason,
                rev_status,
                reviewed_by,
                reviewed_at,
                review_note,
                cycle_ms,
                top_img,
                side_img,
                top_roi,
                side_roi,
                angle_scores,
                batch,
                created_at,
            ),
        )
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
                med["id"],
            ),
        )

    conn.execute(
        """
        INSERT INTO audit_logs (actor_username, actor_role, action_type, target_type, target_id, summary, details_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "system",
            "admin",
            "SYSTEM_BOOT",
            "station",
            "pharmasort-v3",
            "تم تشغيل محطة PharmaSort v3.0 في وضع المحاكاة مع حد أمان صيدلي 70.0%.",
            json.dumps({"confidence_threshold": 70.0, "seeded_inspections": len(samples)}),
            now.isoformat(),
        ),
    )
    conn.executemany(
        """
        INSERT INTO hardware_events (event_type, severity, component, message, before_context, after_context, payload_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, '{}', ?)
        """,
        [
            (
                "CAPTURE_RETRY_RECOVERED",
                "WARNING",
                "CAM_SIDE_IMX708",
                "إعادة التقاط صورة الزاوية 270° بسبب انعكاس إضاءة على علبة Cataflam 50mg.",
                "المنصة الدوارة توقفت عند الزاوية 270° — شدة الإضاءة 85% — أول قراءة بثقة 58%.",
                "تم تفعيل HDR وإعادة التصوير تلقائياً — تحسنت القراءة وتم إرسال العلبة لبوابة الفرز.",
                (now - timedelta(minutes=22)).isoformat(),
            ),
            (
                "STATION_READY",
                "INFO",
                "SYSTEM",
                "جميع الوحدات متصلة وجاهزة: Raspberry Pi 5، الكاميرتان، وجسر المحاكاة.",
                "بدء إقلاع النظام وفحص قاعدة البيانات SQLite.",
                "المحطة في حالة READY بانتظار بدء خط الفرز.",
                now.isoformat(),
            ),
        ],
    )
