import subprocess
from pathlib import Path

WORKSPACE = Path(r"C:\Users\Adel\Desktop\Robotics")
HTML_PATH = WORKSPACE / "temp_diverter.html"
OUT_PNG = WORKSPACE / "assets" / "sorting_diverter_mechanism.png"

html = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<style>
  * { box-sizing: border-box; }
  body {
    margin: 0; padding: 0;
    width: 1920px; height: 900px;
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
  .header h1 { margin: 0; font-size: 28px; font-weight: 800; color: #38bdf8; }
  .header p { margin: 4px 0 0 0; font-size: 15px; color: #94a3b8; }
  .badge {
    background: #db2777; color: #fff; padding: 6px 16px; border-radius: 20px;
    font-size: 14px; font-weight: 700; direction: ltr;
  }
  svg { position: absolute; inset: 0; width: 1920px; height: 900px; }
</style>
</head>
<body>
  <div class="bg-grid"></div>
  <div class="header">
    <div class="badge">SORTING MECHANISM — Y-CHUTE DIVERTER GATE</div>
    <div style="text-align: right;">
      <h1>ميكانيزم الفرز في نهاية السير 2 (بوابة التوجيه Y-Chute + سيرفو MG996R)</h1>
      <p>نظرة علوية توضح كيف يفتح السيرفو مسار اليسار (سليم) أو مسار اليمين (منتهي الصلاحية) قبل نزول العلبة</p>
    </div>
  </div>

  <svg viewBox="0 0 1920 900" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <marker id="arr-green" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#22c55e"/>
      </marker>
      <marker id="arr-red" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#ef4444"/>
      </marker>
      <marker id="arr-blue" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#38bdf8"/>
      </marker>
    </defs>

    <!-- ================= LEFT PANEL: CASE 1 (NOT EXPIRED -> LEFT BIN) ================= -->
    <g>
      <rect x="60" y="130" width="870" height="710" rx="16" fill="#0f172a" stroke="#22c55e" stroke-width="2.5"/>
      <text x="495" y="175" fill="#4ade80" font-size="22" font-weight="bold" text-anchor="middle">الحالة 1: الدواء سليم (Not Expired) ← التوجيه لليسار</text>

      <!-- Conveyor 2 End -->
      <rect x="100" y="420" width="320" height="140" rx="8" fill="#1e293b" stroke="#64748b" stroke-width="2"/>
      <line x1="130" y1="490" x2="390" y2="490" stroke="#38bdf8" stroke-width="3" stroke-dasharray="10,6" marker-end="url(#arr-blue)"/>
      <text x="260" y="405" fill="#94a3b8" font-size="14" font-weight="bold" text-anchor="middle">نهاية السير 2</text>

      <!-- Medicine Box -->
      <rect x="200" y="452" width="90" height="76" rx="6" fill="#f59e0b" stroke="#fef3c7" stroke-width="2"/>
      <text x="245" y="496" fill="#0f172a" font-size="15" font-weight="bold" text-anchor="middle">علبة سليمة</text>

      <!-- Y-Chute Walls (Acrylic Guide) -->
      <polyline points="420,420 560,260 660,260" fill="none" stroke="#94a3b8" stroke-width="6"/>
      <polyline points="420,560 560,720 660,720" fill="none" stroke="#94a3b8" stroke-width="6"/>
      <polyline points="560,490 660,410" fill="none" stroke="#475569" stroke-width="5"/>
      <polyline points="560,490 660,570" fill="none" stroke="#475569" stroke-width="5"/>

      <!-- DIVERTER SERVO & PADDLE (Blocked Right, Open Left) -->
      <circle cx="560" cy="490" r="18" fill="#ec4899" stroke="#fbcfe8" stroke-width="2.5"/>
      <!-- Paddle angled down-left to block bottom path and guide up-left -->
      <line x1="560" y1="490" x2="435" y2="552" stroke="#f472b6" stroke-width="12" stroke-linecap="round"/>
      <text x="560" y="535" fill="#f9a8d4" font-size="13" font-weight="bold" text-anchor="middle">سيرفو MG996R</text>

      <!-- Path Arrow to Left (Up) Bin -->
      <path d="M 410,490 Q 490,460 580,340 L 670,340" fill="none" stroke="#22c55e" stroke-width="5" marker-end="url(#arr-green)"/>

      <!-- Left Bin (Valid - Green) -->
      <rect x="680" y="255" width="190" height="150" rx="12" fill="#064e3b" stroke="#22c55e" stroke-width="3"/>
      <text x="775" y="325" fill="#ffffff" font-size="18" font-weight="bold" text-anchor="middle">صندوق الشمال</text>
      <text x="775" y="355" fill="#86efac" font-size="14" font-weight="bold" text-anchor="middle">سليم (Not Expired)</text>

      <!-- Right Bin (Expired - Dimmed) -->
      <rect x="680" y="575" width="190" height="150" rx="12" fill="#1e293b" stroke="#475569" stroke-width="2" opacity="0.5"/>
      <text x="775" y="645" fill="#94a3b8" font-size="16" font-weight="bold" text-anchor="middle">صندوق اليمين</text>
      <text x="775" y="672" fill="#64748b" font-size="13" text-anchor="middle">(مسار مغلق بالريشة)</text>

      <text x="495" y="795" fill="#cbd5e1" font-size="15" text-anchor="middle">الريشة بتقفل مسار اليمين بزاوية 35°، فالعلبة تتزحلق تلقائياً لصندوق الشمال</text>
    </g>

    <!-- ================= RIGHT PANEL: CASE 2 (EXPIRED -> RIGHT BIN) ================= -->
    <g>
      <rect x="990" y="130" width="870" height="710" rx="16" fill="#0f172a" stroke="#ef4444" stroke-width="2.5"/>
      <text x="1425" y="175" fill="#f87171" font-size="22" font-weight="bold" text-anchor="middle">الحالة 2: الدواء منتهي الصلاحية (Expired) ← التوجيه لليمين</text>

      <!-- Conveyor 2 End -->
      <rect x="1030" y="420" width="320" height="140" rx="8" fill="#1e293b" stroke="#64748b" stroke-width="2"/>
      <line x1="1060" y1="490" x2="1320" y2="490" stroke="#38bdf8" stroke-width="3" stroke-dasharray="10,6" marker-end="url(#arr-blue)"/>
      <text x="1190" y="405" fill="#94a3b8" font-size="14" font-weight="bold" text-anchor="middle">نهاية السير 2</text>

      <!-- Medicine Box -->
      <rect x="1130" y="452" width="90" height="76" rx="6" fill="#f59e0b" stroke="#fef3c7" stroke-width="2"/>
      <text x="1175" y="496" fill="#0f172a" font-size="15" font-weight="bold" text-anchor="middle">علبة منتهية</text>

      <!-- Y-Chute Walls -->
      <polyline points="1350,420 1490,260 1590,260" fill="none" stroke="#94a3b8" stroke-width="6"/>
      <polyline points="1350,560 1490,720 1590,720" fill="none" stroke="#94a3b8" stroke-width="6"/>
      <polyline points="1490,490 1590,410" fill="none" stroke="#475569" stroke-width="5"/>
      <polyline points="1490,490 1590,570" fill="none" stroke="#475569" stroke-width="5"/>

      <!-- DIVERTER SERVO & PADDLE (Blocked Left, Open Right) -->
      <circle cx="1490" cy="490" r="18" fill="#ec4899" stroke="#fbcfe8" stroke-width="2.5"/>
      <!-- Paddle angled up-left to block top path and guide down-right -->
      <line x1="1490" y1="490" x2="1365" y2="428" stroke="#f472b6" stroke-width="12" stroke-linecap="round"/>
      <text x="1490" y="465" fill="#f9a8d4" font-size="13" font-weight="bold" text-anchor="middle">سيرفو MG996R</text>

      <!-- Path Arrow to Right (Down) Bin -->
      <path d="M 1340,490 Q 1420,520 1510,640 L 1600,640" fill="none" stroke="#ef4444" stroke-width="5" marker-end="url(#arr-red)"/>

      <!-- Left Bin (Valid - Dimmed) -->
      <rect x="1610" y="255" width="190" height="150" rx="12" fill="#1e293b" stroke="#475569" stroke-width="2" opacity="0.5"/>
      <text x="1705" y="325" fill="#94a3b8" font-size="16" font-weight="bold" text-anchor="middle">صندوق الشمال</text>
      <text x="1705" y="352" fill="#64748b" font-size="13" text-anchor="middle">(مسار مغلق بالريشة)</text>

      <!-- Right Bin (Expired - Red) -->
      <rect x="1610" y="575" width="190" height="150" rx="12" fill="#7f1d1d" stroke="#ef4444" stroke-width="3"/>
      <text x="1705" y="645" fill="#ffffff" font-size="18" font-weight="bold" text-anchor="middle">صندوق اليمين</text>
      <text x="1705" y="675" fill="#fecaca" font-size="14" font-weight="bold" text-anchor="middle">منتهي (Expired)</text>

      <text x="1425" y="795" fill="#cbd5e1" font-size="15" text-anchor="middle">الريشة بتقفل مسار الشمال بزاوية -35°، فالعلبة تتزحلق تلقائياً لصندوق اليمين</text>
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
    "--window-size=1920,900",
    str(HTML_PATH.as_uri())
], check=True)

HTML_PATH.unlink(missing_ok=True)
print("Sorting Diverter Diagram generated:", OUT_PNG)
