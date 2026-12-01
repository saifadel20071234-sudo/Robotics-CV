<div align="center">

# 🤖 PharmaSort (فارما سورت): Autonomous Medicine Inspection & Sorting Station
### Standalone Cyber-Physical Pharmaceutical Inspection, AI Vision & Conveyor Sorting System (`v3.0`)
*(محطة فحص وفرز الأدوية الذكية المستقلة بنظام السير الناقل والمنصة الدوارة والرؤية الحاسوبية)*

[![Python Version](https://img.shields.io/badge/Python-3.10%2B-blue.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Compute](https://img.shields.io/badge/Compute-Raspberry%20Pi%205%20(8GB)-C51A4A.svg?logo=raspberry-pi&logoColor=white)](https://www.raspberrypi.com/)
[![OpenCV](https://img.shields.io/badge/OpenCV-Computer%20Vision-5C3EE8.svg?logo=opencv&logoColor=white)](https://opencv.org/)
[![YOLO + OCR](https://img.shields.io/badge/AI-YOLOv8n%20NCNN%20%2B%20PaddleOCR-orange.svg)](https://github.com/PaddlePaddle/PaddleOCR)
[![Controller](https://img.shields.io/badge/Firmware-Arduino%20Mega%202560-00979D.svg?logo=arduino&logoColor=white)](https://www.arduino.cc/)
[![Status](https://img.shields.io/badge/Status-v3.0%20Conveyor%20%26%20Turntable-success.svg)](#)

<br/>

<img src="assets/pharmasort_conveyor_blueprint.png" alt="PharmaSort v3.0 Conveyor Belt & 360° Turntable Architecture" width="100%" style="border-radius: 10px; box-shadow: 0 4px 12px rgba(0,0,0,0.15);" />

<br/>

**A standalone, fully enclosed autonomous robotic inspection cell powered by an embedded `Raspberry Pi 5 (8GB)` and `Arduino Mega 2560`. Using a dual-conveyor transport system, a servo pusher mechanism, a `360°` rotary inspection turntable with top & side/bottom dual cameras, and `YOLOv8n + PaddleOCR`, PharmaSort inspects Egyptian pharmaceutical cartons and routes them into Right (Expired) or Left (Not Expired) bins with a live Wi-Fi Streamlit Dashboard.**

</div>

---

## 📌 Executive Summary | نبذة عن المشروع

Manual expiry verification across local medicine cartons in pharmacies and distribution centers is slow and error-prone—especially on Egyptian packaging where expiration dates are printed via inkjet, dot-matrix, or blind debossed stamps without GS1 DataMatrix barcodes.

**PharmaSort (فارما سورت) v3.0** solves this end-to-end as a **100% standalone unit** (no external laptop required):
1. **Conveyor Belt & Servo Pusher Transport**: Cartons are placed on **Conveyor Belt 1**, detected by an IR sensor, and pushed onto the central **360° Rotary Turntable** via a servo pusher arm.
2. **Dual-Camera 360° Rotary Inspection Stage**: Both cameras are mounted **directly at the rotary turntable** (one **Top Camera** + one **Side/Bottom Angled Camera**) under directional grazing LED lighting to capture all 4 angles and faces of the carton.
3. **2-Stage Edge AI Pipeline (No Barcode Dependency)**: **`YOLOv8n (NCNN)`** locates and crops exact `drug_name` and `expiry_area` ROIs, feeding **`PaddleOCR Mobile (ONNX)` + Regex + RapidFuzz** running natively on **`Raspberry Pi 5 (8GB RAM)`**.
4. **Automated Dual-Direction Sorting**: After inspection, the servo pushes the carton onto **Conveyor Belt 2**, where a sorting diverter routes it **Right (Expired)** or **Left (Not Expired / Valid)** (with low-confidence `< 70%` fail-safe to Expired/Review).
5. **Wireless Local Dashboard**: Hosted directly on the Raspberry Pi 5 over a local Wi-Fi Hotspot (`Streamlit + SQLite3`), accessible from any smartphone or laptop browser.

---

## 📐 System Specifications (`v3.0`)

- **Compute Unit:** `Raspberry Pi 5 (8GB RAM)` + Active Cooler + Fast Storage (`NVMe SSD / MicroSD`) + `5V/5A (27W)` PSU
- **Microcontroller:** `Arduino Mega 2560` + Motor/Servo Drivers
- **Transport & Kinematics:**
  - `Conveyor Belt 1` (Infeed) & `Conveyor Belt 2` (Outfeed) — bidirectional capability
  - `IR Sensor` + `Entry/Exit Pusher Servo`
  - `360° Rotary Turntable` with **Side `RPi Camera Module 3 (12MP HDR)`** (expiry date) + **Top `Logitech C920/C922 Pro`** (front box data)
  - `Sorting Diverter Gate` (Right: Expired | Left: Not Expired)
- **Documentation & Blueprints:**
  - Full Updated Specification (Arabic): [PHARMASORT_MASTER_SPEC_V3.md](docs/PHARMASORT_MASTER_SPEC_V3.md)
  - Printable PDF Guide: [PharmaSort_Master_Spec_V3.pdf](docs/PharmaSort_Master_Spec_V3.pdf)
  - Conveyor Internal Cutaway Diagram: [conveyor_internal_mechanism.png](assets/conveyor_internal_mechanism.png)
  - Y-Chute Sorting Diverter Diagram: [sorting_diverter_mechanism.png](assets/sorting_diverter_mechanism.png)

---

## 👥 Team & Work Breakdown (4 Hybrid Sub-Teams)

Under Team Leader **Saif Adel**, each of the 4 teams has clearly defined **Hardware** and **Software** responsibilities:

| Team | Hardware Responsibility | Software / AI Responsibility |
| :--- | :--- | :--- |
| **Team 1 (Karim)** | **Conveyor Motion:** Full movement of Conveyor 1 & Conveyor 2 (forward/backward motors & belt mechanics). | **AI & Image Processing:** `YOLOv8n` + `PaddleOCR` model training, expiry date extraction, and sorting decision logic. |
| **Team 2 (Reda)** | **Detection, Pushing & Sorting (Shared Conveyor):** Box detection sensors on the belt, pusher servo to/from the turntable, stop/move timing, and sorting diverter mechanism (**Right = Expired / Left = Not Expired**). | **Image Capture & Enhancement:** Operating both cameras (top + side/bottom), capturing frames, and preprocessing/enhancing image quality & lighting before AI inference. |
| **Team 3 (Ziad)** | **Rotary Turntable & Camera Mounting:** Building the 360° rotary turntable and mounting both cameras (top + side/bottom for 4-angle coverage). | **Dashboard & System:** `Streamlit` live Wi-Fi dashboard and `SQLite3` database (plus secondary support with Amir on Raspberry Pi 5). |
| **Team 4 (Amir)** | **Electronics, Power & Controllers:** `Raspberry Pi 5 (8GB)`, `Arduino Mega 2560`, power supplies, motor drivers, LED lighting, and full electrical wiring. | **Motion Firmware & Pi 5 Setup:** `Arduino Mega` firmware (conveyors, servos, turntable, diverter, lighting) + **Primary owner of Raspberry Pi 5 OS & system setup** (with Ziad). |

---

## 📄 License

Distributed under the **MIT License**.
