"""End-to-end API tests covering Auth, RBAC, Edge Ingest, Review Overrides, Config Safety, and Exports."""

from __future__ import annotations

from datetime import date, timedelta

from fastapi.testclient import TestClient

from app.core.config import settings


def _login(client: TestClient, username: str, password: str) -> str:
    resp = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def test_auth_and_rbac_boundaries(test_client: TestClient) -> None:
    # Unauthenticated access blocked
    assert test_client.get("/api/v1/station/telemetry").status_code == 401

    # Invalid password rejected
    bad = test_client.post(
        "/api/v1/auth/login",
        json={"username": settings.seed_admin_username, "password": "wrong"},
    )
    assert bad.status_code == 401

    # Pharmacist cannot run admin-only hardware overrides or config edits
    pharma_token = _login(
        test_client, settings.seed_pharmacist_username, settings.seed_pharmacist_password
    )
    headers = {"Authorization": f"Bearer {pharma_token}"}

    denied_cmd = test_client.post(
        "/api/v1/station/command",
        json={"command": "BELT1_FWD"},
        headers=headers,
    )
    assert denied_cmd.status_code == 403

    denied_cfg = test_client.patch(
        "/api/v1/config",
        json={"confidence_threshold": 75.0},
        headers=headers,
    )
    assert denied_cfg.status_code == 403

    # Pharmacist CAN start/safe-stop the line
    ok_start = test_client.post(
        "/api/v1/station/command",
        json={"command": "START_AUTO"},
        headers=headers,
    )
    assert ok_start.status_code == 200
    assert ok_start.json()["machine_status"] == "RUNNING"


def test_edge_ingest_idempotency_and_review_override_safety(test_client: TestClient) -> None:
    # Reject invalid edge key
    unauth_edge = test_client.post(
        "/api/v1/edge/inspections",
        json={
            "idempotency_key": "EDGE-001",
            "detected_name": "Panadol Extra",
            "raw_ocr_text": "EXP ??/202?",
            "ocr_confidence": 58.0,
            "yolo_confidence": 96.0,
        },
        headers={"X-Edge-Key": "wrong-key"},
    )
    assert unauth_edge.status_code == 401

    edge_payload = {
        "idempotency_key": "EDGE-TEST-9001",
        "detected_name": "بانادول اكسترا",  # Matches Arabic alias!
        "raw_ocr_text": "E?P 05/202?",
        "parsed_expiry_date": None,
        "print_type": "debossed",
        "ocr_confidence": 62.4,
        "yolo_confidence": 95.1,
        "best_angle_deg": 180,
        "retry_count": 2,
        "cycle_time_ms": 2350,
        "batch_code": "EG-2026-TEST",
    }
    res1 = test_client.post(
        "/api/v1/edge/inspections",
        json=edge_payload,
        headers={"X-Edge-Key": settings.edge_ingest_api_key},
    )
    assert res1.status_code == 201, res1.text
    created = res1.json()
    assert created["decision"] == "REVIEW_LOW_CONFIDENCE"
    assert created["sort_lane"] == "RIGHT"
    assert created["fail_safe_triggered"] is True
    assert created["medicine_id"] is not None  # Matched via Arabic alias!

    # Re-sending same idempotency_key returns existing record without duplicating
    res2 = test_client.post(
        "/api/v1/edge/inspections",
        json=edge_payload,
        headers={"X-Edge-Key": settings.edge_ingest_api_key},
    )
    assert res2.status_code == 201
    assert res2.json()["id"] == created["id"]

    pharma_token = _login(
        test_client, settings.seed_pharmacist_username, settings.seed_pharmacist_password
    )
    headers = {"Authorization": f"Bearer {pharma_token}"}

    # Reject marking VALID without a valid corrected expiry date
    bad_override = test_client.post(
        f"/api/v1/inspections/{created['id']}/review",
        json={"action": "MARK_VALID", "note": "Looks ok"},
        headers=headers,
    )
    assert bad_override.status_code == 422

    # Approve with explicit future date and audit note
    future_date = (date.today() + timedelta(days=365)).isoformat()
    ok_override = test_client.post(
        f"/api/v1/inspections/{created['id']}/review",
        json={
            "action": "MARK_VALID",
            "corrected_expiry_date": future_date,
            "note": "تمت قراءة التاريخ يدوياً من الختم الجانبي: صالح.",
        },
        headers=headers,
    )
    assert ok_override.status_code == 200
    updated = ok_override.json()
    assert updated["decision"] == "VALID"
    assert updated["review_status"] == "OVERRIDDEN_VALID"
    assert updated["manually_corrected"] is True

    # Audit log recorded the override
    audits = test_client.get("/api/v1/audit-logs", headers=headers).json()
    assert any(a["action_type"] == "MANUAL_REVIEW" and a["target_id"] == "EDGE-TEST-9001" for a in audits)


def test_motion_config_locked_while_running_and_exports(test_client: TestClient) -> None:
    admin_token = _login(
        test_client, settings.seed_admin_username, settings.seed_admin_password
    )
    headers = {"Authorization": f"Bearer {admin_token}"}

    # Start machine
    test_client.post("/api/v1/station/command", json={"command": "START_AUTO"}, headers=headers)

    # Motion change while RUNNING must fail with 409 Conflict
    locked = test_client.patch(
        "/api/v1/config",
        json={"conveyor_speed_pct": 90},
        headers=headers,
    )
    assert locked.status_code == 409

    # Stop machine -> motion change succeeds
    test_client.post("/api/v1/station/command", json={"command": "PAUSE_AUTO"}, headers=headers)
    ok_cfg = test_client.patch(
        "/api/v1/config",
        json={"conveyor_speed_pct": 80, "confidence_threshold": 72.0},
        headers=headers,
    )
    assert ok_cfg.status_code == 200
    assert ok_cfg.json()["conveyor_speed_pct"] == 80
    assert ok_cfg.json()["confidence_threshold"] == 72.0

    # Verify CSV, XLSX, and PDF exports work cleanly
    for fmt, expected_prefix in [("csv", b"\xef\xbb\xbf"), ("xlsx", b"PK"), ("pdf", b"%PDF")]:
        exp = test_client.get(f"/api/v1/reports/export?format={fmt}", headers=headers)
        assert exp.status_code == 200
        assert exp.content.startswith(expected_prefix)

    # Verify path traversal blocked on captures
    trav = test_client.get("/api/v1/captures/..%2F..%2Ftest_pharmasort.db")
    assert trav.status_code == 404


def test_pharmacy_inventory_and_recall_quarantine(test_client: TestClient) -> None:
    pharma_token = _login(
        test_client, settings.seed_pharmacist_username, settings.seed_pharmacist_password
    )
    headers = {"Authorization": f"Bearer {pharma_token}"}

    # Register a recalled batch
    rec = test_client.post(
        "/api/v1/pharmacy/recalls",
        json={
            "batch_code": "EG-RECALL-777",
            "medicine_name": "Panadol Extra",
            "reason": "منشور سحب عاجل للتشغيلة",
        },
        headers=headers,
    )
    assert rec.status_code == 201

    # Ingest a future-dated high-confidence box matching the recalled batch -> MUST be routed RIGHT!
    future_date = (date.today() + timedelta(days=400)).isoformat()
    ing = test_client.post(
        "/api/v1/edge/inspections",
        json={
            "idempotency_key": "EDGE-RECALL-001",
            "detected_name": "Panadol Extra",
            "raw_ocr_text": "EXP 12/2028",
            "parsed_expiry_date": future_date,
            "ocr_confidence": 98.0,
            "yolo_confidence": 99.0,
            "batch_code": "EG-RECALL-777",
            "supplier_name": "ابن سينا فارما",
        },
        headers={"X-Edge-Key": settings.edge_ingest_api_key},
    )
    assert ing.status_code == 201
    assert ing.json()["sort_lane"] == "RIGHT"
    assert ing.json()["decision"] == "EXPIRED"
    assert "مسحوبة" in ing.json()["review_reason_text"]
    assert ing.json()["generic_name"] != ""
    assert ing.json()["manufacturer"] != ""

    inv = test_client.get("/api/v1/pharmacy/inventory", headers=headers)
    assert inv.status_code == 200
    data = inv.json()
    assert data["summary"]["active_recalls_count"] >= 1
    assert len(data["shelf_stock"]) >= 1
    assert len(data["supplier_stats"]) >= 1
    assert "generic_name" in data["shelf_stock"][0]
    assert "manufacturer" in data["shelf_stock"][0]
    assert "dosage_form" in data["shelf_stock"][0]
    assert len(data["quarantined_returns"]) >= 1
    assert "generic_name" in data["quarantined_returns"][0]

    telem = test_client.get("/api/v1/station/telemetry", headers=headers)
    assert telem.status_code == 200
    assert "recent_valid" in telem.json()
    assert "recent_expired" in telem.json()

    # FEFO Dispense 1 valid box and verify return-note PDF export
    disp = test_client.post("/api/v1/pharmacy/dispense?medicine_name=Panadol%20Extra", headers=headers)
    assert disp.status_code == 200
    assert disp.json()["medicine_name"] == "Panadol Extra"

    ret_pdf = test_client.get("/api/v1/pharmacy/return-note.pdf", headers=headers)
    assert ret_pdf.status_code == 200
    assert ret_pdf.content.startswith(b"%PDF")

    # Manual coding of 3 new medicine boxes + periodic interval report
    manual = test_client.post(
        "/api/v1/pharmacy/manual-code",
        json={
            "medicine_name": "Voltaren 50mg",
            "generic_name": "Diclofenac Sodium",
            "batch_code": "EG-MAN-2026",
            "expiry_date": future_date,
            "supplier_name": "فارما أوفرسيز",
            "quantity": 3,
        },
        headers=headers,
    )
    assert manual.status_code == 201
    assert manual.json()["quantity"] == 3
    assert manual.json()["sku"].startswith("PH-")

    sched = test_client.patch(
        "/api/v1/reports/schedule",
        json={"report_interval_hours": 12},
        headers=headers,
    )
    assert sched.status_code == 200
    assert sched.json()["report_interval_hours"] == 12

    periodic = test_client.get("/api/v1/reports/periodic?hours=24", headers=headers)
    assert periodic.status_code == 200
    assert periodic.json()["summary"]["manual_coded"] >= 3
    assert periodic.json()["period"]["saved_schedule_hours"] == 12

    # Grouped near-expiry check: ingest/manual-code 5 boxes expiring within 30 days -> 1 grouped entry with box_count >= 5
    near_date = (date.today() + timedelta(days=25)).isoformat()
    man_near = test_client.post(
        "/api/v1/pharmacy/manual-code",
        json={
            "medicine_name": "GroupedNearMed",
            "generic_name": "Test Molecule",
            "batch_code": "EG-NEAR-55",
            "expiry_date": near_date,
            "supplier_name": "المتحدة للصيادلة",
            "quantity": 5,
        },
        headers=headers,
    )
    assert man_near.status_code == 201
    analytics = test_client.get("/api/v1/analytics/summary?range=all", headers=headers)
    assert analytics.status_code == 200
    grouped_matches = [
        a for a in analytics.json()["near_expiry_alerts"] if a["detected_name"] == "GroupedNearMed"
    ]
    assert len(grouped_matches) == 1
    assert grouped_matches[0]["box_count"] == 5

    # Edit and Delete stock item cleanly
    edit_res = test_client.patch(
        "/api/v1/pharmacy/stock",
        json={
            "current_medicine_name": "GroupedNearMed",
            "medicine_name": "GroupedNearMed Edited",
            "generic_name": "Updated Molecule",
            "quantity": 2,
        },
        headers=headers,
    )
    assert edit_res.status_code == 200
    assert edit_res.json()["quantity"] == 2

    del_res = test_client.delete(
        "/api/v1/pharmacy/stock?medicine_name=GroupedNearMed%20Edited&scope=valid",
        headers=headers,
    )
    assert del_res.status_code == 200
    assert del_res.json()["deleted_count"] == 2
