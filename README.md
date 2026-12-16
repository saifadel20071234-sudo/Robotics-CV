# PharmaSort v3.0 — Autonomous Egyptian Medicine Inspection & Sorting System

An end-to-end autonomous mechatronics, computer vision, and bilingual OCR system that inspects Egyptian medicine cartons in 360°, verifies expiry dates, enforces a strict `≤ 70%` fail-safe medical safety rule, mechanically sorts valid vs. expired/review boxes, and streams live results over Wi-Fi to a full-stack SCADA Web Dashboard.

> **Full Arabic Master Documentation:** See [docs/PHARMASORT_PROJECT_SUMMARY.md](docs/PHARMASORT_PROJECT_SUMMARY.md) for the complete motion mechanism, wiring tables, and deployment guide.

---

## System Architecture

```mermaid
flowchart LR
    A["Medicine Carton on Belt 1"] --> B["US1 < 14cm → Motor 1 ON"]
    B --> C["US2 < 14cm → Motor 1 STOP + Servo 1 (90→135→90)"]
    C --> D["Arduino → BOX_READY → RPi 5"]
    D --> E["360° Stepper Turntable (90°×4) + Dual USB Webcams"]
    E --> F["Overlapped Streaming AI (ONNX + RapidOCR AR/EN + OpenCV)"]
    F --> G{"Fail-Safe Decision\n(OCR Conf > 70%)"}
    G -- "VALID (> 70%)" --> H["Cmd 'V' → Servo 3 Left (45°)"]
    G -- "EXPIRED / REVIEW (≤ 70%)" --> I["Cmd 'E'/'R' → Servo 3 Right (135°)"]
    H & I --> J["PUSH_EXIT → Servo 2 (90→135→90) → US3 → Motor 2"]
    J --> K["Live Wi-Fi Push → FastAPI SCADA Dashboard (HTTP 201)"]
```

---

## Repository Structure

```text
.
├── README.md                                  # Project overview & quick start
├── pharmasort_pi_controller.py                # Raspberry Pi 5 autonomous hardware + AI controller
├── pyproject.toml                             # Python packaging, Ruff & Pytest configuration
├── requirements_rpi5.txt                      # Raspberry Pi 5 production runtime dependencies
├── requirements_windows.txt                   # Windows development & dashboard dependencies
├── docs/
│   ├── PHARMASORT_PROJECT_SUMMARY.md          # Complete Arabic technical & defense summary
│   └── SEC6_CAMERA_PREPROCESSING_HANDOFF.md   # Camera & OpenCV preprocessing specification
├── firmware/
│   └── pharmasort_mega_ramps14/
│       └── pharmasort_mega_ramps14.ino        # Arduino Mega 2560 + RAMPS v1.4 motion firmware
├── src/
│   ├── pharmasort_ai/                         # EfficientNet-B0 ONNX, Bilingual RapidOCR, Fail-Safe Engine, Dashboard Client
│   └── pharmasort_cam/                        # OpenCV glare suppression, deskew, Scharr relief, burst averaging, USB backends
├── artifacts/
│   ├── drug_classifier.onnx                   # Quantized/exported EfficientNet-B0 classifier (44 classes)
│   ├── class_index.json                       # 44 Egyptian medicine class definitions
│   ├── reference_batch_db.json                # Reference drug & batch catalog
│   └── ocr_arabic/                            # Arabic PP-OCRv3 ONNX model & dictionary
├── dashboard/
│   ├── backend/                               # FastAPI SCADA API + Embedded AI endpoints + SQLite DB
│   ├── frontend/                              # React + TypeScript SCADA UI + Live AI Webcam Scanner
│   ├── data/                                  # Clean sample captures & SQLite database
│   └── start_pharmasort.bat                   # One-click Windows Dashboard launcher
├── integration_examples/                      # Reference Arduino & Dashboard integration bridge
└── tests/                                     # Unit & integration test suite (52 tests)
```

---

## Key Features

- **Full Mechatronic Motion Control (Arduino Mega 2560 + RAMPS v1.4):**
  - `3× HC-SR04` Ultrasonic sensors (`< 14 cm` trigger with 2-hit debounce) on `X/Y/Z` endstop headers.
  - `2× DC Conveyor Motors` via `L298N` (`D11/D53/D51` and `D5/D47/D49`).
  - `1× 360° Stepper Turntable` on RAMPS `E0` (`STEP=26, DIR=28, EN=24`, smooth acceleration ramp).
  - `3× Servos` on `AUX-4` (`D16`, `D17`, `D23`) with auto-return to `90°` center and live serial calibration (`S1:`, `S2:`, `S3:`).
- **Overlapped Edge AI & Bilingual OCR (Raspberry Pi 5):**
  - `EfficientNet-B0 (ONNX)` + `RapidOCR (PP-OCRv4 + Arabic PP-OCRv3 ONNX)` + `RapidFuzz`.
  - Structured box-geometry extraction separating **Brand Name**, **Active Ingredient**, and **Dosage/Strength**.
  - Parses `EXP`, `MFG`/`MAN`, compact `MMYYYY`, `Batch/LOT`, and Egyptian prices (`PT` / `LE`), plus near-expiry & recalled-batch alerts.
  - **Fail-Safe Safety Rule:** Any expiry OCR confidence `≤ 70.0%` automatically routes to `MANUAL_REVIEW` (`RIGHT` bin).
  - **Budget USB Webcam OpenCV Pipeline:** 3-frame burst noise averaging, `2.5×` upscaling, specular glare suppression, auto-crop/deskew, and Scharr debossed relief enhancement.
  - **Zero-Retrain Visual Prototypes:** Enroll new medicine cartons directly from the Dashboard without retraining.
- **Full-Stack SCADA Web Dashboard (`FastAPI` + `React`):**
  - Live edge ingestion over Wi-Fi (`POST /api/v1/edge/inspections`), pharmacist review queue, live USB webcam scanner, and analytics.

---

## Quick Start

### 1. Run the SCADA Dashboard (Windows / Laptop)
```powershell
cd dashboard\backend
.\.venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8005
```
Open `http://127.0.0.1:8005` in your browser.

### 2. Flash Arduino Mega 2560 Firmware
Open `firmware/pharmasort_mega_ramps14/pharmasort_mega_ramps14.ino` in Arduino IDE → select **Arduino Mega 2560** → **Upload** (`115200 baud`).

### 3. Run Autonomous Controller on Raspberry Pi 5
```bash
python3 -m venv --system-site-packages .venv
.venv/bin/pip install -r requirements_rpi5.txt
python3 pharmasort_pi_controller.py --dashboard-url http://<LAPTOP-IP>:8005 --edge-api-key pharmasort-local-edge-key
```
Utility test flags:
- `--ping` — Verify Arduino serial link (`PING → PONG`)
- `--cams` — Test dual USB webcams and save sample frames

### 4. Run Automated Tests & Linter
```powershell
pytest
ruff check .
```
