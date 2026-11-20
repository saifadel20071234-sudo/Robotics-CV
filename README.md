<div align="center">

# 🤖 MedScan: Smart Medicine Inspection & Sorting Station
### Automated Pharmaceutical Packaging Verification, AI Vision & Robotic Sorting System
*(محطة فحص وفرز الأدوية الذكية بتقنيات الرؤية الحاسوبية والروبوتات)*

[![Python Version](https://img.shields.io/badge/Python-3.10%2B-blue.svg?logo=python&logoColor=white)](https://www.python.org/)
[![OpenCV](https://img.shields.io/badge/OpenCV-Computer%20Vision-5C3EE8.svg?logo=opencv&logoColor=white)](https://opencv.org/)
[![PaddleOCR](https://img.shields.io/badge/PaddleOCR-Deep%20Learning%20OCR-red.svg)](https://github.com/PaddlePaddle/PaddleOCR)
[![Microcontroller](https://img.shields.io/badge/Firmware-ESP32%20%2F%20Arduino-00979D.svg?logo=arduino&logoColor=white)](https://www.arduino.cc/)
[![Project Status](https://img.shields.io/badge/Status-Active%20Development-success.svg)](#)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

<br/>

<img src="assets/system_overview.jpg" alt="Smart Medicine Inspection & Sorting Station Concept" width="100%" style="border-radius: 10px; box-shadow: 0 4px 12px rgba(0,0,0,0.15);" />

<br/>

**An intelligent, autonomous cyber-physical robotic workcell designed to inspect pharmaceutical packaging, extract expiry dates, prices, batch numbers, and barcodes/DataMatrix using computer vision and deep learning, and automatically segregate valid medicines from expired or unreadable items.**

---

</div>

## 📌 Executive Summary | نبذة عن المشروع

In hospitals, pharmacies, and pharmaceutical distribution hubs, manual inspection of drug expiry dates and batch records is repetitive, prone to human error, and labor-intensive. Overlooked expired drugs pose severe risks to patient safety, while manual logging slows inventory auditing.

**MedScan (Robotics-CV)** solves this challenge by integrating:
1. **Robotic Pick-and-Place**: Pneumatic vacuum suction mechanism to handle delicate medicine cartons without structural damage.
2. **360° Inspection Stage**: Rotary platform that exposes carton faces to high-resolution imaging under controlled multi-angle lighting.
3. **Hybrid AI Vision Pipeline**: Sub-second decoding of **GS1 DataMatrix (2D)** and **EAN-13 (1D)** barcodes, coupled with **Deep Learning OCR** for dot-matrix and debossed (embossed) expiry dates.
4. **Automated Dual-Bin Sorting**: Autonomous routing of approved medicine to the **Valid Bin (Green)** and expired/flagged units to the **Rejected Bin (Red)**.
5. **Real-time Central Dashboard**: Live monitoring interface logging inspected units, batch metrics, and inventory alerts to an auditable database.

---

## 🎯 Key Features & Capabilities

- 🔄 **Full Carton Visibility**: Continuous 360° rotary motion ensures inspection of sides and top surfaces where manufacturing data is imprinted.
- ⚡ **Dual-Track Decoding Pipeline**:
  - **Fast Track (GS1 DataMatrix)**: Instant extraction of GTIN, Expiration Date (`YYMMDD`), Lot Number, and Serial Number in under `50ms`.
  - **Deep OCR Fallback**: Dedicated text detection and recognition for medicine cartons relying strictly on legacy inkjet or blind debossing.
- 💡 **Shadow-Enhanced Deboss Optics**: Directional grazing lighting to cast readable micro-shadows inside colorless embossed/debossed expiry stamps on cardboard.
- 🛡️ **Zero-False-Pass Philosophy**: Any box with degraded, ambiguous, or unconfirmed expiration data is flagged for manual secondary review rather than passed through.
- 📊 **Auditable Cloud/Local Dashboard**: Live webcam overlay with bounding boxes, real-time statistics, inspection history, and exportable CSV/Excel reports.

---

## 📐 System Architecture & Workflow

```mermaid
flowchart TD
    subgraph Mechanical_Layer [1. Handling & Actuation]
        A[Infeed Tray / صينية التغذية] -->|Pneumatic Vacuum Pick| B[Cartesian / SCARA Arm]
        B -->|Place Box| C[360° Rotary Inspection Stage]
    end

    subgraph Vision_Layer [2. Computer Vision & AI]
        C -->|Synchronized Rotation| D[Camera & Controlled Lighting]
        D --> E{GS1 DataMatrix / Barcode?}
        E -->|Found| F[Direct GS1 Decode: GTIN, Exp, Batch]
        E -->|Not Found / Degraded| G[Deep Learning OCR Engine]
        G --> H[Regex & Fuzzy Date/Price Normalizer]
    end

    subgraph Decision_Layer [3. Decision & Sorting]
        F --> I{Validation Engine: Today vs Exp Date}
        H --> I
        I -->|Valid Medicine| J[Bin 1: Approved - Green]
        I -->|Expired / Unreadable| K[Bin 2: Expired / Review - Red]
    end

    subgraph Management_Layer [4. Telemetry & Telematics]
        I --> L[(Database / Inventory Log)]
        L --> M[Real-time Streamlit / Web Dashboard]
    end
```

---

## 🔬 Hardware & Mechatronics Specifications

| Subsystem | Components | Function |
| :--- | :--- | :--- |
| **Manipulator / Gantry** | 2-Axis / Cartesian linear rails, NEMA 17 Stepper Motors, A4988 / TMC drivers | Precision X-Z movement transferring cartons between feeder, stage, and bins |
| **Pneumatic Gripper** | 12V Micro Vacuum Pump, 2-Way Quick Exhaust Solenoid Valve, Bellows Silicone Suction Cup | Soft carton suction with zero residual vacuum release delay |
| **Rotary Stage** | 360° Turntable driven by MG996R Metal-Gear Servo or geared stepper | Controlled angular stepping during vision capture |
| **Optics & Illumination** | High-Definition USB Camera (Manual Focus / Macro Lens) + Grazing LED Strips | Consistent focal plane with low-angle lighting to reveal embossed expiry text |
| **Enclosure & Frame** | 2020 / 3030 T-slot Aluminum Extrusions, Acrylic safety panels | Rigid vibration-free chassis shielding external ambient light fluctuations |
| **Controller** | ESP32 / Arduino Uno communicating over High-Speed Serial | Executes G-code/JSON commands received from the Python host controller |

---

## 🧠 AI & Vision Pipeline Details

```
Input Frame ───► Preprocessing (Contrast/CLAHE)
                      │
           ┌──────────┴──────────┐
           ▼                     ▼
   [2D DataMatrix / Barcode]   [Text Detection (YOLO / PaddleOCR)]
           │                     │
   (pylibdmtx / pyzbar)       [Text Recognition (CRNN / SVTR)]
           │                     │
           ▼                     ▼
     Decoded Metadata       Regex Parsing: EXP / BATCH / PRICE
           │                     │
           └──────────┬──────────┘
                      ▼
            Fuzzy Drug Database Match
                      ▼
           Decision: VALID or EXPIRED
```

1. **Barcode / 2D DataMatrix Parsing**: Reads standard pharmaceutical GS1 formats:
   - `(01)`: Global Trade Item Number (GTIN)
   - `(17)`: Expiration Date (`YYMMDD`)
   - `(10)`: Batch / Lot Code
   - `(21)`: Unique Serial Identifier
2. **OCR Parsing Engine**: Employs `PaddleOCR` / `EasyOCR` coupled with regex heuristics to isolate varying expiry formats (`MM/YYYY`, `MM-YY`, `EXP: DD/MM/YY`).
3. **Database Validation**: Cross-references recognized trade names with internal pharmaceutical records via fuzzy string matching (`RapidFuzz`).

---

## 🗂️ Project Directory Structure

```plaintext
Robotics-CV/
├── assets/                  # Diagrams, concept renders, and visual assets
│   └── system_overview.jpg  # Workcell concept schematic
├── src/                     # Core host application (Python)
│   ├── vision/              # Image capture, preprocessing, and camera drivers
│   ├── ai/                  # OCR models, GS1 decoders, and regex parsers
│   ├── controller/          # Serial communication interface with microcontroller
│   └── utils/               # Helpers, logging, and database connectors
├── firmware/                # Embedded firmware (Arduino / ESP32 C++)
│   └── medscan_firmware/    # Stepper, servo, and solenoid pneumatic controller
├── dashboard/               # Real-time monitoring UI (Streamlit / Web)
│   └── app.py               # Live telemetry, inspection stream, and logs
├── tests/                   # Unit tests and vision pipeline benchmarks
├── docs/                    # Technical documentation, schematics, and pinouts
├── requirements.txt         # Python dependencies
└── README.md                # Project documentation
```

---

## 🚀 Getting Started

### 1. Prerequisites
- **Python**: `>= 3.10`
- **Operating System**: Linux (Ubuntu 20.04/22.04), Windows 10/11, or macOS
- **Hardware**: USB Webcam (1080p recommended), Arduino/ESP32 (for hardware-in-the-loop)

### 2. Installation
```bash
# 1. Clone the repository
git clone https://github.com/saifadel20071234-sudo/Robotics-CV.git
cd Robotics-CV

# 2. Create and activate a virtual environment
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

# 3. Install core dependencies
pip install -r requirements.txt
```

### 3. Running the Simulation / Vision Test
```bash
# Run standalone computer vision pipeline on sample carton images
python src/vision_test.py --input sample_box.jpg

# Launch the live monitoring dashboard
streamlit run dashboard/app.py
```

---

## 👥 Team & Work Breakdown (25 Members Structure)

To execute this multidisciplinary project efficiently across 25 team members, tasks are partitioned into 4 core sub-teams under project leadership:

- ⚙️ **Mechanical & Structural Team (6-7 Members)**:
  - Chassis fabrication (Aluminum extrusion frame & acrylic casing).
  - Vacuum suction end-effector and pneumatic routing.
  - 360° Rotary stage mechanical integration.
- ⚡ **Electronics & Embedded Systems Team (4-5 Members)**:
  - Microcontroller firmware (ESP32/Arduino) and motor drivers.
  - Sensor integration (Pressure switch, home optical endstops).
  - Power distribution unit (12V / 5V rail stabilization).
- 👁️ **Computer Vision & AI Team (7-8 Members)**:
  - Dataset collection and annotation (diverse pharmaceutical cartons).
  - GS1 DataMatrix and barcode recognition pipeline.
  - OCR tuning and debossed text detection algorithms.
- 💻 **Software & Integration Team (4-5 Members)**:
  - Streamlit / Web real-time telemetry dashboard.
  - SQLite / PostgreSQL inventory database logging.
  - Serial protocol bridging Python host with embedded hardware.

---

## 📜 Roadmap & Milestones

- [x] Project Brief & Concept Mechanical Design
- [x] Initial Repository Architecture & Team Task Allocation
- [ ] Vision Pipeline MVP (GS1 Decoding + OCR on golden samples)
- [ ] Gantry and Suction Pneumatics Prototype Testing
- [ ] Real-time Streamlit Dashboard with Mocked Data
- [ ] Microcontroller Serial Protocol Handshake
- [ ] Full System Integration & Benchmarking (Target: `<15s` per carton)

---

## 📄 License & Attribution

This project is developed as part of an engineering research and robotics development initiative. Distributed under the **MIT License**. See `LICENSE` for details.
