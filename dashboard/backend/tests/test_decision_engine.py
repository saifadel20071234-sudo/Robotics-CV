"""Unit tests for the Pharmaceutical Fail-Safe decision engine."""

from __future__ import annotations

from datetime import date

import pytest

from app.services.decision_engine import evaluate_pharmaceutical_decision


@pytest.mark.parametrize(
    ("ocr_conf", "expiry", "threshold", "expected_decision", "expected_lane", "expected_failsafe"),
    [
        (95.2, "2028-08-31", 70.0, "VALID", "LEFT", False),
        (70.1, "2027-01-15", 70.0, "VALID", "LEFT", False),
        # Boundary: exactly 70.0% MUST trigger Fail-Safe (strictly > 70% required)
        (70.0, "2028-08-31", 70.0, "REVIEW_LOW_CONFIDENCE", "RIGHT", True),
        (61.5, "2028-08-31", 70.0, "REVIEW_LOW_CONFIDENCE", "RIGHT", True),
        # Unreadable / missing expiry date MUST trigger Fail-Safe regardless of confidence
        (98.0, None, 70.0, "REVIEW_LOW_CONFIDENCE", "RIGHT", True),
        (92.0, "invalid-date", 70.0, "REVIEW_LOW_CONFIDENCE", "RIGHT", True),
        # Expired or expiring today MUST route RIGHT as EXPIRED
        (93.0, "2026-12-15", 70.0, "EXPIRED", "RIGHT", False),
        (91.0, "2025-05-01", 70.0, "EXPIRED", "RIGHT", False),
    ],
    ids=[
        "high_conf_future",
        "just_above_threshold",
        "exact_threshold_failsafe",
        "low_conf_failsafe",
        "missing_date_failsafe",
        "malformed_date_failsafe",
        "expires_today",
        "past_expiry",
    ],
)
def test_evaluate_pharmaceutical_decision(
    ocr_conf: float,
    expiry: str | None,
    threshold: float,
    expected_decision: str,
    expected_lane: str,
    expected_failsafe: bool,
) -> None:
    decision, lane, fail_safe, *_ = evaluate_pharmaceutical_decision(
        ocr_confidence=ocr_conf,
        parsed_expiry_date=expiry,
        confidence_threshold=threshold,
        reference_date=date(2026, 12, 15),
    )
    assert decision == expected_decision
    assert lane == expected_lane
    assert fail_safe is expected_failsafe
