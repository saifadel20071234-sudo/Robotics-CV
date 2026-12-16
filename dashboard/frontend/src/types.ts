export type UserRole = "admin" | "pharmacist";

export interface UserProfile {
  id: number;
  username: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
}

export type DecisionType = "VALID" | "EXPIRED" | "REVIEW_LOW_CONFIDENCE";
export type SortLane = "LEFT" | "RIGHT";
export type ReviewStatus =
  | "AUTO_APPROVED"
  | "PENDING_REVIEW"
  | "OVERRIDDEN_VALID"
  | "CONFIRMED_EXPIRED"
  | "QUARANTINED";

export type FailureReason =
  | "NONE"
  | "BLURRY_IMAGE"
  | "UNREADABLE_DATE"
  | "NAME_MISMATCH"
  | "EXPIRED_DATE"
  | "LOW_CONFIDENCE";

export interface Inspection {
  id: number;
  inspection_uid: string;
  medicine_id: number | null;
  detected_name: string;
  raw_ocr_text: string;
  parsed_expiry_date: string | null;
  expiry_year_month: string | null;
  print_type: "inkjet" | "debossed" | "laser" | "unknown";
  ocr_confidence: number;
  yolo_confidence: number;
  best_angle_deg: number;
  retry_count: number;
  decision: DecisionType;
  sort_lane: SortLane;
  fail_safe_triggered: boolean;
  failure_reason: FailureReason;
  review_reason_text: string;
  review_status: ReviewStatus;
  reviewed_by: string | null;
  reviewed_at: string | null;
  review_note: string | null;
  manually_corrected: boolean;
  cycle_time_ms: number;
  top_image_url: string | null;
  side_image_url: string | null;
  top_roi_url: string | null;
  side_roi_url: string | null;
  angle_scores: Record<string, number>;
  batch_code: string;
  supplier_name: string;
  generic_name?: string;
  manufacturer?: string;
  dosage_form?: string;
  storage_temp?: string;
  aliases?: string[];
  source_mode: string;
  created_at: string;
}

export interface PharmacyInventoryResponse {
  summary: {
    total_dispensable: number;
    near_expiry_count: number;
    return_queue_count: number;
    active_recalls_count: number;
    near_expiry_warning_days: number;
  };
  shelf_stock: Array<{
    medicine_name: string;
    valid_boxes: number;
    earliest_expiry: string | null;
    latest_expiry: string | null;
    primary_supplier: string;
    days_to_earliest: number | null;
    latest_batch_code?: string;
    latest_added_at?: string;
    avg_confidence?: number;
    print_type?: string;
    generic_name?: string;
    manufacturer?: string;
    dosage_form?: string;
    storage_temp?: string;
  }>;
  quarantined_returns: Array<{
    medicine_name: string;
    batch_code: string;
    supplier_name: string;
    parsed_expiry_date: string | null;
    decision: DecisionType;
    review_reason_text: string;
    box_count: number;
    latest_added_at?: string;
    avg_confidence?: number;
    print_type?: string;
    generic_name?: string;
    manufacturer?: string;
    dosage_form?: string;
    storage_temp?: string;
  }>;
  supplier_stats: Array<{
    supplier_name: string;
    total_boxes: number;
    valid_boxes: number;
    expired_boxes: number;
    review_boxes: number;
    near_expiry_boxes: number;
  }>;
  recalls: Array<{
    id: number;
    batch_code: string;
    medicine_name: string;
    reason: string;
    issued_by: string;
    created_at: string;
  }>;
}

export type MachineStatus =
  | "READY"
  | "RUNNING"
  | "SAFE_STOPPING"
  | "STOPPED"
  | "MAINTENANCE"
  | "ESTOP_ERROR";

export type OperationalStage =
  | "IDLE"
  | "INFEED"
  | "INSPECT_360"
  | "AI_OCR"
  | "SORT_DECISION";

export interface StationTelemetry {
  machine_status: MachineStatus;
  stage: OperationalStage;
  safe_stop_pending: boolean;
  estop_active: boolean;
  active_box_uid: string | null;
  active_box_name: string | null;
  boxes_entered: number;
  boxes_finished: number;
  throughput_per_hour: number;
  oee_percent: number;
  confidence_threshold: number;
  sim_speed_multiplier: number;
  counters: {
    total: number;
    valid: number;
    expired: number;
    review: number;
    pending_review: number;
    avg_cycle_ms: number;
  };
  top_medicines: Array<{
    name: string;
    count: number;
    avg_conf: number;
  }>;
  sparklines: {
    confidence: number[];
    cycle_sec: number[];
  };
  recent_inspections: Inspection[];
  recent_valid?: Inspection[];
  recent_expired?: Inspection[];
  hardware: {
    mode: string;
    arduino_connected: boolean;
    arduino_port: string;
    arduino_last_seen_at: string;
    cam_top_status: string;
    cam_top_model: string;
    cam_top_last_seen_at: string;
    cam_side_status: string;
    cam_side_model: string;
    cam_side_last_seen_at: string;
    lighting_pwm: number;
    lighting_status: string;
    lighting_last_seen_at: string;
    ir_infeed_triggered: boolean;
    ir_infeed_last_seen_at: string;
    ir_exit_triggered: boolean;
    ir_exit_last_seen_at: string;
    belt1: "STOP" | "FWD" | "REV";
    belt2: "STOP" | "FWD" | "REV";
    conveyor_speed_pct: number;
    pusher_servo: string;
    turntable_angle_deg: number;
    turntable_rotating: boolean;
    sort_gate: "LEFT" | "RIGHT";
    motors_last_seen_at: string;
  };
  rpi5: {
    connected: boolean;
    cpu_percent: number;
    memory_percent: number;
    memory_used_gb: number;
    memory_total_gb: number;
    disk_percent: number;
    cpu_temp_c: number;
    last_seen_at: string;
  };
  last_inspection: Inspection | null;
  last_updated_at: string;
}

export interface AnalyticsSummary {
  kpis: {
    total: number;
    valid: number;
    expired: number;
    review: number;
    avg_ocr_confidence: number;
    avg_cycle_time_ms: number;
    total_retries: number;
    manual_corrections: number;
    near_expiry_warning_days: number;
  };
  by_medicine: Array<{
    name: string;
    total: number;
    avg_confidence: number;
    valid_count: number;
    expired_count: number;
    review_count: number;
    retries: number;
  }>;
  by_print_type: Array<{
    print_type: string;
    total: number;
    avg_confidence: number;
    retries: number;
  }>;
  by_angle: Array<{
    angle: number;
    wins: number;
    avg_confidence: number;
  }>;
  recent_series: Array<{
    uid: string;
    name: string;
    confidence: number;
    cycle_ms: number;
    decision: DecisionType;
  }>;
  failure_reasons: Array<{
    reason: FailureReason;
    count: number;
  }>;
  timeline: Array<{
    day: string;
    total: number;
    valid_count: number;
    expired_count: number;
    review_count: number;
  }>;
  near_expiry_alerts: Array<{
    id: number;
    inspection_uid: string;
    detected_name: string;
    batch_code: string;
    parsed_expiry_date: string;
    ocr_confidence: number;
    box_count: number;
    print_type?: string;
    supplier_name?: string;
    generic_name?: string;
    dosage_form?: string;
    manufacturer?: string;
  }>;
}

export interface HardwareEvent {
  id: number;
  event_type: string;
  severity: "INFO" | "WARNING" | "CRITICAL";
  component: string;
  message: string;
  before_context: string;
  after_context: string;
  payload: Record<string, unknown>;
  created_at: string;
}

export interface AuditLog {
  id: number;
  actor_username: string;
  actor_role: string;
  action_type: string;
  target_type: string;
  target_id: string;
  summary: string;
  details: Record<string, unknown>;
  created_at: string;
}

export interface Medicine {
  id: number;
  trade_name: string;
  generic_name: string;
  aliases: string[];
  manufacturer: string;
  dosage_form: string;
  print_type: "inkjet" | "debossed" | "laser";
  storage_temp: string;
  total_scanned: number;
  total_valid: number;
  total_expired: number;
  created_at: string;
}

export interface SystemConfig {
  confidence_threshold: number;
  near_expiry_warning_days: number;
  lighting_pwm: number;
  camera_hdr_enabled: boolean;
  max_capture_retries: number;
  hardware_mode: string;
  conveyor_speed_pct: number;
  turntable_dwell_ms: number;
  image_retention_valid_days: number;
  image_retention_review_days: number;
  keep_review_images_only: boolean;
  storage: {
    image_count: number;
    total_mb: number;
  };
}
