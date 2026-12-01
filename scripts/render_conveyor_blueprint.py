import subprocess
from pathlib import Path

WORKSPACE = Path(r"C:\Users\Adel\Desktop\Robotics")
HTML_PATH = WORKSPACE / "temp_blueprint.html"
OUT_PNG = WORKSPACE / "assets" / "pharmasort_conveyor_blueprint.png"

html = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<style>
  body {
    margin: 0; padding: 24px;
    background: #0f172a;
    font-family: 'Segoe UI', Tahoma, Arial, sans-serif;
    color: #f8fafc;
    display: flex; flex-direction: column; align-items: center;
  }
  .header {
    text-align: center; margin-bottom: 16px;
  }
  .header h1 {
    margin: 0; font-size: 28px; color: #38bdf8; letter-spacing: 0.5px;
  }
  .header p {
    margin: 4px 0 0 0; font-size: 15px; color: #94a3b8;
  }
  svg {
    background: #1e293b;
    border-radius: 16px;
    border: 2px solid #334155;
    box-shadow: 0 20px 50px rgba(0,0,0,0.5);
  }
</style>
</head>
<body>
  <div class="header">
    <h1>PharmaSort v3.0 — Conveyor Belt &amp; 360° Turntable Architecture</h1>
    <p>نظام السير الناقل + المنصة الدوارة + الكاميرتين (فوق وتحت/جانبية) + الفرز يمين/شمال | Raspberry Pi 5 (8GB) + Arduino Mega</p>
  </div>

  <svg width="1440" height="760" viewBox="0 0 1440 760" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <marker id="arrow-blue" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#38bdf8" />
      </marker>
      <marker id="arrow-green" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#22c55e" />
      </marker>
      <marker id="arrow-red" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#ef4444" />
      </marker>
    </defs>

    <!-- Background Grid -->
    <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
      <path d="M 40 0 L 0 0 0 40" fill="none" stroke="#334155" stroke-width="0.6" opacity="0.4"/>
    </pattern>
    <rect width="1440" height="760" fill="url(#grid)" />

    <!-- UPPER CHAMBER: 60 x 60 x 50 cm -->
    <rect x="60" y="40" width="1320" height="480" rx="14" fill="none" stroke="#64748b" stroke-width="2.5" stroke-dasharray="10,6" />
    <text x="1360" y="68" fill="#94a3b8" font-size="15" font-weight="bold" text-anchor="end">غرفة الفحص والفرز العلوية (أكريليك شفاف)</text>

    <!-- Conveyor Belt 1 (Infeed) -->
    <rect x="110" y="290" width="420" height="90" rx="10" fill="#334155" stroke="#475569" stroke-width="3" />
    <line x1="125" y1="335" x2="515" y2="335" stroke="#38bdf8" stroke-width="3" stroke-dasharray="14,10" marker-end="url(#arrow-blue)" />
    <text x="320" y="275" fill="#e2e8f0" font-size="16" font-weight="bold" text-anchor="middle">السير الناقل 1 (تيم كريم)</text>

    <!-- Medicine Box on Belt 1 -->
    <rect x="170" y="305" width="75" height="60" rx="6" fill="#f59e0b" stroke="#fbbf24" stroke-width="2" />
    <text x="207" y="340" fill="#0f172a" font-size="14" font-weight="bold" text-anchor="middle">علبة دواء</text>

    <!-- IR Sensor -->
    <rect x="460" y="255" width="36" height="24" rx="4" fill="#ef4444" />
    <text x="478" y="245" fill="#fca5a5" font-size="13" font-weight="bold" text-anchor="middle">IR Sensor (تيم رضا)</text>

    <!-- Entry Pusher Servo -->
    <rect x="470" y="410" width="60" height="45" rx="6" fill="#8b5cf6" stroke="#a78bfa" stroke-width="2" />
    <line x1="500" y1="410" x2="500" y2="380" stroke="#c4b5fd" stroke-width="6" />
    <text x="500" y="475" fill="#c4b5fd" font-size="14" font-weight="bold" text-anchor="middle">سيرفو الزق (تيم رضا)</text>

    <!-- Rotary Turntable (Center) -->
    <circle cx="720" cy="335" r="105" fill="#0f172a" stroke="#38bdf8" stroke-width="4" />
    <circle cx="720" cy="335" r="85" fill="#1e293b" stroke="#0284c7" stroke-width="2" stroke-dasharray="8,6" />
    <rect x="682" y="305" width="76" height="60" rx="6" fill="#f59e0b" stroke="#fbbf24" stroke-width="2" />
    <text x="720" y="340" fill="#0f172a" font-size="14" font-weight="bold" text-anchor="middle">فحص 360°</text>
    <text x="720" y="465" fill="#38bdf8" font-size="16" font-weight="bold" text-anchor="middle">المنصة الدوارة (تيم زياد)</text>

    <!-- Top Camera (above turntable) -->
    <rect x="685" y="100" width="70" height="40" rx="8" fill="#10b981" stroke="#34d399" stroke-width="2" />
    <circle cx="720" cy="120" r="10" fill="#064e3b" />
    <line x1="720" y1="140" x2="720" y2="230" stroke="#34d399" stroke-width="2" stroke-dasharray="5,5" />
    <text x="720" y="88" fill="#6ee7b7" font-size="15" font-weight="bold" text-anchor="middle">الكاميرا العلوية (تيم زياد / رضا)</text>

    <!-- Side/Bottom Angled Camera -->
    <rect x="855" y="315" width="60" height="40" rx="8" fill="#10b981" stroke="#34d399" stroke-width="2" />
    <line x1="855" y1="335" x2="770" y2="335" stroke="#34d399" stroke-width="2" stroke-dasharray="5,5" />
    <text x="900" y="378" fill="#6ee7b7" font-size="14" font-weight="bold" text-anchor="middle">كاميرا جانبية/سفلية (4 زوايا)</text>

    <!-- Conveyor Belt 2 (Outfeed) -->
    <rect x="940" y="290" width="260" height="90" rx="10" fill="#334155" stroke="#475569" stroke-width="3" />
    <line x1="955" y1="335" x2="1185" y2="335" stroke="#38bdf8" stroke-width="3" stroke-dasharray="14,10" marker-end="url(#arrow-blue)" />
    <text x="1070" y="275" fill="#e2e8f0" font-size="16" font-weight="bold" text-anchor="middle">السير الناقل 2 (تيم كريم)</text>

    <!-- Sorting Diverter Servo (Right/Left) -->
    <polygon points="1210,335 1270,280 1270,390" fill="#ec4899" stroke="#f472b6" stroke-width="2" />
    <text x="1240" y="420" fill="#f9a8d4" font-size="14" font-weight="bold" text-anchor="middle">بوابة الفرز (تيم رضا)</text>

    <!-- Valid Bin (Left/Up) -->
    <rect x="1270" y="130" width="95" height="80" rx="10" fill="#064e3b" stroke="#22c55e" stroke-width="3" />
    <text x="1317" y="165" fill="#4ade80" font-size="15" font-weight="bold" text-anchor="middle">شمال: سليم</text>
    <text x="1317" y="188" fill="#86efac" font-size="13" text-anchor="middle">Not Expired</text>
    <line x1="1220" y1="310" x2="1270" y2="195" stroke="#22c55e" stroke-width="3" marker-end="url(#arrow-green)" />

    <!-- Expired Bin (Right/Down) -->
    <rect x="1270" y="410" width="95" height="80" rx="10" fill="#7f1d1d" stroke="#ef4444" stroke-width="3" />
    <text x="1317" y="445" fill="#fca5a5" font-size="15" font-weight="bold" text-anchor="middle">يمين: منتهي</text>
    <text x="1317" y="468" fill="#fecaca" font-size="13" text-anchor="middle">Expired</text>
    <line x1="1220" y1="360" x2="1270" y2="430" stroke="#ef4444" stroke-width="3" marker-end="url(#arrow-red)" />

    <!-- LOWER BASE BAY: 10 cm Enclosed -->
    <rect x="60" y="540" width="1320" height="175" rx="14" fill="#0f172a" stroke="#38bdf8" stroke-width="3" />
    <text x="1355" y="570" fill="#38bdf8" font-size="16" font-weight="bold" text-anchor="end">القاعدة السفلية المغلقة (التحكم والكهرباء — مسؤولية تيم أمير + تيم زياد للداشبورد)</text>

    <!-- Raspberry Pi 5 (8GB) -->
    <rect x="120" y="595" width="330" height="95" rx="10" fill="#4c0519" stroke="#f43f5e" stroke-width="2.5" />
    <text x="285" y="632" fill="#fda4af" font-size="18" font-weight="bold" text-anchor="middle">Raspberry Pi 5 (8GB RAM)</text>
    <text x="285" y="658" fill="#fecdd3" font-size="13" text-anchor="middle">AI (YOLOv8n + PaddleOCR) | SQLite | Streamlit Wi-Fi</text>

    <!-- Arduino Mega 2560 -->
    <rect x="520" y="595" width="340" height="95" rx="10" fill="#042f2e" stroke="#14b8a6" stroke-width="2.5" />
    <text x="690" y="632" fill="#5eead4" font-size="18" font-weight="bold" text-anchor="middle">Arduino Mega 2560 + Drivers</text>
    <text x="690" y="658" fill="#99f6e4" font-size="13" text-anchor="middle">مواتير السيور + السيرفوهات + المنصة الدوارة + الإضاءة</text>

    <!-- Power Supply & Lighting -->
    <rect x="930" y="595" width="390" height="95" rx="10" fill="#1e1b4b" stroke="#818cf8" stroke-width="2.5" />
    <text x="1125" y="632" fill="#a5b4fc" font-size="18" font-weight="bold" text-anchor="middle">Power Bay (12V 20A SMPS + 5V/5A PSU)</text>
    <text x="1125" y="658" fill="#c7d2fe" font-size="13" text-anchor="middle">توزيع الكهرباء + الإضاءة + مراوح التبريد + E-Stop</text>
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
    "--window-size=1520,900",
    str(HTML_PATH.as_uri())
], check=True)

HTML_PATH.unlink(missing_ok=True)
print("Blueprint generated:", OUT_PNG)
