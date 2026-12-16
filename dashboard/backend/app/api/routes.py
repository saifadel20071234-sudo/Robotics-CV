"""REST API and WebSocket routes for PharmaSort v3.0."""

from __future__ import annotations

import asyncio
import json
import sqlite3
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Annotated, Any, Literal

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Response,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
    status,
)
from fastapi.responses import FileResponse

from app.core.config import settings
from app.core.security import (
    AuthenticatedUser,
    create_access_token,
    decode_access_token,
    get_current_user,
    hash_password,
    require_roles,
    verify_edge_api_key,
    verify_password,
)
from app.db.database import get_db
from app.db.models import (
    AuditLogOut,
    CreateUserRequest,
    EdgeInspectionIngest,
    HardwareCommandRequest,
    HardwareEventOut,
    InspectionListResponse,
    InspectionOut,
    LoginRequest,
    LoginResponse,
    ManualCodeRequest,
    MedicineAliasesUpdateRequest,
    MedicineCreateRequest,
    MedicineOut,
    PharmacyStockUpdateRequest,
    RecalledBatchCreateRequest,
    RecalledBatchOut,
    ReportScheduleRequest,
    ReviewOverrideRequest,
    SystemConfigUpdateRequest,
    UserProfile,
)
from app.integrations.arduino_bridge import ARDUINO_SERIAL_PROTOCOL
from app.services.decision_engine import (
    attach_medicine_metadata,
    get_config_value,
    record_inspection,
    row_to_inspection_out,
)
from app.services.report_exporter import (
    cleanup_expired_images,
    export_inspections_csv,
    export_inspections_pdf,
    export_inspections_xlsx,
    export_supplier_return_pdf,
    get_storage_stats,
)
from app.services.station_runtime import station_runtime

router = APIRouter()

ADMIN_ONLY_COMMANDS = {
    "SET_MAINTENANCE",
    "RESET_ESTOP",
    "BELT1_FWD",
    "BELT1_REV",
    "BELT1_STOP",
    "BELT2_FWD",
    "BELT2_REV",
    "BELT2_STOP",
    "PUSHER_TEST",
    "TURNTABLE_STEP_90",
    "TURNTABLE_HOME",
    "GATE_LEFT",
    "GATE_RIGHT",
    "SET_LIGHTING",
}


def _build_inspection_filter(
    *,
    search: str | None = None,
    decision: str | None = None,
    review_status: str | None = None,
    min_confidence: float | None = None,
    max_confidence: float | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> tuple[str, list[Any]]:
    clauses: list[str] = []
    params: list[Any] = []

    if search and search.strip():
        like = f"%{search.strip()}%"
        clauses.append(
            "(detected_name LIKE ? OR raw_ocr_text LIKE ? OR inspection_uid LIKE ? OR parsed_expiry_date LIKE ? OR batch_code LIKE ?)"
        )
        params.extend([like, like, like, like, like])
    if decision and decision != "ALL":
        clauses.append("decision = ?")
        params.append(decision)
    if review_status and review_status != "ALL":
        clauses.append("review_status = ?")
        params.append(review_status)
    if min_confidence is not None:
        clauses.append("ocr_confidence >= ?")
        params.append(min_confidence)
    if max_confidence is not None:
        clauses.append("ocr_confidence <= ?")
        params.append(max_confidence)
    if date_from:
        clauses.append("created_at >= ?")
        params.append(date_from)
    if date_to:
        # Include entire end date if YYYY-MM-DD
        end_bound = f"{date_to}T23:59:59.999999+00:00" if len(date_to) == 10 else date_to
        clauses.append("created_at <= ?")
        params.append(end_bound)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    return where_sql, params


# ---------------------------------------------------------------------------
# Auth & Users
# ---------------------------------------------------------------------------


@router.post("/api/v1/auth/login", response_model=LoginResponse)
def login(payload: LoginRequest, response: Response) -> LoginResponse:
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ? AND is_active = 1",
            (payload.username.strip(),),
        ).fetchone()
    if not row or not verify_password(payload.password, row["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="اسم المستخدم أو كلمة المرور غير صحيحة",
        )

    user = AuthenticatedUser(
        id=int(row["id"]),
        username=row["username"],
        full_name=row["full_name"],
        role=row["role"],
    )
    token, expires_in = create_access_token(user)
    response.set_cookie(
        key="pharmasort_token",
        value=token,
        httponly=True,
        samesite="lax",
        max_age=expires_in,
    )
    return LoginResponse(
        access_token=token,
        expires_in=expires_in,
        user=UserProfile(
            id=user.id,
            username=user.username,
            full_name=user.full_name,
            role=user.role,
            is_active=True,
        ),
    )


@router.post("/api/v1/auth/logout")
def logout(response: Response) -> dict[str, str]:
    response.delete_cookie("pharmasort_token")
    return {"status": "logged_out"}


@router.get("/api/v1/auth/me", response_model=UserProfile)
def get_me(user: Annotated[AuthenticatedUser, Depends(get_current_user)]) -> UserProfile:
    return UserProfile(
        id=user.id,
        username=user.username,
        full_name=user.full_name,
        role=user.role,
        is_active=True,
    )


@router.get("/api/v1/users", response_model=list[UserProfile])
def list_users(
    _: Annotated[AuthenticatedUser, Depends(require_roles("admin"))],
) -> list[UserProfile]:
    with get_db() as conn:
        rows = conn.execute("SELECT id, username, full_name, role, is_active FROM users ORDER BY id").fetchall()
    return [
        UserProfile(
            id=int(r["id"]),
            username=r["username"],
            full_name=r["full_name"],
            role=r["role"],
            is_active=bool(r["is_active"]),
        )
        for r in rows
    ]


@router.post("/api/v1/users", response_model=UserProfile, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: CreateUserRequest,
    admin: Annotated[AuthenticatedUser, Depends(require_roles("admin"))],
) -> UserProfile:
    now = datetime.now(UTC).isoformat()
    with get_db() as conn:
        try:
            cur = conn.execute(
                """
                INSERT INTO users (username, full_name, role, password_hash, is_active, created_at)
                VALUES (?, ?, ?, ?, 1, ?)
                """,
                (payload.username, payload.full_name, payload.role, hash_password(payload.password), now),
            )
        except sqlite3.IntegrityError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="اسم المستخدم موجود بالفعل") from exc

        conn.execute(
            """
            INSERT INTO audit_logs (actor_username, actor_role, action_type, target_type, target_id, summary, details_json, created_at)
            VALUES (?, ?, 'USER_CREATED', 'user', ?, ?, ?, ?)
            """,
            (
                admin.username,
                admin.role,
                payload.username,
                f"إنشاء حساب {payload.role} جديد: {payload.username}",
                json.dumps({"role": payload.role}),
                now,
            ),
        )
        user_id = int(cur.lastrowid or 0)
    return UserProfile(
        id=user_id,
        username=payload.username,
        full_name=payload.full_name,
        role=payload.role,
        is_active=True,
    )


@router.patch("/api/v1/users/{user_id}/toggle", response_model=UserProfile)
def toggle_user_active(
    user_id: int,
    admin: Annotated[AuthenticatedUser, Depends(require_roles("admin"))],
) -> UserProfile:
    if user_id == admin.id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="لا يمكنك تعطيل حسابك الحالي",
        )
    now = datetime.now(UTC).isoformat()
    with get_db() as conn:
        row = conn.execute(
            "SELECT id, username, full_name, role, is_active FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        next_active = 0 if row["is_active"] else 1
        conn.execute("UPDATE users SET is_active = ? WHERE id = ?", (next_active, user_id))
        conn.execute(
            """
            INSERT INTO audit_logs (actor_username, actor_role, action_type, target_type, target_id, summary, details_json, created_at)
            VALUES (?, ?, 'USER_TOGGLED', 'user', ?, ?, ?, ?)
            """,
            (
                admin.username,
                admin.role,
                row["username"],
                f"{'تفعيل' if next_active else 'تعطيل'} حساب {row['username']}",
                json.dumps({"is_active": bool(next_active)}),
                now,
            ),
        )
    return UserProfile(
        id=int(row["id"]),
        username=row["username"],
        full_name=row["full_name"],
        role=row["role"],
        is_active=bool(next_active),
    )


# ---------------------------------------------------------------------------
# Live Telemetry, WebSocket & Hardware Control
# ---------------------------------------------------------------------------


@router.get("/api/v1/health")
def health_check() -> dict[str, str]:
    return {"status": "ok", "version": settings.app_version}


@router.get("/api/v1/station/telemetry")
def get_telemetry(
    _: Annotated[AuthenticatedUser, Depends(get_current_user)],
) -> dict[str, Any]:
    return station_runtime.get_snapshot()


@router.post("/api/v1/station/command")
async def post_station_command(
    payload: HardwareCommandRequest,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
) -> dict[str, Any]:
    if payload.command in ADMIN_ONLY_COMMANDS and user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="هذا التحكم مخصص لمهندس/مشرف النظام (Admin) فقط لتجنب أخطاء الحركة والفرز.",
        )
    try:
        return await station_runtime.execute_command(
            payload,
            actor_username=user.username,
            actor_role=user.role,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.websocket("/ws/telemetry")
async def websocket_telemetry(ws: WebSocket, token: str | None = None) -> None:
    jwt_token = token or ws.cookies.get("pharmasort_token")
    if not jwt_token:
        await ws.close(code=1008)
        return
    try:
        decode_access_token(jwt_token)
    except HTTPException:
        await ws.close(code=1008)
        return

    await station_runtime.register_ws(ws)
    try:
        while True:
            # Keep connection alive and handle client pings
            msg = await ws.receive_text()
            if msg == "ping":
                await ws.send_json({"type": "pong", "data": station_runtime.get_snapshot()})
    except WebSocketDisconnect:
        station_runtime.unregister_ws(ws)
    except Exception:
        station_runtime.unregister_ws(ws)


# ---------------------------------------------------------------------------
# Edge Integration Contract (Team 1 AI + Team 2 Cameras + Team 4 Serial)
# ---------------------------------------------------------------------------


@router.post("/api/v1/edge/inspections", response_model=InspectionOut, status_code=status.HTTP_201_CREATED)
async def ingest_edge_inspection(
    payload: EdgeInspectionIngest,
    _: Annotated[None, Depends(verify_edge_api_key)],
) -> InspectionOut:
    with get_db() as conn:
        result, created_new = record_inspection(conn, payload, source_mode="hardware_edge")
    if created_new:
        station_runtime.boxes_entered += 1
        station_runtime.boxes_finished += 1
        station_runtime.last_inspection = result.model_dump()
        station_runtime.hardware["sort_gate"] = result.sort_lane
        await station_runtime.broadcast_snapshot()
    return result


@router.get("/api/v1/ai/status")
def get_live_ai_status(
    _: Annotated[AuthenticatedUser, Depends(get_current_user)],
) -> dict[str, Any]:
    from app.services.ai_engine_service import get_ai_engine_status

    return get_ai_engine_status()


@router.get("/api/v1/ai/opencv-snap")
def get_opencv_camera_snap(
    _: Annotated[AuthenticatedUser, Depends(get_current_user)],
    camera_index: int = Query(default=0, ge=0, le=5),
) -> Response:
    """Grab a single live JPEG frame directly via OpenCV DirectShow (bypasses browser WebRTC locks)."""
    import os

    import cv2

    api = cv2.CAP_DSHOW if os.name == "nt" else cv2.CAP_ANY
    cap = cv2.VideoCapture(camera_index, api)
    if not cap.isOpened():
        cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"تعذر فتح الكاميرا رقم {camera_index} عبر OpenCV — تأكد من توصيل سلك الـ USB في بورت آخر.",
        )
    try:
        frame = None
        for _ in range(3):
            ok, candidate = cap.read()
            if ok and candidate is not None:
                frame = candidate
        if frame is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"الكاميرا رقم {camera_index} اتفتحت لكن لم ترسل فريم — افصل ووصّل سلك الـ USB.",
            )
        ok_enc, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
        if not ok_enc:
            raise HTTPException(status_code=500, detail="فشل ضغط الصورة.")
        return Response(content=buf.tobytes(), media_type="image/jpeg")
    finally:
        cap.release()


@router.post("/api/v1/ai/inspect-upload", status_code=status.HTTP_201_CREATED)
async def inspect_live_upload(
    _: Annotated[AuthenticatedUser, Depends(get_current_user)],
    top_image: Annotated[UploadFile, File(...)],
    side_image: Annotated[UploadFile | None, File()] = None,
    allow_batch_fallback: Annotated[bool, Form()] = False,
) -> dict[str, Any]:
    """
    Run the full embedded PharmaSort v3.0 AI + OpenCV + Bilingual OCR pipeline on
    live browser webcam snapshots or uploaded photos, persist into SQLite, and broadcast live.
    """
    from app.services.ai_engine_service import inspect_uploaded_images

    max_upload_bytes = 12 * 1024 * 1024
    top_bytes = await top_image.read()
    if len(top_bytes) > max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="حجم صورة وش العلبة يتجاوز الحد الأقصى (12 MB).",
        )
    side_bytes = await side_image.read() if side_image is not None else None
    if side_bytes is not None and len(side_bytes) > max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="حجم صورة جنب التاريخ يتجاوز الحد الأقصى (12 MB).",
        )

    recalled_set: set[str] = set()
    near_days = 90
    with get_db() as conn:
        try:
            rows = conn.execute("SELECT batch_code FROM recalled_batches WHERE is_active = 1").fetchall()
            recalled_set = {str(r["batch_code"]) for r in rows if r["batch_code"]}
        except Exception:
            recalled_set = set()
        try:
            near_days = int(get_config_value(conn, "near_expiry_warning_days", str(settings.near_expiry_warning_days)))
        except Exception:
            near_days = 90

    try:
        ingest_payload, ai_details = await asyncio.to_thread(
            inspect_uploaded_images,
            top_bytes,
            side_bytes,
            allow_batch_fallback=allow_batch_fallback,
            recalled_batches=recalled_set or None,
            near_expiry_days=near_days,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"تعذر تشغيل محرك الذكاء الاصطناعي: {exc}",
        ) from exc

    with get_db() as conn:
        saved, created_new = record_inspection(conn, ingest_payload, source_mode="hardware_edge")
    if created_new:
        station_runtime.boxes_entered += 1
        station_runtime.boxes_finished += 1
        station_runtime.last_inspection = saved.model_dump()
        station_runtime.hardware["sort_gate"] = saved.sort_lane
        await station_runtime.broadcast_snapshot()

    return {
        "inspection": saved.model_dump(),
        "ai_details": ai_details,
    }


@router.post("/api/v1/ai/enroll-prototype", status_code=status.HTTP_201_CREATED)
async def enroll_live_prototype(
    _: Annotated[AuthenticatedUser, Depends(get_current_user)],
    top_image: Annotated[UploadFile, File(...)],
    english_name: Annotated[str, Form()] = "",
    arabic_name: Annotated[str, Form()] = "",
) -> dict[str, Any]:
    """Zero-retrain enrollment: save a new medicine's visual/color prototype from its captured photo."""
    from app.services.ai_engine_service import enroll_new_drug_prototype

    top_bytes = await top_image.read()
    if len(top_bytes) > 12 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="حجم الصورة يتجاوز 12 MB.",
        )
    if not (english_name.strip() or arabic_name.strip()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="يرجى إدخال اسم الدواء قبل الحفظ.",
        )
    try:
        return await asyncio.to_thread(
            enroll_new_drug_prototype,
            english_name=english_name,
            arabic_name=arabic_name,
            top_bytes=top_bytes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/api/v1/integrations/protocol")
def get_integration_protocol(
    _: Annotated[AuthenticatedUser, Depends(get_current_user)],
) -> dict[str, Any]:
    return {
        "arduino_mega_2560": ARDUINO_SERIAL_PROTOCOL,
        "edge_ai_http_ingest": {
            "endpoint": "/api/v1/edge/inspections",
            "method": "POST",
            "auth_header": "X-Edge-Key",
            "fail_safe_rule": "ocr_confidence <= threshold OR invalid expiry -> RIGHT (REVIEW_LOW_CONFIDENCE)",
            "sample_payload": {
                "idempotency_key": "PS-RPI-20261215-0001",
                "detected_name": "Panadol Extra",
                "raw_ocr_text": "EXP 08/2028",
                "parsed_expiry_date": "2028-08-31",
                "print_type": "inkjet",
                "ocr_confidence": 94.5,
                "yolo_confidence": 98.2,
                "best_angle_deg": 90,
                "retry_count": 0,
                "cycle_time_ms": 1920,
                "batch_code": "EG-2026-9911",
            },
        },
    }


# ---------------------------------------------------------------------------
# Inspections, Review Queue & Captures
# ---------------------------------------------------------------------------


@router.get("/api/v1/inspections", response_model=InspectionListResponse)
def list_inspections(
    _: Annotated[AuthenticatedUser, Depends(get_current_user)],
    search: str | None = None,
    decision: str | None = None,
    review_status: str | None = None,
    min_confidence: float | None = Query(default=None, ge=0.0, le=100.0),
    max_confidence: float | None = Query(default=None, ge=0.0, le=100.0),
    date_from: str | None = None,
    date_to: str | None = None,
    limit: int = Query(default=25, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> InspectionListResponse:
    where_sql, params = _build_inspection_filter(
        search=search,
        decision=decision,
        review_status=review_status,
        min_confidence=min_confidence,
        max_confidence=max_confidence,
        date_from=date_from,
        date_to=date_to,
    )
    with get_db() as conn:
        total = int(
            conn.execute(f"SELECT COUNT(*) FROM inspections {where_sql}", params).fetchone()[0]
        )
        rows = conn.execute(
            f"SELECT * FROM inspections {where_sql} ORDER BY id DESC LIMIT ? OFFSET ?",
            [*params, limit, offset],
        ).fetchall()
        enriched_items = attach_medicine_metadata(conn, [row_to_inspection_out(r) for r in rows])

    return InspectionListResponse(
        items=enriched_items,
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("/api/v1/inspections/{inspection_id}/review", response_model=InspectionOut)
async def submit_review_override(
    inspection_id: int,
    payload: ReviewOverrideRequest,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
) -> InspectionOut:
    now = datetime.now(UTC).isoformat()
    with get_db() as conn:
        row = conn.execute("SELECT * FROM inspections WHERE id = ?", (inspection_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inspection not found")

        threshold = float(get_config_value(conn, "confidence_threshold", "70.0"))
        old_decision = row["decision"]
        old_expiry = row["parsed_expiry_date"]
        old_name = row["detected_name"]
        new_expiry = payload.corrected_expiry_date or old_expiry
        new_name = (payload.corrected_name or old_name).strip()

        # Safety Rule: Never allow marking a <70% or unreadable box VALID without explicit corrected future date + audit note
        if payload.action == "MARK_VALID":
            if not new_expiry:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="لا يمكن تحويل علبة بثقة منخفضة أو تاريخ غير مقروء إلى 'سليم' بدون إدخال تاريخ الصلاحية الصحيح وتوثيق التصحيح.",
                )
            exp_date = date.fromisoformat(new_expiry)
            if exp_date <= date.today():
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="تاريخ الصلاحية المدخل منتهي بالفعل — لا يمكن اعتماده كـ 'سليم'.",
                )
            if float(row["ocr_confidence"]) <= threshold and not payload.corrected_expiry_date and len(payload.note.strip()) < 5:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="يجب تسجيل سبب واضح وتأكيد التاريخ يدوياً للعلب ذات الثقة الأقل من حد الأمان.",
                )
            new_review_status = "OVERRIDDEN_VALID"
            new_decision = "VALID"
            manually_corrected = 1
        elif payload.action == "CONFIRM_EXPIRED":
            new_review_status = "CONFIRMED_EXPIRED"
            new_decision = "EXPIRED"
            manually_corrected = 1 if (payload.corrected_expiry_date or payload.corrected_name) else 0
        else:
            new_review_status = "QUARANTINED"
            new_decision = row["decision"]
            manually_corrected = 1 if (payload.corrected_expiry_date or payload.corrected_name) else 0

        expiry_ym = new_expiry[:7] if new_expiry else None

        conn.execute(
            """
            UPDATE inspections
            SET detected_name = ?,
                parsed_expiry_date = ?,
                expiry_year_month = ?,
                decision = ?,
                review_status = ?,
                reviewed_by = ?,
                reviewed_at = ?,
                review_note = ?,
                manually_corrected = ?
            WHERE id = ?
            """,
            (
                new_name,
                new_expiry,
                expiry_ym,
                new_decision,
                new_review_status,
                user.username,
                now,
                payload.note.strip(),
                manually_corrected,
                inspection_id,
            ),
        )

        conn.execute(
            """
            INSERT INTO audit_logs (actor_username, actor_role, action_type, target_type, target_id, summary, details_json, created_at)
            VALUES (?, ?, 'MANUAL_REVIEW', 'inspection', ?, ?, ?, ?)
            """,
            (
                user.username,
                user.role,
                row["inspection_uid"],
                f"مراجعة يدوية ({payload.action}) للعلبة {row['inspection_uid']} — {new_name}",
                json.dumps(
                    {
                        "old_decision": old_decision,
                        "new_decision": new_decision,
                        "old_expiry": old_expiry,
                        "new_expiry": new_expiry,
                        "old_name": old_name,
                        "new_name": new_name,
                        "note": payload.note.strip(),
                    },
                    ensure_ascii=False,
                ),
                now,
            ),
        )
        updated = conn.execute("SELECT * FROM inspections WHERE id = ?", (inspection_id,)).fetchone()
        assert updated is not None
        out = row_to_inspection_out(updated)
        attach_medicine_metadata(conn, [out])

    await station_runtime.broadcast_snapshot()
    return out


@router.get("/api/v1/captures/{filename}")
def get_capture_image(filename: str) -> FileResponse:
    safe_name = Path(filename).name
    target = (settings.captures_dir / safe_name).resolve()
    if target.parent != settings.captures_dir.resolve() or not target.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Image not found")
    return FileResponse(target, media_type="image/jpeg")


# ---------------------------------------------------------------------------
# Analytics & Reports
# ---------------------------------------------------------------------------


@router.get("/api/v1/analytics/summary")
def get_analytics_summary(
    _: Annotated[AuthenticatedUser, Depends(get_current_user)],
    range_preset: str = Query(default="all", alias="range"),
    date_from: str | None = None,
    date_to: str | None = None,
    decision: str | None = None,
) -> dict[str, Any]:
    now = datetime.now(UTC)
    resolved_from = date_from
    if range_preset == "today":
        resolved_from = now.date().isoformat()
    elif range_preset == "week":
        resolved_from = (now.date() - timedelta(days=7)).isoformat()

    where_sql, params = _build_inspection_filter(
        decision=decision,
        date_from=resolved_from,
        date_to=date_to,
    )

    with get_db() as conn:
        near_days = int(get_config_value(conn, "near_expiry_warning_days", "60"))
        totals = conn.execute(
            f"""
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN decision = 'VALID' THEN 1 ELSE 0 END) AS valid_count,
                SUM(CASE WHEN decision = 'EXPIRED' THEN 1 ELSE 0 END) AS expired_count,
                SUM(CASE WHEN decision = 'REVIEW_LOW_CONFIDENCE' THEN 1 ELSE 0 END) AS review_count,
                AVG(ocr_confidence) AS avg_ocr_conf,
                AVG(cycle_time_ms) AS avg_cycle_ms,
                SUM(retry_count) AS total_retries,
                SUM(CASE WHEN manually_corrected = 1 THEN 1 ELSE 0 END) AS manual_corrections
            FROM inspections {where_sql}
            """,
            params,
        ).fetchone()

        by_medicine = conn.execute(
            f"""
            SELECT
                detected_name AS name,
                COUNT(*) AS total,
                ROUND(AVG(ocr_confidence), 1) AS avg_confidence,
                SUM(CASE WHEN decision = 'VALID' THEN 1 ELSE 0 END) AS valid_count,
                SUM(CASE WHEN decision = 'EXPIRED' THEN 1 ELSE 0 END) AS expired_count,
                SUM(CASE WHEN decision = 'REVIEW_LOW_CONFIDENCE' THEN 1 ELSE 0 END) AS review_count,
                SUM(retry_count) AS retries
            FROM inspections {where_sql}
            GROUP BY detected_name
            ORDER BY total DESC
            LIMIT 10
            """,
            params,
        ).fetchall()

        by_print_type = conn.execute(
            f"""
            SELECT
                print_type,
                COUNT(*) AS total,
                ROUND(AVG(ocr_confidence), 1) AS avg_confidence,
                SUM(retry_count) AS retries
            FROM inspections {where_sql}
            GROUP BY print_type
            ORDER BY total DESC
            """,
            params,
        ).fetchall()

        failure_reasons = conn.execute(
            f"""
            SELECT failure_reason AS reason, COUNT(*) AS count
            FROM inspections
            {where_sql + (" AND " if where_sql else "WHERE ")} failure_reason != 'NONE'
            GROUP BY failure_reason
            ORDER BY count DESC
            """,
            params,
        ).fetchall()

        timeline = conn.execute(
            f"""
            SELECT
                SUBSTR(created_at, 1, 10) AS day,
                COUNT(*) AS total,
                SUM(CASE WHEN decision = 'VALID' THEN 1 ELSE 0 END) AS valid_count,
                SUM(CASE WHEN decision = 'EXPIRED' THEN 1 ELSE 0 END) AS expired_count,
                SUM(CASE WHEN decision = 'REVIEW_LOW_CONFIDENCE' THEN 1 ELSE 0 END) AS review_count
            FROM inspections {where_sql}
            GROUP BY SUBSTR(created_at, 1, 10)
            ORDER BY day ASC
            LIMIT 30
            """,
            params,
        ).fetchall()

        today_iso = date.today().isoformat()
        near_iso = (date.today() + timedelta(days=near_days)).isoformat()
        near_expiry = conn.execute(
            """
            SELECT
                MIN(i.id) AS id,
                MAX(i.inspection_uid) AS inspection_uid,
                i.detected_name,
                COALESCE(i.batch_code, '') AS batch_code,
                i.parsed_expiry_date,
                ROUND(AVG(i.ocr_confidence), 1) AS ocr_confidence,
                COUNT(*) AS box_count,
                MAX(i.print_type) AS print_type,
                MAX(i.supplier_name) AS supplier_name,
                COALESCE(MAX(m.generic_name), '') AS generic_name,
                COALESCE(MAX(m.dosage_form), '') AS dosage_form,
                COALESCE(MAX(m.manufacturer), '') AS manufacturer
            FROM inspections i
            LEFT JOIN medicines m
                ON m.id = COALESCE(
                    i.medicine_id,
                    (SELECT m2.id FROM medicines m2 WHERE LOWER(m2.trade_name) = LOWER(i.detected_name) LIMIT 1)
                )
            WHERE i.parsed_expiry_date IS NOT NULL
              AND i.parsed_expiry_date > ?
              AND i.parsed_expiry_date <= ?
              AND i.dispensed = 0
            GROUP BY LOWER(i.detected_name), COALESCE(i.batch_code, ''), i.parsed_expiry_date
            ORDER BY i.parsed_expiry_date ASC, box_count DESC
            LIMIT 25
            """,
            (today_iso, near_iso),
        ).fetchall()

        by_angle = conn.execute(
            f"""
            SELECT
                best_angle_deg AS angle,
                COUNT(*) AS wins,
                ROUND(AVG(ocr_confidence), 1) AS avg_confidence
            FROM inspections {where_sql}
            GROUP BY best_angle_deg
            ORDER BY best_angle_deg ASC
            """,
            params,
        ).fetchall()

        recent_series = conn.execute(
            f"""
            SELECT
                inspection_uid AS uid,
                detected_name AS name,
                ROUND(ocr_confidence, 1) AS confidence,
                cycle_time_ms AS cycle_ms,
                decision
            FROM inspections {where_sql}
            ORDER BY id DESC
            LIMIT 20
            """,
            params,
        ).fetchall()

    return {
        "kpis": {
            "total": int(totals["total"] or 0),
            "valid": int(totals["valid_count"] or 0),
            "expired": int(totals["expired_count"] or 0),
            "review": int(totals["review_count"] or 0),
            "avg_ocr_confidence": round(float(totals["avg_ocr_conf"] or 0.0), 1),
            "avg_cycle_time_ms": round(float(totals["avg_cycle_ms"] or 0.0), 0),
            "total_retries": int(totals["total_retries"] or 0),
            "manual_corrections": int(totals["manual_corrections"] or 0),
            "near_expiry_warning_days": near_days,
        },
        "by_medicine": [dict(r) for r in by_medicine],
        "by_print_type": [dict(r) for r in by_print_type],
        "by_angle": [dict(r) for r in by_angle],
        "recent_series": [dict(r) for r in reversed(recent_series)],
        "failure_reasons": [dict(r) for r in failure_reasons],
        "timeline": [dict(r) for r in timeline],
        "near_expiry_alerts": [dict(r) for r in near_expiry],
    }


@router.get("/api/v1/reports/export")
def export_report(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    export_format: str = Query(default="csv", alias="format", pattern="^(csv|xlsx|pdf)$"),
    search: str | None = None,
    decision: str | None = None,
    review_status: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    hours: int | None = Query(default=None, ge=1, le=8760),
) -> Response:
    resolved_from = date_from
    if hours is not None and not resolved_from:
        resolved_from = (datetime.now(UTC) - timedelta(hours=hours)).isoformat()
    where_sql, params = _build_inspection_filter(
        search=search,
        decision=decision,
        review_status=review_status,
        date_from=resolved_from,
        date_to=date_to,
    )
    with get_db() as conn:
        rows = conn.execute(
            f"SELECT * FROM inspections {where_sql} ORDER BY id DESC LIMIT 2000",
            params,
        ).fetchall()
        conn.execute(
            """
            INSERT INTO audit_logs (actor_username, actor_role, action_type, target_type, target_id, summary, details_json, created_at)
            VALUES (?, ?, 'REPORT_EXPORT', 'report', ?, ?, ?, ?)
            """,
            (
                user.username,
                user.role,
                export_format.upper(),
                f"تصدير تقرير {export_format.upper()} ({len(rows)} سجل)",
                json.dumps({"count": len(rows), "format": export_format}),
                datetime.now(UTC).isoformat(),
            ),
        )

    stamp = datetime.now(UTC).strftime("%Y%m%d_%H%M")
    if export_format == "csv":
        content = export_inspections_csv(rows)
        return Response(
            content=content,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="pharmasort_audit_{stamp}.csv"'},
        )
    if export_format == "xlsx":
        content = export_inspections_xlsx(rows)
        return Response(
            content=content,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="pharmasort_audit_{stamp}.xlsx"'},
        )
    content = export_inspections_pdf(rows)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="pharmasort_audit_{stamp}.pdf"'},
    )


# ---------------------------------------------------------------------------
# Hardware Fault Log, Audit Trail, Settings, Medicines & Retention
# ---------------------------------------------------------------------------


@router.get("/api/v1/hardware/events", response_model=list[HardwareEventOut])
def list_hardware_events(
    _: Annotated[AuthenticatedUser, Depends(get_current_user)],
    limit: int = Query(default=50, ge=1, le=200),
) -> list[HardwareEventOut]:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM hardware_events ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [
        HardwareEventOut(
            id=int(r["id"]),
            event_type=r["event_type"],
            severity=r["severity"],
            component=r["component"],
            message=r["message"],
            before_context=r["before_context"] or "",
            after_context=r["after_context"] or "",
            payload=json.loads(r["payload_json"] or "{}"),
            created_at=r["created_at"],
        )
        for r in rows
    ]


@router.get("/api/v1/audit-logs", response_model=list[AuditLogOut])
def list_audit_logs(
    _: Annotated[AuthenticatedUser, Depends(get_current_user)],
    limit: int = Query(default=60, ge=1, le=200),
) -> list[AuditLogOut]:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM audit_logs ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [
        AuditLogOut(
            id=int(r["id"]),
            actor_username=r["actor_username"],
            actor_role=r["actor_role"],
            action_type=r["action_type"],
            target_type=r["target_type"],
            target_id=r["target_id"],
            summary=r["summary"],
            details=json.loads(r["details_json"] or "{}"),
            created_at=r["created_at"],
        )
        for r in rows
    ]


@router.get("/api/v1/config")
def get_system_config(
    _: Annotated[AuthenticatedUser, Depends(get_current_user)],
) -> dict[str, Any]:
    with get_db() as conn:
        rows = conn.execute("SELECT key, value, updated_at, updated_by FROM system_config").fetchall()
    cfg = {r["key"]: r["value"] for r in rows}
    return {
        "confidence_threshold": float(cfg.get("confidence_threshold", "70.0")),
        "near_expiry_warning_days": int(cfg.get("near_expiry_warning_days", "60")),
        "lighting_pwm": int(cfg.get("lighting_pwm", "85")),
        "camera_hdr_enabled": cfg.get("camera_hdr_enabled", "true") == "true",
        "max_capture_retries": int(cfg.get("max_capture_retries", "2")),
        "hardware_mode": cfg.get("hardware_mode", "simulator"),
        "conveyor_speed_pct": int(cfg.get("conveyor_speed_pct", "75")),
        "turntable_dwell_ms": int(cfg.get("turntable_dwell_ms", "450")),
        "image_retention_valid_days": int(cfg.get("image_retention_valid_days", "3")),
        "image_retention_review_days": int(cfg.get("image_retention_review_days", "30")),
        "keep_review_images_only": cfg.get("keep_review_images_only", "false") == "true",
        "storage": get_storage_stats(),
    }


@router.patch("/api/v1/config")
async def update_system_config(
    payload: SystemConfigUpdateRequest,
    admin: Annotated[AuthenticatedUser, Depends(require_roles("admin"))],
) -> dict[str, Any]:
    motion_fields_touched = (
        payload.conveyor_speed_pct is not None or payload.turntable_dwell_ms is not None
    )
    if motion_fields_touched and station_runtime.machine_status in ("RUNNING", "SAFE_STOPPING"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="ممنوع تعديل إعدادات حركة السير أو المنصة الدوارة أثناء التشغيل — أوقف الماكينة أولاً لتجنب فرز خاطئ.",
        )

    updates: dict[str, str] = {}
    for field_name, val in payload.model_dump(exclude_none=True).items():
        updates[field_name] = str(val).lower() if isinstance(val, bool) else str(val)

    now = datetime.now(UTC).isoformat()
    with get_db() as conn:
        for k, v in updates.items():
            conn.execute(
                """
                INSERT INTO system_config (key, value, updated_at, updated_by)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at, updated_by=excluded.updated_by
                """,
                (k, v, now, admin.username),
            )
        if updates:
            conn.execute(
                """
                INSERT INTO audit_logs (actor_username, actor_role, action_type, target_type, target_id, summary, details_json, created_at)
                VALUES (?, ?, 'CONFIG_UPDATED', 'system_config', 'global', ?, ?, ?)
                """,
                (
                    admin.username,
                    admin.role,
                    f"تحديث إعدادات النظام ({', '.join(updates.keys())})",
                    json.dumps(updates),
                    now,
                ),
            )

    if "lighting_pwm" in updates:
        station_runtime.hardware["lighting_pwm"] = int(updates["lighting_pwm"])
    if "conveyor_speed_pct" in updates:
        station_runtime.hardware["conveyor_speed_pct"] = int(updates["conveyor_speed_pct"])

    await station_runtime.broadcast_snapshot()
    return get_system_config(admin)


@router.post("/api/v1/storage/cleanup")
def run_storage_cleanup(
    admin: Annotated[AuthenticatedUser, Depends(require_roles("admin"))],
) -> dict[str, Any]:
    now = datetime.now(UTC).isoformat()
    with get_db() as conn:
        result = cleanup_expired_images(conn)
        conn.execute(
            """
            INSERT INTO audit_logs (actor_username, actor_role, action_type, target_type, target_id, summary, details_json, created_at)
            VALUES (?, ?, 'STORAGE_CLEANUP', 'storage', 'captures', ?, ?, ?)
            """,
            (
                admin.username,
                admin.role,
                f"تنظيف صور الفحص القديمة: حذف {result['deleted_files']} ملف",
                json.dumps(result),
                now,
            ),
        )
    return {**result, "storage": get_storage_stats()}


@router.get("/api/v1/medicines", response_model=list[MedicineOut])
def list_medicines(
    _: Annotated[AuthenticatedUser, Depends(get_current_user)],
) -> list[MedicineOut]:
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM medicines ORDER BY total_scanned DESC, trade_name ASC").fetchall()
    return [
        MedicineOut(
            id=int(r["id"]),
            trade_name=r["trade_name"],
            generic_name=r["generic_name"],
            aliases=json.loads(r["aliases_json"] or "[]"),
            manufacturer=r["manufacturer"],
            dosage_form=r["dosage_form"],
            print_type=r["print_type"],
            storage_temp=r["storage_temp"],
            total_scanned=int(r["total_scanned"]),
            total_valid=int(r["total_valid"]),
            total_expired=int(r["total_expired"]),
            created_at=r["created_at"],
        )
        for r in rows
    ]


@router.post("/api/v1/medicines", response_model=MedicineOut, status_code=status.HTTP_201_CREATED)
def create_medicine(
    payload: MedicineCreateRequest,
    user: Annotated[AuthenticatedUser, Depends(require_roles("admin", "pharmacist"))],
) -> MedicineOut:
    now = datetime.now(UTC).isoformat()
    with get_db() as conn:
        try:
            cur = conn.execute(
                """
                INSERT INTO medicines (trade_name, generic_name, aliases_json, manufacturer, dosage_form, print_type, storage_temp, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payload.trade_name.strip(),
                    payload.generic_name.strip(),
                    json.dumps([a.strip() for a in payload.aliases if a.strip()], ensure_ascii=False),
                    payload.manufacturer.strip(),
                    payload.dosage_form.strip(),
                    payload.print_type,
                    payload.storage_temp.strip(),
                    now,
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="اسم الدواء موجود بالفعل") from exc
        med_id = int(cur.lastrowid or 0)
        row = conn.execute("SELECT * FROM medicines WHERE id = ?", (med_id,)).fetchone()
        assert row is not None
        conn.execute(
            """
            INSERT INTO audit_logs (actor_username, actor_role, action_type, target_type, target_id, summary, details_json, created_at)
            VALUES (?, ?, 'MEDICINE_ADDED', 'medicine', ?, ?, '{}', ?)
            """,
            (user.username, user.role, str(med_id), f"إضافة دواء جديد: {payload.trade_name}", now),
        )
    return MedicineOut(
        id=int(row["id"]),
        trade_name=row["trade_name"],
        generic_name=row["generic_name"],
        aliases=json.loads(row["aliases_json"] or "[]"),
        manufacturer=row["manufacturer"],
        dosage_form=row["dosage_form"],
        print_type=row["print_type"],
        storage_temp=row["storage_temp"],
        total_scanned=0,
        total_valid=0,
        total_expired=0,
        created_at=row["created_at"],
    )


@router.patch("/api/v1/medicines/{medicine_id}/aliases", response_model=MedicineOut)
def update_medicine_aliases(
    medicine_id: int,
    payload: MedicineAliasesUpdateRequest,
    user: Annotated[AuthenticatedUser, Depends(require_roles("admin", "pharmacist"))],
) -> MedicineOut:
    cleaned = [a.strip() for a in payload.aliases if a.strip()]
    now = datetime.now(UTC).isoformat()
    with get_db() as conn:
        row = conn.execute("SELECT * FROM medicines WHERE id = ?", (medicine_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medicine not found")
        conn.execute(
            "UPDATE medicines SET aliases_json = ? WHERE id = ?",
            (json.dumps(cleaned, ensure_ascii=False), medicine_id),
        )
        conn.execute(
            """
            INSERT INTO audit_logs (actor_username, actor_role, action_type, target_type, target_id, summary, details_json, created_at)
            VALUES (?, ?, 'MEDICINE_ALIASES_UPDATED', 'medicine', ?, ?, ?, ?)
            """,
            (
                user.username,
                user.role,
                str(medicine_id),
                f"تحديث الأسماء البديلة للدواء: {row['trade_name']}",
                json.dumps({"aliases": cleaned}, ensure_ascii=False),
                now,
            ),
        )
        updated = conn.execute("SELECT * FROM medicines WHERE id = ?", (medicine_id,)).fetchone()
        assert updated is not None
    return MedicineOut(
        id=int(updated["id"]),
        trade_name=updated["trade_name"],
        generic_name=updated["generic_name"],
        aliases=json.loads(updated["aliases_json"] or "[]"),
        manufacturer=updated["manufacturer"],
        dosage_form=updated["dosage_form"],
        print_type=updated["print_type"],
        storage_temp=updated["storage_temp"],
        total_scanned=int(updated["total_scanned"]),
        total_valid=int(updated["total_valid"]),
        total_expired=int(updated["total_expired"]),
        created_at=updated["created_at"],
    )


# ---------------------------------------------------------------------------
# Pharmacy Stock, Suppliers & EDA Drug Recalls
# ---------------------------------------------------------------------------


@router.get("/api/v1/pharmacy/inventory")
def get_pharmacy_inventory(
    _: Annotated[AuthenticatedUser, Depends(get_current_user)],
) -> dict[str, Any]:
    """Aggregate usable shelf stock, near-expiry batches, supplier scorecard, and recalls."""
    with get_db() as conn:
        near_days = int(get_config_value(conn, "near_expiry_warning_days", "60"))
        today = date.today()
        today_iso = today.isoformat()
        near_iso = (today + timedelta(days=near_days)).isoformat()

        shelf_stock = conn.execute(
            """
            SELECT
                i.detected_name AS medicine_name,
                COUNT(*) AS valid_boxes,
                MIN(i.parsed_expiry_date) AS earliest_expiry,
                MAX(i.parsed_expiry_date) AS latest_expiry,
                MAX(i.supplier_name) AS primary_supplier,
                MAX(i.batch_code) AS latest_batch_code,
                MAX(i.created_at) AS latest_added_at,
                ROUND(AVG(i.ocr_confidence), 1) AS avg_confidence,
                MAX(i.print_type) AS print_type,
                COALESCE(MAX(m.generic_name), '') AS generic_name,
                COALESCE(MAX(m.manufacturer), '') AS manufacturer,
                COALESCE(MAX(m.dosage_form), '') AS dosage_form,
                COALESCE(MAX(m.storage_temp), '15-25°C') AS storage_temp
            FROM inspections i
            LEFT JOIN medicines m
                ON m.id = COALESCE(
                    i.medicine_id,
                    (SELECT m2.id FROM medicines m2 WHERE LOWER(m2.trade_name) = LOWER(i.detected_name) LIMIT 1)
                )
            WHERE i.decision = 'VALID' AND i.dispensed = 0
            GROUP BY i.detected_name
            ORDER BY earliest_expiry ASC, valid_boxes DESC
            """
        ).fetchall()

        quarantined_returns = conn.execute(
            """
            SELECT
                i.detected_name AS medicine_name,
                i.batch_code,
                i.supplier_name,
                MAX(i.parsed_expiry_date) AS parsed_expiry_date,
                i.decision,
                MAX(i.review_reason_text) AS review_reason_text,
                COUNT(*) AS box_count,
                MAX(i.created_at) AS latest_added_at,
                ROUND(AVG(i.ocr_confidence), 1) AS avg_confidence,
                MAX(i.print_type) AS print_type,
                COALESCE(MAX(m.generic_name), '') AS generic_name,
                COALESCE(MAX(m.manufacturer), '') AS manufacturer,
                COALESCE(MAX(m.dosage_form), '') AS dosage_form,
                COALESCE(MAX(m.storage_temp), '15-25°C') AS storage_temp
            FROM inspections i
            LEFT JOIN medicines m
                ON m.id = COALESCE(
                    i.medicine_id,
                    (SELECT m2.id FROM medicines m2 WHERE LOWER(m2.trade_name) = LOWER(i.detected_name) LIMIT 1)
                )
            WHERE i.decision != 'VALID'
            GROUP BY i.detected_name, i.batch_code, i.supplier_name, i.decision
            ORDER BY MAX(i.id) DESC
            LIMIT 25
            """
        ).fetchall()

        supplier_stats = conn.execute(
            """
            SELECT
                supplier_name,
                COUNT(*) AS total_boxes,
                SUM(CASE WHEN decision = 'VALID' THEN 1 ELSE 0 END) AS valid_boxes,
                SUM(CASE WHEN decision = 'EXPIRED' THEN 1 ELSE 0 END) AS expired_boxes,
                SUM(CASE WHEN decision = 'REVIEW_LOW_CONFIDENCE' THEN 1 ELSE 0 END) AS review_boxes,
                SUM(CASE WHEN parsed_expiry_date IS NOT NULL AND parsed_expiry_date > ? AND parsed_expiry_date <= ? THEN 1 ELSE 0 END) AS near_expiry_boxes
            FROM inspections
            GROUP BY supplier_name
            ORDER BY total_boxes DESC
            """,
            (today_iso, near_iso),
        ).fetchall()

        recalls = conn.execute(
            "SELECT * FROM recalled_batches ORDER BY id DESC"
        ).fetchall()

        summary_row = conn.execute(
            """
            SELECT
                SUM(CASE WHEN decision = 'VALID' AND dispensed = 0 THEN 1 ELSE 0 END) AS total_dispensable,
                SUM(CASE WHEN decision = 'VALID' AND dispensed = 0 AND parsed_expiry_date > ? AND parsed_expiry_date <= ? THEN 1 ELSE 0 END) AS near_expiry_count,
                SUM(CASE WHEN decision != 'VALID' THEN 1 ELSE 0 END) AS return_queue_count
            FROM inspections
            """,
            (today_iso, near_iso),
        ).fetchone()

    stock_list = []
    for r in shelf_stock:
        exp_str = r["earliest_expiry"]
        days_left: int | None = None
        if exp_str:
            try:
                days_left = (date.fromisoformat(exp_str) - today).days
            except ValueError:
                days_left = None
        stock_list.append({**dict(r), "days_to_earliest": days_left})

    return {
        "summary": {
            "total_dispensable": int(summary_row["total_dispensable"] or 0),
            "near_expiry_count": int(summary_row["near_expiry_count"] or 0),
            "return_queue_count": int(summary_row["return_queue_count"] or 0),
            "active_recalls_count": len(recalls),
            "near_expiry_warning_days": near_days,
        },
        "shelf_stock": stock_list,
        "quarantined_returns": [dict(r) for r in quarantined_returns],
        "supplier_stats": [dict(r) for r in supplier_stats],
        "recalls": [
            RecalledBatchOut(
                id=int(rc["id"]),
                batch_code=rc["batch_code"],
                medicine_name=rc["medicine_name"],
                reason=rc["reason"],
                issued_by=rc["issued_by"],
                created_at=rc["created_at"],
            ).model_dump()
            for rc in recalls
        ],
    }


@router.post("/api/v1/pharmacy/recalls", response_model=RecalledBatchOut, status_code=status.HTTP_201_CREATED)
def create_recall(
    payload: RecalledBatchCreateRequest,
    user: Annotated[AuthenticatedUser, Depends(require_roles("admin", "pharmacist"))],
) -> RecalledBatchOut:
    now = datetime.now(UTC).isoformat()
    with get_db() as conn:
        try:
            cur = conn.execute(
                """
                INSERT INTO recalled_batches (batch_code, medicine_name, reason, issued_by, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    payload.batch_code.strip().upper(),
                    payload.medicine_name.strip(),
                    payload.reason.strip(),
                    payload.issued_by.strip(),
                    now,
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="رقم التشغيلة المسحوبة مسجل بالفعل") from exc
        rec_id = int(cur.lastrowid or 0)
        conn.execute(
            """
            INSERT INTO audit_logs (actor_username, actor_role, action_type, target_type, target_id, summary, details_json, created_at)
            VALUES (?, ?, 'RECALL_ADDED', 'recall', ?, ?, '{}', ?)
            """,
            (
                user.username,
                user.role,
                payload.batch_code.strip().upper(),
                f"إضافة منشور سحب تشغيلة: {payload.medicine_name} ({payload.batch_code.strip().upper()})",
                now,
            ),
        )
        row = conn.execute("SELECT * FROM recalled_batches WHERE id = ?", (rec_id,)).fetchone()
        assert row is not None
    return RecalledBatchOut(
        id=int(row["id"]),
        batch_code=row["batch_code"],
        medicine_name=row["medicine_name"],
        reason=row["reason"],
        issued_by=row["issued_by"],
        created_at=row["created_at"],
    )


@router.delete("/api/v1/pharmacy/recalls/{recall_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_recall(
    recall_id: int,
    user: Annotated[AuthenticatedUser, Depends(require_roles("admin", "pharmacist"))],
) -> None:
    now = datetime.now(UTC).isoformat()
    with get_db() as conn:
        row = conn.execute("SELECT * FROM recalled_batches WHERE id = ?", (recall_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recall not found")
        conn.execute("DELETE FROM recalled_batches WHERE id = ?", (recall_id,))
        conn.execute(
            """
            INSERT INTO audit_logs (actor_username, actor_role, action_type, target_type, target_id, summary, details_json, created_at)
            VALUES (?, ?, 'RECALL_REMOVED', 'recall', ?, ?, '{}', ?)
            """,
            (user.username, user.role, row["batch_code"], f"إلغاء منشور سحب: {row['batch_code']}", now),
        )


@router.post("/api/v1/pharmacy/dispense")
def dispense_fefo_box(
    medicine_name: str = Query(min_length=1, max_length=150),
    user: Annotated[AuthenticatedUser, Depends(require_roles("admin", "pharmacist"))] = None,  # type: ignore[assignment]
) -> dict[str, Any]:
    """Dispense 1 valid box using FEFO (First-Expired, First-Out), blocking recalled batches."""
    now = datetime.now(UTC).isoformat()
    with get_db() as conn:
        candidate = conn.execute(
            """
            SELECT * FROM inspections
            WHERE LOWER(detected_name) = LOWER(?)
              AND decision = 'VALID'
              AND dispensed = 0
            ORDER BY COALESCE(parsed_expiry_date, '9999-12-31') ASC, id ASC
            LIMIT 1
            """,
            (medicine_name.strip(),),
        ).fetchone()
        if not candidate:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"لا توجد عبوات صالحة متاحة للصرف من {medicine_name}",
            )
        conn.execute(
            "UPDATE inspections SET dispensed = 1, dispensed_by = ?, dispensed_at = ? WHERE id = ?",
            (user.username, now, candidate["id"]),
        )
        conn.execute(
            """
            INSERT INTO audit_logs (actor_username, actor_role, action_type, target_type, target_id, summary, details_json, created_at)
            VALUES (?, ?, 'FEFO_DISPENSE', 'inspection', ?, ?, ?, ?)
            """,
            (
                user.username,
                user.role,
                candidate["inspection_uid"],
                f"صرف دوائي FEFO: {candidate['detected_name']} (تشغيلة {candidate['batch_code']} - انتهاء {candidate['parsed_expiry_date']})",
                json.dumps({"expiry": candidate["parsed_expiry_date"], "batch": candidate["batch_code"]}),
                now,
            ),
        )
    return {
        "dispensed_uid": candidate["inspection_uid"],
        "medicine_name": candidate["detected_name"],
        "batch_code": candidate["batch_code"],
        "expiry_date": candidate["parsed_expiry_date"],
        "dispensed_by": user.username,
        "dispensed_at": now,
    }


@router.get("/api/v1/pharmacy/return-note.pdf")
def download_supplier_return_note(
    supplier: str = Query(default="ALL", max_length=120),
    user: Annotated[AuthenticatedUser, Depends(get_current_user)] = None,  # type: ignore[assignment]
) -> Response:
    """Export official PDF Return Note for expired/quarantined boxes grouped by distributor."""
    with get_db() as conn:
        if supplier != "ALL":
            rows = conn.execute(
                "SELECT * FROM inspections WHERE decision != 'VALID' AND supplier_name = ? ORDER BY id DESC LIMIT 200",
                (supplier,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM inspections WHERE decision != 'VALID' ORDER BY id DESC LIMIT 200"
            ).fetchall()
    content = export_supplier_return_pdf(supplier if supplier != "ALL" else "All Suppliers", rows)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="pharmasort_return_note.pdf"'},
    )


@router.post("/api/v1/pharmacy/manual-code", status_code=status.HTTP_201_CREATED)
async def create_manual_coded_boxes(
    payload: ManualCodeRequest,
    user: Annotated[AuthenticatedUser, Depends(require_roles("admin", "pharmacist"))],
) -> dict[str, Any]:
    """Manually encode and register medicine boxes + generate internal Pharmacy SKU barcode."""
    import uuid

    now = datetime.now(UTC)
    now_iso = now.isoformat()
    sku = (
        payload.internal_sku.strip().upper()
        if payload.internal_sku and payload.internal_sku.strip()
        else f"PH-{now.strftime('%y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    )
    med_name = payload.medicine_name.strip()
    batch = payload.batch_code.strip().upper()

    created_uids: list[str] = []
    last_out: InspectionOut | None = None

    with get_db() as conn:
        # Ensure medicine exists in catalog
        existing_med = conn.execute(
            "SELECT id FROM medicines WHERE LOWER(trade_name) = LOWER(?)",
            (med_name,),
        ).fetchone()
        if not existing_med:
            conn.execute(
                """
                INSERT INTO medicines (trade_name, generic_name, aliases_json, manufacturer, dosage_form, print_type, created_at)
                VALUES (?, ?, '[]', 'تكويد يدوي صيدلي', 'Pack', ?, ?)
                """,
                (med_name, payload.generic_name.strip(), payload.print_type, now_iso),
            )

        for idx in range(payload.quantity):
            uid = f"PH-MAN-{now.strftime('%H%M%S')}-{uuid.uuid4().hex[:4].upper()}-{idx + 1}"
            ingest = EdgeInspectionIngest(
                idempotency_key=uid,
                detected_name=med_name,
                raw_ocr_text=f"MAN:{sku} EXP:{payload.expiry_date}",
                parsed_expiry_date=payload.expiry_date,
                print_type=payload.print_type,
                ocr_confidence=100.0,
                yolo_confidence=100.0,
                best_angle_deg=0,
                retry_count=0,
                cycle_time_ms=0,
                batch_code=batch,
                supplier_name=payload.supplier_name.strip(),
            )
            saved, _ = record_inspection(conn, ingest, source_mode="hardware_edge")
            conn.execute(
                "UPDATE inspections SET reviewed_by = ?, reviewed_at = ?, review_note = ? WHERE id = ?",
                (user.username, now_iso, f"تكويد يدوي صيدلي — SKU: {sku}", saved.id),
            )
            created_uids.append(uid)
            last_out = saved

        conn.execute(
            """
            INSERT INTO audit_logs (actor_username, actor_role, action_type, target_type, target_id, summary, details_json, created_at)
            VALUES (?, ?, 'MANUAL_CODING', 'pharmacy', ?, ?, ?, ?)
            """,
            (
                user.username,
                user.role,
                sku,
                f"تكويد يدوي ({payload.quantity} عبوة): {med_name} | تشغيلة {batch}",
                json.dumps({"sku": sku, "quantity": payload.quantity, "expiry": payload.expiry_date}),
                now_iso,
            ),
        )

    station_runtime.boxes_entered += payload.quantity
    station_runtime.boxes_finished += payload.quantity
    if last_out:
        station_runtime.last_inspection = last_out.model_dump()
    await station_runtime.broadcast_snapshot()

    return {
        "sku": sku,
        "medicine_name": med_name,
        "batch_code": batch,
        "expiry_date": payload.expiry_date,
        "supplier_name": payload.supplier_name.strip(),
        "quantity": payload.quantity,
        "decision": last_out.decision if last_out else "VALID",
        "created_uids": created_uids,
    }


@router.patch("/api/v1/pharmacy/stock")
async def update_pharmacy_stock_item(
    payload: PharmacyStockUpdateRequest,
    user: Annotated[AuthenticatedUser, Depends(require_roles("admin", "pharmacist"))],
) -> dict[str, Any]:
    """Edit an existing medicine/stock batch details and optionally adjust valid shelf quantity."""
    import uuid

    now_iso = datetime.now(UTC).isoformat()
    old_name = payload.current_medicine_name.strip()
    new_name = payload.medicine_name.strip()
    new_batch = payload.batch_code.strip().upper()
    new_supplier = payload.supplier_name.strip()
    expiry_ym = payload.expiry_date[:7] if payload.expiry_date else None

    with get_db() as conn:
        existing_rows = conn.execute(
            "SELECT * FROM inspections WHERE LOWER(detected_name) = LOWER(?) AND decision = 'VALID' AND dispensed = 0 ORDER BY id ASC",
            (old_name,),
        ).fetchall()
        if not existing_rows:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"لم يتم العثور على رصيد صالح لـ {old_name}")

        # Update or ensure medicine catalog row
        med_row = conn.execute(
            "SELECT * FROM medicines WHERE LOWER(trade_name) = LOWER(?)",
            (old_name,),
        ).fetchone()
        if med_row:
            # Check conflict if renaming onto another existing medicine
            conflict = (
                conn.execute(
                    "SELECT id FROM medicines WHERE LOWER(trade_name) = LOWER(?) AND id != ?",
                    (new_name, med_row["id"]),
                ).fetchone()
                if old_name.lower() != new_name.lower()
                else None
            )
            if conflict:
                med_id = int(conflict["id"])
                conn.execute(
                    """
                    UPDATE medicines
                    SET generic_name = COALESCE(NULLIF(?, ''), generic_name),
                        manufacturer = COALESCE(NULLIF(?, ''), manufacturer),
                        dosage_form = COALESCE(NULLIF(?, ''), dosage_form),
                        storage_temp = COALESCE(NULLIF(?, ''), storage_temp)
                    WHERE id = ?
                    """,
                    (
                        payload.generic_name.strip(),
                        payload.manufacturer.strip(),
                        payload.dosage_form.strip(),
                        payload.storage_temp.strip(),
                        med_id,
                    ),
                )
            else:
                med_id = int(med_row["id"])
                conn.execute(
                    """
                    UPDATE medicines
                    SET trade_name = ?,
                        generic_name = COALESCE(NULLIF(?, ''), generic_name),
                        manufacturer = COALESCE(NULLIF(?, ''), manufacturer),
                        dosage_form = COALESCE(NULLIF(?, ''), dosage_form),
                        storage_temp = COALESCE(NULLIF(?, ''), storage_temp)
                    WHERE id = ?
                    """,
                    (
                        new_name,
                        payload.generic_name.strip(),
                        payload.manufacturer.strip(),
                        payload.dosage_form.strip(),
                        payload.storage_temp.strip(),
                        med_id,
                    ),
                )
        else:
            cur = conn.execute(
                """
                INSERT INTO medicines (trade_name, generic_name, aliases_json, manufacturer, dosage_form, print_type, storage_temp, created_at)
                VALUES (?, ?, '[]', ?, ?, 'inkjet', ?, ?)
                """,
                (
                    new_name,
                    payload.generic_name.strip() or "Active Ingredient",
                    payload.manufacturer.strip() or "تعديل صيدلي",
                    payload.dosage_form.strip() or "Pack",
                    payload.storage_temp.strip() or "15-25°C",
                    now_iso,
                ),
            )
            med_id = int(cur.lastrowid or 0)

        conn.execute(
            """
            UPDATE inspections
            SET medicine_id = ?,
                detected_name = ?,
                batch_code = CASE WHEN ? != '' THEN ? ELSE batch_code END,
                parsed_expiry_date = COALESCE(?, parsed_expiry_date),
                expiry_year_month = COALESCE(?, expiry_year_month),
                supplier_name = ?
            WHERE LOWER(detected_name) = LOWER(?) AND decision = 'VALID' AND dispensed = 0
            """,
            (
                med_id,
                new_name,
                new_batch,
                new_batch,
                payload.expiry_date,
                expiry_ym,
                new_supplier,
                old_name,
            ),
        )

        current_qty = len(existing_rows)
        final_qty = current_qty
        if payload.quantity is not None and payload.quantity != current_qty:
            if payload.quantity < current_qty:
                diff = current_qty - payload.quantity
                to_del = [r["id"] for r in existing_rows[-diff:]]
                conn.execute(
                    f"DELETE FROM inspections WHERE id IN ({','.join('?' for _ in to_del)})",
                    to_del,
                )
            else:
                diff = payload.quantity - current_qty
                ref = existing_rows[0]
                exp_val = payload.expiry_date or ref["parsed_expiry_date"]
                batch_val = new_batch or ref["batch_code"] or "MANUAL-BATCH"
                for idx in range(diff):
                    uid = f"PH-MAN-{datetime.now(UTC).strftime('%H%M%S')}-{uuid.uuid4().hex[:4].upper()}-{idx + 1}"
                    ingest = EdgeInspectionIngest(
                        idempotency_key=uid,
                        detected_name=new_name,
                        raw_ocr_text=f"EXP:{exp_val or ''}",
                        parsed_expiry_date=exp_val,
                        print_type=ref["print_type"] if ref["print_type"] in ("inkjet", "debossed", "laser") else "inkjet",
                        ocr_confidence=100.0,
                        yolo_confidence=100.0,
                        best_angle_deg=0,
                        retry_count=0,
                        cycle_time_ms=0,
                        batch_code=batch_val,
                        supplier_name=new_supplier,
                    )
                    record_inspection(conn, ingest, source_mode="hardware_edge")
            final_qty = payload.quantity

        conn.execute(
            """
            INSERT INTO audit_logs (actor_username, actor_role, action_type, target_type, target_id, summary, details_json, created_at)
            VALUES (?, ?, 'STOCK_UPDATED', 'pharmacy', ?, ?, ?, ?)
            """,
            (
                user.username,
                user.role,
                new_name,
                f"تعديل بيانات الصنف: {old_name} ← {new_name} (الكمية: {final_qty})",
                json.dumps({"old_name": old_name, "new_name": new_name, "quantity": final_qty}),
                now_iso,
            ),
        )

    await station_runtime.broadcast_snapshot()
    return {"medicine_name": new_name, "quantity": final_qty, "updated": True}


@router.delete("/api/v1/pharmacy/stock")
async def delete_pharmacy_stock_item(
    medicine_name: str = Query(min_length=1, max_length=150),
    scope: Annotated[Literal["valid", "returns", "all"], Query()] = "valid",
    batch_code: str | None = Query(default=None, max_length=64),
    user: Annotated[AuthenticatedUser, Depends(require_roles("admin", "pharmacist"))] = None,  # type: ignore[assignment]
) -> dict[str, Any]:
    """Delete wrongly added or coded medicine boxes from shelf stock or quarantined returns."""
    now_iso = datetime.now(UTC).isoformat()
    name_clean = medicine_name.strip()

    with get_db() as conn:
        clauses = ["LOWER(detected_name) = LOWER(?)"]
        params: list[Any] = [name_clean]
        if scope == "valid":
            clauses.append("decision = 'VALID' AND dispensed = 0")
        elif scope == "returns":
            clauses.append("decision != 'VALID'")
        if batch_code is not None and batch_code.strip():
            clauses.append("batch_code = ?")
            params.append(batch_code.strip())

        where_clause = " AND ".join(clauses)
        count_row = conn.execute(f"SELECT COUNT(*) FROM inspections WHERE {where_clause}", params).fetchone()
        deleted_count = int(count_row[0] or 0) if count_row else 0
        if deleted_count == 0:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"لم يتم العثور على عناصر لحذفها لـ {name_clean}")

        conn.execute(f"DELETE FROM inspections WHERE {where_clause}", params)

        # Clean up unused medicine catalog entry if zero inspections remain
        rem = conn.execute(
            "SELECT COUNT(*) FROM inspections WHERE LOWER(detected_name) = LOWER(?)",
            (name_clean,),
        ).fetchone()[0]
        if int(rem or 0) == 0:
            conn.execute("DELETE FROM medicines WHERE LOWER(trade_name) = LOWER(?)", (name_clean,))

        conn.execute(
            """
            INSERT INTO audit_logs (actor_username, actor_role, action_type, target_type, target_id, summary, details_json, created_at)
            VALUES (?, ?, 'STOCK_DELETED', 'pharmacy', ?, ?, ?, ?)
            """,
            (
                user.username,
                user.role,
                name_clean,
                f"حذف {deleted_count} عبوة من {name_clean} (نطاق: {scope})",
                json.dumps({"medicine_name": name_clean, "scope": scope, "deleted": deleted_count}),
                now_iso,
            ),
        )

    await station_runtime.broadcast_snapshot()
    return {"medicine_name": name_clean, "deleted_count": deleted_count}


@router.get("/api/v1/reports/periodic")
def get_periodic_report(
    _: Annotated[AuthenticatedUser, Depends(get_current_user)],
    hours: int | None = Query(default=None, ge=1, le=8760),
    date_from: str | None = None,
    date_to: str | None = None,
) -> dict[str, Any]:
    """Generate a summary report for any user-selected interval (hours or explicit date range)."""
    now = datetime.now(UTC)
    resolved_from = date_from
    if hours is not None and not resolved_from:
        resolved_from = (now - timedelta(hours=hours)).isoformat()

    where_sql, params = _build_inspection_filter(date_from=resolved_from, date_to=date_to)
    with get_db() as conn:
        interval_hours = int(get_config_value(conn, "report_interval_hours", "8"))
        totals = conn.execute(
            f"""
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN decision = 'VALID' THEN 1 ELSE 0 END) AS valid_count,
                SUM(CASE WHEN decision = 'EXPIRED' THEN 1 ELSE 0 END) AS expired_count,
                SUM(CASE WHEN decision = 'REVIEW_LOW_CONFIDENCE' THEN 1 ELSE 0 END) AS review_count,
                SUM(CASE WHEN dispensed = 1 THEN 1 ELSE 0 END) AS dispensed_count,
                SUM(CASE WHEN inspection_uid LIKE 'PH-MAN-%' THEN 1 ELSE 0 END) AS manual_coded_count,
                SUM(CASE WHEN manually_corrected = 1 THEN 1 ELSE 0 END) AS manual_corrections,
                ROUND(AVG(ocr_confidence), 1) AS avg_confidence
            FROM inspections {where_sql}
            """,
            params,
        ).fetchone()

        top_meds = conn.execute(
            f"""
            SELECT detected_name AS name, COUNT(*) AS total,
                   SUM(CASE WHEN decision = 'VALID' THEN 1 ELSE 0 END) AS valid_count,
                   SUM(CASE WHEN decision != 'VALID' THEN 1 ELSE 0 END) AS isolated_count
            FROM inspections {where_sql}
            GROUP BY detected_name
            ORDER BY total DESC
            LIMIT 8
            """,
            params,
        ).fetchall()

        by_supplier = conn.execute(
            f"""
            SELECT supplier_name, COUNT(*) AS total,
                   SUM(CASE WHEN decision = 'VALID' THEN 1 ELSE 0 END) AS valid_count,
                   SUM(CASE WHEN decision != 'VALID' THEN 1 ELSE 0 END) AS isolated_count
            FROM inspections {where_sql}
            GROUP BY supplier_name
            ORDER BY total DESC
            """,
            params,
        ).fetchall()

    return {
        "period": {
            "hours": hours,
            "date_from": resolved_from,
            "date_to": date_to,
            "generated_at": now.isoformat(),
            "saved_schedule_hours": interval_hours,
        },
        "summary": {
            "total": int(totals["total"] or 0),
            "valid": int(totals["valid_count"] or 0),
            "expired": int(totals["expired_count"] or 0),
            "review": int(totals["review_count"] or 0),
            "dispensed": int(totals["dispensed_count"] or 0),
            "manual_coded": int(totals["manual_coded_count"] or 0),
            "manual_corrections": int(totals["manual_corrections"] or 0),
            "avg_confidence": float(totals["avg_confidence"] or 0.0),
        },
        "top_medicines": [dict(r) for r in top_meds],
        "by_supplier": [dict(r) for r in by_supplier],
    }


@router.patch("/api/v1/reports/schedule")
def update_report_schedule(
    payload: ReportScheduleRequest,
    user: Annotated[AuthenticatedUser, Depends(require_roles("admin", "pharmacist"))],
) -> dict[str, int]:
    now = datetime.now(UTC).isoformat()
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO system_config (key, value, updated_at, updated_by)
            VALUES ('report_interval_hours', ?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at, updated_by=excluded.updated_by
            """,
            (str(payload.report_interval_hours), now, user.username),
        )
        conn.execute(
            """
            INSERT INTO audit_logs (actor_username, actor_role, action_type, target_type, target_id, summary, details_json, created_at)
            VALUES (?, ?, 'REPORT_SCHEDULE_UPDATED', 'report', 'periodic', ?, ?, ?)
            """,
            (
                user.username,
                user.role,
                f"ضبط دورية التقارير التلقائية كل {payload.report_interval_hours} ساعة",
                json.dumps({"hours": payload.report_interval_hours}),
                now,
            ),
        )
    return {"report_interval_hours": payload.report_interval_hours}
