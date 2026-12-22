<div align="center">

# 📋 PharmaSort v3.0 — Complete Project Details & Engineering Dossier

[![University](https://img.shields.io/badge/Kafrelsheikh%20National%20University-Faculty%20of%20AI-0F766E?style=for-the-badge)](../team/README.md)
[![Year](https://img.shields.io/badge/Academic%20Year-2026-0F172A?style=for-the-badge)](../research/PharmaSort_v3_Arabic_Research.pdf)
[![Budget](https://img.shields.io/badge/Total%20Budget-25%2C774.62%20EGP-F59E0B?style=for-the-badge)](../budget/README.md)
[![Tests](https://img.shields.io/badge/Pytest-52%2F52%20Passing-22C55E?style=for-the-badge)](../tests/)
[![RPi5](https://img.shields.io/badge/Raspberry%20Pi%205-Auto--Start%20Verified-A22846?style=for-the-badge)](../pharmasort_pi_controller.py)

<img src="../assets/pharmasort_v3_real_machine.jpg" alt="PharmaSort v3.0 Real Physical Machine" width="85%" />

</div>

---

## 1. Academic Identity & Supervision

| Field | Details |
| :--- | :--- |
| **Project Title** | **PharmaSort v3.0** — Autonomous Egyptian Medicine Inspection & Smart Sorting System |
| **University** | **Kafrelsheikh National University** (جامعة كفر الشيخ الأهلية) |
| **Faculty & Department** | **Faculty of Artificial Intelligence — AI Department** (كلية الذكاء الاصطناعي — قسم AI) |
| **Academic Year** | **2026** |
| **Course Professor & Dean** | **Prof. Dr. Tamer Medhat** — Dean of the Faculty of AI & Course Professor (Project Requester) |
| **Project Supervisor** | **Eng. Abdelraouf** — Teaching Assistant & Executive Supervisor |
| **Team Name** | **4-LOOP Team** (21 Students: 1 Project Head + 1 Deputy + 4 Sub-Team Leaders + 15 Members) |

> 👥 **Full Team Photo Directory:** See [team/README.md](../team/README.md) or open [team/index.html](../team/index.html).

### Team Roster
- **Leadership:** **Saif El-Islam Adel** *(Project Head & Overall Team Leader)* · **Ziad Asaad** *(Deputy Project Head)*
- **Sub-Team Leaders:** **Kareem Mansour** · **Amir Magdy** · **Reda El-Qablawy** · **Ziad Ahmed**
- **Team Members (15):** Ahmed Mohamed Abdelfattah · Ahmed Mohamed Abdelsattar · Gamila Mohamed Tawfik · Ammar Saber · Mirna Hany · Farah El-Sherbiny · Rofaida Mohamed · Basmala Khairallah · Hassan Gomaa · Hager Hamdy Abo Halima · Rowaida Hany El-Moradny · Retaj Mostafa · Amr Gomaa Bassiouny · Mahmoud El-Saeed El-Menshawy · Ahmed Nader

---

## 2. Executive Summary & Core Innovation

Manual expiry-date auditing in Egyptian pharmacies and pharmaceutical warehouses is slow, repetitive, and error-prone—especially with mixed **Arabic/English** labels, **inkjet** vs. **colorless debossed** expiry stamps, and varying carton orientations.

**PharmaSort v3.0** solves this with a fully autonomous, zero-human-intervention sorting machine combining:
1. **Mechatronic Conveyor & 360° Turntable System** driven by **Arduino Mega 2560 + RAMPS v1.4**.
2. **Overlapped Edge AI & Bilingual OCR** running on **Raspberry Pi 5 (8GB)** (`EfficientNet-B0 ONNX` + `RapidOCR` Arabic/English + `OpenCV`).
3. **Strict Medical Fail-Safe Gate:** Any expiry reading with OCR confidence **`≤ 70.0%`**, missing date, expired date, or recalled batch is **never** marked valid—it is automatically routed to the **`MANUAL_REVIEW` / `EXPIRED`** right bin.
4. **Live Wi-Fi SCADA Web Dashboard** (`FastAPI` + `React` + `SQLite`) receiving real-time inspections, thumbnails, and pharmacist review overrides.

---

## 3. End-to-End Architecture & 6-Stage Motion Mechanism

```mermaid
flowchart LR
    A["📦 Carton on Belt 1"] --> B["US1 (< 14cm)\nMotor 1 ON"]
    B --> C["US2 (< 14cm)\nMotor 1 STOP\nServo 1: 90°→135°→90°"]
    C --> D["Mega → BOX_READY → RPi 5"]
    D --> E["360° Turntable (90°×4)\n0.50s Settle + Dual Webcams"]
    E --> F["Overlapped AI\nONNX + RapidOCR + OpenCV"]
    F --> G{"Fail-Safe\n(> 70%?)"}
    G -- "VALID" --> H["Cmd 'V'\nServo 3 Left (45°)"]
    G -- "EXPIRED / REVIEW" --> I["Cmd 'E'/'R'\nServo 3 Right (135°)"]
    H & I --> J["PUSH_EXIT → Servo 2 (90°→135°→90°)\nUS3 (< 14cm) → Motor 2 (4.5s)\nServo 3 Return (+1.0s delay)"]
    J --> K["📡 Wi-Fi POST → SCADA Dashboard (HTTP 201)"]
```

| Stage | State | Exact Hardware & Software Sequence |
| :--- | :--- | :--- |
| **0. Idle** | `STATE_IDLE` | All motors stopped; all 3 `MG995` servos upright at **`90°`**; 3× `HC-SR04` ultrasonics armed (`< 14 cm`, 2-hit debounce). |
| **1. Infeed** | `STATE_BELT1_RUNNING` | `US1` detects carton `< 14 cm` → **Motor 1** (`L298N`) moves box forward (`12s` safety timeout). |
| **2. Transfer** | `BOX_READY` | `US2` detects arrival → **Motor 1** stops → **Servo 1 (`D16`)** pushes (`90°→135°`, `700ms` hold, auto-returns `90°`) → sends `BOX_READY`. |
| **3. 360° Vision** | `STATE_INSPECTING_360` | Dual USB webcams capture 3-frame burst at `0°`, then step `ROTATE:90 → 180 → 270` (`800` steps/90°, `0.50s` settle). `StreamingBoxInspector` processes each face in parallel **during** rotation. |
| **4. Gate & Exit** | `STATE_WAIT_US3` | After `1.0s` settle, RPi 5 positions **Servo 3 (`D23`)** **first** (`V`=Left `45°`, `E`/`R`=Right `135°`), then sends `PUSH_EXIT` → **Servo 2 (`D17`)** pushes (`90°→135°→90°`). |
| **5. Sort & Telemetry** | `STATE_BELT2_RUNNING` | `US3` triggers **Motor 2** (`4.5s`, Motor 1 stays off) → `+1.0s` extra clearance delay before Servo 3 returns to `90°` → `EVT:SORT_DONE` + live Wi-Fi `POST` to Dashboard. |

---

## 4. Hardware Pinout & Serial Protocol (`115200 baud`)

| Component | Driver / Header | Arduino Mega Pins | Configuration |
| :--- | :--- | :--- | :--- |
| **Conveyor Motor 1** | `L298N` | `ENA=D11`, `IN1=D53`, `IN2=D51`, `ENB=D6` | `PWM = 200`, `12s` timeout |
| **Conveyor Motor 2** | `L298N` | `ENA=D5`, `IN1=D47`, `IN2=D49`, `ENB=D4` | `PWM = 200`, `4.5s` exit run |
| **360° Turntable Stepper** | RAMPS **`E0`** (`A4988`/`DRV8825`) | `STEP=26`, `DIR=28`, `EN=24` | `800` steps/90°, smooth acceleration ramp |
| **3× Servos (`MG995`)** | `AUX-4` Signal | `S1=D16` · `S2=D17` · `S3=D23` | `90°` center, `135°` push, `45°/135°` gate |
| **3× Ultrasonics (`HC-SR04`)** | Endstop Headers | `X(D3,D2)` · `Y(D14,D15)` · `Z(D18,D19)` | `< 14 cm` trigger, 2-hit debounce |

- **Firmware:** [`firmware/pharmasort_mega_ramps14/pharmasort_mega_ramps14.ino`](../firmware/pharmasort_mega_ramps14/pharmasort_mega_ramps14.ino)
- **Live Calibration Commands:** `PING`, `STATUS`, `S1:<deg>`, `S2:<deg>`, `S3:<deg>`, `STOP`, `RESUME`.

---

## 5. Edge AI, Bilingual OCR, OpenCV & SCADA Dashboard

- **Classifier:** `EfficientNet-B0` exported to **ONNX** (`16.2 MB`, 44 Egyptian medicine classes) + Open-Set OCR fallback + Zero-Retrain `VisualPrototypeStore`.
- **Bilingual OCR (`RapidOCR`):** Dual `PP-OCRv4` + Arabic `PP-OCRv3 ONNX` with RTL Arabic normalization, structured separation of **Brand Name**, **Active Ingredient**, and **Dosage/Strength**, compact `MMYYYY` parsing (`EXP 102027`), `MAN` label, Piastres pricing (`7800PT → 78.0 EGP`), and `Batch/LOT` extraction.
- **OpenCV Pipeline:** 3-frame burst noise averaging, automatic `2.5×` bicubic upscaling for `480p` USB webcams, specular glare suppression, auto-crop/deskew, and Scharr debossed relief enhancement.
- **SCADA Web Dashboard (`dashboard/`):** `FastAPI` (`0.0.0.0:8005`) + `React` + `SQLite` with live Wi-Fi ingestion (`POST /api/v1/edge/inspections`), pharmacist review queue, live USB webcam scanner, and analytics.
- **Raspberry Pi 5 Auto-Start:** Deployed to `/home/ziad/pharmasort/` with `systemd` service `pharmasort.service` (`enabled`, auto-retries USB serial every `5s`).

---

## 6. 3D Simulation, 3D-Print CAD & Project Deliverables Index

| Deliverable | Folder / File | Description |
| :--- | :--- | :--- |
| **Arabic Academic Research** | [`research/PharmaSort_v3_Arabic_Research.pdf`](../research/PharmaSort_v3_Arabic_Research.pdf) · [`.docx`](../research/PharmaSort_v3_Arabic_Research.docx) | Full academic research paper (University, Supervision, Team, Mechanism, Pinout, Results) |
| **Team Showcase (23 Photos)** | [`team/README.md`](../team/README.md) · [`team/index.html`](../team/index.html) | Supervision, Leadership & all 15 Members with portrait gallery |
| **Offline 3D Simulator** | [`simulation_3d/index.html`](../simulation_3d/index.html) | Interactive Three.js simulator mirrored from `4loop-ser` (works offline) |
| **3D-Printable CAD (`.STL`)** | [`cad_3d_print/README.md`](../cad_3d_print/README.md) | 6 watertight binary `.STL` parts ready for Cura/PrusaSlicer (`Supports: None`) |
| **Budget & BOM** | [`budget/README.md`](../budget/README.md) · [`.xlsx`](../budget/PharmaSort_v3_Budget_BOM.xlsx) · [`.pdf`](../budget/PharmaSort_v3_Budget_BOM.pdf) | Itemized BOM (**25,774.62 EGP** total) |
| **Technical Summary (AR)** | [`docs/PHARMASORT_PROJECT_SUMMARY.md`](../docs/PHARMASORT_PROJECT_SUMMARY.md) | Full Arabic technical & defense cheat sheet |

---

## 7. Complete Project Budget Summary (`25,774.62 EGP`)

| Category | Details | Cost (EGP) |
| :--- | :--- | ---: |
| **Electronics & Control (Most Electronic + Market)** | RPi 5 (8GB) + 27W PSU + Mega 2560 + RAMPS 1.4 + 12V PSU + XL4016 + 2× L298N + A4988 + NEMA 17 + 2× DC Gear Motors + **3× MG995 Servos** + 3× HC-SR04 + 2× Fans + Switches/Plug/Terminal | **20,774.62 EGP** |
| **Wood, Iron & Mechanical Fabrication** | Machine chassis (`140×55×10 cm`), steel shafts, conveyor belts, PVC rollers & craftsmanship | **3,000.00 EGP** |
| **360° Turntable & Wiring** | Turntable assembly, jumper wires, power cabling & connectors | **1,000.00 EGP** |
| **3D Printed Parts** | Servo brackets, PVC centering discs, 608ZZ tension blocks, pusher arms & turntable disc | **500.00 EGP** |
| **Decor, Paint & Finishing** | Exterior paint, branding, colors & enclosure finishing | **500.00 EGP** |
| **Grand Total** | **Complete Turnkey Hardware Prototype** | **25,774.62 EGP** |

---

## 8. Verified Engineering Proof

- **`pytest` Test Suite:** `52 / 52` passing (`40` core AI/OCR/OpenCV + `12` FastAPI SCADA backend).
- **`ruff check`:** `0` lint errors across `src/`, `tests/`, `pharmasort_pi_controller.py`, and `dashboard/backend/app/`.
- **Raspberry Pi 5 On-Device Inference:** Verified `PharmaSortInspector` (`ONNX + RapidOCR`) reading `Brufen` (`EXP 2029-07-31`, `82.5%` confidence → `ROUTE_VALID_BIN`).
- **Live Wi-Fi Telemetry:** Verified `POST /api/v1/edge/inspections` from Raspberry Pi 5 (`10.148.110.68`) → Laptop Dashboard (`10.148.110.31:8005`) returning **`HTTP 201 Created`**.

