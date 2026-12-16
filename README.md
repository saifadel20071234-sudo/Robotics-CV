<div align="center">

# 🤖 PharmaSort (فارما سورت) v3.0
### Autonomous Pharmaceutical Inspection, Bilingual Edge AI & Conveyor Sorting System
*(محطة فحص وفرز الأدوية الذكية المستقلة — نظام السيور المزدوجة والمنصة الدوارة 360° والذكاء الاصطناعي)*

[![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.13-blue.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Compute](https://img.shields.io/badge/Edge%20Compute-Raspberry%20Pi%205%20(8GB)-C51A4A.svg?logo=raspberry-pi&logoColor=white)](https://www.raspberrypi.com/)
[![Controller](https://img.shields.io/badge/Firmware-Arduino%20Mega%202560%20%2B%20RAMPS%20v1.4-00979D.svg?logo=arduino&logoColor=white)](https://www.arduino.cc/)
[![AI Engine](https://img.shields.io/badge/AI-EfficientNet--B0%20ONNX%20%2B%20RapidOCR-orange.svg)](https://onnxruntime.ai/)
[![SCADA](https://img.shields.io/badge/Dashboard-FastAPI%20SCADA%20(Port%208005)-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Tests](https://img.shields.io/badge/Tests-52%2F52%20Passed%20%7C%20Ruff%200%20Errors-success.svg)](#)

<br/>

<img src="assets/pharmasort_v3_3d_studio.jpg" alt="PharmaSort v3.0 60x60x60cm 3D Studio Render" width="92%" style="border-radius: 12px; box-shadow: 0 8px 24px rgba(0,0,0,0.22);" />

<br/><br/>

**A 100% standalone (`Zero Human Intervention`), enclosed `60 × 60 × 60 cm` cyber-physical pharmaceutical sorting station powered by `Raspberry Pi 5 (8GB)` and `Arduino Mega 2560 (RAMPS v1.4)`. Using dual PVC conveyors, 3× `HC-SR04` ultrasonic sensors, 3× `MG996R` servos, a `360°` rotary inspection stage, `EfficientNet-B0 ONNX + Bilingual RapidOCR`, and a live Wi-Fi `FastAPI SCADA` dashboard, PharmaSort inspects Egyptian medicine cartons without barcodes and routes them into Valid or Expired/Review bins.**

</div>

---

## 📌 Executive Summary | نبذة عن المشروع

Most Egyptian pharmaceutical cartons lack standardized GS1 DataMatrix barcodes containing expiration dates—instead relying on faint dot-matrix, inkjet, or blind debossed stamps in Arabic and English.

**PharmaSort v3.0** solves this end-to-end as a **100% standalone edge unit**:
1. **6-Stage Automated Transport (`STATE_IDLE` → `EVT:SORT_DONE`):** Three `HC-SR04` ultrasonic sensors (`< 14 cm` with `DEBOUNCE_HITS = 2`) coordinate **Conveyor 1**, **Servo 1** (entry push), the **360° Rotary Turntable** (`800` steps per `90°` at `1/16` microstepping), **Servo 2** (exit push), **Conveyor 2**, and **Servo 3** (`Y-Chute` sorting gate).
2. **Parallel `360°` Dual-Camera Inspection (`StreamingBoxInspector`):** Captures 3-frame burst averages across `0°, 90°, 180°, 270°` (`SETTLE_AFTER_ROTATE_S = 0.50s`), applying specular glare suppression, `2.5×` bicubic upscaling, auto-crop/deskew, and `Scharr` debossed relief extraction.
3. **Bilingual Edge AI (`ONNX` + `RapidOCR`):** **`EfficientNet-B0` (`16.2 MB` ONNX)** classifies 44 Egyptian drug classes with Open-Set OCR fallback + `VisualPrototypeStore` for zero-retraining enrollment, while **`RapidOCR` (`PP-OCRv4` + `arabic_rec.onnx`)** extracts `Brand Name`, `Active Ingredient`, `Dosage`, `EXP/MFG`, `Batch/LOT`, and `Price`.
4. **Pharmaceutical Fail-Safe (`≤ 70.0%` Rule):** Any expired, recalled, or low-confidence (`≤ 70.0%`) carton is strictly routed **Right (`Expired / Review`)**; verified valid cartons route **Left (`Valid`)**.
5. **Live Wi-Fi `FastAPI SCADA` Dashboard:** Runs on port `8005` with `SQLite`, Arabic SCADA UI, live camera scanner widget, and real-time `POST /api/v1/edge/inspections` telemetry from the Raspberry Pi 5 (`systemd` auto-start).

---

## 🗂️ System Architecture & Repository Map

| Layer | Path | Role |
| :--- | :--- | :--- |
| **Arduino Firmware** | `firmware/pharmasort_mega_ramps14/pharmasort_mega_ramps14.ino` | Full mechanical control (2× DC Belts via `L298N`, `E0` `DRV8825` Turntable, 3× Servos, 3× Ultrasonic) |
| **RPi 5 Controller** | `pharmasort_pi_controller.py` | Main orchestrator on Raspberry Pi 5 (dual cameras, parallel inspection, `115200 baud` serial, Wi-Fi `POST`) |
| **Edge AI Engine** | `src/pharmasort_ai/` | `EfficientNet-B0` ONNX + `RapidOCR` (AR/EN) + `VisualPrototypeStore` + Date/Price/Batch parser + Fail-Safe |
| **Vision & Camera** | `src/pharmasort_cam/preprocessor.py` | `average_burst_frames`, `suppress_specular_glare`, `auto_crop_and_deskew_carton`, `compute_scharr_debossed_relief` |
| **Models & Artifacts** | `artifacts/` | `drug_classifier.onnx`, `ocr_arabic/arabic_rec.onnx`, `class_index.json`, `reference_batch_db.json` |
| **SCADA Dashboard** | `dashboard/` | `FastAPI` (`:8005`) + `SQLite` + Arabic SCADA UI + live camera widget (`ai-scanner-widget.js`) |

---

## 📚 Complete Documentation & Visual Blueprints

* 🧠 **[Complete Master Knowledge Base (Arabic)](docs/PHARMASORT_COMPLETE_MASTER_KNOWLEDGE_BASE.md)** — Full hardware pinout, 6-stage state machine, serial protocol, AI/OCR pipeline, SCADA APIs, RPi 5 `systemd` deployment & verified test evidence.
* 🚀 **[New Chat Master Context](docs/PHARMASORT_NEW_CHAT_CONTEXT.md)** — Ready-to-use context handoff for starting new development/AI chats.
* 📘 **[Master Technical Spec v3.0 (MD)](docs/PHARMASORT_MASTER_SPEC_V3.md)** | **[Printable PDF](docs/PharmaSort_Master_Spec_V3.pdf)**
* 📊 **[Project Presentation Deck (PPTX)](docs/PharmaSort_Presentation_V3.pptx)** — 8-slide 16:9 presentation (`2.93 MB`).
* 💰 **[Detailed Budget & BOM (PDF)](docs/PharmaSort_Budget_BOM_V3.pdf)** — Real Egyptian market & Ampere Electronics BOM.
* 🤖 **Sub-Team Handoffs:** [AI Model Training Handoff](docs/AI_MODEL_TRAINING_HANDOFF.md) | [Section 6 Camera & Preprocessing Handoff](docs/SEC6_CAMERA_PREPROCESSING_HANDOFF.md)
* 📐 **Engineering Diagrams:**
  * [3D Isometric System Blueprint](assets/pharmasort_conveyor_blueprint.png)
  * [Conveyor Internal Cutaway](assets/conveyor_internal_mechanism.png)
  * [Y-Chute Sorting Diverter Gate](assets/sorting_diverter_mechanism.png)

---

## 🔌 Hardware Pinout (`Arduino Mega 2560 + RAMPS v1.4`)

| Component | RAMPS Header / Driver | Pins | Operational Config |
| :--- | :--- | :--- | :--- |
| **Belt 1 DC Motor** | `L298N` | `ENA=D11, IN1=D53, IN2=D51, ENB=D6` | `PWM = 200`, `12s` safety timeout |
| **Belt 2 DC Motor** | `L298N` | `ENA=D5, IN1=D47, IN2=D49, ENB=D4` | `PWM = 200`, `4.5s` exit run |
| **360° Turntable** | `Stepper E0 (DRV8825)` | `STEP=26, DIR=28, EN=24` | `800` steps/`90°` (`1/16`), smooth ramp |
| **Servo 1 (Entry Push)** | `AUX-4` | `D16` | Home `90°` → Push `135°` (`700ms`) → `90°` |
| **Servo 2 (Exit Push)** | `AUX-4` | `D17` | Home `90°` → Push `135°` (`700ms`) → `90°` |
| **Servo 3 (Sort Gate)** | `AUX-4` | `D23` | `90°` → `45°` Left (Valid) / `135°` Right (Expired/Review) |
| **Ultrasonic 1 (`US1`)** | `X-MIN / X-MAX` | `TRIG=D3, ECHO=D2` | Belt 1 entry (`< 14 cm`, 2 hits debounce) |
| **Ultrasonic 2 (`US2`)** | `Y-MIN / Y-MAX` | `TRIG=D14, ECHO=D15` | Belt 1 end before turntable (`< 14 cm`) |
| **Ultrasonic 3 (`US3`)** | `Z-MIN / Z-MAX` | `TRIG=D18, ECHO=D19` | Belt 2 entry after turntable (`< 14 cm`) |

*(External `5V–6V` Buck powers Servos with common `GND`; `D9` LED control is disabled per operational requirements).*

---

## ✅ Verified Evidence & Deployment

* **Unit & Integration Tests:** `52 / 52 Passed` (`40` in `tests/` + `12` in `dashboard/backend/tests/`).
* **Code Quality:** `ruff check` → `0 Errors` across the entire repository.
* **Edge Hardware (`4loop` — RPi 5 `aarch64` / `systemd`):** `pharmasort.service` auto-starts on boot, connects to `/dev/ttyACM0` (`115200 baud`), executes `EfficientNet-B0 + RapidOCR` locally (`EXIT CODE: 0 | LOAD MS=35 | Brufen | EXP=2029-07-31 | VALID | 82.5%`), and streams live `HTTP 201 Created` inspections over Wi-Fi to the SCADA dashboard.

---

## 👥 Supervision, Leadership & Team (21 Members)

* **Academic Supervisor:** **Dr. / Eng. Tamer**
* **Overall Team Leader:** **Saif Adel**
* **Sub-Team Leaders:** **Karim** (Conveyors + AI/OCR), **Reda** (Detection/Push/Sorting + Camera/Preprocessing), **Ziad** (Turntable/Camera Mounts + SCADA Dashboard), **Amir** (Electronics/Power + Arduino Firmware & RPi 5 Setup), and **Ziad** (Team Lead).

---

## 📄 License

Distributed under the **MIT License**.
