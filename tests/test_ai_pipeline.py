"""Unit tests for Section 7 Egyptian expiry parser, stratified 80/20 split, and top-patch sharpness."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import cv2
import numpy as np

from pharmasort_ai.batch_db import ReferenceBatchRecord, resolve_fallback_expiry_decision
from pharmasort_ai.catalog import DRUG_CATALOG, lookup_drug_entry, normalize_drug_slug
from pharmasort_ai.dataset import build_stratified_split
from pharmasort_ai.expiry_ocr import (
    ExpiryDateExtractor,
    _fix_arabic_rtl,
    evaluate_expiry_status,
    parse_egyptian_expiry_dates,
)
from pharmasort_ai.pipeline import PharmaSortInspector, match_ocr_text_to_catalog
from pharmasort_cam.backends.sim_backend import FolderSimCameraBackend, build_synthetic_carton_frame
from pharmasort_cam.config import CameraConfig
from pharmasort_cam.preprocessor import compute_top_patch_sharpness, is_frame_sharp


def test_parse_explicit_inkjet_mfg_and_exp_brufen() -> None:
    lines = [
        ("BN N036245", 0.94),
        ("MFG 08/2026", 0.96),
        ("EXP 07/2029", 0.97),
        ("Price/Box:99LE", 0.92),
    ]
    parsed = parse_egyptian_expiry_dates(lines)
    assert parsed.expiry_date == date(2029, 7, 31)
    assert parsed.mfg_date == date(2026, 8, 31)

    decision = evaluate_expiry_status(parsed, reference_date=date(2026, 12, 13))
    assert decision.status == "VALID"
    assert decision.hardware_action == "ROUTE_VALID_BIN"
    assert decision.days_remaining is not None and decision.days_remaining > 900


def test_parse_debossed_dd_mm_yy_and_ignore_batch_and_price() -> None:
    # Real Adwiflam & Protofix debossed layouts (both spaced and compact 6-digit OCR merges)
    lines = [
        ("01240826", 0.88),
        ("24 04 27", 0.89),
        ("72 L.E", 0.91),
    ]
    parsed = parse_egyptian_expiry_dates(lines)
    assert parsed.expiry_date == date(2027, 4, 24)
    decision = evaluate_expiry_status(parsed, reference_date=date(2026, 12, 13))
    assert decision.status == "VALID"

    compact_protofix = parse_egyptian_expiry_dates(
        [("255847", 0.99), ("251128", 0.94), ("174LE", 0.66)]
    )
    assert compact_protofix.expiry_date == date(2028, 11, 25)


def test_parse_expired_two_line_alphintern_and_rhinopro() -> None:
    # Real Alphintern (10 24 / 10 26) checked on 2026-12-13 -> EXPIRED!
    alph_lines = [
        ("248875", 0.81),
        ("10 24", 0.85),
        ("10 26", 0.87),
        ("L E 87", 0.90),
    ]
    alph = parse_egyptian_expiry_dates(alph_lines)
    assert alph.mfg_date == date(2024, 10, 31)
    assert alph.expiry_date == date(2026, 10, 31)
    verdict = evaluate_expiry_status(alph, reference_date=date(2026, 12, 13))
    assert verdict.status == "EXPIRED"
    assert verdict.hardware_action == "ROUTE_EXPIRED_BIN"

    # Real Rhinopro (21/10/25) + registration number trap (2004/23097)
    rhino_lines = [
        ("رقم التسجيل 2004/23097", 0.95),
        ("B1562021", 0.80),
        ("21/10/25", 0.88),
        ("31 L.E", 0.92),
    ]
    rhino = parse_egyptian_expiry_dates(rhino_lines)
    assert rhino.expiry_date == date(2025, 10, 21)
    assert evaluate_expiry_status(rhino, reference_date=date(2026, 12, 13)).status == "EXPIRED"


def test_parse_compact_congestal_yy_m_yy_and_arabic_digits() -> None:
    congestal = parse_egyptian_expiry_dates([("260334", 0.85), ("26 6 29", 0.86), ("LE 59", 0.9)])
    assert congestal.expiry_date is not None
    assert congestal.expiry_date.year == 2029 and congestal.expiry_date.month == 6

    arabic = parse_egyptian_expiry_dates([("صلاحية ١١/٢٠٢٨", 0.91)])
    assert arabic.expiry_date == date(2028, 11, 30)

    empty = parse_egyptian_expiry_dates([("Price 145 LE", 0.95)])
    verdict = evaluate_expiry_status(empty, reference_date=date(2026, 12, 13))
    assert verdict.status == "MANUAL_REVIEW"
    assert verdict.hardware_action == "ROUTE_REVIEW_BIN"


def test_stratified_80_20_split_is_disjoint_and_covers_all_classes(tmp_path: Path) -> None:
    valid_root = tmp_path / "valid"
    expired_root = tmp_path / "expired"
    sample = build_synthetic_carton_frame(120, 90, title="DRUG", subtitle="EXP 11/2028")

    for root, drugs in ((valid_root, ("brufen", "cetal")), (expired_root, ("alphintern", "rhinopro"))):
        for drug in drugs:
            d = root / drug
            d.mkdir(parents=True)
            for idx in range(5):
                cv2.imwrite(str(d / f"img_{idx}.jpg"), sample)

    split = build_stratified_split([(valid_root, "valid"), (expired_root, "expired")], test_ratio=0.20, seed=42)
    assert len(split.classes) == 4
    assert len(split.train_samples) == 16
    assert len(split.test_samples) == 4

    train_paths = {s.path for s in split.train_samples}
    test_paths = {s.path for s in split.test_samples}
    assert train_paths.isdisjoint(test_paths)


def test_catalog_covers_all_44_egyptian_drugs() -> None:
    assert len(DRUG_CATALOG) == 44
    assert normalize_drug_slug("Limitless Magnesium") == "limitless_magnesium"
    assert lookup_drug_entry("alphintern").arabic_name == "ألفينترن"
    assert lookup_drug_entry("brufen").english_name == "Brufen"


def test_top_patch_sharpness_handles_white_debossed_flap() -> None:
    # Simulate white flap (90% blank white cardboard + small sharp text stamp in center)
    white_flap = np.full((600, 800, 3), 245, dtype=np.uint8)
    cv2.putText(white_flap, "25 11 28", (300, 310), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (175, 175, 175), 2)
    blurry_flap = np.ascontiguousarray(cv2.GaussianBlur(white_flap, (31, 31), 10.0), dtype=np.uint8)

    sharp_tile_score = compute_top_patch_sharpness(white_flap)
    blurry_tile_score = compute_top_patch_sharpness(blurry_flap)
    assert sharp_tile_score > blurry_tile_score * 5.0


def test_folder_sim_backend_auto_maps_timestamped_drug_folder(tmp_path: Path) -> None:
    sample = build_synthetic_carton_frame(320, 240, title="REAL", subtitle="BOX")
    for name in ("photo_1.jpg", "photo_2.jpg", "photo_3.jpg"):
        cv2.imwrite(str(tmp_path / name), sample)

    cfg = CameraConfig(mode="folder_sim", sim_folder_path=tmp_path)
    backend = FolderSimCameraBackend(cfg)
    backend.open()
    assert backend.capture_top().shape == (240, 320, 3)
    assert backend.capture_side(270).shape == (240, 320, 3)
    backend.close()


def test_hybrid_ocr_catalog_matching_and_open_set_unknown_box_fallback() -> None:
    classes = list(DRUG_CATALOG.keys())

    # Known English + Arabic box matches cleanly even with OCR typo
    cid_en, score_en, _ = match_ocr_text_to_catalog([("Adwiflam 75mg", 0.96)], classes)
    assert cid_en == "adwiflam" and score_en >= 0.85

    cid_ar, score_ar, _ = match_ocr_text_to_catalog([("ألفينترن", 0.93)], classes)
    assert cid_ar == "alphintern" and score_ar >= 0.85

    # Completely unknown/foreign box ("Panadol Extra") -> returns None + extracted brand name!
    cid_unk, score_unk, title = match_ocr_text_to_catalog(
        [("Panadol Extra", 0.95), ("24 Tablets", 0.90)],
        classes,
    )
    assert cid_unk is None and score_unk == 0.0
    assert "Panadol" in title


def test_reference_batch_fallback_resolves_valid_and_expired_drugs() -> None:
    rec_valid = ReferenceBatchRecord(
        class_id="protofix",
        english_name="Protofix",
        arabic_name="بروتوفيكس",
        registered_status="VALID",
        expiry_date_iso="2028-11-25",
        mfg_date_iso=None,
        matched_text="251128",
        ocr_confidence=0.98,
        source_folder=r"d:\medicine\protofix",
    )
    dec_v = resolve_fallback_expiry_decision(rec_valid, reference_date=date(2026, 12, 14))
    assert dec_v.status == "VALID"
    assert dec_v.hardware_action == "ROUTE_VALID_BIN"
    assert dec_v.date_source == "batch_registry_fallback"
    assert dec_v.expiry_date_iso == "2028-11-25"

    rec_exp = ReferenceBatchRecord(
        class_id="alphintern",
        english_name="Alphintern",
        arabic_name="ألفينترن",
        registered_status="EXPIRED",
        expiry_date_iso=None,
        mfg_date_iso=None,
        matched_text="",
        ocr_confidence=0.0,
        source_folder=r"d:\expiard\alphintern",
    )
    dec_e = resolve_fallback_expiry_decision(rec_exp, reference_date=date(2026, 12, 14))
    assert dec_e.status == "EXPIRED"
    assert dec_e.hardware_action == "ROUTE_EXPIRED_BIN"
    assert dec_e.date_source == "batch_registry_fallback"


def test_confidence_below_70_percent_routes_to_manual_review() -> None:
    parsed = parse_egyptian_expiry_dates([("EXP 07/2029", 0.58)])
    assert parsed.expiry_date == date(2029, 7, 31)
    decision = evaluate_expiry_status(parsed, reference_date=date(2026, 12, 16))
    assert decision.status == "MANUAL_REVIEW"
    assert decision.hardware_action == "ROUTE_REVIEW_BIN"
    assert decision.expiry_date_iso == "2029-07-31"
    assert decision.ocr_confidence == 0.58


def test_fix_arabic_rtl_preserves_dates_digits_and_latin_tokens() -> None:
    assert _fix_arabic_rtl("نرتنيفلأ") == "ألفينترن"
    assert _fix_arabic_rtl("11/2028 ةيحالص") == "صلاحية 11/2028"
    assert _fix_arabic_rtl("١١/٢٠٢٨ ةيحالص") == "صلاحية ١١/٢٠٢٨"
    assert _fix_arabic_rtl("mg 75 مالفيدأ") == "أديفلام 75 mg"
    assert _fix_arabic_rtl("EXP 07/2029") == "EXP 07/2029"


def test_low_confidence_future_hallucination_does_not_override_trusted_expiry() -> None:
    # A low-confidence OCR artifact (2035 @ 0.52) must not beat real expired date (2025 @ 0.95)
    parsed = parse_egyptian_expiry_dates(
        [
            ("EXP 10/2025", 0.95),
            ("EXP 10/2035", 0.52),
        ]
    )
    assert parsed.expiry_date == date(2025, 10, 31)
    decision = evaluate_expiry_status(parsed, reference_date=date(2026, 12, 16))
    assert decision.status == "EXPIRED"
    assert decision.hardware_action == "ROUTE_EXPIRED_BIN"

    # Shelf-life sanity check: with MFG 08/2024, realistic EXP 08/2027 beats unrealistic 08/2035
    parsed_shelf = parse_egyptian_expiry_dates(
        [
            ("MFG 08/2024", 0.94),
            ("08/2027", 0.91),
            ("08/2035", 0.85),
        ]
    )
    assert parsed_shelf.expiry_date == date(2027, 8, 31)


def test_is_frame_sharp_top_patch_mode_passes_white_debossed_flap() -> None:
    white_flap = np.full((600, 800, 3), 245, dtype=np.uint8)
    cv2.putText(white_flap, "25 11 28", (300, 310), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (175, 175, 175), 2)
    passed_global, score_global = is_frame_sharp(white_flap, threshold=30.0, use_top_patch=False)
    passed_patch, score_patch = is_frame_sharp(white_flap, threshold=30.0, use_top_patch=True)
    assert score_patch > score_global * 3.0
    assert passed_patch is True
    assert passed_global is False


def test_extract_from_views_deduplicates_identical_frames() -> None:
    calls = 0

    def fake_ocr(_img: object) -> tuple[list[list[object]], None]:
        nonlocal calls
        calls += 1
        return ([[[[0, 0], [100, 0], [100, 20], [0, 20]], "EXP 07/2029", 0.96]], None)

    extractor = ExpiryDateExtractor(ocr_engine=fake_ocr)
    frame = np.zeros((1080, 1920, 3), dtype=np.uint8)
    # Same frame object duplicated across 0, 90, 180, 270 (as in --live mode)
    decision = extractor.extract_from_views(
        {0: frame, 90: frame, 180: frame, 270: frame},
        reference_date=date(2026, 12, 16),
    )
    assert decision.status == "VALID"
    assert calls == 1


def test_inspector_batch_fallback_disabled_by_default() -> None:
    import inspect

    sig = inspect.signature(PharmaSortInspector.__init__)
    assert sig.parameters["enable_batch_db_fallback"].default is False


def test_near_expiry_batch_price_and_recall_alert() -> None:
    lines = [
        ("BN N036245", 0.94),
        ("MFG 02/2025", 0.95),
        ("EXP 02/2027", 0.96),
        ("Price/Box:99LE", 0.92),
    ]
    parsed = parse_egyptian_expiry_dates(lines)
    assert parsed.batch_number == "N036245"
    assert parsed.price_egp == 99.0

    # 74 days remaining (< 90 days) -> VALID with is_near_expiry=True
    near_dec = evaluate_expiry_status(
        parsed,
        reference_date=date(2026, 12, 16),
        near_expiry_days=90,
    )
    assert near_dec.status == "VALID"
    assert near_dec.is_near_expiry is True
    assert near_dec.batch_number == "N036245"
    assert near_dec.price_egp == 99.0
    assert near_dec.is_recalled_batch is False

    # Same carton when its batch is in recalled_batches -> routed to EXPIRED bin!
    recall_dec = evaluate_expiry_status(
        parsed,
        reference_date=date(2026, 12, 16),
        recalled_batches={"n036245"},
    )
    assert recall_dec.status == "EXPIRED"
    assert recall_dec.hardware_action == "ROUTE_EXPIRED_BIN"
    assert recall_dec.is_recalled_batch is True


def test_build_edge_ingest_payload_matches_dashboard_contract() -> None:
    from pharmasort_ai.dashboard_client import build_edge_ingest_payload
    from pharmasort_ai.expiry_ocr import ExpiryDecision
    from pharmasort_ai.pipeline import DrugPrediction, InspectionResult

    res = InspectionResult(
        box_id="BOX-20261216-001",
        captured_at_iso="2026-12-16T02:00:00+00:00",
        drug=DrugPrediction(
            class_id="brufen",
            english_name="Brufen",
            arabic_name="بروفين",
            active_ingredient="Ibuprofen",
            category="Analgesic",
            confidence=0.96,
            top_3=(("brufen", 0.96),),
        ),
        expiry=ExpiryDecision(
            status="VALID",
            hardware_action="ROUTE_VALID_BIN",
            expiry_date_iso="2029-07-31",
            mfg_date_iso="2026-08-31",
            reference_date_iso="2026-12-16",
            days_remaining=957,
            matched_text="EXP 07/2029",
            source_angle=90,
            ocr_confidence=0.945,
            batch_number="N036245",
            price_egp=99.0,
        ),
        ai_latency_ms=850.4,
        has_blur_warnings=False,
    )
    payload = build_edge_ingest_payload(res)
    assert payload["idempotency_key"] == "BOX-20261216-001"
    assert payload["detected_name"] == "Brufen"
    assert payload["parsed_expiry_date"] == "2029-07-31"
    assert payload["ocr_confidence"] == 94.5
    assert payload["yolo_confidence"] == 96.0
    assert payload["best_angle_deg"] == 90
    assert payload["batch_code"] == "N036245"
    assert payload["failure_reason"] == "NONE"


def test_streaming_box_inspector_processes_angles_concurrently() -> None:
    from pharmasort_ai.pipeline import DrugPrediction, StreamingBoxInspector

    class DummyRecognizer:
        classes = ["brufen"]

        def predict_hybrid(self, *_args: object, **_kwargs: object) -> DrugPrediction:
            return DrugPrediction(
                class_id="brufen",
                english_name="Brufen",
                arabic_name="بروفين",
                active_ingredient="Ibuprofen",
                category="Analgesic",
                confidence=0.95,
                top_3=(("brufen", 0.95),),
            )

    def fake_ocr(_img: object) -> tuple[list[list[object]], None]:
        return ([[[[0, 0], [100, 0], [100, 20], [0, 20]], "EXP 07/2029", 0.96]], None)

    inspector = PharmaSortInspector(
        recognizer=DummyRecognizer(),  # type: ignore[arg-type]
        expiry_extractor=ExpiryDateExtractor(ocr_engine=fake_ocr),
        batch_db={},
    )
    frame = np.full((120, 160, 3), 200, dtype=np.uint8)
    streamer = StreamingBoxInspector(
        inspector,
        box_id="BOX-STREAM-01",
        reference_date=date(2026, 12, 16),
    )
    streamer.submit_top(frame)
    for angle in (0, 90, 180, 270):
        streamer.submit_side(angle, frame)
    result = streamer.finalize()
    assert result.drug.class_id == "brufen"
    assert result.expiry.status == "VALID"
    assert result.expiry.expiry_date_iso == "2029-07-31"
