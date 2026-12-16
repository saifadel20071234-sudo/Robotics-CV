r"""
Reference Batch Registry (`artifacts/reference_batch_db.json`) for PharmaSort v3.0.

Scans the registered valid (`d:\medicine`) and expired (`d:\expiard`) stock folders once,
extracts any OCR-readable reference expiry dates, and stores a verified batch record per
known drug class. Used STRICTLY as a secondary fallback when live camera OCR cannot read
a faint/glared debossed expiry stamp on an already-recognized catalog drug.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from typing import Literal

import cv2
import numpy as np

from pharmasort_ai.catalog import lookup_drug_entry, normalize_drug_slug
from pharmasort_ai.dataset import IMAGE_EXTENSIONS
from pharmasort_ai.expiry_ocr import (
    ExpiryDateExtractor,
    ExpiryDecision,
    HardwareAction,
    ValidityStatus,
    evaluate_expiry_status,
)


@dataclass(frozen=True, slots=True)
class ReferenceBatchRecord:
    """Registered reference stock batch for one known drug class."""

    class_id: str
    english_name: str
    arabic_name: str
    registered_status: Literal["VALID", "EXPIRED"]
    expiry_date_iso: str | None
    mfg_date_iso: str | None
    matched_text: str
    ocr_confidence: float
    source_folder: str


def build_reference_batch_db(
    *,
    valid_dir: Path,
    expired_dir: Path,
    output_path: Path,
    reference_date: date | None = None,
    run_ocr_scan: bool = True,
) -> dict[str, ReferenceBatchRecord]:
    """Scan all 44 medicine folders and persist `artifacts/reference_batch_db.json`."""
    today = reference_date or date.today()
    extractor = ExpiryDateExtractor() if run_ocr_scan else None
    records: dict[str, ReferenceBatchRecord] = {}

    groups: list[tuple[Path, Literal["VALID", "EXPIRED"]]] = [
        (valid_dir, "VALID"),
        (expired_dir, "EXPIRED"),
    ]

    for root_dir, reg_status in groups:
        if not root_dir.is_dir():
            continue
        for drug_dir in sorted(p for p in root_dir.iterdir() if p.is_dir()):
            slug = normalize_drug_slug(drug_dir.name)
            entry = lookup_drug_entry(slug)
            exp_iso: str | None = None
            mfg_iso: str | None = None
            matched_text = ""
            ocr_conf = 0.0

            if extractor is not None:
                img_paths = sorted(
                    p
                    for p in drug_dir.rglob("*")
                    if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
                )
                # Fast scan: inspect the last 2 photos (expiry flaps) at 0° and 90° (raw + relief)
                candidates = list(reversed(img_paths))[:2]
                for img_p in candidates:
                    loaded = cv2.imread(str(img_p), cv2.IMREAD_COLOR)
                    if loaded is None:
                        continue
                    bgr = np.ascontiguousarray(loaded, dtype=np.uint8)
                    variants = [bgr, extractor._build_debossed_variants(bgr)[0]]
                    found_valid = False
                    for var in variants:
                        for rot in (0, 90):
                            view = (
                                np.ascontiguousarray(cv2.rotate(var, cv2.ROTATE_90_CLOCKWISE), dtype=np.uint8)
                                if rot == 90
                                else var
                            )
                            from pharmasort_ai.expiry_ocr import parse_egyptian_expiry_dates

                            parsed = parse_egyptian_expiry_dates(extractor.read_text_lines(view))
                            dec = evaluate_expiry_status(parsed, reference_date=today)
                            if dec.expiry_date_iso is not None and dec.status == reg_status:
                                exp_iso = dec.expiry_date_iso
                                mfg_iso = dec.mfg_date_iso
                                matched_text = dec.matched_text
                                ocr_conf = dec.ocr_confidence
                                found_valid = True
                                break
                        if found_valid:
                            break
                    if found_valid:
                        break

            records[slug] = ReferenceBatchRecord(
                class_id=slug,
                english_name=entry.english_name,
                arabic_name=entry.arabic_name,
                registered_status=reg_status,
                expiry_date_iso=exp_iso,
                mfg_date_iso=mfg_iso,
                matched_text=matched_text,
                ocr_confidence=ocr_conf,
                source_folder=str(drug_dir),
            )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    serialized = {cid: asdict(rec) for cid, rec in sorted(records.items())}
    output_path.write_text(
        json.dumps(serialized, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return records


def load_reference_batch_db(db_path: Path) -> dict[str, ReferenceBatchRecord]:
    """Load `reference_batch_db.json` if present, otherwise return empty dict."""
    if not db_path.is_file():
        return {}
    raw = json.loads(db_path.read_text(encoding="utf-8"))
    return {cid: ReferenceBatchRecord(**rec) for cid, rec in raw.items()}


def resolve_fallback_expiry_decision(
    record: ReferenceBatchRecord,
    *,
    reference_date: date | None = None,
) -> ExpiryDecision:
    """
    Build an `ExpiryDecision` from a registered stock batch record when live camera OCR failed.
    If the record has an extracted ISO expiry date, compares it dynamically against `reference_date`;
    otherwise uses the verified `registered_status` (`VALID` / `EXPIRED`).
    """
    today = reference_date or date.today()
    if record.expiry_date_iso is not None:
        from pharmasort_ai.expiry_ocr import ParsedDateResult

        parsed = ParsedDateResult(
            expiry_date=date.fromisoformat(record.expiry_date_iso),
            mfg_date=date.fromisoformat(record.mfg_date_iso) if record.mfg_date_iso else None,
            matched_text=record.matched_text or record.expiry_date_iso,
            confidence=record.ocr_confidence or 0.90,
            all_candidate_dates=(record.expiry_date_iso,),
        )
        base = evaluate_expiry_status(parsed, reference_date=today, source_angle=None)
        return ExpiryDecision(
            status=base.status,
            hardware_action=base.hardware_action,
            expiry_date_iso=base.expiry_date_iso,
            mfg_date_iso=base.mfg_date_iso,
            reference_date_iso=base.reference_date_iso,
            days_remaining=base.days_remaining,
            matched_text=base.matched_text,
            source_angle=None,
            ocr_confidence=base.ocr_confidence,
            date_source="batch_registry_fallback",
        )

    status: ValidityStatus = record.registered_status
    action: HardwareAction = "ROUTE_VALID_BIN" if status == "VALID" else "ROUTE_EXPIRED_BIN"
    return ExpiryDecision(
        status=status,
        hardware_action=action,
        expiry_date_iso=None,
        mfg_date_iso=None,
        reference_date_iso=today.isoformat(),
        days_remaining=None,
        matched_text="registered_batch_status",
        source_angle=None,
        ocr_confidence=0.0,
        date_source="batch_registry_fallback",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Build 44-drug reference batch DB JSON")
    parser.add_argument("--valid-dir", type=Path, default=Path(r"d:\medicine"))
    parser.add_argument("--expired-dir", type=Path, default=Path(r"d:\expiard"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/reference_batch_db.json"))
    parser.add_argument("--skip-ocr", action="store_true")
    args = parser.parse_args()

    records = build_reference_batch_db(
        valid_dir=args.valid_dir,
        expired_dir=args.expired_dir,
        output_path=args.output,
        run_ocr_scan=not args.skip_ocr,
    )
    with_dates = sum(1 for r in records.values() if r.expiry_date_iso is not None)
    print(f"Built reference batch DB: {len(records)} drugs ({with_dates} with OCR-extracted dates) -> {args.output}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
