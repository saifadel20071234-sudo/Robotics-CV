# 📋 MedScan: Comprehensive Project Plan & Execution Roadmap
**Project Title:** MedScan: Smart Medicine Inspection & Sorting System  
**Team Leader:** Saif Adel  
**Total Team Members:** 21 Members  
**Target Delivery Window:** 6 Weeks (Phased Delivery)

---

## 👥 1. Team Organizational Structure (21 Members)

```
                            [ Saif Adel - Team Leader ]
                     Overall Architecture & Systems Integration
                                        │
    ┌───────────────────┬───────────────┴───────────────┬───────────────────┐
    ▼                   ▼                               ▼                   ▼
[Mechanical Team]  [Electronics & Firmware]       [Vision & AI Team]   [Software & Dashboard]
 (5 Members)           (4 Members)                   (6 Members)           (5 Members)
 • Sub-Lead: M1        • Sub-Lead: E1                • Sub-Lead: V1        • Sub-Lead: S1
 • CAD & 3D Print: M2  • Power & Drivers: E2         • Dataset Lead: V2    • Frontend / UI: S2
 • Gantry/Motion: M3   • Firmware (G-code): E3       • 2D/GS1 Pipeline: V3 • DB & Telemetry: S3
 • Vacuum & Grip: M4   • Sensors & Safety: E4        • OCR & Deboss: V4    • Master Host Pipe: S4
 • Assembly & QA: M5                                 • Regex/NLP: V5       • QA & Test Scripts: S5
                                                     • Model Tuning: V6
```

---

## 🛠️ 2. Sub-Team Responsibilities & Work Breakdown (WBS)

### ⚙️ Team A: Mechanical & Structural Engineering (5 Members)
* **Goal:** Build a rigid, vibration-free workcell with precision Cartesian/Gantry motion, 360° rotary turntable, and reliable pneumatic vacuum handling.
* **Core Tasks:**
  1. **CAD Modeling (Week 1):** Complete 3D assembly in SolidWorks/Fusion360 matching real component dimensions.
  2. **Frame & Chassis (Week 2):** Cut and assemble 2020/3030 aluminum extrusion framework with acrylic light-diffusing panels.
  3. **Turntable Stage (Week 2-3):** Design and 3D print a high-friction rotary platform coupled to an MG996R servo / stepper.
  4. **Pneumatic Vacuum Gripper (Week 2-3):** Mount 12V vacuum pump, silicone suction cup, and solenoid quick-exhaust valve to the Z-axis carriage.
  5. **Infeed & Sorting Trays (Week 3-4):** Fabricate 5-box loading cassette and two distinct sorting bins (Green: Valid, Red: Expired/Flagged).
  6. **Kinematic Testing (Week 4-5):** Calibrate step-per-mm, smooth acceleration curves, and zero carton dropping.

### ⚡ Team B: Electronics, Power & Firmware (4 Members)
* **Goal:** Deliver a stable 12V/5V power grid, responsive microcontroller firmware, and deterministic USB-Serial command execution.
* **Core Tasks:**
  1. **Power Distribution Board (Week 1-2):** Design a regulated power rail supplying 12V 5A for pump/steppers and 5V 3A for MCU/servos with common ground.
  2. **Motor Driver Circuitry (Week 2):** Wire A4988/TMC2209 drivers for X/Z axes with optical/mechanical limit switches for homing.
  3. **Pneumatic Control Relay/MOSFET (Week 2):** Build driver circuit for the vacuum motor and exhaust solenoid valve.
  4. **Firmware Command Parser (Week 3):** Implement serial command protocol (e.g., `HOME`, `PICK_FEEDER`, `PLACE_TABLE`, `ROTATE_STEP 90`, `DROP_PASS`, `DROP_FAIL`).
  5. **Safety Interlocks (Week 4):** Emergency Stop (E-Stop) hardware button and vacuum pressure sensing switch.

### 👁️ Team C: Computer Vision & AI Engineering (6 Members)
* **Goal:** Develop a robust, sub-second vision pipeline reading GS1 DataMatrix, barcodes, and debossed/inkjet expiry dates with 99%+ accuracy.
* **Core Tasks:**
  1. **Dataset Acquisition (Week 1):** Gather 50+ diverse medicine cartons (inkjet dates, debossed/embossed, varied fonts, glossy packaging).
  2. **Lighting & Optical Setup (Week 1-2):** Calibrate grazing/low-angle LED lighting to cast shadows inside colorless debossed expiry text.
  3. **Fast-Track Barcode/GS1 Pipeline (Week 2):** Implement sub-50ms decoder using `pylibdmtx` and `pyzbar` for GTIN, Expiry (`YYMMDD`), and Batch.
  4. **Deep OCR Engine (Week 2-3):** Integrate `PaddleOCR` / `EasyOCR` on preprocessed ROI (Region of Interest) frames.
  5. **Regex Parsing & Fuzzy Matcher (Week 3-4):** Extract dates (`MM/YYYY`, `EXP: ...`) and match drug trade names against master registry via `RapidFuzz`.
  6. **Inference Optimization (Week 4-5):** Benchmark end-to-end inference latency under 1.5 seconds per carton.

### 💻 Team D: Software Architecture & Dashboard UI (5 Members)
* **Goal:** Create an intuitive, high-tech monitoring dashboard, manage historical telemetry in an SQLite database, and orchestrate the master Python control loop.
* **Core Tasks:**
  1. **Master Controller Script (Week 2-3):** Python state machine coordinating Serial (Hardware) + Camera Capture + AI Inference.
  2. **Real-time Telemetry Dashboard (Week 2-4):** Build a sleek Streamlit/Web dashboard displaying live video stream, bounding boxes, current drug details, and counters.
  3. **Database Architecture (Week 3):** Schema for inspection audit logs (`id`, `timestamp`, `drug_name`, `expiry_date`, `status`, `confidence`, `image_path`).
  4. **Reporting Module (Week 4):** Generate one-click PDF and CSV audit summaries for hospital inventory auditing.
  5. **Simulation & Mock Mode (Week 1-2):** Provide dummy hardware feeds so UI and AI testing proceed without waiting for physical assembly.

---

## 📅 3. 6-Week Master Roadmap & Milestones

| Week | Milestone | Mechanical | Electronics | Vision / AI | Software / UI |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **W1** | **System Specs & PoC** | Complete CAD & BOM | Power schematic & MCU choice | Collect 30 boxes & lighting test | Mock Dashboard & DB schema |
| **W2** | **Subsystems Alpha** | Cut frame & 3D print mounts | Driver wiring & homing logic | GS1 decoding & OCR benchmark | Python Master State Machine |
| **W3** | **Hardware Movement** | Turntable & Gantry assembled | Full Serial G-code parser | Regex date parsing & Fuzzy matching | Live stream with bounding boxes |
| **W4** | **First Closed-Loop** | Pneumatic suction verified | Vacuum sensor & Solenoid control | Multi-face stitching / OCR merge | End-to-end Serial-AI-UI loop |
| **W5** | **Edge Cases & Tuning** | Repeatability & cycle time tuning | Wire harness & neat cabling | Debossed text accuracy tuning | Reporting (PDF/Excel) & Error UI |
| **W6** | **Golden Demo & Final QA** | Final chassis polish | Safety E-stop verification | 10 Golden test boxes verification | Pitch deck & live demo practice |

---

## 🎯 4. Definition of Done (DoD) for Core Deliverables

1. **Carton Pickup:** 10 consecutive picks and releases without drop or misalignment.
2. **Barcode / 2D Matrix:** 100% decode rate on clean GS1 DataMatrix labels under 100ms.
3. **Expiry Date Extraction:** >95% accuracy on readable print; uncertain reads safely routed to the **Review/Red Bin**.
4. **Inspection Cycle Time:** Entire 6-face scan and sorting sequence completed under 15 seconds per unit.
5. **Fail-Safe Operation:** If camera fails or vacuum drops, system halts safely and updates the dashboard immediately.
