"""Hardware Abstraction Layer & Team 4 Arduino Mega 2560 USB Serial Contract."""

from __future__ import annotations

import logging
from typing import Protocol

from app.core.config import settings

logger = logging.getLogger(__name__)

# Documented Serial Protocol between Raspberry Pi 5 (Team 3/4) and Arduino Mega 2560 (Team 4)
ARDUINO_SERIAL_PROTOCOL = {
    "baud_rate": 115200,
    "line_ending": "\\n",
    "outbound_commands": {
        "BELT1_FWD": "Run Conveyor Belt 1 forward",
        "BELT1_REV": "Run Conveyor Belt 1 reverse",
        "BELT1_STOP": "Stop Conveyor Belt 1",
        "BELT2_FWD": "Run Conveyor Belt 2 forward",
        "BELT2_REV": "Run Conveyor Belt 2 reverse",
        "BELT2_STOP": "Stop Conveyor Belt 2",
        "PUSHER_EXTEND": "Actuate Servo 1 (~200°) to push box onto 360° turntable",
        "PUSH_EXIT": "Actuate Servo 2 (~180°) after 360° + 1s settle to push box to Conveyor 2",
        "TURNTABLE_STEP:90": "Rotate 360° turntable by +90 degrees (overlapped per-angle AI)",
        "TURNTABLE_HOME": "Return turntable to 0° home index",
        "GATE_LEFT": "Set Servo 3 (Y-Chute) to LEFT — Valid / Not Expired (also 'V')",
        "GATE_RIGHT": "Set Servo 3 (Y-Chute) to RIGHT — Expired / Review (also 'E' / 'R')",
        "LED_PWM:<0-100>": "Set inspection ring LED illumination duty cycle",
        "ESTOP": "Immediate firmware motor & servo cutoff",
    },
    "inbound_events": [
        "EVT:US1_DETECTED (<14cm -> Conveyor 1 ON)",
        "EVT:US2_DETECTED (<14cm -> Conveyor 1 STOP + Servo 1)",
        "EVT:US3_DETECTED (<14cm -> Conveyor 2 ON)",
        "EVT:START_INSPECT",
        "EVT:PUSHER_DONE",
        "EVT:TURNTABLE_AT:<deg>",
        "EVT:ESTOP_PRESSED",
        "EVT:ESTOP_CLEARED",
        "EVT:HEARTBEAT",
    ],
}


class HardwareBridge(Protocol):
    """Interface implemented by both the Live Simulator and Physical Arduino Serial Bridge."""

    def send_command(self, command: str) -> bool:
        ...

    def is_connected(self) -> bool:
        ...


class SerialArduinoBridge:
    """
    USB Serial bridge to Team 4's Arduino Mega 2560.
    Falls back cleanly when running off-hardware (e.g., laptop development or simulator mode).
    """

    def __init__(self, port: str | None = None, baud_rate: int | None = None) -> None:
        self.port = port or settings.arduino_serial_port
        self.baud_rate = baud_rate or settings.arduino_baud_rate
        self._serial = None

    def connect(self) -> bool:
        try:
            import serial  # type: ignore import-untyped

            self._serial = serial.Serial(self.port, self.baud_rate, timeout=1.0)
            logger.info("Connected to Arduino Mega 2560 at %s", self.port)
            return True
        except Exception as exc:
            logger.warning("Arduino serial unavailable (%s): %s", self.port, exc)
            self._serial = None
            return False

    def is_connected(self) -> bool:
        return bool(self._serial and getattr(self._serial, "is_open", False))

    def send_command(self, command: str) -> bool:
        if not self.is_connected():
            return False
        try:
            assert self._serial is not None
            self._serial.write(f"{command.strip()}\n".encode("ascii"))
            return True
        except Exception as exc:
            logger.error("Failed to send Arduino command '%s': %s", command, exc)
            return False
