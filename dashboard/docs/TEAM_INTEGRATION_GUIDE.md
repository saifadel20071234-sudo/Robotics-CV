# PharmaSort v3.0 — دليل التكامل والتشغيل (Teams 1, 2, 3, 4)

## 1. المعمارية العامة (Standalone on Raspberry Pi 5)
يعمل النظام كوحدة مستقلة بالكامل على **Raspberry Pi 5 (8GB)** عبر الشبكة المحلية (Wi-Fi):
- **Backend + Static UI Server:** `FastAPI` + `Uvicorn` على المنفذ `8000` يقدم الواجهة المبنية (`frontend/dist`) وواجهات REST وWebSocket (`/ws/telemetry`).
- **Database:** `SQLite` بوضع `WAL` في `data/pharmasort.db`، مع تخزين صور الفحص وقصاصات الـ ROI في `data/captures/`.

---

## 2. عقود الربط بين التيمات (Integration Contracts)

### أ. تيم 1 (كريم — YOLOv8n + PaddleOCR) وتيم 2 (رضا — الكاميرات)
عند انتهاء فحص العلبة في الـ 4 زوايا، أرسل طلب `POST` محلي إلى:
- **Endpoint:** `http://127.0.0.1:8000/api/v1/edge/inspections`
- **Header:** `X-Edge-Key: pharmasort-local-edge-key` (أو القيمة المعرّفة في `PHARMASORT_EDGE_INGEST_API_KEY`)

```json
{
  "idempotency_key": "PS-RPI-20261215-0042",
  "detected_name": "Panadol Extra",
  "raw_ocr_text": "EXP 08/2028",
  "parsed_expiry_date": "2028-08-31",
  "print_type": "inkjet",
  "ocr_confidence": 94.5,
  "yolo_confidence": 98.2,
  "best_angle_deg": 90,
  "retry_count": 0,
  "cycle_time_ms": 1920,
  "batch_code": "EG-2026-9911",
  "angle_scores": {"0": 78.2, "90": 94.5, "180": 81.0, "270": 83.4},
  "top_image_base64": "<optional base64 JPEG>",
  "side_image_base64": "<optional base64 JPEG>"
}
```
- **قاعدة الأمان الصيدلي (Fail-Safe):** يعيد الـ API حقل `sort_lane` (`"LEFT"` أو `"RIGHT"`). أي قراءة بثقة `<= 70%` أو بدون تاريخ صالح تُوجَّه تلقائياً لليمين (`REVIEW_LOW_CONFIDENCE`).

### ب. تيم 4 (أمير — Arduino Mega 2560 USB Serial)
- **Baud Rate:** `115200` (`\n` terminated)
- **الأوامر الصادرة من RPi 5:** `BELT1_FWD`, `BELT1_REV`, `BELT1_STOP`, `BELT2_FWD`, `BELT2_REV`, `BELT2_STOP`, `PUSHER_EXTEND`, `TURNTABLE_STEP:90`, `TURNTABLE_HOME`, `GATE_LEFT`, `GATE_RIGHT`, `LED_PWM:<0-100>`, `ESTOP`
- **الأحداث الواردة من Arduino:** `EVT:IR_INFEED_DETECTED`, `EVT:PUSHER_DONE`, `EVT:TURNTABLE_AT:<deg>`, `EVT:IR_EXIT_DETECTED`, `EVT:ESTOP_PRESSED`, `EVT:ESTOP_CLEARED`, `EVT:HEARTBEAT`

---

## 3. التشغيل المحلي والتطوير
```powershell
# 1. بناء الواجهة الأمامية
cd "d:\Pharma sort dash\frontend"
npm.cmd run build

# 2. تشغيل الخادم المتكامل (Backend + Frontend + Simulator)
cd "d:\Pharma sort dash\backend"
.\.venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000
```
افتح المتصفح على: `http://127.0.0.1:8000`
- حساب المشرف: `admin` / `Admin@2026`
- حساب الصيدلي: `pharmacist` / `Pharma@2026`
