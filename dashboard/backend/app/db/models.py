"""Pydantic schemas and API contracts for PharmaSort v3.0."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

DecisionType = Literal["VALID", "EXPIRED", "REVIEW_LOW_CONFIDENCE"]
SortLane = Literal["LEFT", "RIGHT"]
PrintType = Literal["inkjet", "debossed", "laser", "unknown"]
FailureReason = Literal[
    "NONE",
    "BLURRY_IMAGE",
    "UNREADABLE_DATE",
    "NAME_MISMATCH",
    "EXPIRED_DATE",
    "LOW_CONFIDENCE",
]
ReviewStatus = Literal[
    "AUTO_APPROVED",
    "PENDING_REVIEW",
    "OVERRIDDEN_VALID",
    "CONFIRMED_EXPIRED",
    "QUARANTINED",
]
ReviewAction = Literal["MARK_VALID", "CONFIRM_EXPIRED", "QUARANTINE"]
UserRole = Literal["admin", "pharmacist"]


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class LoginRequest(BaseModel):
    username: str = Field(min_length=2, max_length=64)
    password: str = Field(min_length=4, max_length=128)


class UserProfile(BaseModel):
    id: int
    username: str
    full_name: str
    role: UserRole
    is_active: bool


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserProfile


class CreateUserRequest(BaseModel):
    username: str = Field(min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_.-]+$")
    full_name: str = Field(min_length=2, max_length=100)
    role: UserRole
    password: str = Field(min_length=6, max_length=128)


class EdgeInspectionIngest(BaseModel):
    """Contract for Team 1 (AI) + Team 2 (Cameras) to submit a real box inspection."""

    idempotency_key: str = Field(min_length=4, max_length=128)
    detected_name: str = Field(min_length=1, max_length=150)
    raw_ocr_text: str = Field(max_length=200)
    parsed_expiry_date: str | None = Field(
        default=None,
        description="ISO date YYYY-MM-DD if parsed successfully",
    )
    print_type: PrintType = "inkjet"
    ocr_confidence: float = Field(ge=0.0, le=100.0)
    yolo_confidence: float = Field(ge=0.0, le=100.0)
    best_angle_deg: Literal[0, 90, 180, 270] = 90
    retry_count: int = Field(ge=0, le=10, default=0)
    failure_reason: FailureReason | None = None
    cycle_time_ms: int = Field(ge=0, le=60_000, default=1950)
    batch_code: str = Field(default="", max_length=64)
    supplier_name: str = Field(default="المتحدة للصيادلة", max_length=120)
    angle_scores: dict[str, float] = Field(default_factory=dict)
    top_image_base64: str | None = None
    side_image_base64: str | None = None


class InspectionOut(BaseModel):
    id: int
    inspection_uid: str
    medicine_id: int | None
    detected_name: str
    raw_ocr_text: str
    parsed_expiry_date: str | None
    expiry_year_month: str | None
    print_type: PrintType
    ocr_confidence: float
    yolo_confidence: float
    best_angle_deg: int
    retry_count: int
    decision: DecisionType
    sort_lane: SortLane
    fail_safe_triggered: bool
    failure_reason: FailureReason
    review_reason_text: str
    review_status: ReviewStatus
    reviewed_by: str | None
    reviewed_at: str | None
    review_note: str | None
    manually_corrected: bool
    cycle_time_ms: int
    top_image_url: str | None
    side_image_url: str | None
    top_roi_url: str | None
    side_roi_url: str | None
    angle_scores: dict[str, float]
    batch_code: str
    supplier_name: str = "المتحدة للصيادلة"
    generic_name: str = ""
    manufacturer: str = ""
    dosage_form: str = ""
    storage_temp: str = "15-25°C"
    aliases: list[str] = Field(default_factory=list)
    source_mode: str
    created_at: str


class RecalledBatchCreateRequest(BaseModel):
    batch_code: str = Field(min_length=3, max_length=64)
    medicine_name: str = Field(min_length=2, max_length=120)
    reason: str = Field(min_length=3, max_length=300)
    issued_by: str = Field(default="هيئة الدواء المصرية", max_length=120)


class RecalledBatchOut(BaseModel):
    id: int
    batch_code: str
    medicine_name: str
    reason: str
    issued_by: str
    created_at: str


class ManualCodeRequest(BaseModel):
    medicine_name: str = Field(min_length=2, max_length=120)
    generic_name: str = Field(default="Generic Formula", max_length=150)
    batch_code: str = Field(min_length=2, max_length=64)
    expiry_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    supplier_name: str = Field(default="المتحدة للصيادلة", min_length=2, max_length=120)
    print_type: Literal["inkjet", "debossed", "laser"] = "inkjet"
    quantity: int = Field(default=1, ge=1, le=50)
    internal_sku: str | None = Field(default=None, max_length=48)


class ReportScheduleRequest(BaseModel):
    report_interval_hours: int = Field(ge=1, le=720)


class PharmacyStockUpdateRequest(BaseModel):
    current_medicine_name: str = Field(min_length=1, max_length=150)
    medicine_name: str = Field(min_length=2, max_length=150)
    generic_name: str = Field(default="", max_length=150)
    manufacturer: str = Field(default="", max_length=120)
    dosage_form: str = Field(default="", max_length=80)
    storage_temp: str = Field(default="15-25°C", max_length=40)
    batch_code: str = Field(default="", max_length=64)
    expiry_date: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    supplier_name: str = Field(default="المتحدة للصيادلة", min_length=2, max_length=120)
    quantity: int | None = Field(default=None, ge=1, le=500)


class InspectionListResponse(BaseModel):
    items: list[InspectionOut]
    total: int
    limit: int
    offset: int


class ReviewOverrideRequest(BaseModel):
    action: ReviewAction
    corrected_expiry_date: str | None = Field(
        default=None,
        pattern=r"^\d{4}-\d{2}-\d{2}$",
    )
    corrected_name: str | None = Field(default=None, max_length=150)
    note: str = Field(min_length=3, max_length=500)


class HardwareCommandRequest(BaseModel):
    command: Literal[
        "START_AUTO",
        "SAFE_STOP",
        "PAUSE_AUTO",
        "SET_MAINTENANCE",
        "TRIGGER_ESTOP",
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
        "SIM_INJECT_VALID",
        "SIM_INJECT_EXPIRED",
        "SIM_INJECT_LOW_CONF",
        "SIM_INJECT_FAULT",
        "SIM_SET_SPEED",
    ]
    value: int | float | None = None


class SystemConfigUpdateRequest(BaseModel):
    confidence_threshold: float | None = Field(default=None, ge=50.0, le=99.0)
    near_expiry_warning_days: int | None = Field(default=None, ge=7, le=365)
    lighting_pwm: int | None = Field(default=None, ge=0, le=100)
    camera_hdr_enabled: bool | None = None
    max_capture_retries: int | None = Field(default=None, ge=0, le=5)
    conveyor_speed_pct: int | None = Field(default=None, ge=20, le=100)
    turntable_dwell_ms: int | None = Field(default=None, ge=150, le=2000)
    image_retention_valid_days: int | None = Field(default=None, ge=1, le=90)
    image_retention_review_days: int | None = Field(default=None, ge=1, le=365)
    keep_review_images_only: bool | None = None


class MedicineCreateRequest(BaseModel):
    trade_name: str = Field(min_length=2, max_length=120)
    generic_name: str = Field(min_length=2, max_length=150)
    aliases: list[str] = Field(default_factory=list)
    manufacturer: str = Field(min_length=2, max_length=120)
    dosage_form: str = Field(min_length=2, max_length=80)
    print_type: Literal["inkjet", "debossed", "laser"] = "inkjet"
    storage_temp: str = Field(default="15-25°C", max_length=40)


class MedicineAliasesUpdateRequest(BaseModel):
    aliases: list[str] = Field(default_factory=list)


class MedicineOut(BaseModel):
    id: int
    trade_name: str
    generic_name: str
    aliases: list[str]
    manufacturer: str
    dosage_form: str
    print_type: str
    storage_temp: str
    total_scanned: int
    total_valid: int
    total_expired: int
    created_at: str


class AuditLogOut(BaseModel):
    id: int
    actor_username: str
    actor_role: str
    action_type: str
    target_type: str
    target_id: str
    summary: str
    details: dict[str, Any]
    created_at: str


class HardwareEventOut(BaseModel):
    id: int
    event_type: str
    severity: str
    component: str
    message: str
    before_context: str
    after_context: str
    payload: dict[str, Any]
    created_at: str
