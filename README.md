<div align="center">

# 💊 PharmaSort v3.0
### Autonomous Egyptian Medicine Inspection, Bilingual OCR & Smart Sorting Machine

[![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.13-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Raspberry Pi 5](https://img.shields.io/badge/Edge-Raspberry%20Pi%205-A22846?style=for-the-badge&logo=raspberrypi&logoColor=white)](https://www.raspberrypi.com/)
[![Arduino Mega](https://img.shields.io/badge/MCU-Arduino%20Mega%202560-00979D?style=for-the-badge&logo=arduino&logoColor=white)](https://www.arduino.cc/)
[![ONNX Runtime](https://img.shields.io/badge/AI-ONNX%20Runtime-005CED?style=for-the-badge&logo=onnx&logoColor=white)](https://onnxruntime.ai/)
[![OpenCV](https://img.shields.io/badge/Vision-OpenCV-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)](https://opencv.org/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/Frontend-React%20%2B%20TS-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![Tests](https://img.shields.io/badge/Tests-52%2F52%20Passing-22C55E?style=for-the-badge&logo=pytest&logoColor=white)](tests/)

<br/>

<img src="assets/pharmasort_v3_real_machine.jpg" alt="PharmaSort v3.0 Real Physical Machine" width="90%" />

<p>
  <strong>Zero-Human-Intervention Pharmaceutical Sorting</strong> · 360° Turntable Vision · Bilingual Arabic/English OCR · Strict <code>≤ 70%</code> Medical Fail-Safe · Real-Time Wi-Fi SCADA Dashboard
</p>

[📋 **00_PROJECT_DETAILS (Full English Dossier)**](00_PROJECT_DETAILS/README.md) · [📖 Arabic Research (PDF)](research/PharmaSort_v3_Arabic_Research.pdf) · [📝 Research (Word)](research/PharmaSort_v3_Arabic_Research.docx) · [👥 Team Showcase](team/README.md) · [💰 Budget & BOM](budget/README.md) · [🧊 3D Simulator](simulation_3d/index.html) · [🖨️ 3D-Print STLs](cad_3d_print/README.md) · [📋 Arabic Summary](docs/PHARMASORT_PROJECT_SUMMARY.md)

</div>

---

## 🎯 Overview

**PharmaSort v3.0** is a fully autonomous standalone mechatronic and AI-powered sorting machine built for Egyptian pharmacies and pharmaceutical warehouses. It eliminates manual expiry-date inspection by combining:

- **Dual-Conveyor + 360° Stepper Turntable Mechatronics** controlled by **Arduino Mega 2560 + RAMPS v1.4**.
- **Overlapped Edge AI & Bilingual OCR** running locally on **Raspberry Pi 5** (`EfficientNet-B0 ONNX` + `RapidOCR` Arabic/English + `OpenCV` glare/deskew/debossed-relief preprocessing).
- **Strict Medical Fail-Safe Gate:** Any expiry reading with OCR confidence **`≤ 70.0%`** or unreadable date is **never** passed as valid—it is automatically diverted to the **`MANUAL_REVIEW`** chute.
- **Live Wi-Fi SCADA Web Dashboard** (`FastAPI` + `React` + `SQLite`) for real-time telemetry, pharmacist review overrides, analytics, and zero-retrain visual enrollment of new medicines.

---

## 📊 Key Engineering Highlights

| Capability | Specification |
| :--- | :--- |
| **Medicine Classification** | `EfficientNet-B0 (ONNX)` trained on **44 Egyptian medicine classes** + Open-Set OCR fallback + Zero-Retrain Visual Prototypes |
| **Bilingual OCR Engine** | `RapidOCR` (`PP-OCRv4` + Arabic `PP-OCRv3 ONNX`) with RTL Arabic digit fixing & structured Brand / Active Ingredient / Dosage separation |
| **Date, Batch & Price Parsing** | `EXP`, `MFG`/`MAN`, compact `MMYYYY`, `Batch`/`LOT`, Egyptian prices (`7800PT` → `78.0 EGP`, `75 LE`), near-expiry & recall alerts |
| **Budget USB Webcam Vision** | 3-frame burst noise averaging, `2.5×` bicubic upscaling, specular glare suppression, auto-crop/deskew, Scharr debossed relief |
| **Parallel Overlapped Pipeline** | `StreamingBoxInspector` processes each face (`0°/90°/180°/270°`) in background threads **while** the stepper rotates to the next angle |
| **Medical Fail-Safe Threshold** | `OCR Confidence ≤ 70.0%` → Mandatory `MANUAL_REVIEW` (`ROUTE_REVIEW_BIN` → Right chute) |
| **Plug & Play Edge Deployment** | Auto-starts on power-up via `systemd` (`pharmasort.service`), auto-retries USB serial, streams live `HTTP 201` payloads over Wi-Fi |

---

## 🏗️ Mechanical Design & Blueprints

| 3D Conveyor & Inspection Blueprint | Internal Mechanism Cutaway | Y-Chute Sorting Diverter |
| :---: | :---: | :---: |
| <img src="assets/pharmasort_conveyor_blueprint.png" alt="Conveyor Blueprint" width="100%" /> | <img src="assets/conveyor_internal_mechanism.png" alt="Internal Mechanism" width="100%" /> | <img src="assets/sorting_diverter_mechanism.png" alt="Sorting Diverter" width="100%" /> |

---

## ⚡ End-to-End System Architecture

```mermaid
flowchart LR
    A["📦 Carton on Belt 1"] --> B["US1 (< 14cm)\nMotor 1 ON"]
    B --> C["US2 (< 14cm)\nMotor 1 STOP\nServo 1: 90°→135°→90°"]
    C --> D["Mega → BOX_READY → RPi 5"]
    D --> E["360° Stepper Turntable\n(90°×4, 0.50s settle)\nDual USB Webcams"]
    E --> F["StreamingBoxInspector\nONNX + RapidOCR AR/EN\n+ OpenCV (Overlapped)"]
    F --> G{"Fail-Safe Gate\n(OCR Conf > 70%?)"}
    G -- "VALID (> 70%)" --> H["Cmd 'V'\nServo 3 Left (45°)"]
    G -- "EXPIRED / REVIEW (≤ 70%)" --> I["Cmd 'E' / 'R'\nServo 3 Right (135°)"]
    H & I --> J["PUSH_EXIT → Servo 2 (90°→135°→90°)\nUS3 (< 14cm) → Motor 2 (4.5s)\nServo 3 Return (+1.0s delay)"]
    J --> K["📡 Wi-Fi POST /api/v1/edge/inspections\nSCADA Dashboard (HTTP 201 Live)"]
```

---

## ⚙️ Autonomous 6-Stage Motion Mechanism

1. **Idle (`STATE_IDLE`):** All motors off; all 3 servos upright at **`90°`** center; 3× `HC-SR04` ultrasonics armed (`< 14 cm`, 2-hit debounce).
2. **Entry Conveyor (`STATE_BELT1_RUNNING`):** `US1` detects carton → **Motor 1** (`L298N`) conveys carton toward the turntable (12s safety timeout).
3. **Turntable Transfer:** `US2` detects arrival → **Motor 1** stops → **Servo 1 (`D16`)** pushes (`90° → 135°`, holds `700ms`, auto-returns to `90°`) → Arduino sends `BOX_READY`.
4. **360° Overlapped Inspection (`STATE_INSPECTING_360`):**
   - At `0°`, top & side USB webcams capture a 3-frame averaged burst and submit immediately to `StreamingBoxInspector` in the background.
   - RPi 5 steps `ROTATE:90` → `180` → `270` (`800` steps/90° with smooth acceleration ramp, `0.50s` settle per angle), overlapping AI inference with mechanical rotation.
5. **Gate Pre-Positioning & Exit Sorting (`STATE_WAIT_US3` → `STATE_BELT2_RUNNING`):**
   - After `1.0s` post-360° settle, RPi 5 positions **Servo 3 (`D23`)** **first**: **`V`** (Valid → Left `45°`) or **`E`/`R`** (Expired/Review → Right `135°`).
   - RPi 5 sends `PUSH_EXIT` → **Servo 2 (`D17`)** pushes (`90° → 135° → 90°`) → `US3` triggers **Motor 2** (`4.5s`) → `+1.0s` extra clearance delay → Servo 3 returns to `90°` → Arduino emits `EVT:SORT_DONE`.
6. **Live Wi-Fi Telemetry:** In parallel with Conveyor 2 exit, RPi 5 pushes the structured inspection record and thumbnails via `POST /api/v1/edge/inspections` to the SCADA Dashboard.

---

## 🔌 Hardware Pinout (Arduino Mega 2560 + RAMPS v1.4)

| Subsystem | Driver / Header | Arduino Mega Pins | Parameters |
| :--- | :--- | :--- | :--- |
| **Conveyor Motor 1** | `L298N` | `ENA=D11`, `IN1=D53`, `IN2=D51`, `ENB=D6` | `PWM = 200`, `12s` safety timeout |
| **Conveyor Motor 2** | `L298N` | `ENA=D5`, `IN1=D47`, `IN2=D49`, `ENB=D4` | `PWM = 200`, `4.5s` sort run |
| **360° Turntable Stepper** | RAMPS **`E0`** (`DRV8825`) | `STEP=26`, `DIR=28`, `EN=24` | `800` steps/90° (`1/16`), smooth ramp *(set `TURNTABLE_USE_E0=false` for `Z`)* |
| **Servo 1 (Push In)** | `AUX-4` Signal | `D16` | `90° → 135° → 90°` (`700ms` hold) |
| **Servo 2 (Push Exit)** | `AUX-4` Signal | `D17` | `90° → 135° → 90°` (`700ms` hold) |
| **Servo 3 (Y-Gate)** | `AUX-4` Signal | `D23` | `90°` Center · `45°` Left (Valid) · `135°` Right (Expired/Review) |
| **Ultrasonic 1 (`US1`)** | `X-MIN` / `X-MAX` | `TRIG=D3`, `ECHO=D2` | Belt 1 entry (`< 14 cm`) |
| **Ultrasonic 2 (`US2`)** | `Y-MIN` / `Y-MAX` | `TRIG=D14`, `ECHO=D15` | Belt 1 end / pre-turntable (`< 14 cm`) |
| **Ultrasonic 3 (`US3`)** | `Z-MIN` / `Z-MAX` | `TRIG=D18`, `ECHO=D19` | Belt 2 entry (`< 14 cm`) |

> **Serial Protocol (`115200 baud`):** Supports `PING`/`PONG`, `BOX_READY`, `ROTATE:90`, `ROTATE_DONE`, `V`/`E`/`R`, `PUSH_EXIT`, `EVT:SORT_DONE`, `STOP`/`RESUME`, `STATUS`, plus live servo angle calibration (`S1:<deg>`, `S2:<deg>`, `S3:<deg>`).

---

## 📁 Repository Structure

```text
Robotics-CV/
├── README.md                                  # Project showcase & quick-start guide
├── pharmasort_pi_controller.py                # Raspberry Pi 5 autonomous hardware + AI controller
├── pyproject.toml                             # Packaging, Ruff linter & Pytest config
├── requirements_rpi5.txt                      # Raspberry Pi 5 runtime dependencies
├── requirements_windows.txt                   # Windows dev & dashboard dependencies
├── firmware/
│   └── pharmasort_mega_ramps14/
│       └── pharmasort_mega_ramps14.ino        # Arduino Mega 2560 + RAMPS v1.4 firmware
├── src/
│   ├── pharmasort_ai/                         # ONNX classifier, bilingual OCR, date/batch/price parser, dashboard client
│   └── pharmasort_cam/                        # OpenCV glare/deskew/Scharr relief, burst averaging, USB webcam backends
├── artifacts/
│   ├── drug_classifier.onnx                   # EfficientNet-B0 ONNX model (44 classes)
│   ├── class_index.json                       # Egyptian medicine catalog definitions
│   ├── reference_batch_db.json                # Batch & reference registry
│   └── ocr_arabic/                            # Arabic PP-OCRv3 ONNX model & dictionary
├── dashboard/
│   ├── backend/                               # FastAPI SCADA API + Embedded AI endpoints + SQLite DB
│   ├── frontend/                              # React + TypeScript SCADA UI + Live AI Scanner widget
│   └── start_pharmasort.bat                   # One-click Windows launcher
├── docs/                                      # Master Arabic summary, V3 PDF specs, BOM, presentation
├── assets/                                    # 3D studio renders, mechanical blueprints & diagrams
├── integration_examples/                      # Hardware & dashboard bridge reference scripts
└── tests/                                     # 52 automated unit & API integration tests
```

---

## 🚀 Quick Start

### 1. Launch the SCADA Web Dashboard (Laptop / Server)
```powershell
cd dashboard\backend
.\.venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8005
```
Open **`http://127.0.0.1:8005`** in your browser *(allow inbound TCP `8005` in Windows Firewall for live Wi-Fi telemetry from the Raspberry Pi 5)*.

### 2. Upload Firmware to Arduino Mega 2560
Open [`firmware/pharmasort_mega_ramps14/pharmasort_mega_ramps14.ino`](firmware/pharmasort_mega_ramps14/pharmasort_mega_ramps14.ino) in Arduino IDE → select **Arduino Mega 2560** → **Upload**.

### 3. Run on Raspberry Pi 5 (Manual or Auto-Start)
```bash
python3 -m venv --system-site-packages .venv
.venv/bin/pip install -r requirements_rpi5.txt

# Verify Arduino link & dual USB webcams:
.venv/bin/python pharmasort_pi_controller.py --ping
.venv/bin/python pharmasort_pi_controller.py --cams

# Start full autonomous inspection + Wi-Fi Dashboard streaming:
.venv/bin/python pharmasort_pi_controller.py \
  --dashboard-url http://<LAPTOP-IP>:8005 \
  --edge-api-key pharmasort-local-edge-key
```

### 4. Run Test Suite & Linter
```powershell
pytest tests dashboard/backend/tests
ruff check src tests pharmasort_pi_controller.py dashboard/backend/app
```

---

## ✅ Verification Status

- **Automated Test Suite:** `52 / 52` passing (`40` core AI/OCR/OpenCV tests + `12` FastAPI SCADA backend tests)
- **Code Quality (`ruff`):** `0` lint errors across the entire codebase
- **On-Device Raspberry Pi 5 E2E Inference:** Verified real ARM64 ONNX + Bilingual RapidOCR execution (`LOAD_MS=35`, `ROUTE_VALID_BIN`)
- **Live Wi-Fi Edge-to-Dashboard Telemetry:** Verified `POST /api/v1/edge/inspections` → `HTTP 201 Created` (`hardware_edge`)

---

<div align="center">
  <sub>Built with ❤️ by the <strong>PharmaSort / 4-LOOP Robotics & Computer Vision Team</strong></sub>
</div>
