import subprocess
from pathlib import Path

WORKSPACE = Path(r"C:\Users\Adel\Desktop\Robotics")
HTML_PATH = WORKSPACE / "budget_v3_temp.html"
PDF_PATH = WORKSPACE / "docs" / "PharmaSort_Budget_BOM_V3.pdf"

html_content = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<title>PharmaSort v3.0 — الميزانية التفصيلية وقائمة المشتريات</title>
<style>
    @page {
        size: A4;
        margin: 14mm 13mm 14mm 13mm;
    }
    * { box-sizing: border-box; }
    body {
        font-family: 'Segoe UI', Tahoma, Arial, sans-serif;
        font-size: 9.5pt;
        line-height: 1.5;
        color: #1e293b;
        background-color: #ffffff;
        margin: 0;
        padding: 0;
        direction: rtl;
        text-align: right;
    }
    .header {
        border-bottom: 3px solid #0284c7;
        padding-bottom: 10px;
        margin-bottom: 14px;
    }
    .header h1 {
        font-size: 18pt;
        color: #0f172a;
        margin: 0 0 4px 0;
        font-weight: 800;
    }
    .header p {
        margin: 0;
        color: #475569;
        font-size: 9.5pt;
    }
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 10px;
        margin-bottom: 16px;
    }
    .kpi-card {
        background: #f8fafc;
        border: 1px solid #cbd5e1;
        border-top: 4px solid #0284c7;
        border-radius: 8px;
        padding: 8px 10px;
        text-align: center;
    }
    .kpi-card.highlight {
        background: #eff6ff;
        border-top-color: #1d4ed8;
    }
    .kpi-label {
        font-size: 8pt;
        color: #64748b;
        font-weight: 700;
    }
    .kpi-val {
        font-size: 13pt;
        color: #0f172a;
        font-weight: 800;
        margin-top: 3px;
    }
    .note-box {
        background: #f0fdf4;
        border: 1px solid #86efac;
        border-right: 4px solid #16a34a;
        border-radius: 6px;
        padding: 8px 12px;
        margin-bottom: 14px;
        font-size: 9pt;
        color: #14532d;
    }
    h2 {
        font-size: 12pt;
        color: #1e40af;
        border-right: 4px solid #2563eb;
        padding-right: 9px;
        margin: 14px 0 6px 0;
        font-weight: 700;
        page-break-after: avoid;
    }
    table {
        width: 100%;
        border-collapse: collapse;
        margin-bottom: 10px;
        font-size: 8.8pt;
        page-break-inside: avoid;
    }
    th, td {
        border: 1px solid #cbd5e1;
        padding: 5px 8px;
        text-align: right;
        vertical-align: middle;
    }
    th {
        background-color: #1e293b;
        color: #ffffff;
        font-weight: 700;
    }
    tr:nth-child(even) {
        background-color: #f8fafc;
    }
    tr.subtotal td {
        background-color: #e2e8f0;
        font-weight: 800;
        color: #0f172a;
    }
    .center { text-align: center; }
    .total-table {
        margin-top: 14px;
        border: 2px solid #0284c7;
    }
    .total-table tr.grand td {
        background-color: #0f172a;
        color: #ffffff;
        font-size: 10.5pt;
        font-weight: 800;
    }
</style>
</head>
<body>
    <div class="header">
        <h1>PharmaSort (فارما سورت) v3.0 — الميزانية التفصيلية وقائمة المشتريات (BOM)</h1>
        <p>حسبة التكاليف الفعلية بناءً على الأسعار الحية من موقع Ampere Electronics والسوق المصري</p>
    </div>

    <div class="kpi-grid">
        <div class="kpi-card highlight">
            <div class="kpi-label">الميزانية الكاملة الآمنة</div>
            <div class="kpi-val">34,000 ج.م</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">إجمالي البنود الصافي</div>
            <div class="kpi-val">33,097 ج.م</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">الماكينة + الكاميرات + الورشة</div>
            <div class="kpi-val">15,747 ج.م</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">Raspberry Pi 5 (8GB) وملحقاته</div>
            <div class="kpi-val">17,350 ج.م</div>
        </div>
    </div>

    <div class="note-box">
        <strong>ملاحظة:</strong> تم استبعاد البنود المتوفرة بالفعل لدى التيم (مكواة اللحام والقصدير، الأفوميتر، أسلاك الجمبر، الروزيتات، كابل الأردوينو، وكابل الـ 220V). كما تم اعتماد <strong>السير المسطح الأملس (PVC/Rubber)</strong> على رولرز وبلي 608ZZ لتسهيل دفع العلب بالسيرفو نحو المنصة الدوارة بدون تعرقُل.
    </div>

    <h2>1. العقل التحليلي وملحقاته (تيم أمير + تيم زياد)</h2>
    <table>
        <thead><tr><th>القطعة</th><th class="center">الكمية</th><th class="center">سعر الوحدة</th><th class="center">الإجمالي (ج.م)</th><th>المصدر / الملاحظة</th></tr></thead>
        <tbody>
            <tr><td>Raspberry Pi 5 (8GB RAM)</td><td class="center">1</td><td class="center">14,500</td><td class="center">14,500</td><td>السوق المصري (RAM / Micro Ohm)</td></tr>
            <tr><td>شاحن أصلي Raspberry Pi 27W USB-C PD (5V/5A)</td><td class="center">1</td><td class="center">1,750</td><td class="center">1,750</td><td>السوق المصري</td></tr>
            <tr><td>مبرد نشط رسمي (Official Active Cooler for Pi 5)</td><td class="center">1</td><td class="center">500</td><td class="center">500</td><td>السوق المصري</td></tr>
            <tr><td>كارت MicroSD سريع 64GB (A2 / V30)</td><td class="center">1</td><td class="center">600</td><td class="center">600</td><td>سوق الكمبيوتر</td></tr>
            <tr class="subtotal"><td colspan="3">الإجمالي الفرعي (العقل التحليلي)</td><td class="center">17,350 ج.م</td><td></td></tr>
        </tbody>
    </table>

    <h2>2. الكاميرات الاحترافية (تيم زياد للتثبيت + تيم رضا للصور)</h2>
    <table>
        <thead><tr><th>القطعة</th><th class="center">الكمية</th><th class="center">سعر الوحدة</th><th class="center">الإجمالي (ج.م)</th><th>المصدر / الملاحظة</th></tr></thead>
        <tbody>
            <tr><td><strong>الجانبية (تاريخ الصلاحية):</strong> RPi Camera Module 3 (12MP Sony IMX708 + HDR)</td><td class="center">1</td><td class="center">2,300</td><td class="center">2,300</td><td>RAM / Micro Ohm</td></tr>
            <tr><td>كابل تحويل RPi 5 CSI (22-pin to 15-pin, 30cm)</td><td class="center">1</td><td class="center">150</td><td class="center">150</td><td>RAM / Micro Ohm</td></tr>
            <tr><td><strong>العلوية (بيانات الوش):</strong> Logitech C920 / C922 Pro HD (USB)</td><td class="center">1</td><td class="center">3,000</td><td class="center">3,000</td><td>مول البستان / أمازون مصر</td></tr>
            <tr class="subtotal"><td colspan="3">الإجمالي الفرعي (الكاميرات)</td><td class="center">5,450 ج.م</td><td></td></tr>
        </tbody>
    </table>

    <h2>3. الكنترول والكهرباء والإضاءة (تيم أمير)</h2>
    <table>
        <thead><tr><th>القطعة</th><th class="center">الكمية</th><th class="center">سعر الوحدة</th><th class="center">الإجمالي (ج.م)</th><th>المصدر / الملاحظة</th></tr></thead>
        <tbody>
            <tr><td>Arduino MEGA 2560 CH340</td><td class="center">1</td><td class="center">1,150</td><td class="center">1,150</td><td>أمبير إلكترونيكس (متوفر)</td></tr>
            <tr><td>باور سبلاي 12V 20A SMPS</td><td class="center">1</td><td class="center">435</td><td class="center">435</td><td>أمبير إلكترونيكس</td></tr>
            <tr><td>منظم جهد Step-Down 5A (XL4015) لتغذية السيرفوهات</td><td class="center">1</td><td class="center">95</td><td class="center">95</td><td>سوق الإلكترونيات</td></tr>
            <tr><td>مفتاح طوارئ E-Stop (XB2-BS542)</td><td class="center">1</td><td class="center">65</td><td class="center">65</td><td>أمبير إلكترونيكس (متوفر)</td></tr>
            <tr><td>مفتاح تشغيل رئيسي Rocker Switch 16A (KCD3)</td><td class="center">1</td><td class="center">12</td><td class="center">12</td><td>أمبير إلكترونيكس (متوفر)</td></tr>
            <tr><td>مراوح تبريد للقاعدة (6025 Cooling Fan 12Vdc)</td><td class="center">2</td><td class="center">60</td><td class="center">120</td><td>أمبير إلكترونيكس (متوفر)</td></tr>
            <tr><td>موديول MOSFET 400W Trigger للتحكم في الإضاءة</td><td class="center">1</td><td class="center">45</td><td class="center">45</td><td>أمبير إلكترونيكس (متوفر)</td></tr>
            <tr><td>شريط إضاءة LED 12V أبيض نقي (2 متر)</td><td class="center">1</td><td class="center">150</td><td class="center">150</td><td>باب اللوق</td></tr>
            <tr><td>أسلاك باور سميكة 1.5 مم (5 متر) + هيت شيرنك + أفيز بلاستيك</td><td class="center">1 طقم</td><td class="center">100</td><td class="center">100</td><td>سوق الكهرباء</td></tr>
            <tr class="subtotal"><td colspan="3">الإجمالي الفرعي (الكهرباء والكنترول)</td><td class="center">2,172 ج.م</td><td></td></tr>
        </tbody>
    </table>

    <h2>4. حركة السيور — السير 1 والسير 2 (تيم كريم)</h2>
    <table>
        <thead><tr><th>القطعة</th><th class="center">الكمية</th><th class="center">سعر الوحدة</th><th class="center">الإجمالي (ج.م)</th><th>المصدر / الملاحظة</th></tr></thead>
        <tbody>
            <tr><td>موتور جير 25GA370 DC 12V (130RPM)</td><td class="center">2</td><td class="center">250</td><td class="center">500</td><td>أمبير إلكترونيكس (متوفر)</td></tr>
            <tr><td>درايفر مواتير L298N Dual H-Bridge</td><td class="center">1</td><td class="center">135</td><td class="center">135</td><td>أمبير إلكترونيكس (متوفر)</td></tr>
            <tr><td>قاعدة تثبيت موتور JGY-370 / 370 Bracket بالمسامير</td><td class="center">2</td><td class="center">75</td><td class="center">150</td><td>أمبير إلكترونيكس (متوفر)</td></tr>
            <tr><td>كابلر عمود (Shaft Coupler 4mm-to-8mm)</td><td class="center">2</td><td class="center">47</td><td class="center">94</td><td>أمبير إلكترونيكس (متوفر)</td></tr>
            <tr><td>رولمان بلي للرولرز (F608ZZ Ball Bearing 8×22×7)</td><td class="center">8</td><td class="center">25</td><td class="center">200</td><td>أمبير إلكترونيكس (متوفر)</td></tr>
            <tr><td>مواسير رولرز (4 رولر PVC/ألومنيوم + أكس 8 مم)</td><td class="center">4</td><td class="center">80</td><td class="center">320</td><td>ورشة / شارع الجمهورية</td></tr>
            <tr><td>سير PVC مسطح أملس (للسير 1 + السير 2)</td><td class="center">2 سير</td><td class="center">200</td><td class="center">400</td><td>شارع الجمهورية / السبتية</td></tr>
            <tr class="subtotal"><td colspan="3">الإجمالي الفرعي (حركة السيور)</td><td class="center">1,799 ج.م</td><td></td></tr>
        </tbody>
    </table>

    <h2>5. الاكتشاف والزق وميكانيزم الفرز (تيم رضا)</h2>
    <table>
        <thead><tr><th>القطعة</th><th class="center">الكمية</th><th class="center">سعر الوحدة</th><th class="center">الإجمالي (ج.م)</th><th>المصدر / الملاحظة</th></tr></thead>
        <tbody>
            <tr><td>حساس ضوئي E18-D80NK Infrared Photoelectric</td><td class="center">2</td><td class="center">210</td><td class="center">420</td><td>أمبير إلكترونيكس (متوفر)</td></tr>
            <tr><td>سيرفو تروس معدن MG996R (11kg/cm) (دخول + خروج + بوابة فرز)</td><td class="center">3</td><td class="center">195</td><td class="center">585</td><td>أمبير إلكترونيكس (متوفر)</td></tr>
            <tr><td>أذرع دفع وبوابة توجيه + هورن معدن (ليزر / 3D Print)</td><td class="center">1 طقم</td><td class="center">180</td><td class="center">180</td><td>ورشة ليزر / طباعة 3D</td></tr>
            <tr class="subtotal"><td colspan="3">الإجمالي الفرعي (الاكتشاف والفرز)</td><td class="center">1,185 ج.م</td><td></td></tr>
        </tbody>
    </table>

    <h2>6. المنصة الدوارة (تيم زياد)</h2>
    <table>
        <thead><tr><th>القطعة</th><th class="center">الكمية</th><th class="center">سعر الوحدة</th><th class="center">الإجمالي (ج.م)</th><th>المصدر / الملاحظة</th></tr></thead>
        <tbody>
            <tr><td>موتور ستيبر Nema 17 (17HS4023)</td><td class="center">1</td><td class="center">310</td><td class="center">310</td><td>أمبير إلكترونيكس (متوفر)</td></tr>
            <tr><td>درايفر ستيبر DRV8825 + Heatsink + بوردة التوسعة</td><td class="center">1 طقم</td><td class="center">120</td><td class="center">120</td><td>أمبير إلكترونيكس (متوفر)</td></tr>
            <tr><td>بكرة GT2 16T (5mm Bore) + بكرة شد GT2 20T</td><td class="center">1 طقم</td><td class="center">65</td><td class="center">65</td><td>أمبير إلكترونيكس (متوفر)</td></tr>
            <tr><td>سير GT2 + بكرة قرص كبيرة مطبوعة 3D</td><td class="center">1 طقم</td><td class="center">120</td><td class="center">120</td><td>أمبير + طباعة 3D</td></tr>
            <tr><td>رولمان بلي محوري للمنصة (Lazy Susan / 608ZZ)</td><td class="center">1</td><td class="center">100</td><td class="center">100</td><td>شارع الجمهورية / أمبير</td></tr>
            <tr><td>قرص المنصة الدوارة (15 سم) + حامل الكاميرتين</td><td class="center">1 طقم</td><td class="center">150</td><td class="center">150</td><td>ورشة الليزر</td></tr>
            <tr class="subtotal"><td colspan="3">الإجمالي الفرعي (المنصة الدوارة)</td><td class="center">865 ج.م</td><td></td></tr>
        </tbody>
    </table>

    <h2>7. الهيكل والشاسيه والورشة (60×60×60 سم)</h2>
    <table>
        <thead><tr><th>البند</th><th class="center">الكمية</th><th class="center">سعر الوحدة</th><th class="center">الإجمالي (ج.م)</th><th>المصدر / الملاحظة</th></tr></thead>
        <tbody>
            <tr><td>بروفايل ألومنيوم 2020 أسود مستورد (1 متر)</td><td class="center">4 قطع</td><td class="center">299</td><td class="center">1,196</td><td>أمبير إلكترونيكس (متوفر)</td></tr>
            <tr><td>صواميل M4 Spring T-Nut لبروفايل 2020</td><td class="center">40 قطعة</td><td class="center">5</td><td class="center">200</td><td>أمبير إلكترونيكس (متوفر)</td></tr>
            <tr><td>زوايا ربط L-Bracket + مسامير Allen M4</td><td class="center">20 طقم</td><td class="center">15</td><td class="center">300</td><td>شارع الجمهورية / أمبير</td></tr>
            <tr><td>مفصلات (Flag Hinges) + مقبض ومغناطيس للباب</td><td class="center">2</td><td class="center">40</td><td class="center">80</td><td>أمبير / موان</td></tr>
            <tr><td>ألواح أكريليك شفاف 3 مم (للغرفة + صناديق الفرز)</td><td class="center">1 طقم</td><td class="center">1,100</td><td class="center">1,100</td><td>ورشة الليزر</td></tr>
            <tr><td>ألواح خشب MDF / كلادنج للقاعدة المغلقة (10 سم)</td><td class="center">1 طقم</td><td class="center">400</td><td class="center">400</td><td>ورشة الليزر</td></tr>
            <tr><td>مصنعية الورشة والتجميع الميكانيكي واللحامات</td><td class="center">—</td><td class="center">1,000</td><td class="center">1,000</td><td>الورشة</td></tr>
            <tr class="subtotal"><td colspan="3">الإجمالي الفرعي (الهيكل والورشة)</td><td class="center">4,276 ج.م</td><td></td></tr>
        </tbody>
    </table>

    <table class="total-table">
        <tbody>
            <tr><td>تكلفة الماكينة والورشة والكهرباء والكاميرات (بدون Raspberry Pi 5)</td><td class="center" style="width:160px;"><strong>15,747 ج.م</strong></td></tr>
            <tr><td>تكلفة Raspberry Pi 5 (8GB) وملحقاته</td><td class="center"><strong>17,350 ج.م</strong></td></tr>
            <tr><td>الإجمالي الصافي لكل البنود</td><td class="center"><strong>33,097 ج.م</strong></td></tr>
            <tr><td>احتياطي طوارئ (نثريات، صمغ، قطع غيار، مواصلات)</td><td class="center"><strong>~903 ج.م</strong></td></tr>
            <tr class="grand"><td>الميزانية الكاملة الآمنة للمشروع</td><td class="center">34,000 ج.م</td></tr>
        </tbody>
    </table>
</body>
</html>
"""

with open(HTML_PATH, "w", encoding="utf-8") as f:
    f.write(html_content)

edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
subprocess.run([
    edge_path,
    "--headless=new",
    "--disable-gpu",
    "--no-sandbox",
    f"--print-to-pdf={PDF_PATH}",
    str(HTML_PATH.as_uri())
], check=True)

HTML_PATH.unlink(missing_ok=True)
print("Budget PDF generated:", PDF_PATH)
