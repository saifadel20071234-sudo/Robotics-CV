"""Live Station State Machine, Hardware/AI Simulator, and WebSocket Broadcaster."""

from __future__ import annotations

import asyncio
import json
import random
import uuid
from datetime import UTC, date, datetime, timedelta
from typing import Any

import psutil
from fastapi import WebSocket

from app.core.config import settings
from app.db.database import get_db
from app.db.models import EdgeInspectionIngest, HardwareCommandRequest
from app.integrations.arduino_bridge import SerialArduinoBridge
from app.services.capture_renderer import render_inspection_frames
from app.services.decision_engine import (
    attach_medicine_metadata,
    evaluate_pharmaceutical_decision,
    get_config_value,
    record_inspection,
    row_to_inspection_out,
)


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


def _read_rpi_telemetry(now_iso: str) -> dict[str, Any]:
    cpu = psutil.cpu_percent(interval=None)
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage(str(settings.data_dir if settings.data_dir.exists() else "/"))
    temp_c = 46.5
    try:
        temps = psutil.sensors_temperatures()  # type: ignore[attr-defined]
        if temps:
            first_group = next(iter(temps.values()))
            if first_group:
                temp_c = round(float(first_group[0].current), 1)
    except (AttributeError, NotImplementedError):
        temp_c = round(45.0 + (cpu * 0.22), 1)

    return {
        "connected": True,
        "cpu_percent": round(float(cpu), 1),
        "memory_percent": round(float(mem.percent), 1),
        "memory_used_gb": round(mem.used / (1024**3), 2),
        "memory_total_gb": round(mem.total / (1024**3), 2),
        "disk_percent": round(float(disk.percent), 1),
        "cpu_temp_c": temp_c,
        "last_seen_at": now_iso,
    }


class StationRuntimeManager:
    """Manages live machine telemetry, safe-stop state, simulation loop, and WS clients."""

    def __init__(self) -> None:
        self._ws_clients: set[WebSocket] = set()
        self._sim_task: asyncio.Task[None] | None = None
        self._lock = asyncio.Lock()
        self._arduino = SerialArduinoBridge()
        now = _utc_now()

        self.machine_status: str = "READY"  # READY | RUNNING | SAFE_STOPPING | STOPPED | MAINTENANCE | ESTOP_ERROR
        self.stage: str = "IDLE"  # IDLE | INFEED | INSPECT_360 | AI_OCR | SORT_DECISION
        self.safe_stop_pending: bool = False
        self.estop_active: bool = False
        self.active_box_uid: str | None = None
        self.active_box_name: str | None = None

        self.boxes_entered: int = 0
        self.boxes_finished: int = 0
        self.session_started_at: str = now
        self.last_updated_at: str = now
        self.sim_speed_multiplier: float = 1.0
        self._forced_queue: list[str] = []  # "VALID" | "EXPIRED" | "LOW_CONF"

        self.hardware: dict[str, Any] = {
            "mode": settings.hardware_mode,
            "arduino_connected": True,
            "arduino_port": settings.arduino_serial_port,
            "arduino_last_seen_at": now,
            "cam_top_status": "ONLINE",
            "cam_top_model": "USB Webcam Top (OpenCV V4L2/DSHOW)",
            "cam_top_last_seen_at": now,
            "cam_side_status": "ONLINE",
            "cam_side_model": "USB Webcam Side (OpenCV 2.5x OCR + Burst)",
            "cam_side_last_seen_at": now,
            "lighting_pwm": 85,
            "lighting_status": "ON",
            "lighting_last_seen_at": now,
            "ir_infeed_triggered": False,
            "ir_infeed_last_seen_at": now,
            "ir_exit_triggered": False,
            "ir_exit_last_seen_at": now,
            "belt1": "STOP",
            "belt2": "STOP",
            "conveyor_speed_pct": 75,
            "pusher_servo": "IDLE",
            "turntable_angle_deg": 0,
            "turntable_rotating": False,
            "sort_gate": "LEFT",
            "motors_last_seen_at": now,
        }
        self.last_inspection: dict[str, Any] | None = None

    def sync_initial_state(self) -> None:
        """Load initial counters, config, and latest inspection from SQLite."""
        with get_db() as conn:
            total = conn.execute("SELECT COUNT(*) FROM inspections").fetchone()[0]
            self.boxes_entered = int(total)
            self.boxes_finished = int(total)
            self.hardware["lighting_pwm"] = int(get_config_value(conn, "lighting_pwm", "85"))
            self.hardware["conveyor_speed_pct"] = int(get_config_value(conn, "conveyor_speed_pct", "75"))
            self.hardware["mode"] = get_config_value(conn, "hardware_mode", settings.hardware_mode)
            latest = conn.execute(
                "SELECT * FROM inspections ORDER BY id DESC LIMIT 1"
            ).fetchone()
            if latest:
                latest_out = row_to_inspection_out(latest)
                attach_medicine_metadata(conn, [latest_out])
                self.last_inspection = latest_out.model_dump()
        if settings.environment != "test" and self.hardware["mode"] == "simulator":
            self.machine_status = "RUNNING"
            self.sim_speed_multiplier = 0.75

    async def start_background_loop(self) -> None:
        self.sync_initial_state()
        if self._sim_task is None or self._sim_task.done():
            self._sim_task = asyncio.create_task(self._simulator_loop(), name="pharmasort-sim")

    async def stop_background_loop(self) -> None:
        if self._sim_task and not self._sim_task.done():
            self._sim_task.cancel()
            try:
                await self._sim_task
            except asyncio.CancelledError:
                pass

    async def register_ws(self, ws: WebSocket) -> None:
        await ws.accept()
        self._ws_clients.add(ws)
        await ws.send_json({"type": "telemetry", "data": self.get_snapshot()})

    def unregister_ws(self, ws: WebSocket) -> None:
        self._ws_clients.discard(ws)

    async def broadcast_snapshot(self) -> None:
        if not self._ws_clients:
            return
        payload = {"type": "telemetry", "data": self.get_snapshot()}
        dead: list[WebSocket] = []
        for ws in list(self._ws_clients):
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self._ws_clients.discard(ws)

    def get_snapshot(self) -> dict[str, Any]:
        now_iso = _utc_now()
        self.last_updated_at = now_iso
        with get_db() as conn:
            row = conn.execute(
                """
                SELECT
                    COUNT(*) AS total,
                    SUM(CASE WHEN decision = 'VALID' THEN 1 ELSE 0 END) AS valid_count,
                    SUM(CASE WHEN decision = 'EXPIRED' THEN 1 ELSE 0 END) AS expired_count,
                    SUM(CASE WHEN decision = 'REVIEW_LOW_CONFIDENCE' THEN 1 ELSE 0 END) AS review_count,
                    SUM(CASE WHEN review_status = 'PENDING_REVIEW' THEN 1 ELSE 0 END) AS pending_review_count,
                    AVG(cycle_time_ms) AS avg_cycle_ms,
                    SUM(CASE WHEN created_at >= ? THEN 1 ELSE 0 END) AS last_hour_count
                FROM inspections
                """,
                ((datetime.now(UTC) - timedelta(hours=1)).isoformat(),),
            ).fetchone()
            threshold = float(get_config_value(conn, "confidence_threshold", "70.0"))
            recent_rows = conn.execute(
                "SELECT * FROM inspections ORDER BY id DESC LIMIT 8"
            ).fetchall()
            recent_valid_rows = conn.execute(
                "SELECT * FROM inspections WHERE decision = 'VALID' ORDER BY id DESC LIMIT 6"
            ).fetchall()
            recent_expired_rows = conn.execute(
                "SELECT * FROM inspections WHERE decision = 'EXPIRED' ORDER BY id DESC LIMIT 6"
            ).fetchall()
            top_meds = conn.execute(
                """
                SELECT detected_name AS name, COUNT(*) AS count,
                       ROUND(AVG(ocr_confidence), 1) AS avg_conf
                FROM inspections
                GROUP BY detected_name
                ORDER BY count DESC
                LIMIT 3
                """
            ).fetchall()

        last_hour = int(row["last_hour_count"] or 0) if row else 0
        # Extrapolate instantaneous rate if running, otherwise show actual last-hour count
        rate_per_hour = max(last_hour, round(3600 / max(1.8, (float(row["avg_cycle_ms"] or 2000) / 1000.0)))) if self.machine_status == "RUNNING" else last_hour
        total_n = int(row["total"] or 0) if row else 0
        valid_n = int(row["valid_count"] or 0) if row else 0
        avg_ms = float(row["avg_cycle_ms"] or 2200.0) if row else 2200.0
        quality_ratio = (valid_n / total_n) if total_n > 0 else 1.0
        speed_ratio = min(1.0, 2200.0 / max(1200.0, avg_ms))
        availability_ratio = 0.0 if self.estop_active else 0.98
        oee_percent = round(availability_ratio * speed_ratio * quality_ratio * 100.0, 1)

        with get_db() as conn:
            recent_outs = attach_medicine_metadata(conn, [row_to_inspection_out(r) for r in recent_rows])
            valid_outs = attach_medicine_metadata(conn, [row_to_inspection_out(r) for r in recent_valid_rows])
            expired_outs = attach_medicine_metadata(conn, [row_to_inspection_out(r) for r in recent_expired_rows])

        recent_list = [o.model_dump() for o in recent_outs]
        recent_valid = [o.model_dump() for o in valid_outs]
        recent_expired = [o.model_dump() for o in expired_outs]
        spark_conf = [round(float(r["ocr_confidence"]), 1) for r in reversed(recent_rows)]
        spark_cycle = [round(float(r["cycle_time_ms"]) / 1000.0, 2) for r in reversed(recent_rows)]

        return {
            "machine_status": self.machine_status,
            "stage": self.stage,
            "safe_stop_pending": self.safe_stop_pending,
            "estop_active": self.estop_active,
            "active_box_uid": self.active_box_uid,
            "active_box_name": self.active_box_name,
            "boxes_entered": self.boxes_entered,
            "boxes_finished": self.boxes_finished,
            "throughput_per_hour": rate_per_hour,
            "oee_percent": oee_percent,
            "confidence_threshold": threshold,
            "sim_speed_multiplier": self.sim_speed_multiplier,
            "counters": {
                "total": total_n,
                "valid": valid_n,
                "expired": int(row["expired_count"] or 0) if row else 0,
                "review": int(row["review_count"] or 0) if row else 0,
                "pending_review": int(row["pending_review_count"] or 0) if row else 0,
                "avg_cycle_ms": round(avg_ms, 0),
            },
            "top_medicines": [dict(m) for m in top_meds],
            "sparklines": {
                "confidence": spark_conf,
                "cycle_sec": spark_cycle,
            },
            "recent_inspections": recent_list[:5],
            "recent_valid": recent_valid,
            "recent_expired": recent_expired,
            "hardware": self.hardware,
            "rpi5": _read_rpi_telemetry(now_iso),
            "last_inspection": self.last_inspection,
            "last_updated_at": now_iso,
        }

    async def execute_command(
        self,
        req: HardwareCommandRequest,
        *,
        actor_username: str,
        actor_role: str,
    ) -> dict[str, Any]:
        cmd = req.command
        now = _utc_now()
        before_state = f"status={self.machine_status}, stage={self.stage}, belt1={self.hardware['belt1']}, belt2={self.hardware['belt2']}"

        async with self._lock:
            if cmd == "TRIGGER_ESTOP":
                self.estop_active = True
                self.safe_stop_pending = False
                self.machine_status = "ESTOP_ERROR"
                self.stage = "IDLE"
                self.hardware["belt1"] = "STOP"
                self.hardware["belt2"] = "STOP"
                self.hardware["turntable_rotating"] = False
                self.hardware["pusher_servo"] = "IDLE"
                self._arduino.send_command("ESTOP")
                self._log_event(
                    "ESTOP_TRIGGERED",
                    "CRITICAL",
                    "ESTOP_CIRCUIT",
                    f"تم تفعيل زر الطوارئ E-Stop بواسطة {actor_username} — فصل فوري للمواتير والسيرفوهات.",
                    before_state,
                    "status=ESTOP_ERROR, all_motors=STOP",
                )
            elif cmd == "RESET_ESTOP":
                self.estop_active = False
                self.machine_status = "READY"
                self.stage = "IDLE"
                self._log_event(
                    "ESTOP_CLEARED",
                    "INFO",
                    "ESTOP_CIRCUIT",
                    f"تمت إعادة ضبط زر الطوارئ بواسطة {actor_username}.",
                    before_state,
                    "status=READY",
                )
            elif self.estop_active:
                raise ValueError("E-Stop is active. Reset E-Stop before issuing hardware commands.")
            elif cmd == "START_AUTO":
                self.safe_stop_pending = False
                self.machine_status = "RUNNING"
                self.hardware["cam_top_status"] = "ONLINE"
                self.hardware["cam_side_status"] = "ONLINE"
                self.hardware["lighting_status"] = "ON"
                self._log_event(
                    "LINE_STARTED",
                    "INFO",
                    "SYSTEM",
                    f"تم تشغيل خط الفرز التلقائي بواسطة {actor_username}.",
                    before_state,
                    "status=RUNNING",
                )
            elif cmd == "SAFE_STOP":
                if self.machine_status == "RUNNING" and self.stage != "IDLE":
                    self.safe_stop_pending = True
                    self.machine_status = "SAFE_STOPPING"
                    self._log_event(
                        "SAFE_STOP_REQUESTED",
                        "INFO",
                        "SYSTEM",
                        f"طلب إيقاف آمن بواسطة {actor_username} — سيتم إكمال فحص العلبة الحالية ثم التوقف.",
                        before_state,
                        "status=SAFE_STOPPING",
                    )
                else:
                    self.safe_stop_pending = False
                    self.machine_status = "STOPPED"
                    self.stage = "IDLE"
                    self.hardware["belt1"] = "STOP"
                    self.hardware["belt2"] = "STOP"
            elif cmd == "PAUSE_AUTO":
                self.safe_stop_pending = False
                self.machine_status = "STOPPED"
                self.stage = "IDLE"
                self.hardware["belt1"] = "STOP"
                self.hardware["belt2"] = "STOP"
                self.hardware["turntable_rotating"] = False
                self._log_event(
                    "LINE_STOPPED",
                    "INFO",
                    "SYSTEM",
                    f"تم إيقاف خط الفرز بواسطة {actor_username}.",
                    before_state,
                    "status=STOPPED",
                )
            elif cmd == "SET_MAINTENANCE":
                self.safe_stop_pending = False
                self.machine_status = "MAINTENANCE"
                self.stage = "IDLE"
                self.hardware["belt1"] = "STOP"
                self.hardware["belt2"] = "STOP"
            elif cmd in ("BELT1_FWD", "BELT1_REV", "BELT1_STOP"):
                self._ensure_manual_allowed()
                state = cmd.split("_")[1]
                self.hardware["belt1"] = state
                self.hardware["motors_last_seen_at"] = now
                self._arduino.send_command(cmd)
            elif cmd in ("BELT2_FWD", "BELT2_REV", "BELT2_STOP"):
                self._ensure_manual_allowed()
                state = cmd.split("_")[1]
                self.hardware["belt2"] = state
                self.hardware["motors_last_seen_at"] = now
                self._arduino.send_command(cmd)
            elif cmd == "PUSHER_TEST":
                self._ensure_manual_allowed()
                self.hardware["pusher_servo"] = "EXTENDED"
                self.hardware["motors_last_seen_at"] = now
                self._arduino.send_command("PUSHER_EXTEND")
            elif cmd == "TURNTABLE_STEP_90":
                self._ensure_manual_allowed()
                self.hardware["turntable_angle_deg"] = (self.hardware["turntable_angle_deg"] + 90) % 360
                self.hardware["motors_last_seen_at"] = now
                self._arduino.send_command("TURNTABLE_STEP:90")
            elif cmd == "TURNTABLE_HOME":
                self._ensure_manual_allowed()
                self.hardware["turntable_angle_deg"] = 0
                self.hardware["motors_last_seen_at"] = now
                self._arduino.send_command("TURNTABLE_HOME")
            elif cmd == "GATE_LEFT":
                self._ensure_manual_allowed()
                self.hardware["sort_gate"] = "LEFT"
                self.hardware["motors_last_seen_at"] = now
                self._arduino.send_command("GATE_LEFT")
            elif cmd == "GATE_RIGHT":
                self._ensure_manual_allowed()
                self.hardware["sort_gate"] = "RIGHT"
                self.hardware["motors_last_seen_at"] = now
                self._arduino.send_command("GATE_RIGHT")
            elif cmd == "SET_LIGHTING":
                pwm = int(max(0, min(100, req.value if req.value is not None else 85)))
                self.hardware["lighting_pwm"] = pwm
                self.hardware["lighting_status"] = "ON" if pwm > 0 else "OFF"
                self.hardware["lighting_last_seen_at"] = now
                self._arduino.send_command(f"LED_PWM:{pwm}")
                with get_db() as conn:
                    conn.execute(
                        "UPDATE system_config SET value = ?, updated_at = ?, updated_by = ? WHERE key = 'lighting_pwm'",
                        (str(pwm), now, actor_username),
                    )
            elif cmd == "SIM_INJECT_VALID":
                self._forced_queue.append("VALID")
                if self.machine_status in ("READY", "STOPPED"):
                    await self._run_single_cycle("VALID")
            elif cmd == "SIM_INJECT_EXPIRED":
                self._forced_queue.append("EXPIRED")
                if self.machine_status in ("READY", "STOPPED"):
                    await self._run_single_cycle("EXPIRED")
            elif cmd == "SIM_INJECT_LOW_CONF":
                self._forced_queue.append("LOW_CONF")
                if self.machine_status in ("READY", "STOPPED"):
                    await self._run_single_cycle("LOW_CONF")
            elif cmd == "SIM_INJECT_FAULT":
                self.machine_status = "ESTOP_ERROR"
                self.hardware["cam_side_status"] = "CAPTURE_TIMEOUT"
                self.hardware["belt1"] = "STOP"
                self.hardware["belt2"] = "STOP"
                self._log_event(
                    "CAMERA_CAPTURE_FAULT",
                    "CRITICAL",
                    "CAM_SIDE_IMX708",
                    "تعذر التقاط إطار الزاوية 180° من كاميرا RPi Camera Module 3 — تم إيقاف السير احترازياً.",
                    before_state,
                    "تم عزل السير وإصدار تنبيه صيانة — يتطلب فحص الكابل 22-pin ثم Reset.",
                )
            elif cmd == "SIM_SET_SPEED":
                val = float(req.value if req.value is not None else 1.0)
                self.sim_speed_multiplier = max(0.5, min(3.0, val))

            with get_db() as conn:
                conn.execute(
                    """
                    INSERT INTO audit_logs (actor_username, actor_role, action_type, target_type, target_id, summary, details_json, created_at)
                    VALUES (?, ?, 'HARDWARE_CMD', 'station', ?, ?, ?, ?)
                    """,
                    (
                        actor_username,
                        actor_role,
                        cmd,
                        f"تنفيذ أمر هاردوير: {cmd}",
                        json.dumps({"value": req.value}),
                        now,
                    ),
                )

        await self.broadcast_snapshot()
        return self.get_snapshot()

    def _ensure_manual_allowed(self) -> None:
        if self.machine_status in ("RUNNING", "SAFE_STOPPING"):
            raise ValueError("أوقف خط التشغيل التلقائي أو انتقل لوضع الصيانة قبل التحكم اليدوي.")

    def _log_event(
        self,
        event_type: str,
        severity: str,
        component: str,
        message: str,
        before_context: str,
        after_context: str,
    ) -> None:
        with get_db() as conn:
            conn.execute(
                """
                INSERT INTO hardware_events (
                    event_type, severity, component, message, before_context, after_context, payload_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, '{}', ?)
                """,
                (event_type, severity, component, message, before_context, after_context, _utc_now()),
            )

    async def _simulator_loop(self) -> None:
        while True:
            try:
                if self.machine_status == "RUNNING":
                    forced = self._forced_queue.pop(0) if self._forced_queue else None
                    await self._run_single_cycle(forced)
                    if self.safe_stop_pending:
                        self.safe_stop_pending = False
                        self.machine_status = "STOPPED"
                        self.stage = "IDLE"
                        self.hardware["belt1"] = "STOP"
                        self.hardware["belt2"] = "STOP"
                        self._log_event(
                            "SAFE_STOP_COMPLETED",
                            "INFO",
                            "SYSTEM",
                            "اكتمل فحص العلبة الحالية وتم تنفيذ الإيقاف الآمن بنجاح.",
                            "status=SAFE_STOPPING",
                            "status=STOPPED",
                        )
                        await self.broadcast_snapshot()
                    await asyncio.sleep(0.8 / self.sim_speed_multiplier)
                else:
                    # Heartbeat update for connected telemetry every 2.5s
                    await asyncio.sleep(2.5)
                    await self.broadcast_snapshot()
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                self._log_event(
                    "SIMULATOR_ERROR",
                    "WARNING",
                    "SIMULATOR",
                    f"خطأ في حلقة المحاكاة: {exc}",
                    f"stage={self.stage}",
                    "تمت استعادة الحلقة التلقائية",
                )
                await asyncio.sleep(2.0)

    async def _run_single_cycle(self, forced_outcome: str | None = None) -> None:
        delay = 0.45 / self.sim_speed_multiplier
        now = _utc_now()
        uid = f"PS-{datetime.now(UTC).strftime('%H%M%S')}-{uuid.uuid4().hex[:4].upper()}"

        with get_db() as conn:
            meds = conn.execute(
                "SELECT id, trade_name, generic_name, print_type FROM medicines"
            ).fetchall()
            threshold = float(get_config_value(conn, "confidence_threshold", "70.0"))
        med = random.choice(meds)

        # Stage 1: INFEED & IR DETECTION
        self.boxes_entered += 1
        self.active_box_uid = uid
        self.active_box_name = med["trade_name"]
        self.stage = "INFEED"
        self.hardware["belt1"] = "FWD"
        self.hardware["ir_infeed_triggered"] = True
        self.hardware["ir_infeed_last_seen_at"] = now
        self.hardware["pusher_servo"] = "EXTENDED"
        self.hardware["motors_last_seen_at"] = now
        await self.broadcast_snapshot()
        await asyncio.sleep(delay)

        # Stage 2: 360° ROTARY INSPECTION
        self.stage = "INSPECT_360"
        self.hardware["belt1"] = "STOP"
        self.hardware["ir_infeed_triggered"] = False
        self.hardware["pusher_servo"] = "IDLE"
        self.hardware["turntable_rotating"] = True
        for angle in (0, 90, 180, 270):
            if self.estop_active:
                return
            self.hardware["turntable_angle_deg"] = angle
            self.hardware["cam_top_last_seen_at"] = _utc_now()
            self.hardware["cam_side_last_seen_at"] = _utc_now()
            await self.broadcast_snapshot()
            await asyncio.sleep(delay * 0.55)
        self.hardware["turntable_rotating"] = False

        # Stage 3: AI OCR EXTRACTION (YOLOv8n + PaddleOCR)
        self.stage = "AI_OCR"
        await self.broadcast_snapshot()
        await asyncio.sleep(delay)

        outcome = forced_outcome or random.choices(
            ["VALID", "EXPIRED", "LOW_CONF"],
            weights=[0.66, 0.18, 0.16],
            k=1,
        )[0]
        today = date.today()
        best_angle = random.choice([0, 90, 180, 270])
        yolo_conf = round(random.uniform(93.0, 99.4), 1)
        batch_code = f"EG-{random.randint(2024, 2026)}-{random.randint(1000, 9999)}"
        supplier_name = random.choice(
            ["المتحدة للصيادلة", "ابن سينا فارما", "فارما أوفرسيز", "مالتي فارما"]
        )

        if outcome == "VALID":
            exp_date = today + timedelta(days=random.randint(45, 820))
            raw_ocr = f"EXP {exp_date.strftime('%m/%Y')}"
            ocr_conf = round(random.uniform(max(threshold + 8.0, 82.0), 99.1), 1)
            retry_count = 0
            failure_reason = None
        elif outcome == "EXPIRED":
            exp_date = today - timedelta(days=random.randint(30, 520))
            raw_ocr = f"EXP {exp_date.strftime('%m/%Y')}"
            ocr_conf = round(random.uniform(84.0, 96.5), 1)
            retry_count = random.choice([0, 0, 1])
            failure_reason = "EXPIRED_DATE"
        else:
            # Fail-Safe case <= 70%
            unreadable = random.random() < 0.35
            exp_date = None if unreadable else today + timedelta(days=random.randint(60, 400))
            raw_ocr = "EXP ??/202?" if unreadable else f"E?P {exp_date.strftime('%m')}/202?"
            ocr_conf = round(random.uniform(42.0, max(45.0, threshold - 1.5)), 1)
            retry_count = random.choice([1, 2])
            failure_reason = (
                "UNREADABLE_DATE"
                if unreadable
                else random.choice(["BLURRY_IMAGE", "LOW_CONFIDENCE", "NAME_MISMATCH"])
            )

        decision_preview, lane_preview, *_ = evaluate_pharmaceutical_decision(
            ocr_confidence=ocr_conf,
            parsed_expiry_date=exp_date.isoformat() if exp_date else None,
            confidence_threshold=threshold,
            requested_failure_reason=failure_reason,  # type: ignore[arg-type]
        )

        cycle_ms = int((delay * 4.5) * 1000) + random.randint(1100, 1850) + (retry_count * 380)
        top_img, side_img, top_roi, side_roi = render_inspection_frames(
            inspection_uid=uid,
            medicine_name=med["trade_name"],
            generic_name=med["generic_name"],
            raw_ocr_text=raw_ocr,
            batch_code=batch_code,
            print_type=med["print_type"],
            ocr_confidence=ocr_conf,
            yolo_confidence=yolo_conf,
            best_angle_deg=best_angle,
            decision=decision_preview,
        )

        angle_scores = {
            str(a): round(
                ocr_conf if a == best_angle else max(35.0, ocr_conf - random.uniform(5.0, 16.0)),
                1,
            )
            for a in (0, 90, 180, 270)
        }

        ingest = EdgeInspectionIngest(
            idempotency_key=uid,
            detected_name=med["trade_name"],
            raw_ocr_text=raw_ocr,
            parsed_expiry_date=exp_date.isoformat() if exp_date else None,
            print_type=med["print_type"],
            ocr_confidence=ocr_conf,
            yolo_confidence=yolo_conf,
            best_angle_deg=best_angle,
            retry_count=retry_count,
            failure_reason=failure_reason,  # type: ignore[arg-type]
            cycle_time_ms=cycle_ms,
            batch_code=batch_code,
            supplier_name=supplier_name,
            angle_scores=angle_scores,
        )

        with get_db() as conn:
            saved_out, _ = record_inspection(
                conn,
                ingest,
                source_mode="simulator",
                top_image_filename=top_img,
                side_image_filename=side_img,
                top_roi_filename=top_roi,
                side_roi_filename=side_roi,
            )

        # Stage 4: EXIT CONVEYOR 2 & SORTING GATE
        self.stage = "SORT_DECISION"
        self.hardware["belt2"] = "FWD"
        self.hardware["sort_gate"] = lane_preview
        self.hardware["ir_exit_triggered"] = True
        self.hardware["ir_exit_last_seen_at"] = _utc_now()
        self.hardware["motors_last_seen_at"] = _utc_now()
        self.last_inspection = saved_out.model_dump()
        self.boxes_finished += 1
        await self.broadcast_snapshot()
        await asyncio.sleep(delay)

        self.hardware["belt2"] = "STOP"
        self.hardware["ir_exit_triggered"] = False
        self.stage = "IDLE"
        self.active_box_uid = None
        self.active_box_name = None
        await self.broadcast_snapshot()


station_runtime = StationRuntimeManager()
