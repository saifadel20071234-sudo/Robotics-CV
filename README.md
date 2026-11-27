<div align="center">

# 🤖 PharmaSort (فارما سورت): Autonomous Medicine Inspection & Sorting Station
### Standalone Cyber-Physical Pharmaceutical Inspection, AI Vision & 3-Axis Robotic Sorting System
*(محطة فحص وفرز الأدوية الذكية المستقلة بتقنيات الرؤية الحاسوبية والروبوتات)*

[![Python Version](https://img.shields.io/badge/Python-3.10%2B-blue.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Compute](https://img.shields.io/badge/Compute-Raspberry%20Pi%205%20(4GB)-C51A4A.svg?logo=raspberry-pi&logoColor=white)](https://www.raspberrypi.com/)
[![OpenCV](https://img.shields.io/badge/OpenCV-Computer%20Vision-5C3EE8.svg?logo=opencv&logoColor=white)](https://opencv.org/)
[![YOLO + OCR](https://img.shields.io/badge/AI-YOLOv8n%20NCNN%20%2B%20PaddleOCR-orange.svg)](https://github.com/PaddlePaddle/PaddleOCR)
[![Controller](https://img.shields.io/badge/Firmware-Arduino%20Mega%202560-00979D.svg?logo=arduino&logoColor=white)](https://www.arduino.cc/)
[![Status](https://img.shields.io/badge/Status-v2.0%20Spec%20Finalized-success.svg)](#)

<br/>

<img src="assets/pharmasort_enclosed_xyz_blueprint.png" alt="PharmaSort 60x60x60cm Enclosed 3-Axis Vision-Guided Architecture" width="100%" style="border-radius: 10px; box-shadow: 0 4px 12px rgba(0,0,0,0.15);" />

<br/>

**A standalone, fully enclosed (`60 × 60 × 60 cm`) autonomous robotic inspection cell powered by an embedded `Raspberry Pi 5 (4GB)` and `Arduino Mega 2560`. Using vision-guided `3-Axis (X-Y-Z)` picking, a belt-driven `360°` rotary stage, grazing illumination, and `YOLOv8n + PaddleOCR`, PharmaSort inspects Egyptian pharmaceutical cartons and routes them into Valid or Expired/Review bins with a live Wi-Fi Streamlit Dashboard.**

</div>

---

## 📌 Executive Summary | نبذة عن المشروع

Manual expiry verification across local medicine cartons in pharmacies and distribution centers is slow and error-prone—especially on Egyptian packaging where expiration dates are printed via inkjet, dot-matrix, or blind debossed stamps without GS1 DataMatrix barcodes.

**PharmaSort (فارما سورت)** solves this end-to-end as a **100% standalone unit** (no external laptop required):
1. **Vision-Guided 3-Axis Pick & Place**: Top overhead USB camera detects box coordinates `(u, v)` on a large `25 × 40 cm` 2D infeed tray, converts them via `Homography` to `(X_mm, Y_mm)`, and commands a `4-side perimeter X-Y-Z` gantry with a spring-compliant vacuum cup to pick each carton.
2. **Belt-Driven 360° Rotary Inspection Stage**: Steps cartons `4 × 90°` under directional **`15°–20°` grazing LED lighting** while a manual-focus macro lateral camera captures crisp side views.
3. **2-Stage Edge AI Pipeline (No Barcode Dependency)**: **`YOLOv8n (NCNN)`** locates and crops exact `drug_name` and `expiry_area` ROIs, feeding **`PaddleOCR Mobile (ONNX)` + Regex + RapidFuzz** running natively on `Raspberry Pi OS Lite (64-bit)`.
4. **Fail-Safe Automated Sorting**: Approved cartons route to the **Green Valid Bin**; expired or low-confidence (`< 70%`) cartons route to the **Red Expired/Review Bin**.
5. **Wireless Local Dashboard**: Hosted directly on the Raspberry Pi 5 over a local Wi-Fi Hotspot (`Streamlit + SQLite3`), accessible from any smartphone or laptop browser.

---

## 📐 Final System Specifications (`v2.0`)

- **Total Footprint (`W × D × H`):** **`60 × 60 × 60 cm`** (`600 × 600 × 600 mm`)
  - **Lower Enclosed Electrical & Compute Bay:** `60 × 60 × 10 cm` (`12V 20A SMPS`, `RPi 5 4GB + Active Cooler + 27W PSU`, `Arduino Mega + RAMPS 1.5`, `4–5x DRV8825`, dual cooling fans, `E-Stop`)
  - **Upper Acrylic Inspection Chamber:** `60 × 60 × 50 cm` (clear acrylic enclosure with front-access door)
- **Gantry Travel:** `X = 50 cm` | `Y = 48 cm` | `Z = 20 cm` (`T8 Lead Screw` + compliant vacuum gripper + cable management)
- **Documentation:**
  - Full Updated Specification (Arabic): [PHARMASORT_MASTER_SPEC_V2.md](docs/PHARMASORT_MASTER_SPEC_V2.md)
  - Printable PDF Guide: [PharmaSort_Master_Spec_V2.pdf](docs/PharmaSort_Master_Spec_V2.pdf)

---

## 🗂️ Project Directory Structure

```plaintext
Robotics-CV/
├── assets/
│   ├── pharmasort_enclosed_xyz_blueprint.png  # v2.0 60x60x60cm Full Architecture
│   ├── medscan_xyz_gantry_mechanism.png       # 3-Axis X-Y-Z Gantry Breakdown
│   ├── team1_karim_scope.jpg                  # Team 1 Deliverables (Sec 1 & 7)
│   ├── team2_reda_scope.jpg                   # Team 2 Deliverables (Sec 2 & 6)
│   ├── team3_ziad_scope.jpg                   # Team 3 Deliverables (Sec 3 & 8)
│   └── team4_amir_scope.png                   # Team 4 Deliverables (Sec 4 & 5)
├── src/                                       # Host Python application (runs on RPi 5)
│   ├── vision/                                # Dual USB UVC cameras, Homography, CLAHE
│   ├── ai/                                    # YOLOv8n NCNN + PaddleOCR ONNX + Regex
│   └── control/                               # Serial orchestrator & SQLite state machine
├── firmware/                                  # Arduino Mega 2560 AccelStepper firmware
├── dashboard/                                 # Streamlit live Wi-Fi dashboard
├── docs/                                      # Master specs & printable PDFs
├── scripts/                                   # Documentation & PDF build utilities
├── tests/                                     # Unit tests & vision benchmarks
└── requirements.txt
```

---

## 👥 Team & Work Breakdown (21 Members — 4 Hybrid Sub-Teams)

Each of the 4 teams under Team Leader **Saif Adel** owns **1 Hardware Section + 1 Software Section**:

| Team | Hardware Responsibility | Software / AI Responsibility |
| :--- | :--- | :--- |
| **Team 1 (Karim)** | **Sec 1:** Enclosed `60×60×60` Chassis, `10 cm` Base & `4-Side X-Y-Z` Gantry | **Sec 7:** `YOLOv8n (NCNN)` + `PaddleOCR Mobile (ONNX)` + Expiry Decision |
| **Team 2 (Reda)** | **Sec 2:** `12V/6V` Vacuum Pump, Solenoid Valve, Pressure Sensor & Cable Routing | **Sec 6:** Dual `1080p Manual Focus` Cameras + `Pixel-to-mm` Homography + Preprocessing |
| **Team 3 (Ziad)** | **Sec 3:** Belt-Driven `360°` Turntable, `25×40 cm` 2D Tray & Dual Sorting Bins | **Sec 8:** `RPi 5 Lite OS` Setup, Orchestrator State Machine, `SQLite3` & Wi-Fi `Streamlit` |
| **Team 4 (Amir)** | **Sec 4:** `12V 20A` Power Bay, `RPi 5` Power, Cooling Fans, Drivers & `15°–20°` LEDs | **Sec 5:** `Arduino Mega` Firmware (`AccelStepper`) & `CMD_PICK_AT <X>,<Y>` Protocol |

---

## 📄 License

Distributed under the **MIT License**.
