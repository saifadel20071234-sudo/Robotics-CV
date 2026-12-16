# 📷 PharmaSort v3.0 — Section 6 Engineering Spec & Handoff (v3.1)
## Camera Capture, Turntable Synchronization & Image Preprocessing

| الحقل | القيمة |
| :--- | :--- |
| **الإصدار والحالة** | `v3.1 — Audited & Approved Architecture Spec` (مُدقّق هندسياً قبل الكود) |
| **الفريق المسؤول** | **Section 6 — تيم رضا** (برمجيات الكاميرات وبوابة فحص وتحسين الصور) |
| **العتاد المستهدف** | `Raspberry Pi 5 (8GB RAM)` — نظام `Raspberry Pi OS (64-bit Bookworm)` |
| **بيئة التطوير والاختبار** | دعم مزدوج: تشغيل عتادي أصلي (`RPi 5`) + وضع محاكاة كامل (`Windows / Mock CI`) |
| **التكامل القبلي (Upstream)** | **Section 5 — تيم أمير** (`Pi 5 Orchestrator` + متحكم `Arduino Stepper`) |
| **التكامل البعدي (Downstream)** | **Section 7 — تيم كريم** (`YOLOv8n` + `PaddleOCR`) و **Section 8 — تيم زياد** (`Dashboard & SQLite`) |

---

## 1. الدور المعماري للقسم 6 في منظومة PharmaSort v3.0

في مشروع **PharmaSort v3.0**، تم الاستغناء تماماً عن قارئ الباركود والاعتماد بنسبة **100%** على الرؤية الحاسوبية لقراءة اسم الدواء وتواريخ الصلاحية المطبوعة بالحبر (`Inkjet` / `Dot-Matrix`) أو المحفورة بدون حبر (`Debossed / Stamped`) على علب الأدوية المصرية بمختلف أحجامها وخاماتها.

يمثل **القسم 6 (تيم رضا)** بوابة الإدخال البصري (`Optical Ingestion & Quality Gate`) للمنظومة بالكامل؛ فأي صورة مهزوزة، أو قديمة من ذاكرة الكاميرا، أو منعكسة الإضاءة، أو مقلوبة القنوات اللونية ستؤدي مباشرة إلى فشل `YOLOv8n` و `PaddleOCR` مهما بلغت دقة نماذج الذكاء الاصطناعي.

### مخطط التفاعل الزمني بين الأقسام (End-to-End Sequence)

```mermaid
sequenceDiagram
    autonumber
    participant Amir as "Sec 5: Orchestrator (Amir)"
    participant CamMgr as "Sec 6: DualCameraManager (Reda)"
    participant SideCam as "RPi Cam v3 (IMX708 CSI)"
    participant TopCam as "Logitech C920 (USB V4L2)"
    participant Preproc as "Sec 6: Quality & Preprocessor"
    participant AI as "Sec 7: YOLOv8n + PaddleOCR (Kareem)"
    participant Dash as "Sec 8: SQLite & Dashboard (Ziad)"

    Amir->>CamMgr: "capture_inspection_bundle(rotate_fn, box_id) أو start_session()"
    Note over CamMgr: "زاوية 0°: انتظار استقرار 120ms"
    par "التقاط متوازٍ عند الزاوية 0°"
        CamMgr->>TopCam: "تفريغ البافر (grab x4) + التقاط 1920x1080"
        CamMgr->>SideCam: "التقاط جانبي 0° (2304x1296 HDR)"
    end
    CamMgr->>Preproc: "فحص الحدة بالمركز (Center Laplacian Gate)"
    alt "الصورة ضبابية (Sharpness < Threshold)"
        Preproc-->>CamMgr: "إعادة المحاولة (بحد أقصى 3 مرات + AF Macro عند الحاجة)"
    end

    loop "الزوايا 90° ثم 180° ثم 270°"
        CamMgr->>Amir: "تحريك المنصة 90° وانتظار التوقف + 120ms"
        CamMgr->>SideCam: "التقاط الصورة الجانبية + فحص الحدة"
    end

    CamMgr->>Preproc: "توليد مصغرات JPEG (640px) للداشبورد"
    CamMgr-->>AI: "تسليم InspectionBundle (top_image + 4 side_images)"
    AI->>Preproc: "preprocess_roi_for_ocr(crop_bgr, mode)"
    Preproc-->>AI: "صورة ROI محسنة (LAB CLAHE + Unsharp Mask + Upscale)"
    CamMgr-->>Dash: "تسليم thumbnails_jpeg + capture_metadata"
```

---

## 2. العتاد الفعلي وضوابط التشغيل الحرجة على Raspberry Pi 5

### 2.1 جدول مواصفات الكاميرات والإضاءة

| المكوّن | الموديل والتوصيل | الواجهة البرمجية | الدقة المعتمدة | مسافة وزاوية التثبيت | الوظيفة الأساسية |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **الكاميرا الجانبية** (`Side Camera`) | `RPi Camera Module 3` (`Sony IMX708`, CSI 22-pin) | `picamera2` + `libcamera` | `2304×1296` (وضع HDR) أو `4608×2592` (بدون HDR) | `15–20 سم` بزاوية مائلة `30°–45°` | تصوير جوانب العلبة الأربعة لقراءة تاريخ الصلاحية المطبوع أو المحفور |
| **الكاميرا العلوية** (`Top Camera`) | `Logitech C920 / C922 Pro` (USB 3.0) | `OpenCV` (`cv2.CAP_V4L2` + `MJPG`) | `1920×1080` @ `30fps` | `22–28 سم` رأسياً فوق المركز | تصوير وجه العلبة العلوي لقراءة الاسم التجاري والتركيز |
| **الإضاءة المحيطة** (`Grazing LED`) | شريط/حلقة `LED 12V DC` أبيض نقي (`5000K–6000K`) | تغذية ثابتة `DC` (خالية من التردد) | — | إضاءة كاشطة مائلة `15°–20°` | إلقاء ظل دقيق داخل الحروف المحفورة (`Debossed`) ومنع اللمعان المباشر |

---

### 2.2 خمسة فخاخ عتادية حرجة على Raspberry Pi 5 (يجب الالتزام بها في الكود)

#### 1. تعارض وضع الـ HDR مع دقة `12MP` الكاملة في حساس `Sony IMX708`

> [!CAUTION]
> يعمل وضع الـ HDR العتادي داخل حساس `IMX708` (`On-Sensor Staggered WDR`) بتقنية دمج البكسلات (`Quad-Bayer Binning`)، ولذلك **يعمل حصرياً على دقة `2304×1296` (~3MP)**. طلب دقة `4608×2592` أثناء تفعيل الـ HDR العتادي يؤدي إلى فشل التهيئة أو إلغاء الـ HDR بصمت.

* **النمط المعتمد في الكود (`CameraConfig`):**
  * `PROFILE_HDR_GLOSSY` (**الافتراضي**): تفعيل `IMX708(cam_num).set_sensor_hdr_mode(True)` **قبل** إنشاء كائن `Picamera2`، وضبط الدقة على `(2304, 1296)` للقضاء على لمعان الكرتون المصقول.
  * `PROFILE_FULL_12MP`: تعطيل `set_sensor_hdr_mode(False)` وضبط الدقة على `(4608, 2592)` للعلب المطفية ذات الحفر الدقيق جداً عند الحاجة.

```python
from picamera2 import Picamera2
from picamera2.devices.imx708 import IMX708

with IMX708(camera_num) as sensor:
    sensor.set_sensor_hdr_mode(True)  # يُضبط قبل فتح Picamera2

picam2 = Picamera2(camera_num)
config = picam2.create_still_configuration(main={"size": (2304, 1296), "format": "RGB888"})
```

#### 2. انعكاس قنوات الألوان (`RGB888` مقابل `BGR888`) في `picamera2`

> [!WARNING]
> تتبع مكتبة `libcamera` تسمية `DRM` للبايتات في الذاكرة، وهي **معكوسة** بالنسبة لتوقعات `OpenCV`: ضبط `"format": "RGB888"` في `picamera2` يُخرج مصفوفة `NumPy` بترتيب **`BGR`** الجاهز مباشرة لـ `OpenCV` و `YOLOv8n`، بينما `"BGR888"` يقلب اللونين الأحمر والأزرق!

* **القاعدة الإلزامية:** استخدم `"format": "RGB888"` دائماً في إعداد `picamera2`، وتعامل مع المصفوفة الناتجة من `capture_array("main")` باعتبارها `BGR uint8` دون استدعاء `COLOR_RGB2BGR`.

#### 3. قراءة صورة العلبة السابقة من بافر كاميرا USB (`V4L2 Stale Buffer Bug`)

> [!IMPORTANT]
> يحتفظ درايفر `V4L2` في لينكس بطابور داخلي (`Ring Buffer` من 4 فريمات عادةً). استدعاء `cap.read()` مرة واحدة بعد وضع علبة جديدة يُرجع صورة قديمة مخزنة في البافر قبل وصول العلبة!

```python
# عند التهيئة:
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

# عند كل التقاط بعد استقرار المنصة:
for _ in range(4):
    cap.grab()
ok, frame_bgr = cap.retrieve()
```

#### 4. تغيّر رقم منفذ الكاميرا `/dev/videoX` على Raspberry Pi 5

يحجز معالج الصور `PiSP` وكاميرا `IMX708` على بوردة `RPi 5` عشرات العُقد (`/dev/video0` حتى `/dev/video19`)، مما يجعل كتابة `cv2.VideoCapture(0)` لكاميرا `Logitech C920` خطأً يتغير مع كل إعادة تشغيل. يتم الاكتشاف التلقائي عبر المسار الثابت داخل `/dev/v4l/by-id/` (مثل `usb-046d_HD_Pro_Webcam_C920_*-video-index0`) مع إتاحة التخصيص عبر متغير البيئة `PHARMASORT_TOP_CAM_DEV`.

#### 5. البيئة الافتراضية لبايثون على نظام `Bookworm` (`libcamera` C++ Bindings)

> [!TIP]
> حزمة `picamera2` تعتمد على `python3-libcamera` المبنية على مستوى النظام عبر `apt` وغير المتوفرة على `PyPI`. عند إنشاء `venv` على الـ Raspberry Pi 5، **يجب** استخدام العلم `--system-site-packages` لتجنب الخطأ الشهير `ModuleNotFoundError: No module named 'libcamera'`.

---

### 2.3 معايرة الفوكس اليدوي بالديوبتر وسرعة الغالق (Focus & Shutter Physics)

لتجنب زمن البحث عن الفوكس (`AF Hunting ~350ms`) عند كل لفة `90°`، يتم تثبيت الفوكس في الوضع اليدوي (`AfModeEnum.Manual`) باستخدام وحدة **الديوبتر (`Dioptres`)**:

$$
\text{LensPosition (Dioptres)} = \frac{1}{d_{\text{meters}}}
$$

| المسافة الفعلية من العدسة لسطح العلبة ($d$) | قيمة `LensPosition` المقابلة | متى تُستخدم؟ |
| :---: | :---: | :--- |
| `12.0 سم` (`0.12 m`) | `8.33` | العلب العريضة جداً القريبة من حافة المنصة |
| `15.0 سم` (`0.15 m`) | `6.67` | الحد الأدنى لمسافة العمل القياسية |
| **`17.5 سم` (`0.175 m`)** | **`5.71`** | **القيمة الافتراضية الموصى بها بعد المعايرة** |
| `20.0 سم` (`0.20 m`) | `5.00` | العلب الصغيرة/الرفيعة القريبة من مركز المنصة |

* **الاسترداد الذكي عند اختلاف حجم العلبة:** إذا فشلت الصورة في اجتياز فحص الحدة (`Blur Gate`) في المحاولة الثانية نتيجة علبة ذات سُمك غير معتاد، يُفعّل المدير تلقائياً نبضة فوكس ماكرو واحدة (`AfRangeEnum.Macro` + `autofocus_cycle()`) قبل المحاولة الثالثة، ثم يعيد قفل العدسة.
* **سرعة الغالق ومنع الرعشة (`Shutter & 50Hz Anti-Flicker`):** تحت إضاءة `12V DC LED` القوية، يُفضّل تحديد زمن التعريض بحيث لا يتجاوز `6000–8000 µs` (`1/125s` أو أسرع) للقضاء جذرياً على أي اهتزاز ميكانيكي دقيق، مع ضبط فلتر التردد الكهربائي في مصر على **`50Hz`** تحسباً لتسرب إضاءة الغرفة المحيطة.

---

## 3. هيكل المشروع ووضع المحاكاة للتطوير (Project Structure & Simulation)

بما أن تطوير واختبار الكود يتم غالباً على أجهزة **Windows** قبل النشر على **Raspberry Pi 5**، يُصمم القسم 6 بنمط **فصل العتاد (`Hardware Abstraction Layer - HAL`)** بحيث يعمل نفس الكود ونفس الاختبارات على البيئتين دون تعديل سطر واحد في كود تيم أمير أو تيم كريم.

```text
section6_camera/
├── pyproject.toml                 # إعدادات الحزمة، Ruff، Mypy، و Pytest
├── README.md                      # دليل التوصيل السريع والتشغيل
├── SEC6_CAMERA_PREPROCESSING_HANDOFF.md
├── src/
│   └── pharmasort_cam/
│       ├── __init__.py            # الواجهة العامة المصدرة لباقي التيمات
│       ├── config.py              # إعدادات الدقة، العتبات، الفوكس، ومسارات الكاميرات
│       ├── contracts.py           # هياكل البيانات الصارمة (InspectionBundle, FrameMeta)
│       ├── exceptions.py          # استثناءات موحدة وواضحة للأعطال العتادية
│       ├── backends/
│       │   ├── base.py            # واجهة CameraBackend القياسية (Protocol)
│       │   ├── rpi5_backend.py    # التشغيل الفعلي: Picamera2 (IMX708) + OpenCV V4L2 (C920)
│       │   └── sim_backend.py     # وضع المحاكاة على Windows: كاميرا اللابتوب أو مجلد صور اختبارية
│       ├── camera_manager.py      # DualCameraManager + التزامن مع المنصة + إعادة الالتقاط
│       ├── preprocessor.py        # Laplacian Blur Gate + LAB CLAHE + Unsharp Mask + التدوير
│       └── calibrate_cli.py       # أداة معايرة حية لضبط الفوكس والـ Threshold قبل التشغيل
└── tests/
    ├── conftest.py                # توليد صور اصطناعية (واضحة، مغبشة، محفورة، مصقولة)
    ├── test_preprocessor.py       # اختبارات CLAHE، Unsharp، القص الآمن، والتدوير
    └── test_camera_manager.py     # اختبارات التزامن (الطريقتين)، إعادة المحاولة، والـ Thumbnails
```

### أوضاع التشغيل (`PHARMASORT_CAM_MODE`)
1. `rpi5` (**إنتاج**): يفتح `Picamera2` + `Logitech V4L2` فعلياً على البوردة.
2. `webcam_sim` (**تطوير Windows**): يستخدم كاميرا ويب متصلة بالـ Windows (`CAP_DSHOW` / `CAP_MSMF`) لمحاكاة الالتقاط الحي.
3. `folder_sim` (**اختبارات آلية و CI**): يقرأ صور علب دواء حقيقية من مجلد `sample_boxes/` لمحاكاة الزوايا الأربع (`top.jpg, side_0.jpg, side_90.jpg, side_180.jpg, side_270.jpg`).

---

## 4. العقود البرمجية الصارمة مع باقي التيمات (Interface Contracts)

### 4.1 عقد البيانات الموحد (`contracts.py`)

جميع الصور المتبادلة بين الأقسام تكون بصيغة **`np.ndarray` (`dtype=np.uint8`, `BGR` ثلاثية القنوات، متصلة في الذاكرة `C-Contiguous`)**:

```python
from dataclasses import dataclass, field
from typing import Literal
import numpy as np

AngleDeg = Literal[0, 90, 180, 270]
OcrEnhanceMode = Literal["inkjet", "debossed", "auto"]

@dataclass(frozen=True, slots=True)
class FrameMetadata:
    source: Literal["top", "side_0", "side_90", "side_180", "side_270"]
    angle_deg: AngleDeg
    width: int
    height: int
    sharpness_score: float          # قيمة Laplacian Variance في منطقة المركز
    attempts_used: int              # عدد محاولات الالتقاط (1 إلى max_retries)
    is_blur_warning: bool           # True فقط إذا استُنفدت المحاولات وبقيت أقل من العتبة
    capture_latency_ms: float       # زمن الالتقاط الفعلي شبيهاً بالواقع

@dataclass(frozen=True, slots=True)
class InspectionBundle:
    box_id: str                                     # معرف فريد لفحص العلبة (UUID أو رقم متسلسل)
    captured_at_iso: str                            # توقيت UTC بصيغة ISO-8601
    top_image: np.ndarray                           # (1080, 1920, 3) BGR uint8 — إلى تيم كريم
    side_images: dict[AngleDeg, np.ndarray]         # {0: img, 90: img, 180: img, 270: img} — إلى تيم كريم
    thumbnails_jpeg: dict[str, bytes]               # {"top": b"...", "side_0": b"..."} (~640px) — إلى تيم زياد
    metadata: dict[str, FrameMetadata]              # تفاصيل الجودة والزمن لكل صورة
    total_cycle_ms: float                           # إجمالي زمن دورة التصوير كاملة

    @property
    def side_images_ordered(self) -> list[np.ndarray]:
        """تُرجع قائمة مرتبة [img_0, img_90, img_180, img_270] للتوافق المباشر مع حلقة YOLOv8n."""
        return [self.side_images[a] for a in (0, 90, 180, 270)]
```

---

### 4.2 واجهة التزامن المزدوجة مع المنصة الدوارة (إلى تيم أمير — Section 5)

يدعم `DualCameraManager` **نمطَي تكامل معاً** لمرونة الربط مع كود الأوركستريتور والموتور:

#### النمط الأول: الدالة الشاملة المُنسَّقة (`All-in-One Orchestrated Mode`)
يمرر تيم أمير دالة تحريك الموتور `rotate_fn(target_angle_deg)` التي تحرك المنصة `90°` وتنتظر إشارة `DONE` من الأردوينو:

```python
# مثال استدعاء من كود تيم أمير:
bundle = cam_manager.capture_inspection_bundle(
    rotate_fn=turntable.rotate_to_angle_blocking,
    box_id="BOX-2026-00042",
)
```
* عند الزاوية `0°`: ينتظر `settling_delay_ms` (`120 ms` افتراضياً)، ثم يلتقط **الكاميرا العلوية والكاميرا الجانبية بالتوازي** عبر `ThreadPoolExecutor(max_workers=2)` لتوفير `~120 ms` من زمن الدورة.
* عند الزوايا `90°, 180°, 270°`: يستدعي `rotate_fn(angle)`، ينتظر `settling_delay_ms`، ثم يلتقط الصورة الجانبية ويفحص حدتها.

#### النمط الثاني: الالتقاط خطوة بخطوة (`Step-by-Step Event-Driven Mode`)
إذا كان تيم أمير يدير حلقة الدوران بنفسه عبر `Serial / GPIO Callbacks`:

```python
# مثال استدعاء خطوة بخطوة:
cam_manager.start_session(box_id="BOX-2026-00042")

for angle in (0, 90, 180, 270):
    turntable.move_to(angle)          # تحريك وتوقف الستيبر
    cam_manager.capture_angle(angle)  # ينتظر 120ms، يلتقط (العلوية+الجانبية عند 0°، والجانبية فقط لغيرها)

bundle = cam_manager.finalize_bundle()
```

---

### 4.3 واجهة المعالجة المسبقة للذكاء الاصطناعي (إلى تيم كريم — Section 7)

```python
def prepare_frame_for_yolo(frame_bgr: np.ndarray) -> np.ndarray:
    """
    تجهيز الصورة الكاملة قبل دخولها لموديل YOLOv8n:
    - تحافظ على الألوان الطبيعية (BGR) بدون حدة مفرطة حتى لا تتشوه خصائص الكشف.
    - تطبق موازنة إضاءة خفيفة جداً فقط إذا كان متوسط الإضاءة منخفضاً بشكل شاذ.
    """

def preprocess_roi_for_ocr(
    crop_bgr: np.ndarray,
    bboxes_xyxy: tuple[int, int, int, int] | None = None,
    mode: OcrEnhanceMode = "auto",
    min_height_px: int = 48,
) -> np.ndarray:
    """
    تحسين مربع تاريخ الصلاحية المقصوص قبل تمريره إلى PaddleOCR:
    1. التحقق الآمن من الأبعاد وقص الإحداثيات داخل حدود الصورة (إذا مُرر الصندوق الأصلي).
    2. تكبير ذكي (BICUBIC Upscaling) إذا كان ارتفاع القص أقل من 48 بكسل.
    3. تنعيم يحافظ على الحواف (Bilateral Filter) لمنع تضخيم ضوضاء الحساس.
    4. تحويل إلى LAB وتطبيق CLAHE (clipLimit=2.5, tileGridSize=(8,8)) على قناة الإضاءة L.
    5. تطبيق Unsharp Mask لإبراز نقاط الحبر (Dot-Matrix) أو حواف الحفر (Debossed).
    تُرجع مصفوفة BGR uint8 جاهزة مباشرة لـ PaddleOCR.
    """

def rotate_roi(
    crop_bgr: np.ndarray,
    angle: Literal[0, 90, 180, 270],
) -> np.ndarray:
    """
    تدوير سريع وبدون فقدان جودة (Lossless Pixel Transpose via cv2.rotate)
    لإعادة قراءة التواريخ الرأسية أو العلب الموضوعة بالمقلوب (180°).
    """
```

---

### 4.4 واجهة المصغرات المضغوطة (إلى تيم زياد — Section 8)

* يتم توليد `bundle.thumbnails_jpeg` تلقائياً عند اكتمال الحزمة بحيث يكون الضلع الأطول **`640 px`** مع الحفاظ على نسبة الأبعاد (`Aspect Ratio`)، وبجودة ضغط `JPEG Quality = 80`.
* لا يتعدى حجم الصورة المصغرة الواحدة **`35–60 KB`**، مما يحمي قاعدة بيانات `SQLite` والداشبورد من التضخم أو بطء التحميل عبر الشبكة المحلية.

---

## 5. الخوارزميات التفصيلية لبوابة الجودة ومعالجة الصور

### 5.1 بوابة كشف الغباش الموزونة بالمركز (`Center-Weighted Blur Gate`)

> [!IMPORTANT]
> **لماذا الفحص في منطقة المركز وليس الصورة الكاملة؟**
> على مسافة `15–20 سم`، تكون الخلفية وراء المنصة الدوارة خارج نطاق الفوكس طبيعياً (`Natural Bokeh`). حساب تباين لابلاس على كامل إطار `2304×1296` يخلط خلفية الغرفة الضبابية مع سطح العلبة، فيخفض الرقم ظلماً للعلب الصغيرة! لذلك يُحسب التباين على **المنطقة النشطة المركزية (`Central 60% × 60% ROI`)** حيث تقع العلبة دائماً.

تُحسب درجة الحدة $\sigma_{\mathcal{L}}^2$ عبر تباين مؤثر لابلاس ثنائي الأبعاد على الصورة الرمادية لمنطقة المركز $I_c$:

$$
\sigma_{\mathcal{L}}^2 = \operatorname{Var}\!\left(\nabla^2 I_c\right) = \operatorname{Var}\!\left(\frac{\partial^2 I_c}{\partial x^2} + \frac{\partial^2 I_c}{\partial y^2}\right)
$$

#### سياسة إعادة المحاولة المحكومة (`Bounded Retry Policy — No Infinite Loops`)
يُمنع منعاً باتاً عمل حلقة `while sharpness < threshold` مفتوحة قد تُجمّد خط الإنتاج:
1. **المحاولة 1:** الالتقاط بعد `settling_delay_ms = 120 ms`. إذا كان $\sigma_{\mathcal{L}}^2 \ge T_{\text{blur}}$ ← نجاح فوري.
2. **المحاولة 2:** انتظار استقرار إضافي `60 ms` + تفريغ البافر وإعادة الالتقاط.
3. **المحاولة 3 (الأخيرة):** للكاميرا الجانبية فقط، إطلاق نبضة `autofocus_cycle()` سريعة في نطاق `Macro` ثم الالتقاط.
4. **قرار الحماية عند الاستنفاد:** إذا بقيت المحاولات الثلاث دون العتبة، **لا ينهار البرنامج**؛ بل يختار الفريم صاحب **أعلى قيمة $\sigma_{\mathcal{L}}^2$** من المحاولات الثلاث، ويضع العلامة `is_blur_warning = True` في `FrameMetadata` ليتمكن الأوركستريتور أو الذكاء الاصطناعي من اتخاذ قرار الفرز الآمن (`Reject / Manual Review Bin`).

* **القيم المبدئية لعتبة الحدة (تُضبط نهائياً بأداة `calibrate_cli.py` على الإضاءة الفعلية):**
  * الكاميرا الجانبية (`RPi Cam v3` @ `2304×1296`): `side_blur_threshold = 110.0`
  * الكاميرا العلوية (`Logitech C920` @ `1920×1080`): `top_blur_threshold = 85.0`

---

### 5.2 خط تحسين مربعات التاريخ (`OCR ROI Preprocessing Pipeline`)

```mermaid
flowchart LR
    A["Crop BGR من YOLOv8n"] --> B["فحص الأبعاد + تكبير Bicubic إذا الارتفاع < 48px"]
    B --> C["Bilateral Filter خفيف لكتم ضوضاء الحساس"]
    C --> D["تحويل BGR إلى LAB"]
    D --> E["تطبيق CLAHE على قناة L فقط"]
    E --> F["دمج القنوات والعودة إلى BGR"]
    F --> G{"نوع الطباعة (mode)"}
    G -- "inkjet / auto" --> H["Unsharp Mask قياسي (amount=0.6, sigma=1.0)"]
    G -- "debossed (محفور)" --> I["CLAHE أقوى (clip=3.5) + Unsharp عالي (amount=1.1)"]
    H --> J["مصفوفة BGR uint8 جاهزة لـ PaddleOCR"]
    I --> J
```

* **لماذا لا نستخدم `Binary Thresholding` (أبيض وأسود حاد) قبل `PaddleOCR`؟**
  لأن نماذج `PaddleOCR` الحديثة (`PP-OCRv3 / v4`) مُدرّبة على صور متعددة التدرجات (`8-bit BGR`)؛ والتحويل الثنائي الحاد (`Otsu / Adaptive Binary`) يقطع حروف الـ `Dot-Matrix` المنقطة أو يطمس ظل الحروف المحفورة (`Debossed`) تحت الإضاءة المائلة. الجمع بين `LAB-CLAHE` و `Unsharp Mask` يضاعف التباين المحلي مع الحفاظ الكامل على التدرجات الناعمة للحرف.

---

## 6. الأوامر التنفيذية، الاختبارات، وضوابط الجودة (Verification & DoD)

### 6.1 أوامر تجهيز البيئة على Raspberry Pi 5 (Bookworm 64-bit)

```bash
# 1. تثبيت حزم النظام الإلزامية للكاميرات وأدوات V4L2
sudo apt update
sudo apt install -y python3-picamera2 python3-libcamera python3-kms++ python3-opencv v4l-utils

# 2. التحقق من رؤية الكاميرتين عتادياً قبل تشغيل بايثون
rpicam-hello --list-cameras          # يجب أن يظهر: imx708 [4608x2592]
v4l2-ctl --list-devices              # يجب أن يظهر: HD Pro Webcam C920
ls -l /dev/v4l/by-id/                # التحقق من المسار الثابت لكاميرا Logitech

# 3. إنشاء البيئة الافتراضية مع وراثة حزم libcamera النظامية (إلزامي!)
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### 6.2 أوامر التطوير والاختبار على Windows أو Raspberry Pi 5

```bash
# تشغيل جميع اختبارات الوحدة والتكامل في وضع المحاكاة
pytest -v --tb=short

# فحص التنميط الثابت وجودة الكود
ruff check src/ tests/
mypy src/pharmasort_cam

# تشغيل أداة المعايرة الحية على Raspberry Pi 5 لضبط الفوكس والـ Blur Threshold
python -m pharmasort_cam.calibrate_cli --mode rpi5 --lens-pos 5.71
```

---

### 6.3 مستهدفات الأداء ومعايير القبول (`Success Criteria & SLAs`)

لا يُعتبر كود القسم 6 جاهزاً للتسليم النهائي إلا بتحقق الشروط القابلة للقياس التالية:

| المعيار | المستهدف الهندسي | طريقة التحقق |
| :--- | :--- | :--- |
| **زمن دورة التصوير الكاملة (4 زوايا + العلوية)** | `< 1.8 ثانية` صافي برمجياً (بخلاف زمن حركة موتور الستيبر نفسه) | قياس `bundle.total_cycle_ms` على `RPi 5` |
| **زمن تحسين مربع التاريخ الواحد (`preprocess_roi_for_ocr`)** | `< 8 ms` لكل `ROI` على معالج `RPi 5` | اختبار قياس الأداء في `test_preprocessor.py` |
| **استهلاك الذاكرة لكل دورة (`RAM Footprint`)** | عدم تسريب الذاكرة (`< 80 MB` زيادة مستقرة بعد 100 علبة متتالية) | اختبار حلقة ضغط `100` دورة مع `gc` |
| **منع الفريمات القديمة (`Zero Stale Frames`)** | `0%` تداخل بين صور علبتين متتاليتين في كاميرا `Logitech C920` | اختبار تبديل بطاقتين مختلفتين متتاليتين عتادياً |
| **سلامة القنوات اللونية (`BGR Fidelity`)** | ظهور اللون الأحمر أحمر والأزرق أزرق في كاميرتي `IMX708` و `C920` معاً | فحص بصري عبر `calibrate_cli.py` على علبة حمراء/زرقاء |
| **مرونة الأعطال (`Fault Isolation`)** | عدم الدخول في حلقة لا نهائية أبداً حتى مع تغطية العدسة بالكامل | اختبار وحدة بحقن صور مغبشة بالكامل (`max_retries=3`) |

---

### 6.4 حدود المسؤولية والضوابط (`Boundaries`)

* **افعل دائماً (`Always Do`):**
  * إغلاق الكاميرتين بأمان عبر `Context Manager` (`with DualCameraManager(...) as mgr:`) أو دالة `close()` في كتلة `finally` لتحرير خط الـ `CSI` ومنفذ الـ `USB`.
  * التحقق من حدود إحداثيات القص (`Bounding Box Clipping`) قبل أي عملية `Array Slicing` لمنع استثناءات الصور الفارغة في `OpenCV`.
  * تسجيل درجات الحدة (`sharpness_score`) وزمن كل لقطة في `logging` مهيكل لتسهيل تشخيص مشاكل الإضاءة أو الاهتزاز في المصنع/الصيدلية.
* **اسأل أولاً قبل التنفيذ (`Ask First`):**
  * إضافة أي مكتبة ثقيلة جديدة خارج (`numpy`, `opencv-python` / `python3-opencv`, `picamera2`).
  * تعديل أسماء الحقول في `InspectionBundle` لأنها عقد مشترك مع تيم أمير وتيم كريم وتيم زياد.
* **لا تفعل أبداً (`Never Do`):**
  * لا تفتح كاميرا `RPi Camera Module 3` عبر `cv2.VideoCapture` التقليدي على الـ Raspberry Pi 5.
  * لا تستخدم مساراً رقمياً ثابتاً مثل `cv2.VideoCapture(0)` لكاميرا `Logitech C920` على لينكس دون اكتشاف المسار عبر `/dev/v4l/by-id/`.
  * لا تطبق `Binary Thresholding` حاداً أو حدة مفرطة على الصورة الكاملة المرسلة لموديل `YOLOv8n`.

### 6.5 خارج نطاق القسم 6 (`Out of Scope — Deferred / Other Teams`)
* تحريك موتور الستيبر أو قراءة حساسات الأشعة تحت الحمراء (`IR Sensors`) مباشرة عبر `GPIO/Serial` ← **مسؤولية تيم أمير (Section 5)**.
* تحميل أوزان `YOLOv8n` أو `PaddleOCR` أو تفسير نصوص التواريخ (`EXP / MFG Parsing`) ← **مسؤولية تيم كريم (Section 7)**.
* إنشاء جداول `SQLite` أو واجهة الويب لعرض الصور ← **مسؤولية تيم زياد (Section 8)**.

---

## 7. سجل التدقيق الهندسي (ما تم تطويره من `v3.0` إلى `v3.1`)

1. **معالجة تعارض `IMX708 HDR` مع دقة `12MP`:** فصل وضع `2304×1296 HDR` (الافتراضي للكرتون اللامع عبر `IMX708.set_sensor_hdr_mode(True)`) عن وضع `4608×2592 Non-HDR`.
2. **منع انقلاب ألوان `picamera2`:** توثيق وإلزام ضبط `"format": "RGB888"` للحصول على مصفوفة `BGR` متوافقة مع `OpenCV` و `YOLOv8n`.
3. **القضاء على مشكلة الفريم القديم في `Logitech C920`:** إلزام `CAP_PROP_BUFFERSIZE = 1` مع تفريغ البافر (`grab() × 4`) واكتشاف المسار الثابت عبر `/dev/v4l/by-id/`.
4. **حسم عقد التزامن مع المنصة الدوارة:** دعم الطريقتين معاً (`capture_inspection_bundle(rotate_fn)` مع التقاط متوازٍ عند `0°` + `start_session / capture_angle / finalize_bundle`).
5. **ترقية بوابة فحص الغباش:** الحساب على المركز (`Central 60%×60%`) لمنع تضليل الخلفية، ووضع سقف محاولات (`max_retries=3`) مع نبضة ماكرو ذكية ومنع تجمّد الخط.
6. **تطوير معالج الـ OCR:** إضافة التكبير التلقائي (`Bicubic Upscaling < 48px`)، وفلتر `Bilateral` قبل `LAB-CLAHE + Unsharp Mask`، وتخصيص وضع للحفر البارز/الغائر (`debossed`)، وتدوير فوري بلا فقدان عبر `cv2.rotate`.
7. **دعم التطوير على Windows والاختبار الآلي:** إضافة طبقة `CameraBackend` بوضعَي محاكاة (`webcam_sim` و `folder_sim`)، وتوضيح شرط `--system-site-packages` على `Bookworm`.

---

## 8. برومبت جاهز لبدء التنفيذ البرمجي للقسم 6

> **"اعتمد ملف المواصفات الهندسية `SEC6_CAMERA_PREPROCESSING_HANDOFF.md (v3.1)` كمرجع وحيد للقسم 6 في مشروع PharmaSort v3.0. ابدأ بتنفيذ الحزمة البرمجية الكاملة داخل المجلد شريحة بشريحة (`contracts.py`، `config.py`، طبقة `backends/` لدعم `RPi 5` ووضع المحاكاة على `Windows`، ثم `preprocessor.py`، ثم `camera_manager.py` بطريقتي التزامن، وأداة `calibrate_cli.py`)، مع كتابة وتشغيل اختبارات `pytest` الشاملة والتحقق من اجتيازها بالكامل."**
