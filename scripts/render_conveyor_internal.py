import subprocess
from pathlib import Path

WORKSPACE = Path(r"C:\Users\Adel\Desktop\Robotics")
HTML_PATH = WORKSPACE / "temp_conveyor_internal.html"
OUT_PNG = WORKSPACE / "assets" / "conveyor_internal_mechanism.png"

html = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<style>
  * { box-sizing: border-box; }
  body {
    margin: 0; padding: 0;
    width: 1920px; height: 1080px;
    overflow: hidden;
    background: radial-gradient(circle at 50% 35%, #131f33 0%, #090e1a 80%);
    font-family: 'Segoe UI', Tahoma, Arial, sans-serif;
    color: #f8fafc;
    position: relative;
  }
  .bg-grid {
    position: absolute; inset: 0;
    background-image:
      linear-gradient(rgba(56, 189, 248, 0.05) 1px, transparent 1px),
      linear-gradient(90deg, rgba(56, 189, 248, 0.05) 1px, transparent 1px);
    background-size: 50px 50px;
  }
  .header {
    position: absolute; top: 24px; left: 48px; right: 48px;
    display: flex; justify-content: space-between; align-items: center;
    border-bottom: 1px solid rgba(56, 189, 248, 0.25);
    padding-bottom: 12px;
  }
  .header h1 { margin: 0; font-size: 30px; font-weight: 800; color: #38bdf8; }
  .header p { margin: 4px 0 0 0; font-size: 15px; color: #94a3b8; }
  .badge {
    background: #0284c7; color: #fff; padding: 6px 16px; border-radius: 20px;
    font-size: 14px; font-weight: 700; direction: ltr;
  }
  svg { position: absolute; inset: 0; width: 1920px; height: 1080px; }
</style>
</head>
<body>
  <div class="bg-grid"></div>
  <div class="header">
    <div class="badge">INTERNAL CUTAWAY &amp; ASSEMBLY — CONVEYOR BELT</div>
    <div style="text-align: right;">
      <h1>التشريح الداخلي لميكانيزم السير الناقل (Drive Roller + Slider Bed + Tensioner)</h1>
      <p>مقطع هندسي يوضح كيفية تركيب الموتور والكابلر والبلي 608ZZ واللوح الساند ومسمار الشد بدون أي انزلاق</p>
    </div>
  </div>

  <svg viewBox="0 0 1920 1080" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <filter id="shadow" x="-10%" y="-10%" width="120%" height="120%">
        <feDropShadow dx="0" dy="10" stdDeviation="10" flood-color="#000" flood-opacity="0.5"/>
      </filter>
      <linearGradient id="roller-metal" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#e2e8f0"/>
        <stop offset="50%" stop-color="#94a3b8"/>
        <stop offset="100%" stop-color="#475569"/>
      </linearGradient>
      <linearGradient id="rubber-grip" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#f97316"/>
        <stop offset="50%" stop-color="#ea580c"/>
        <stop offset="100%" stop-color="#9a3412"/>
      </linearGradient>
      <linearGradient id="slider-bed" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.45"/>
        <stop offset="100%" stop-color="#0284c7" stop-opacity="0.25"/>
      </linearGradient>
      <marker id="arr-blue" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#38bdf8"/>
      </marker>
      <marker id="arr-orange" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#fb923c"/>
      </marker>
    </defs>

    <!-- ================= SECTION 1: SIDE CUTAWAY VIEW ================= -->
    <g>
      <rect x="60" y="120" width="1800" height="445" rx="16" fill="#0f172a" stroke="#1e293b" stroke-width="2"/>
      <text x="960" y="158" fill="#38bdf8" font-size="20" font-weight="bold" text-anchor="middle">1. المقطع الجانبي الداخلي (Side Cross-Section View)</text>

      <!-- Frame Cutaway -->
      <rect x="260" y="320" width="1400" height="145" rx="12" fill="#1e293b" fill-opacity="0.45" stroke="#475569" stroke-width="2" stroke-dasharray="10,6"/>

      <!-- SLIDER BED -->
      <rect x="405" y="355" width="1110" height="22" rx="4" fill="url(#slider-bed)" stroke="#38bdf8" stroke-width="2"/>
      <text x="960" y="371" fill="#e0f2fe" font-size="14" font-weight="bold" text-anchor="middle">لوح ساند أملس (Slider Bed — أكريليك 5 مم أو ألومنيوم) لمنع هبوط السير</text>

      <!-- BELT -->
      <rect x="330" y="336" width="1260" height="16" rx="4" fill="#334155" stroke="#94a3b8" stroke-width="2"/>
      <rect x="330" y="448" width="1260" height="14" rx="4" fill="#1f2937" stroke="#64748b" stroke-width="1.5"/>
      <path d="M 330,336 A 63,63 0 0,0 330,462" fill="none" stroke="#94a3b8" stroke-width="14"/>
      <path d="M 1590,336 A 63,63 0 0,1 1590,462" fill="none" stroke="#94a3b8" stroke-width="14"/>

      <!-- DRIVE ROLLER (LEFT) -->
      <g filter="url(#shadow)">
        <circle cx="330" cy="399" r="54" fill="url(#rubber-grip)" stroke="#fdba74" stroke-width="2"/>
        <circle cx="330" cy="399" r="44" fill="url(#roller-metal)" stroke="#cbd5e1" stroke-width="2"/>
        <circle cx="330" cy="399" r="18" fill="#1e293b" stroke="#cbd5e1" stroke-width="3"/>
        <circle cx="330" cy="399" r="8" fill="#f8fafc"/>
        <path d="M 285,365 A 55,55 0 0,1 375,365" fill="none" stroke="#fb923c" stroke-width="3.5" marker-end="url(#arr-orange)"/>
      </g>

      <!-- IDLER / TENSIONER ROLLER (RIGHT) -->
      <g filter="url(#shadow)">
        <circle cx="1590" cy="399" r="50" fill="url(#roller-metal)" stroke="#cbd5e1" stroke-width="2"/>
        <circle cx="1590" cy="399" r="18" fill="#1e293b" stroke="#cbd5e1" stroke-width="3"/>
        <circle cx="1590" cy="399" r="8" fill="#f8fafc"/>
        <rect x="1575" y="387" width="85" height="24" rx="10" fill="none" stroke="#facc15" stroke-width="2" stroke-dasharray="4,3"/>
        <line x1="1605" y1="399" x2="1675" y2="399" stroke="#facc15" stroke-width="6"/>
        <rect x="1675" y="385" width="12" height="28" rx="2" fill="#eab308"/>
      </g>

      <!-- MEDICINE BOX -->
      <g filter="url(#shadow)" transform="translate(880, 250)">
        <rect x="0" y="0" width="140" height="84" rx="6" fill="#f59e0b" stroke="#fef3c7" stroke-width="2"/>
        <text x="70" y="47" fill="#0f172a" font-size="18" font-weight="bold" text-anchor="middle">علبة دواء</text>
      </g>
      <line x1="480" y1="310" x2="780" y2="310" stroke="#38bdf8" stroke-width="3" marker-end="url(#arr-blue)"/>
      <line x1="1120" y1="310" x2="1420" y2="310" stroke="#38bdf8" stroke-width="3" marker-end="url(#arr-blue)"/>

      <!-- CALLOUTS -->
      <polyline points="295,435 230,510 190,510" fill="none" stroke="#fb923c" stroke-width="2"/>
      <rect x="85" y="475" width="275" height="68" rx="8" fill="#1e293b" stroke="#fb923c" stroke-width="1.5"/>
      <text x="222" y="502" fill="#fdba74" font-size="14" font-weight="bold" text-anchor="middle">رولر القيادة + غلاف مطاطي خشن</text>
      <text x="222" y="524" fill="#cbd5e1" font-size="12" text-anchor="middle">يمسك السير من جوه لمنع الانزلاق (0% Slip)</text>

      <polyline points="620,336 620,225 550,225" fill="none" stroke="#38bdf8" stroke-width="2"/>
      <rect x="260" y="188" width="290" height="66" rx="8" fill="#1e293b" stroke="#38bdf8" stroke-width="1.5"/>
      <text x="405" y="214" fill="#7dd3fc" font-size="14" font-weight="bold" text-anchor="middle">وش السير من بره (PVC ناعم أملس)</text>
      <text x="405" y="236" fill="#cbd5e1" font-size="12" text-anchor="middle">عشان سيرفو تيم رضا يزق العلبة بسهولة</text>

      <polyline points="1681,415 1681,505 1620,505" fill="none" stroke="#facc15" stroke-width="2"/>
      <rect x="1350" y="475" width="275" height="68" rx="8" fill="#1e293b" stroke="#facc15" stroke-width="1.5"/>
      <text x="1487" y="502" fill="#fde047" font-size="14" font-weight="bold" text-anchor="middle">رولر الشد + مسمار المعايرة (Tensioner)</text>
      <text x="1487" y="524" fill="#cbd5e1" font-size="12" text-anchor="middle">لشد السير وإحكامه بسهولة على الرولرز</text>
    </g>

    <!-- ================= SECTION 2: TOP-DOWN EXPLODED ASSEMBLY ================= -->
    <g>
      <rect x="60" y="585" width="1800" height="455" rx="16" fill="#0f172a" stroke="#1e293b" stroke-width="2"/>
      <text x="960" y="625" fill="#34d399" font-size="20" font-weight="bold" text-anchor="middle">2. التجميع من الأعلى (Top-Down View: كيف يركب الموتور والكابلر والبلي في جدران السير)</text>

      <!-- Top & Bottom Frame Walls -->
      <rect x="480" y="675" width="1020" height="24" rx="3" fill="#475569" stroke="#94a3b8" stroke-width="2"/>
      <rect x="480" y="885" width="1020" height="24" rx="3" fill="#475569" stroke="#94a3b8" stroke-width="2"/>
      <text x="1020" y="692" fill="#e2e8f0" font-size="13" font-weight="bold" text-anchor="middle">الجدار الخلفي للسير (2020 Aluminum / Acrylic Wall)</text>
      <text x="1020" y="902" fill="#e2e8f0" font-size="13" font-weight="bold" text-anchor="middle">الجدار الأمامي للسير (2020 Aluminum / Acrylic Wall)</text>

      <!-- Conveyor Belt Surface -->
      <rect x="575" y="712" width="830" height="160" rx="6" fill="#1e293b" stroke="#64748b" stroke-width="2"/>
      <line x1="700" y1="792" x2="1280" y2="792" stroke="#38bdf8" stroke-width="3" stroke-dasharray="12,8" marker-end="url(#arr-blue)"/>
      <text x="1000" y="775" fill="#94a3b8" font-size="16" font-weight="bold" text-anchor="middle">مسار السير الناقل (يمين / يسار)</text>

      <!-- DRIVE ROLLER & SHAFT ASSEMBLY (LEFT) -->
      <!-- 8mm Steel Shaft passing through both bearings and extending down to coupler -->
      <rect x="571" y="662" width="10" height="275" fill="#e2e8f0"/>
      <!-- Drive Roller Cylinder -->
      <rect x="554" y="716" width="44" height="152" rx="6" fill="url(#rubber-grip)" stroke="#fdba74" stroke-width="2"/>
      <!-- 608ZZ Bearings seated inside both walls -->
      <rect x="564" y="673" width="24" height="28" rx="2" fill="#0ea5e9" stroke="#bae6fd" stroke-width="2"/>
      <rect x="564" y="883" width="24" height="28" rx="2" fill="#0ea5e9" stroke="#bae6fd" stroke-width="2"/>

      <!-- Coupler (4mm-to-8mm) + Motor Bracket + 25GA370 Motor inline at bottom -->
      <rect x="566" y="925" width="20" height="32" rx="3" fill="#a855f7" stroke="#e9d5ff" stroke-width="2"/>
      <!-- Motor Bracket (JGY-370) -->
      <rect x="530" y="958" width="92" height="10" rx="2" fill="#94a3b8"/>
      <!-- Motor Body -->
      <rect x="554" y="968" width="44" height="58" rx="5" fill="#065f46" stroke="#34d399" stroke-width="2"/>
      <text x="576" y="1002" fill="#ecfdf5" font-size="11" font-weight="bold" text-anchor="middle">25GA370</text>

      <!-- IDLER ROLLER & SHAFT ASSEMBLY (RIGHT) -->
      <rect x="1399" y="662" width="10" height="260" fill="#e2e8f0"/>
      <rect x="1382" y="716" width="44" height="152" rx="6" fill="url(#roller-metal)" stroke="#cbd5e1" stroke-width="2"/>
      <rect x="1392" y="673" width="24" height="28" rx="2" fill="#0ea5e9" stroke="#bae6fd" stroke-width="2"/>
      <rect x="1392" y="883" width="24" height="28" rx="2" fill="#0ea5e9" stroke="#bae6fd" stroke-width="2"/>

      <!-- CALLOUTS FOR SECTION 2 -->
      <!-- 608ZZ Bearing Callout -->
      <polyline points="564,687 420,687 380,687" fill="none" stroke="#38bdf8" stroke-width="2"/>
      <rect x="90" y="655" width="290" height="62" rx="8" fill="#1e293b" stroke="#38bdf8" stroke-width="1.5"/>
      <text x="235" y="681" fill="#7dd3fc" font-size="14" font-weight="bold" text-anchor="middle">رولمان بلي (608ZZ Bearing × 4 لكل سير)</text>
      <text x="235" y="703" fill="#cbd5e1" font-size="12" text-anchor="middle">بيثبت في الجدار عشان العمود يلف بسلاسة</text>

      <!-- Coupler Callout -->
      <polyline points="566,941 420,941 380,941" fill="none" stroke="#c084fc" stroke-width="2"/>
      <rect x="90" y="905" width="290" height="68" rx="8" fill="#1e293b" stroke="#c084fc" stroke-width="1.5"/>
      <text x="235" y="932" fill="#d8b4fe" font-size="14" font-weight="bold" text-anchor="middle">كابلر عمود (Coupler 4mm-to-8mm)</text>
      <text x="235" y="954" fill="#cbd5e1" font-size="12" text-anchor="middle">يربط عمود الموتور (4مم) بعمود الرولر (8مم)</text>

      <!-- Motor + Bracket Callout -->
      <polyline points="598,996 710,996" fill="none" stroke="#34d399" stroke-width="2"/>
      <rect x="710" y="960" width="330" height="68" rx="8" fill="#1e293b" stroke="#34d399" stroke-width="1.5"/>
      <text x="875" y="987" fill="#6ee7b7" font-size="14" font-weight="bold" text-anchor="middle">موتور 25GA370 12V + قاعدة تثبيت Bracket</text>
      <text x="875" y="1009" fill="#cbd5e1" font-size="12" text-anchor="middle">متثبت على الجدار الخارجي ويلف الرولر الأول مباشرة</text>

      <!-- Idler Shaft Callout -->
      <polyline points="1426,792 1530,792" fill="none" stroke="#94a3b8" stroke-width="2"/>
      <rect x="1530" y="758" width="295" height="68" rx="8" fill="#1e293b" stroke="#94a3b8" stroke-width="1.5"/>
      <text x="1677" y="785" fill="#e2e8f0" font-size="14" font-weight="bold" text-anchor="middle">الرولر الخلفي الحر (Idler Roller)</text>
      <text x="1677" y="807" fill="#cbd5e1" font-size="12" text-anchor="middle">عمود 8 مم حر الحركة على بلي 608ZZ + شداد</text>
    </g>
  </svg>
</body>
</html>
"""

with open(HTML_PATH, "w", encoding="utf-8") as f:
    f.write(html)

edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
subprocess.run([
    edge_path,
    "--headless=new",
    f"--screenshot={OUT_PNG}",
    "--window-size=1920,1080",
    str(HTML_PATH.as_uri())
], check=True)

HTML_PATH.unlink(missing_ok=True)
print("Internal Conveyor Diagram generated:", OUT_PNG)
