"""
Egyptian Pharmaceutical Expiry Date OCR & Validity Engine (Section 7 integration).

Combines Section 6's `preprocess_roi_for_ocr` (inkjet + debossed CLAHE/Unsharp) and
lossless `rotate_roi` (0°/90°/180°/270°) with RapidOCR (PP-OCRv4 ONNX) and a specialized
Egyptian medicine expiry parser that cleanly separates EXP dates from MFG dates, Batch
numbers, Registration numbers, and L.E prices.
"""

from __future__ import annotations

import calendar
import re
import time
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Literal

import cv2
import numpy as np

from pharmasort_cam.contracts import VALID_ANGLES, AngleDeg, BGRImage
from pharmasort_cam.preprocessor import (
    compute_scharr_debossed_relief,
    compute_top_patch_sharpness,
    extract_center_roi,
    rotate_roi,
    suppress_specular_glare,
)

ValidityStatus = Literal["VALID", "EXPIRED", "MANUAL_REVIEW"]
HardwareAction = Literal["ROUTE_VALID_BIN", "ROUTE_EXPIRED_BIN", "ROUTE_REVIEW_BIN"]

_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
_MIN_VALID_YEAR = 2019
_MAX_VALID_YEAR = 2036
DEFAULT_MIN_EXPIRY_CONFIDENCE = 0.70
DEFAULT_NEAR_EXPIRY_DAYS = 90
_MIN_PARSE_LINE_CONFIDENCE = 0.40
_TRUSTED_CANDIDATE_CONFIDENCE = 0.65
_MAX_PHARMA_SHELF_LIFE_YEARS = 7

# Patterns indicating non-date lines (prices, registration numbers, batch/lot)
_PRICE_RE = re.compile(r"(l\.?\s*e\b|egp|price|جنيه|سعر)", re.IGNORECASE)
_REG_RE = re.compile(r"(reg\.?\s*no|التسجيل|وزارة)", re.IGNORECASE)
_EXP_LABEL_RE = re.compile(r"(exp|ex\.|انتهاء|صلاحية|ينتهي)", re.IGNORECASE)
_MFG_LABEL_RE = re.compile(r"(mfg|prod|mfd|\bman\b|انتاج|تاريخ الانتاج)", re.IGNORECASE)
_BATCH_EXPLICIT_RE = re.compile(
    r"(?:b\.?\s*n\.?|batch(?:\s*no\.?)?|lot(?:\s*no\.?)?|تشغيل(?:ة|ه))\s*[:#\-]?\s*([A-Za-z0-9][A-Za-z0-9\-]{2,15})",
    re.IGNORECASE,
)
_PRICE_VAL_AFTER_RE = re.compile(
    r"(?:price(?:/box)?|سعر|l\.?\s*e\.?|egp)\s*[:\-]?\s*(\d{1,4}(?:\.\d{1,2})?)",
    re.IGNORECASE,
)
_PRICE_VAL_BEFORE_RE = re.compile(
    r"(\d{1,4}(?:\.\d{1,2})?)\s*(?:l\.?\s*e\.?\b|egp\b|جنيه|ج\.م)",
    re.IGNORECASE,
)
_PRICE_PT_RE = re.compile(r"(\d{2,6})\s*p\.?\s*t\.?\b", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class ParsedDateResult:
    """Structured dates, batch number, and price extracted from OCR text lines across a carton."""

    expiry_date: date | None
    mfg_date: date | None
    matched_text: str
    confidence: float
    all_candidate_dates: tuple[str, ...]
    batch_number: str | None = None
    price_egp: float | None = None


@dataclass(frozen=True, slots=True)
class ExpiryDecision:
    """Final validity verdict and hardware sorting action compared against today's date."""

    status: ValidityStatus
    hardware_action: HardwareAction
    expiry_date_iso: str | None
    mfg_date_iso: str | None
    reference_date_iso: str
    days_remaining: int | None
    matched_text: str
    source_angle: AngleDeg | None
    ocr_confidence: float
    date_source: str = "live_ocr"  # "live_ocr" | "batch_registry_fallback" | "none"
    is_near_expiry: bool = False
    batch_number: str | None = None
    price_egp: float | None = None
    is_recalled_batch: bool = False


def _normalize_ocr_line(text: str) -> str:
    """Normalize Arabic-Indic digits and unify separators while preserving keywords."""
    return text.translate(_ARABIC_DIGITS).strip()


def _expand_year(raw_year: int) -> int | None:
    if 2000 <= raw_year <= 2099:
        year = raw_year
    elif 0 <= raw_year <= 99:
        year = 2000 + raw_year
    else:
        return None
    if _MIN_VALID_YEAR <= year <= _MAX_VALID_YEAR:
        return year
    return None


def _safe_date(year: int, month: int, day: int | None = None) -> date | None:
    if not (1 <= month <= 12):
        return None
    last_day = calendar.monthrange(year, month)[1]
    if day is None:
        return date(year, month, last_day)
    if 1 <= day <= last_day:
        return date(year, month, day)
    return None


def _extract_dates_from_line(line: str) -> list[tuple[date, str, int]]:
    """
    Extract plausible pharma dates from a single OCR line, returning `(date, snippet, tier)`:
    - tier=1: explicit separator dates (DD/MM/YY, MM/YYYY, DD MM YY)
    - tier=2: compact 6-digit DDMMYY or 7-digit debossed slash-as-'1' fallback (year <= 2032)
    """
    norm = _normalize_ocr_line(line)
    if not norm or _REG_RE.search(norm):
        return []

    # Strip price suffix if a line merges date + price
    cleaned = _PRICE_RE.split(norm)[0] if _PRICE_RE.search(norm) else norm
    found: list[tuple[date, str, int]] = []

    # 1. DD/MM/YYYY or DD-MM-YYYY or DD.MM.YYYY or DD MM YYYY (also 2-digit YY)
    for m in re.finditer(r"(?<!\d)(\d{1,2})\s*[/\-\.\s]\s*(\d{1,2})\s*[/\-\.\s]\s*(\d{2,4})(?!\d)", cleaned):
        a, b, c = int(m.group(1)), int(m.group(2)), int(m.group(3))
        year = _expand_year(c)
        if year is not None:
            dt = _safe_date(year, b, a)
            if dt is not None:
                found.append((dt, m.group(0), 1))
                continue
            y_mfg = _expand_year(a)
            if y_mfg is not None and 1 <= b <= 12 and year > y_mfg:
                dt_mfg = _safe_date(y_mfg, b)
                dt_exp = _safe_date(year, b)
                if dt_mfg is not None:
                    found.append((dt_mfg, m.group(0), 1))
                if dt_exp is not None:
                    found.append((dt_exp, m.group(0), 1))

    if found:
        return found

    # 2. MM/YYYY or MM/YY or MM-YYYY or MM YY (e.g., 07/2029, 10 26)
    for m in re.finditer(r"(?<!\d)(\d{1,2})\s*[/\-\.\s]\s*(\d{2,4})(?!\d)", cleaned):
        mon, yr_raw = int(m.group(1)), int(m.group(2))
        year = _expand_year(yr_raw)
        if year is not None and 1 <= mon <= 12:
            if yr_raw < 100 and yr_raw < 19:
                continue
            dt = _safe_date(year, mon)
            if dt is not None:
                found.append((dt, m.group(0), 1))

    # 3. YYYY/MM or YYYY-MM
    if not found:
        for m in re.finditer(r"(?<!\d)(20\d{2})\s*[/\-\.]\s*(\d{1,2})(?!\d)", cleaned):
            year, mon = int(m.group(1)), int(m.group(2))
            if _MIN_VALID_YEAR <= year <= _MAX_VALID_YEAR:
                dt = _safe_date(year, mon)
                if dt is not None:
                    found.append((dt, m.group(0), 1))

    # 3b. Compact 6-digit MMYYYY (e.g., AstraZeneca "EXP 102027", "MAN 112024")
    if not found:
        for m in re.finditer(r"(?<!\d)(0[1-9]|1[0-2])(20\d{2})(?!\d)", cleaned):
            mon, year = int(m.group(1)), int(m.group(2))
            if _MIN_VALID_YEAR <= year <= _MAX_VALID_YEAR:
                dt = _safe_date(year, mon)
                if dt is not None:
                    found.append((dt, m.group(0), 1))

    # 4. Compact 6-digit DDMMYY from debossed OCR where spaces were merged (tier=2 fallback, <= 2032)
    if not found:
        for m in re.finditer(r"(?<!\d)(\d{2})(\d{2})(\d{2})(?!\d)", cleaned):
            dd, mm, yy = int(m.group(1)), int(m.group(2)), int(m.group(3))
            year = _expand_year(yy)
            if year is not None and year <= 2032 and 1 <= mm <= 12:
                dt = _safe_date(year, mm, dd)
                if dt is not None:
                    found.append((dt, m.group(0), 2))

    # 5. Debossed 7-digit slash-read-as-'1' artifact (e.g., 21/10/25 read as 2111125)
    if not found:
        for m in re.finditer(r"(?<!\d)(\d{2})1(\d{2})(\d{2})(?!\d)", cleaned):
            dd, mm, yy = int(m.group(1)), int(m.group(2)), int(m.group(3))
            year = _expand_year(yy)
            if year is not None and year <= 2032 and 1 <= mm <= 12:
                dt = _safe_date(year, mm, dd)
                if dt is not None:
                    found.append((dt, m.group(0), 2))

    return found


def _select_best_expiry_candidate(
    candidates: list[tuple[date, str, float]],
    *,
    mfg_date: date | None = None,
) -> tuple[date, str, float]:
    """
    Pick the most reliable expiry candidate without letting a low-confidence OCR hallucination
    (e.g. a future year at conf=0.35) override a high-confidence real expiry date.
    """
    trusted = [c for c in candidates if c[2] >= _TRUSTED_CANDIDATE_CONFIDENCE]
    pool = trusted if trusted else candidates

    if mfg_date is not None:
        max_realistic = date(
            min(9999, mfg_date.year + _MAX_PHARMA_SHELF_LIFE_YEARS),
            mfg_date.month,
            min(mfg_date.day, 28),
        )
        plausible = [c for c in pool if mfg_date < c[0] <= max_realistic]
        if plausible:
            pool = plausible

    return max(pool, key=lambda x: (x[0], x[2]))


def extract_batch_and_price(
    ocr_lines: list[tuple[str, float]],
) -> tuple[str | None, float | None]:
    """
    Extract Egyptian pharmaceutical Batch/Lot number (e.g. `BN N036245`, `Lot 248875`)
    and printed retail price in EGP (e.g. `99 L.E`, `Price/Box:99LE`, `72 جنيه`).
    """
    best_batch: str | None = None
    best_batch_conf = 0.0
    best_price: float | None = None
    best_price_conf = 0.0

    for raw_text, conf in ocr_lines:
        if conf < _MIN_PARSE_LINE_CONFIDENCE:
            continue
        norm = _normalize_ocr_line(raw_text)
        if not norm or _REG_RE.search(norm):
            continue

        m_batch = _BATCH_EXPLICIT_RE.search(norm)
        if m_batch and conf >= best_batch_conf:
            candidate = m_batch.group(1).strip().upper()
            if any(ch.isdigit() for ch in candidate):
                best_batch = candidate
                best_batch_conf = conf

        m_pt = _PRICE_PT_RE.search(norm)
        if m_pt and conf >= best_price_conf:
            val_egp = round(int(m_pt.group(1)) / 100.0, 2)
            if 1.0 <= val_egp <= 9999.0:
                best_price = val_egp
                best_price_conf = conf
        elif _PRICE_RE.search(norm):
            m_price = _PRICE_VAL_BEFORE_RE.search(norm) or _PRICE_VAL_AFTER_RE.search(norm)
            if m_price and conf >= best_price_conf:
                val = float(m_price.group(1))
                if 1.0 <= val <= 9999.0:
                    best_price = val
                    best_price_conf = conf

    return best_batch, best_price


def parse_egyptian_expiry_dates(
    ocr_lines: list[tuple[str, float]],
) -> ParsedDateResult:
    """
    Parse all OCR `(text, confidence)` lines from a carton and resolve `(expiry_date, mfg_date)`.

    Priority order:
    1. Explicitly labeled `EXP` dates.
    2. Separated unlabeled dates (`24 04 27`, `10 26`, `21/10/25`, `26 6 29`).
    3. Compact 6-digit debossed dates (`240427`, `251128`) only when no separated date is found.
    """
    exp_candidates: list[tuple[date, str, float]] = []
    mfg_candidates: list[tuple[date, str, float]] = []
    unlabeled_tier1: list[tuple[date, str, float]] = []
    unlabeled_tier2: list[tuple[date, str, float]] = []

    for raw_text, conf in ocr_lines:
        if conf < _MIN_PARSE_LINE_CONFIDENCE:
            continue
        dates = _extract_dates_from_line(raw_text)
        if not dates:
            continue
        is_exp = bool(_EXP_LABEL_RE.search(raw_text))
        is_mfg = bool(_MFG_LABEL_RE.search(raw_text))
        for dt, snippet, tier in dates:
            if is_exp and not is_mfg:
                exp_candidates.append((dt, snippet, conf))
            elif is_mfg and not is_exp:
                mfg_candidates.append((dt, snippet, conf))
            elif tier == 1:
                unlabeled_tier1.append((dt, snippet, conf))
            else:
                unlabeled_tier2.append((dt, snippet, conf))

    active_unlabeled = unlabeled_tier1 if unlabeled_tier1 else unlabeled_tier2
    all_unique = sorted({c[0] for c in (exp_candidates + mfg_candidates + active_unlabeled)})
    all_iso = tuple(d.isoformat() for d in all_unique)

    expiry_date: date | None = None
    mfg_date: date | None = None
    matched_text = ""
    best_conf = 0.0

    if mfg_candidates:
        trusted_mfg = [c for c in mfg_candidates if c[2] >= _TRUSTED_CANDIDATE_CONFIDENCE]
        mfg_pool = trusted_mfg if trusted_mfg else mfg_candidates
        mfg_date = min(mfg_pool, key=lambda x: x[0])[0]

    if exp_candidates:
        best_exp = _select_best_expiry_candidate(exp_candidates, mfg_date=mfg_date)
        expiry_date, matched_text, best_conf = best_exp
    elif active_unlabeled:
        best_exp = _select_best_expiry_candidate(active_unlabeled, mfg_date=mfg_date)
        expiry_date, matched_text, best_conf = best_exp

    if mfg_date is None and len(all_unique) >= 2 and expiry_date is not None:
        earlier = [d for d in all_unique if d < expiry_date]
        if earlier:
            mfg_date = earlier[0]

    batch_number, price_egp = extract_batch_and_price(ocr_lines)

    return ParsedDateResult(
        expiry_date=expiry_date,
        mfg_date=mfg_date,
        matched_text=matched_text,
        confidence=best_conf,
        all_candidate_dates=all_iso,
        batch_number=batch_number,
        price_egp=price_egp,
    )


def evaluate_expiry_status(
    parsed: ParsedDateResult,
    *,
    reference_date: date | None = None,
    source_angle: AngleDeg | None = None,
    min_confidence: float = DEFAULT_MIN_EXPIRY_CONFIDENCE,
    near_expiry_days: int = DEFAULT_NEAR_EXPIRY_DAYS,
    recalled_batches: set[str] | frozenset[str] | None = None,
) -> ExpiryDecision:
    """
    Compare extracted expiry date against today's date and return hardware sorting action.

    Enforces PharmaSort v3.0 safety rules:
    - Any reading with confidence < `min_confidence` (0.70) or missing expiry date -> `MANUAL_REVIEW`.
    - Any carton whose `batch_number` matches `recalled_batches` -> `EXPIRED` (`ROUTE_EXPIRED_BIN`).
    - Valid cartons with `0 <= days_remaining <= near_expiry_days` (default 90) set `is_near_expiry=True`.
    """
    today = reference_date or date.today()
    normalized_recalls = {b.strip().upper() for b in recalled_batches} if recalled_batches else set()
    is_recalled = bool(
        parsed.batch_number and parsed.batch_number.strip().upper() in normalized_recalls
    )

    if is_recalled:
        days_left_rec = (parsed.expiry_date - today).days if parsed.expiry_date else None
        return ExpiryDecision(
            status="EXPIRED",
            hardware_action="ROUTE_EXPIRED_BIN",
            expiry_date_iso=parsed.expiry_date.isoformat() if parsed.expiry_date else None,
            mfg_date_iso=parsed.mfg_date.isoformat() if parsed.mfg_date else None,
            reference_date_iso=today.isoformat(),
            days_remaining=days_left_rec,
            matched_text=parsed.matched_text or f"RECALLED_BATCH:{parsed.batch_number}",
            source_angle=source_angle,
            ocr_confidence=round(parsed.confidence, 3),
            date_source="live_ocr" if parsed.expiry_date is not None else "none",
            is_near_expiry=False,
            batch_number=parsed.batch_number,
            price_egp=parsed.price_egp,
            is_recalled_batch=True,
        )

    if parsed.expiry_date is None:
        return ExpiryDecision(
            status="MANUAL_REVIEW",
            hardware_action="ROUTE_REVIEW_BIN",
            expiry_date_iso=None,
            mfg_date_iso=parsed.mfg_date.isoformat() if parsed.mfg_date else None,
            reference_date_iso=today.isoformat(),
            days_remaining=None,
            matched_text=parsed.matched_text,
            source_angle=source_angle,
            ocr_confidence=round(parsed.confidence, 3),
            date_source="none",
            is_near_expiry=False,
            batch_number=parsed.batch_number,
            price_egp=parsed.price_egp,
            is_recalled_batch=False,
        )

    days_left = (parsed.expiry_date - today).days
    if parsed.confidence <= min_confidence:
        return ExpiryDecision(
            status="MANUAL_REVIEW",
            hardware_action="ROUTE_REVIEW_BIN",
            expiry_date_iso=parsed.expiry_date.isoformat(),
            mfg_date_iso=parsed.mfg_date.isoformat() if parsed.mfg_date else None,
            reference_date_iso=today.isoformat(),
            days_remaining=days_left,
            matched_text=parsed.matched_text,
            source_angle=source_angle,
            ocr_confidence=round(parsed.confidence, 3),
            date_source="live_ocr",
            is_near_expiry=False,
            batch_number=parsed.batch_number,
            price_egp=parsed.price_egp,
            is_recalled_batch=False,
        )

    if days_left < 0:
        status: ValidityStatus = "EXPIRED"
        action: HardwareAction = "ROUTE_EXPIRED_BIN"
        near_expiry = False
    else:
        status = "VALID"
        action = "ROUTE_VALID_BIN"
        near_expiry = 0 <= days_left <= max(0, near_expiry_days)

    return ExpiryDecision(
        status=status,
        hardware_action=action,
        expiry_date_iso=parsed.expiry_date.isoformat(),
        mfg_date_iso=parsed.mfg_date.isoformat() if parsed.mfg_date else None,
        reference_date_iso=today.isoformat(),
        days_remaining=days_left,
        matched_text=parsed.matched_text,
        source_angle=source_angle,
        ocr_confidence=round(parsed.confidence, 3),
        is_near_expiry=near_expiry,
        batch_number=parsed.batch_number,
        price_egp=parsed.price_egp,
        is_recalled_batch=False,
    )


_ARABIC_CHAR_RE = re.compile(r"[\u0600-\u06FF]")
_LTR_RUN_RE = re.compile(r"[A-Za-z0-9\u0660-\u0669]+(?:[/.\-:][A-Za-z0-9\u0660-\u0669]+)*")


def _fix_arabic_rtl(text: str) -> str:
    """
    PaddleOCR's Arabic CTC decoder outputs visual LTR order.
    Reverse the line into logical RTL while keeping Latin words, numbers, and dates
    (e.g. `11/2028`, `75mg`, `١١/٢٠٢٨`) in their original LTR order.
    """
    stripped = text.strip()
    if not stripped or not _ARABIC_CHAR_RE.search(stripped):
        return stripped
    reversed_full = stripped[::-1]
    return _LTR_RUN_RE.sub(lambda m: m.group(0)[::-1], reversed_full).strip()


def _merge_horizontal_ocr_boxes(result: list[Any]) -> list[tuple[str, float]]:
    """
    Return individual `(text, conf)` lines PLUS horizontally merged lines for boxes on the same row.

    Wide-spaced debossed stamps (e.g., `10    26` on Alphintern) are often split by RapidOCR's
    detector into separate digit boxes; grouping boxes with similar vertical midpoints rejoins them!
    """
    individual: list[tuple[str, float]] = []
    geom_items: list[tuple[float, float, float, str, float]] = []

    for item in result:
        if len(item) < 3:
            continue
        box, text, score = item[0], str(item[1]).strip(), float(item[2])
        if not text:
            continue
        individual.append((text, score))
        try:
            ys = [float(pt[1]) for pt in box]
            xs = [float(pt[0]) for pt in box]
            y_mid = 0.5 * (min(ys) + max(ys))
            h = max(4.0, max(ys) - min(ys))
            geom_items.append((y_mid, min(xs), h, text, score))
        except Exception:
            continue

    if len(geom_items) < 2:
        return individual

    geom_items.sort(key=lambda g: g[0])
    rows: list[list[tuple[float, float, float, str, float]]] = []
    for entry in geom_items:
        y_mid, _x_min, h, _txt, _sc = entry
        placed = False
        for row in rows:
            row_y = sum(r[0] for r in row) / len(row)
            row_h = max(r[2] for r in row)
            if abs(y_mid - row_y) <= max(14.0, 0.70 * max(h, row_h)):
                row.append(entry)
                placed = True
                break
        if not placed:
            rows.append([entry])

    merged_lines: list[tuple[str, float]] = list(individual)
    for row in rows:
        if len(row) >= 2:
            row.sort(key=lambda r: r[1])  # left-to-right
            joined = " ".join(r[3] for r in row)
            avg_conf = sum(r[4] for r in row) / len(row)
            merged_lines.append((joined, avg_conf))
    return merged_lines


class ExpiryDateExtractor:
    """
    Multi-angle bilingual OCR extractor built on RapidOCR (PP-OCRv4 ONNX + Arabic PP-OCRv3 ONNX)
    and Section 6 preprocessing (inkjet + Background-Subtracted Debossed Relief enhancement).

    Runs cleanly on both Windows and Raspberry Pi 5 without PaddlePaddle native dependencies.
    """

    def __init__(
        self,
        *,
        ocr_engine: Any | None = None,
        arabic_ocr_engine: Any | None = None,
        arabic_model_dir: Path | None = None,
    ) -> None:
        self._ocr = ocr_engine
        self._arabic_ocr = arabic_ocr_engine
        self._arabic_model_dir = arabic_model_dir or Path("artifacts/ocr_arabic")
        self._arabic_init_attempted = arabic_ocr_engine is not None

    def _get_ocr(self) -> Any:
        if self._ocr is None:
            from rapidocr_onnxruntime import RapidOCR

            self._ocr = RapidOCR()
        return self._ocr

    def _get_arabic_ocr(self) -> Any | None:
        if not self._arabic_init_attempted:
            self._arabic_init_attempted = True
            rec_path = self._arabic_model_dir / "arabic_rec.onnx"
            dict_path = self._arabic_model_dir / "arabic_dict.txt"
            if rec_path.is_file() and dict_path.is_file():
                import rapidocr_onnxruntime
                from rapidocr_onnxruntime import RapidOCR

                try:
                    self._arabic_ocr = RapidOCR(
                        rec_model_path=str(rec_path),
                        rec_keys_path=str(dict_path),
                    )
                except AssertionError:
                    # Compatibility fallback for rapidocr-onnxruntime 1.2.x (e.g. Python 3.13 on RPi OS Trixie)
                    # where `rec_keys_path` kwarg is ignored and `config['Rec']['keys_path']` is required.
                    from rapidocr_onnxruntime.ch_ppocr_v3_rec.text_recognize import TextRecognizer
                    from rapidocr_onnxruntime.utils import concat_model_path, read_yaml

                    cfg_path = Path(rapidocr_onnxruntime.__file__).resolve().parent / "config.yaml"
                    cfg = concat_model_path(read_yaml(str(cfg_path)))
                    cfg["Rec"]["model_path"] = str(rec_path)
                    cfg["Rec"]["keys_path"] = str(dict_path)
                    ocr = RapidOCR()
                    ocr.text_recognizer = TextRecognizer(cfg["Rec"])
                    self._arabic_ocr = ocr
        return self._arabic_ocr

    def read_text_lines(self, img_bgr: BGRImage) -> list[tuple[str, float]]:
        """Extract Latin/digit `(text, confidence)` lines from a single BGR frame."""
        return self._run_ocr_lines(img_bgr)

    def read_bilingual_text_lines(self, img_bgr: BGRImage) -> list[tuple[str, float]]:
        """Extract BOTH English/Latin AND native Arabic `(text, confidence)` lines from a carton face."""
        return [(txt, conf) for txt, conf, _, _ in self.read_bilingual_boxes(img_bgr)]

    def read_bilingual_boxes(self, img_bgr: BGRImage) -> list[tuple[str, float, float, float]]:
        """
        Extract BOTH English/Latin AND native Arabic OCR boxes with layout geometry:
        returns `(text, confidence, box_height_px, y_mid_px)` so downstream logic can separate
        large-font Brand Name from smaller Active Ingredient and Dosage/Pack lines.
        """
        boxes: list[tuple[str, float, float, float]] = []
        engine = self._get_ocr()
        en_res, _ = engine(img_bgr)
        if en_res:
            for item in en_res:
                if len(item) >= 3:
                    txt = str(item[1]).strip()
                    if not txt:
                        continue
                    ys = [float(pt[1]) for pt in item[0]]
                    h = max(4.0, max(ys) - min(ys))
                    y_mid = 0.5 * (min(ys) + max(ys))
                    boxes.append((txt, float(item[2]), h, y_mid))
        ar_engine = self._get_arabic_ocr()
        if ar_engine is not None:
            ar_res, _ = ar_engine(img_bgr)
            if ar_res:
                for item in ar_res:
                    if len(item) >= 3:
                        fixed = _fix_arabic_rtl(str(item[1]))
                        if not fixed:
                            continue
                        ys = [float(pt[1]) for pt in item[0]]
                        h = max(4.0, max(ys) - min(ys))
                        y_mid = 0.5 * (min(ys) + max(ys))
                        boxes.append((fixed, float(item[2]), h, y_mid))
        return boxes

    def _run_ocr_lines(self, img_bgr: BGRImage) -> list[tuple[str, float]]:
        engine = self._get_ocr()
        result, _ = engine(img_bgr)
        if not result:
            return []
        return _merge_horizontal_ocr_boxes(result)

    def _build_debossed_variants(self, frame_bgr: BGRImage) -> list[BGRImage]:
        """
        Generate native-resolution debossed relief enhancements for imperfect/ambient lighting:
        1. Background-Subtracted Local Relief (`RELIEF_BGSUB`) on 78% crop (covers near-edge stamps).
        2. Morphological Top-Hat + Black-Hat Fusion (`MORPH_HAT_INV`) on 62% center crop
           — combines faint bright ridges and dark shadows of embossed digits into bold dark-on-white
           strokes even without ideal 15° grazing studio light!
        3. Percentile-Stretched High-Boost CLAHE (`clipLimit=5.0`) + Unsharp Mask.
        """
        crop_wide = extract_center_roi(frame_bgr, roi_fraction=0.78)
        h, w = crop_wide.shape[:2]
        if max(h, w) < 640:
            scale = 640.0 / float(max(h, w))
            crop_wide = np.ascontiguousarray(
                cv2.resize(
                    crop_wide,
                    (max(2, int(w * scale)), max(2, int(h * scale))),
                    interpolation=cv2.INTER_CUBIC,
                ),
                dtype=np.uint8,
            )

        lab = cv2.cvtColor(crop_wide, cv2.COLOR_BGR2LAB)
        l_chan, _, _ = cv2.split(lab)
        l_den = cv2.bilateralFilter(l_chan, d=5, sigmaColor=30, sigmaSpace=30)

        # Variant 1: Background-Subtracted Local Relief (cancels uneven glare gradients)
        bg = cv2.GaussianBlur(l_den, (31, 31), 0)
        pos = cv2.subtract(l_den, bg).astype(np.float32)
        neg = cv2.subtract(bg, l_den).astype(np.float32)
        relief = np.clip(128.0 + 4.0 * pos - 4.0 * neg, 0, 255).astype(np.uint8)
        relief_smooth = cv2.GaussianBlur(relief, (3, 3), 0.6)
        variant_relief: BGRImage = np.ascontiguousarray(
            cv2.cvtColor(relief_smooth, cv2.COLOR_GRAY2BGR),
            dtype=np.uint8,
        )

        # Variant 2: Morphological Top-Hat + Black-Hat Fusion on 62% crop
        crop_tight = extract_center_roi(frame_bgr, roi_fraction=0.62)
        th, tw = crop_tight.shape[:2]
        if max(th, tw) < 720:
            tscale = 720.0 / float(max(th, tw))
            crop_tight = np.ascontiguousarray(
                cv2.resize(
                    crop_tight,
                    (max(2, int(tw * tscale)), max(2, int(th * tscale))),
                    interpolation=cv2.INTER_CUBIC,
                ),
                dtype=np.uint8,
            )
        gray_tight = cv2.cvtColor(crop_tight, cv2.COLOR_BGR2GRAY)
        gray_tight = cv2.bilateralFilter(gray_tight, d=5, sigmaColor=25, sigmaSpace=25)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
        tophat = cv2.morphologyEx(gray_tight, cv2.MORPH_TOPHAT, kernel)
        blackhat = cv2.morphologyEx(gray_tight, cv2.MORPH_BLACKHAT, kernel)
        combined_hat = cv2.add(tophat, blackhat)
        p99 = float(np.percentile(combined_hat, 99.2))
        if p99 > 3.0:
            norm_hat = np.clip(combined_hat.astype(np.float32) * (255.0 / p99), 0, 255).astype(
                np.uint8
            )
        else:
            norm_hat = combined_hat
        # Invert so embossed grooves/ridges become bold dark ink on a clean white background
        dark_on_light = cv2.bitwise_not(norm_hat)
        variant_morph: BGRImage = np.ascontiguousarray(
            cv2.cvtColor(dark_on_light, cv2.COLOR_GRAY2BGR),
            dtype=np.uint8,
        )

        # Variant 3: Percentile Stretch + Strong CLAHE + Unsharp Mask
        p2, p98 = np.percentile(l_den, (2, 98))
        if p98 > p2 + 2:
            l_stretch = np.clip(
                (l_den.astype(np.float32) - float(p2)) * (255.0 / float(p98 - p2)),
                0,
                255,
            ).astype(np.uint8)
        else:
            l_stretch = l_den
        clahe = cv2.createCLAHE(clipLimit=5.0, tileGridSize=(6, 6))
        l_clahe = clahe.apply(l_stretch)
        blur = cv2.GaussianBlur(l_clahe, (0, 0), 1.2)
        l_sharp = cv2.addWeighted(l_clahe, 2.2, blur, -1.2, 0)
        variant_clahe: BGRImage = np.ascontiguousarray(
            cv2.cvtColor(l_sharp, cv2.COLOR_GRAY2BGR),
            dtype=np.uint8,
        )

        # Variant 4: Directional Scharr Gradient Fusion (excels on grazing-lit debossed stamps)
        variant_scharr = compute_scharr_debossed_relief(frame_bgr, roi_fraction=0.78)

        return [variant_relief, variant_morph, variant_scharr, variant_clahe]

    def extract_from_views_with_lines(
        self,
        side_images: dict[AngleDeg, BGRImage],
        *,
        reference_date: date | None = None,
        min_confidence: float = DEFAULT_MIN_EXPIRY_CONFIDENCE,
        near_expiry_days: int = DEFAULT_NEAR_EXPIRY_DAYS,
        recalled_batches: set[str] | frozenset[str] | None = None,
        time_budget_s: float = 6.0,
    ) -> tuple[ExpiryDecision, list[tuple[str, float]]]:
        """
        Scan turntable side views and return `(ExpiryDecision, collected_side_ocr_lines)`.

        Returning the collected side OCR lines lets `PharmaSortInspector` perform
        Top + Side drug-name voting with ZERO extra OCR inference cost.
        """
        t0 = time.perf_counter()
        best_parsed = ParsedDateResult(None, None, "", 0.0, ())
        best_angle: AngleDeg | None = None
        collected_lines: list[tuple[str, float]] = []

        unique_views: list[tuple[AngleDeg, BGRImage]] = []
        seen_ids: set[int] = set()
        for angle in VALID_ANGLES:
            img = side_images.get(angle)
            if img is None:
                continue
            obj_id = id(img)
            if obj_id in seen_ids:
                continue
            seen_ids.add(obj_id)
            unique_views.append((angle, img))

        def _finalize() -> tuple[ExpiryDecision, list[tuple[str, float]]]:
            return (
                evaluate_expiry_status(
                    best_parsed,
                    reference_date=reference_date,
                    source_angle=best_angle,
                    min_confidence=min_confidence,
                    near_expiry_days=near_expiry_days,
                    recalled_batches=recalled_batches,
                ),
                collected_lines,
            )

        # Pass 1: Fast scan on glare-suppressed natural side frames (catches Inkjet immediately).
        # For low-resolution webcam frames (<= 960px), also run a 2.5x bicubic upscale pass and
        # merge all lines so tiny dot-matrix EXP dates (e.g. "EXP 06 2029") are never missed!
        for angle, img in unique_views:
            deglared = suppress_specular_glare(img)
            h_img, w_img = deglared.shape[:2]
            pass1_variants: list[BGRImage] = [deglared]
            if max(h_img, w_img) <= 960:
                upscaled = np.ascontiguousarray(
                    cv2.resize(deglared, None, fx=2.5, fy=2.5, interpolation=cv2.INTER_CUBIC),
                    dtype=np.uint8,
                )
                pass1_variants.append(upscaled)

            rot_pass1: tuple[AngleDeg, ...] = (0, 90)
            for rot in rot_pass1:
                if time.perf_counter() - t0 >= time_budget_s:
                    return _finalize()
                angle_rot_lines: list[tuple[str, float]] = []
                for p1_img in pass1_variants:
                    if time.perf_counter() - t0 >= time_budget_s:
                        break
                    view = rotate_roi(p1_img, rot) if rot else p1_img
                    lines = self._run_ocr_lines(view)
                    angle_rot_lines.extend(lines)
                    collected_lines.extend(lines)

                parsed = parse_egyptian_expiry_dates(angle_rot_lines)
                if parsed.expiry_date is not None and (
                    best_parsed.expiry_date is None
                    or parsed.expiry_date > best_parsed.expiry_date
                    or (
                        parsed.expiry_date == best_parsed.expiry_date
                        and parsed.confidence > best_parsed.confidence
                    )
                ):
                    best_parsed = parsed
                    best_angle = angle
                    has_explicit_exp = any(_EXP_LABEL_RE.search(t) for t, _ in angle_rot_lines)
                    has_mfg_and_exp = parsed.mfg_date is not None and parsed.expiry_date is not None
                    if parsed.confidence >= max(0.75, min_confidence) and (
                        has_explicit_exp or has_mfg_and_exp
                    ):
                        return _finalize()

        # Pass 2: Debossed white-on-white specialist pass, prioritized by sharpest tile detail first
        prioritized_views = sorted(
            unique_views,
            key=lambda item: compute_top_patch_sharpness(item[1]),
            reverse=True,
        )
        for angle, img in prioritized_views:
            if time.perf_counter() - t0 >= time_budget_s:
                break
            variants = self._build_debossed_variants(img)
            variant_rotations: list[tuple[BGRImage, tuple[AngleDeg, ...]]] = [
                (variants[0], (0, 90, 270, 180)),
                (variants[1], (0, 90, 270, 180)),
                (variants[2], (0, 90)),
                (variants[3], (0, 90)),
            ]
            for variant, rotations in variant_rotations:
                for rot in rotations:
                    if time.perf_counter() - t0 >= time_budget_s:
                        return _finalize()
                    view = rotate_roi(variant, rot) if rot else variant
                    lines = self._run_ocr_lines(view)
                    collected_lines.extend(lines)
                    parsed = parse_egyptian_expiry_dates(lines)
                    if parsed.expiry_date is not None and (
                        best_parsed.expiry_date is None or parsed.confidence > best_parsed.confidence
                    ):
                        best_parsed = parsed
                        best_angle = angle
                        if parsed.confidence >= max(0.72, min_confidence):
                            return _finalize()

        return _finalize()

    def extract_from_views(
        self,
        side_images: dict[AngleDeg, BGRImage],
        *,
        reference_date: date | None = None,
        min_confidence: float = DEFAULT_MIN_EXPIRY_CONFIDENCE,
        near_expiry_days: int = DEFAULT_NEAR_EXPIRY_DAYS,
        recalled_batches: set[str] | frozenset[str] | None = None,
        time_budget_s: float = 6.0,
    ) -> ExpiryDecision:
        """Scan all 4 turntable side views (`0°, 90°, 180°, 270°`) and return `ExpiryDecision`."""
        decision, _ = self.extract_from_views_with_lines(
            side_images,
            reference_date=reference_date,
            min_confidence=min_confidence,
            near_expiry_days=near_expiry_days,
            recalled_batches=recalled_batches,
            time_budget_s=time_budget_s,
        )
        return decision
