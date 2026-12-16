import subprocess
from pathlib import Path

WORKSPACE = Path(r"C:\Users\Adel\Desktop\Robotics")
HTML_PATH = WORKSPACE / "temp_blueprint_pro.html"
OUT_PNG = WORKSPACE / "assets" / "pharmasort_conveyor_blueprint.png"

html = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<style>
  * { box-sizing: border-box; }
  body {
    margin: 0;
    padding: 0;
    width: 1920px;
    height: 1080px;
    overflow: hidden;
    background: radial-gradient(circle at 50% 35%, #162238 0%, #0b1120 75%, #060a14 100%);
    font-family: 'Segoe UI', Tahoma, Arial, sans-serif;
    color: #f8fafc;
    position: relative;
  }

  /* Blueprint subtle grid */
  .bg-grid {
    position: absolute;
    inset: 0;
    background-image:
      linear-gradient(rgba(56, 189, 248, 0.05) 1px, transparent 1px),
      linear-gradient(90deg, rgba(56, 189, 248, 0.05) 1px, transparent 1px),
      linear-gradient(rgba(56, 189, 248, 0.025) 1px, transparent 1px),
      linear-gradient(90deg, rgba(56, 189, 248, 0.025) 1px, transparent 1px);
    background-size: 100px 100px, 100px 100px, 20px 20px, 20px 20px;
    pointer-events: none;
  }

  /* Header Bar */
  .header {
    position: absolute;
    top: 28px;
    left: 48px;
    right: 48px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-bottom: 1px solid rgba(56, 189, 248, 0.25);
    padding-bottom: 16px;
    z-index: 10;
  }
  .title-block {
    text-align: right;
  }
  .title-badge {
    display: inline-block;
    background: linear-gradient(90deg, #0284c7, #2563eb);
    color: #fff;
    font-size: 13px;
    font-weight: 700;
    padding: 4px 12px;
    border-radius: 20px;
    letter-spacing: 0.8px;
    margin-bottom: 6px;
  }
  .title-block h1 {
    margin: 0;
    font-size: 32px;
    font-weight: 800;
    background: linear-gradient(90deg, #ffffff, #bae6fd);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }
  .title-block p {
    margin: 4px 0 0 0;
    font-size: 15px;
    color: #94a3b8;
  }
  .specs-pills {
    display: flex;
    gap: 12px;
    direction: ltr;
  }
  .pill {
    background: rgba(15, 23, 42, 0.85);
    border: 1px solid rgba(56, 189, 248, 0.35);
    border-radius: 10px;
    padding: 8px 16px;
    text-align: center;
    box-shadow: 0 4px 15px rgba(0,0,0,0.3);
  }
  .pill .label { font-size: 11px; color: #64748b; text-transform: uppercase; font-weight: 700; }
  .pill .val { font-size: 15px; color: #38bdf8; font-weight: 800; margin-top: 2px; }

  /* Footer Legend */
  .footer {
    position: absolute;
    bottom: 24px;
    left: 48px;
    right: 48px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: rgba(15, 23, 42, 0.82);
    border: 1px solid rgba(148, 163, 184, 0.2);
    border-radius: 14px;
    padding: 14px 24px;
    backdrop-filter: blur(10px);
    z-index: 10;
  }
  .team-chip {
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 14px;
  }
  .dot {
    width: 14px;
    height: 14px;
    border-radius: 4px;
  }
  .team-name { font-weight: 800; color: #f1f5f9; }
  .team-role { color: #94a3b8; font-size: 13px; }

  svg {
    position: absolute;
    inset: 0;
    width: 1920px;
    height: 1080px;
  }
</style>
</head>
<body>
  <div class="bg-grid"></div>

  <div class="header">
    <div class="specs-pills">
      <div class="pill"><div class="label">COMPUTE CORE</div><div class="val">Raspberry Pi 5 (8GB)</div></div>
      <div class="pill"><div class="label">CONTROLLER</div><div class="val">Arduino Mega 2560</div></div>
      <div class="pill"><div class="label">AI PIPELINE</div><div class="val">YOLOv8n + PaddleOCR</div></div>
      <div class="pill"><div class="label">INSPECTION</div><div class="val">360° Dual-Cam Stage</div></div>
    </div>
    <div class="title-block">
      <div class="title-badge">PHARMASORT v3.0 — INDUSTRIAL CAD ARCHITECTURE</div>
      <h1>المخطط الهندسي ثلاثي الأبعاد لمحطة PharmaSort (فارما سورت)</h1>
      <p>نظام السير الناقل المزدوج + ذراع الدفع + المنصة الدوارة 360° بالكاميرتين + الفرز الآلي (يمين/شمال)</p>
    </div>
  </div>

  <svg viewBox="0 0 1920 1080" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <!-- Shadows & Glows -->
      <filter id="shadow-lg" x="-15%" y="-15%" width="130%" height="130%">
        <feDropShadow dx="0" dy="18" stdDeviation="16" flood-color="#000000" flood-opacity="0.65"/>
      </filter>
      <filter id="glow-blue" x="-30%" y="-30%" width="160%" height="160%">
        <feGaussianBlur stdDeviation="6" result="blur"/>
        <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
      </filter>
      <filter id="glow-green" x="-30%" y="-30%" width="160%" height="160%">
        <feGaussianBlur stdDeviation="5" result="blur"/>
        <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
      </filter>
      <filter id="glow-red" x="-30%" y="-30%" width="160%" height="160%">
        <feGaussianBlur stdDeviation="5" result="blur"/>
        <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
      </filter>

      <!-- Metallic & Surface Gradients -->
      <linearGradient id="metal-top" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#334155"/>
        <stop offset="100%" stop-color="#1e293b"/>
      </linearGradient>
      <linearGradient id="metal-front" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#1e293b"/>
        <stop offset="100%" stop-color="#0f172a"/>
      </linearGradient>
      <linearGradient id="metal-side" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#0f172a"/>
        <stop offset="100%" stop-color="#020617"/>
      </linearGradient>

      <linearGradient id="belt-grad" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0%" stop-color="#1f2937"/>
        <stop offset="50%" stop-color="#374151"/>
        <stop offset="100%" stop-color="#1f2937"/>
      </linearGradient>

      <linearGradient id="alu-rail" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#cbd5e1"/>
        <stop offset="50%" stop-color="#94a3b8"/>
        <stop offset="100%" stop-color="#475569"/>
      </linearGradient>

      <linearGradient id="box-top" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#fde68a"/>
        <stop offset="100%" stop-color="#f59e0b"/>
      </linearGradient>
      <linearGradient id="box-front" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#d97706"/>
        <stop offset="100%" stop-color="#b45309"/>
      </linearGradient>
      <linearGradient id="box-side" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#92400e"/>
        <stop offset="100%" stop-color="#78350f"/>
      </linearGradient>

      <linearGradient id="cam-cone" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#10b981" stop-opacity="0.38"/>
        <stop offset="100%" stop-color="#10b981" stop-opacity="0.02"/>
      </linearGradient>

      <linearGradient id="acrylic-glass" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#e0f2fe" stop-opacity="0.10"/>
        <stop offset="50%" stop-color="#38bdf8" stop-opacity="0.03"/>
        <stop offset="100%" stop-color="#bae6fd" stop-opacity="0.08"/>
      </linearGradient>

      <!-- Markers -->
      <marker id="arr-cyan" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#38bdf8"/>
      </marker>
      <marker id="arr-green" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#22c55e"/>
      </marker>
      <marker id="arr-red" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
        <path d="M 0 1 L 10 5 L 0 9 z" fill="#ef4444"/>
      </marker>
    </defs>

    <!-- ================= 1. ENCLOSED LOWER ELECTRICAL & COMPUTE BAY (3D ISOMETRIC) ================= -->
    <g filter="url(#shadow-lg)">
      <!-- Base Top Deck -->
      <polygon points="240,680 1440,510 1720,660 520,860" fill="url(#metal-top)" stroke="#475569" stroke-width="2"/>
      <!-- Base Front Face (Left-Front) -->
      <polygon points="240,680 520,860 520,975 240,795" fill="url(#metal-front)" stroke="#334155" stroke-width="2"/>
      <!-- Base Right Face (Right-Front) -->
      <polygon points="520,860 1720,660 1720,775 520,975" fill="url(#metal-side)" stroke="#334155" stroke-width="2"/>
      <!-- Aluminum Trim Edge -->
      <polyline points="240,680 520,860 1720,660" fill="none" stroke="#38bdf8" stroke-width="2.5" opacity="0.7"/>
    </g>

    <!-- Cutaway Window Inside Base Bay showing RPi 5, Arduino Mega, SMPS -->
    <g>
      <!-- Cutaway recess -->
      <polygon points="560,875 1180,772 1180,852 560,955" fill="#070b14" stroke="#38bdf8" stroke-width="1.5" stroke-dasharray="6,4"/>

      <!-- Raspberry Pi 5 (8GB) PCB -->
      <g transform="translate(595, 875) skewY(-9.5)">
        <rect x="0" y="0" width="145" height="62" rx="4" fill="#065f46" stroke="#10b981" stroke-width="1.5"/>
        <rect x="42" y="14" width="32" height="32" rx="2" fill="#94a3b8" stroke="#cbd5e1" stroke-width="1"/>
        <text x="58" y="34" fill="#0f172a" font-size="9" font-weight="bold" text-anchor="middle">RPi 5</text>
        <!-- USB Ports -->
        <rect x="118" y="8" width="22" height="18" fill="#cbd5e1"/>
        <rect x="118" y="34" width="22" height="18" fill="#cbd5e1"/>
        <text x="72" y="-8" fill="#34d399" font-size="11" font-weight="bold" text-anchor="middle">Raspberry Pi 5 (8GB)</text>
      </g>

      <!-- Arduino Mega 2560 PCB -->
      <g transform="translate(780, 845) skewY(-9.5)">
        <rect x="0" y="0" width="160" height="62" rx="4" fill="#0e7490" stroke="#22d3ee" stroke-width="1.5"/>
        <rect x="55" y="18" width="26" height="26" fill="#1e293b"/>
        <rect x="10" y="8" width="18" height="44" fill="#1e293b"/>
        <rect x="132" y="12" width="22" height="20" fill="#cbd5e1"/>
        <text x="80" y="-8" fill="#67e8f9" font-size="11" font-weight="bold" text-anchor="middle">Arduino Mega 2560</text>
      </g>

      <!-- 12V 20A SMPS Power Supply -->
      <g transform="translate(975, 813) skewY(-9.5)">
        <rect x="0" y="0" width="175" height="62" rx="4" fill="#334155" stroke="#94a3b8" stroke-width="1.5"/>
        <!-- Ventilation holes -->
        <circle cx="25" cy="20" r="4" fill="#0f172a"/><circle cx="45" cy="20" r="4" fill="#0f172a"/><circle cx="65" cy="20" r="4" fill="#0f172a"/>
        <circle cx="25" cy="40" r="4" fill="#0f172a"/><circle cx="45" cy="40" r="4" fill="#0f172a"/><circle cx="65" cy="40" r="4" fill="#0f172a"/>
        <text x="125" y="35" fill="#e2e8f0" font-size="11" font-weight="bold" text-anchor="middle">12V 20A SMPS</text>
        <text x="87" y="-8" fill="#cbd5e1" font-size="11" font-weight="bold" text-anchor="middle">Power &amp; Drivers Bay</text>
      </g>

      <!-- E-Stop Button on Front Left -->
      <g transform="translate(310, 745)">
        <ellipse cx="0" cy="0" rx="22" ry="13" fill="#eab308" stroke="#ca8a04" stroke-width="2"/>
        <ellipse cx="0" cy="-6" rx="15" ry="9" fill="#ef4444" stroke="#991b1b" stroke-width="2"/>
        <text x="0" y="28" fill="#fca5a5" font-size="12" font-weight="bold" text-anchor="middle">E-STOP</text>
      </g>
    </g>

    <!-- ================= 2. CONVEYOR BELT 1 (INFEED - LEFT TO CENTER) ================= -->
    <g filter="url(#shadow-lg)">
      <!-- Conveyor Support Legs -->
      <rect x="330" y="640" width="16" height="55" fill="url(#alu-rail)"/>
      <rect x="640" y="595" width="16" height="55" fill="url(#alu-rail)"/>

      <!-- Belt Frame Side -->
      <polygon points="300,615 710,555 710,590 300,650" fill="#475569" stroke="#94a3b8" stroke-width="1.5"/>
      <!-- Belt Top Surface -->
      <polygon points="270,585 680,525 710,555 300,615" fill="url(#belt-grad)" stroke="#64748b" stroke-width="2"/>
      <!-- Rollers -->
      <ellipse cx="290" cy="625" rx="10" ry="15" fill="#94a3b8"/>
      <ellipse cx="695" cy="568" rx="10" ry="15" fill="#94a3b8"/>

      <!-- Motion Arrows on Belt 1 -->
      <line x1="340" y1="590" x2="620" y2="550" stroke="#38bdf8" stroke-width="3" stroke-dasharray="12,8" marker-end="url(#arr-cyan)" filter="url(#glow-blue)"/>

      <!-- Medicine Box 1 (Entering) -->
      <g transform="translate(380, 520)">
        <polygon points="0,25 55,17 75,32 20,40" fill="url(#box-top)" stroke="#fef3c7" stroke-width="1"/>
        <polygon points="0,25 20,40 20,78 0,63" fill="url(#box-front)"/>
        <polygon points="20,40 75,32 75,70 20,78" fill="url(#box-side)"/>
        <text x="48" y="56" fill="#fef3c7" font-size="9" font-weight="bold" transform="skewY(-8)" text-anchor="middle">RX BOX</text>
      </g>

      <!-- Medicine Box 2 (At Sensor / Pusher Zone) -->
      <g transform="translate(590, 492)">
        <polygon points="0,25 55,17 75,32 20,40" fill="url(#box-top)" stroke="#fef3c7" stroke-width="1"/>
        <polygon points="0,25 20,40 20,78 0,63" fill="url(#box-front)"/>
        <polygon points="20,40 75,32 75,70 20,78" fill="url(#box-side)"/>
      </g>
    </g>

    <!-- IR Sensor & Entry Pusher Servo (Team Reda) -->
    <g>
      <!-- IR Sensor Post -->
      <rect x="575" y="505" width="8" height="45" fill="#94a3b8"/>
      <rect x="570" y="495" width="18" height="14" rx="2" fill="#ef4444" stroke="#fca5a5"/>
      <line x1="588" y1="502" x2="625" y2="532" stroke="#ef4444" stroke-width="2" stroke-dasharray="4,3" filter="url(#glow-red)"/>

      <!-- Pusher Servo Arm -->
      <g transform="translate(565, 575)">
        <rect x="0" y="0" width="42" height="30" rx="4" fill="#7c3aed" stroke="#c4b5fd" stroke-width="1.5"/>
        <line x1="21" y1="0" x2="45" y2="-35" stroke="#ddd6fe" stroke-width="6" stroke-linecap="round"/>
        <rect x="35" y="-42" width="22" height="10" rx="2" fill="#a78bfa" transform="rotate(-15 45 -35)"/>
      </g>
    </g>

    <!-- ================= 3. 360° ROTARY TURNTABLE & DUAL CAMERAS (CENTER) ================= -->
    <g filter="url(#shadow-lg)">
      <!-- Turntable Pedestal -->
      <ellipse cx="870" cy="590" rx="115" ry="52" fill="#0f172a" stroke="#38bdf8" stroke-width="2.5"/>
      <path d="M 755,590 L 755,615 A 115,52 0 0,0 985,615 L 985,590 Z" fill="#1e293b" stroke="#334155"/>
      <!-- Rotating Disc -->
      <ellipse cx="870" cy="582" rx="102" ry="44" fill="#1e293b" stroke="#0ea5e9" stroke-width="2"/>
      <ellipse cx="870" cy="582" rx="80" ry="34" fill="none" stroke="#38bdf8" stroke-width="1.5" stroke-dasharray="8,6"/>

      <!-- Rotation Curved Arrow -->
      <path d="M 795,605 A 95,42 0 0,0 945,605" fill="none" stroke="#38bdf8" stroke-width="3" marker-end="url(#arr-cyan)" filter="url(#glow-blue)"/>

      <!-- Medicine Box on Turntable -->
      <g transform="translate(835, 515)">
        <polygon points="0,25 58,17 78,32 20,40" fill="url(#box-top)" stroke="#ffffff" stroke-width="1.5"/>
        <polygon points="0,25 20,40 20,78 0,63" fill="url(#box-front)"/>
        <polygon points="20,40 78,32 78,70 20,78" fill="url(#box-side)"/>
        <!-- Expiry Date Label Highlight -->
        <rect x="28" y="45" width="38" height="14" rx="2" fill="#ffffff" opacity="0.9" transform="skewY(-8)"/>
        <text x="47" y="55" fill="#dc2626" font-size="8" font-weight="bold" transform="skewY(-8)" text-anchor="middle">EXP 10/26</text>
      </g>

      <!-- Overhead Camera Arch / Mount (Team Ziad) -->
      <polyline points="750,585 750,275 870,275 870,310" fill="none" stroke="url(#alu-rail)" stroke-width="10" stroke-linejoin="round"/>
      <!-- Grazing LED Light Ring -->
      <ellipse cx="870" cy="360" rx="48" ry="18" fill="none" stroke="#fef08a" stroke-width="4" filter="url(#glow-blue)"/>

      <!-- TOP CAMERA -->
      <g transform="translate(842, 305)">
        <rect x="0" y="0" width="56" height="38" rx="6" fill="#065f46" stroke="#34d399" stroke-width="2"/>
        <circle cx="28" cy="38" r="11" fill="#0f172a" stroke="#6ee7b7" stroke-width="2"/>
        <circle cx="28" cy="38" r="5" fill="#10b981"/>
      </g>
      <!-- Top Camera FOV Cone -->
      <polygon points="870,348 795,570 945,570" fill="url(#cam-cone)"/>

      <!-- SIDE / BOTTOM ANGLED CAMERA (4 Angles) -->
      <g transform="translate(970, 485)">
        <rect x="0" y="0" width="46" height="32" rx="5" fill="#065f46" stroke="#34d399" stroke-width="2" transform="rotate(20)"/>
        <circle cx="0" cy="20" r="8" fill="#0f172a" stroke="#6ee7b7" stroke-width="2"/>
      </g>
      <!-- Side Camera FOV -->
      <polygon points="972,505 870,545 870,595" fill="url(#cam-cone)"/>
    </g>

    <!-- ================= 4. CONVEYOR BELT 2 (OUTFEED) & SORTING DIVERTER (RIGHT) ================= -->
    <g filter="url(#shadow-lg)">
      <!-- Conveyor 2 Legs -->
      <rect x="1040" y="545" width="16" height="55" fill="url(#alu-rail)"/>
      <rect x="1310" y="505" width="16" height="55" fill="url(#alu-rail)"/>

      <!-- Belt 2 Frame -->
      <polygon points="1015,515 1350,465 1350,500 1015,550" fill="#475569" stroke="#94a3b8" stroke-width="1.5"/>
      <!-- Belt 2 Top -->
      <polygon points="985,485 1320,435 1350,465 1015,515" fill="url(#belt-grad)" stroke="#64748b" stroke-width="2"/>

      <!-- Motion Arrow on Belt 2 -->
      <line x1="1040" y1="490" x2="1280" y2="455" stroke="#38bdf8" stroke-width="3" stroke-dasharray="12,8" marker-end="url(#arr-cyan)" filter="url(#glow-blue)"/>

      <!-- Exit Pusher Servo (from Turntable to Belt 2) -->
      <g transform="translate(940, 455)">
        <rect x="0" y="0" width="38" height="26" rx="4" fill="#7c3aed" stroke="#c4b5fd" stroke-width="1.5"/>
        <line x1="19" y1="26" x2="45" y2="48" stroke="#ddd6fe" stroke-width="5" stroke-linecap="round"/>
      </g>

      <!-- Sorting Diverter Gate (Servo Paddle) -->
      <g transform="translate(1335, 445)">
        <circle cx="0" cy="0" r="14" fill="#ec4899" stroke="#fbcfe8" stroke-width="2"/>
        <line x1="0" y1="0" x2="55" y2="-28" stroke="#f472b6" stroke-width="7" stroke-linecap="round"/>
      </g>

      <!-- LEFT PATH: NOT EXPIRED / VALID BIN (GREEN) -->
      <g>
        <path d="M 1340,445 Q 1410,415 1470,385" fill="none" stroke="#22c55e" stroke-width="4" marker-end="url(#arr-green)" filter="url(#glow-green)"/>
        <!-- Green Bin 3D -->
        <g transform="translate(1475, 340)">
          <polygon points="0,25 110,8 145,30 35,47" fill="#064e3b" stroke="#22c55e" stroke-width="2"/>
          <polygon points="0,25 35,47 35,105 0,83" fill="#065f46" stroke="#22c55e" stroke-width="1.5"/>
          <polygon points="35,47 145,30 145,88 35,105" fill="#047857" stroke="#22c55e" stroke-width="1.5"/>
          <text x="90" y="72" fill="#ffffff" font-size="14" font-weight="bold" transform="skewY(-9)" text-anchor="middle">شمال: سليم</text>
          <text x="90" y="90" fill="#a7f3d0" font-size="11" font-weight="bold" transform="skewY(-9)" text-anchor="middle">NOT EXPIRED</text>
        </g>
      </g>

      <!-- RIGHT PATH: EXPIRED BIN (RED) -->
      <g>
        <path d="M 1340,460 Q 1420,485 1495,525" fill="none" stroke="#ef4444" stroke-width="4" marker-end="url(#arr-red)" filter="url(#glow-red)"/>
        <!-- Red Bin 3D -->
        <g transform="translate(1495, 505)">
          <polygon points="0,25 110,8 145,30 35,47" fill="#7f1d1d" stroke="#ef4444" stroke-width="2"/>
          <polygon points="0,25 35,47 35,105 0,83" fill="#991b1b" stroke="#ef4444" stroke-width="1.5"/>
          <polygon points="35,47 145,30 145,88 35,105" fill="#b91c1c" stroke="#ef4444" stroke-width="1.5"/>
          <text x="90" y="72" fill="#ffffff" font-size="14" font-weight="bold" transform="skewY(-9)" text-anchor="middle">يمين: منتهي</text>
          <text x="90" y="90" fill="#fecaca" font-size="11" font-weight="bold" transform="skewY(-9)" text-anchor="middle">EXPIRED / REVIEW</text>
        </g>
      </g>
    </g>

    <!-- ================= 5. UPPER ACRYLIC SAFETY CHAMBER OUTLINE ================= -->
    <g pointer-events="none">
      <polygon points="240,210 1440,80 1720,210 520,350" fill="url(#acrylic-glass)" stroke="#38bdf8" stroke-width="1" stroke-dasharray="8,6" opacity="0.45"/>
      <line x1="240" y1="210" x2="240" y2="680" stroke="#64748b" stroke-width="2" opacity="0.6"/>
      <line x1="520" y1="350" x2="520" y2="860" stroke="#64748b" stroke-width="2" opacity="0.6"/>
      <line x1="1720" y1="210" x2="1720" y2="660" stroke="#64748b" stroke-width="2" opacity="0.6"/>
      <line x1="1440" y1="80" x2="1440" y2="510" stroke="#64748b" stroke-width="2" opacity="0.35"/>
    </g>

    <!-- ================= 6. CLEAN ENGINEERING CALLOUT ANNOTATIONS ================= -->
    <!-- Callout 1: Conveyor 1 (Team Karim) -->
    <g>
      <polyline points="420,545 340,390 250,390" fill="none" stroke="#38bdf8" stroke-width="2"/>
      <circle cx="420" cy="545" r="5" fill="#38bdf8"/>
      <rect x="65" y="348" width="215" height="72" rx="10" fill="#0f172a" stroke="#38bdf8" stroke-width="1.5"/>
      <text x="172" y="376" fill="#38bdf8" font-size="15" font-weight="bold" text-anchor="middle">1. السير الناقل 1 (تيم كريم)</text>
      <text x="172" y="400" fill="#cbd5e1" font-size="12.5" text-anchor="middle">حركة السير للأمام والخلف (Infeed)</text>
    </g>

    <!-- Callout 2: IR Sensor & Pusher Servo (Team Reda) -->
    <g>
      <polyline points="575,595 450,690 365,690" fill="none" stroke="#a78bfa" stroke-width="2"/>
      <circle cx="575" cy="595" r="5" fill="#a78bfa"/>
      <rect x="75" y="648" width="290" height="74" rx="10" fill="#0f172a" stroke="#a78bfa" stroke-width="1.5"/>
      <text x="220" y="677" fill="#c4b5fd" font-size="15" font-weight="bold" text-anchor="middle">2. الاكتشاف والزق (تيم رضا)</text>
      <text x="220" y="701" fill="#cbd5e1" font-size="12.5" text-anchor="middle">حساس IR + سيرفو دفع للمنصة الدوارة</text>
    </g>

    <!-- Callout 3: Top + Side Cameras & Turntable (Team Ziad) -->
    <g>
      <polyline points="870,305 870,205 1035,205" fill="none" stroke="#34d399" stroke-width="2"/>
      <circle cx="870" cy="305" r="5" fill="#34d399"/>
      <rect x="1035" y="165" width="315" height="80" rx="10" fill="#0f172a" stroke="#34d399" stroke-width="1.5"/>
      <text x="1192" y="195" fill="#6ee7b7" font-size="15" font-weight="bold" text-anchor="middle">3. المنصة الدوارة + الكاميرتين (تيم زياد)</text>
      <text x="1192" y="218" fill="#cbd5e1" font-size="12.5" text-anchor="middle">كاميرا علوية + كاميرا جانبية لكشف 4 زوايا 360°</text>
      <text x="1192" y="236" fill="#94a3b8" font-size="11.5" text-anchor="middle">التقاط وتحسين الصور (تيم رضا) | AI (تيم كريم)</text>
    </g>

    <!-- Callout 4: Conveyor 2 & Diverter (Team Reda + Karim) -->
    <g>
      <polyline points="1335,435 1335,310 1440,310" fill="none" stroke="#f472b6" stroke-width="2"/>
      <circle cx="1335" cy="435" r="5" fill="#f472b6"/>
      <rect x="1440" y="255" width="330" height="74" rx="10" fill="#0f172a" stroke="#f472b6" stroke-width="1.5"/>
      <text x="1605" y="284" fill="#f9a8d4" font-size="15" font-weight="bold" text-anchor="middle">4. السير 2 وبوابة الفرز (كريم + رضا)</text>
      <text x="1605" y="308" fill="#cbd5e1" font-size="12.5" text-anchor="middle">توجيه آلي: يمين (Expired) / شمال (Not Expired)</text>
    </g>

    <!-- Callout 5: Lower Electronics Bay (Team Amir + Ziad) -->
    <g>
      <polyline points="1165,865 1330,865 1380,820" fill="none" stroke="#fbbf24" stroke-width="2"/>
      <circle cx="1165" cy="865" r="5" fill="#fbbf24"/>
      <rect x="1380" y="775" width="380" height="82" rx="10" fill="#0f172a" stroke="#fbbf24" stroke-width="1.5"/>
      <text x="1570" y="805" fill="#fde047" font-size="15" font-weight="bold" text-anchor="middle">5. القاعدة السفلية والكنترول (تيم أمير + زياد)</text>
      <text x="1570" y="828" fill="#cbd5e1" font-size="12.5" text-anchor="middle">Raspberry Pi 5 (8GB) + Arduino Mega + 12V SMPS</text>
      <text x="1570" y="846" fill="#94a3b8" font-size="11.5" text-anchor="middle">الداشبورد Wi-Fi (تيم زياد) | الكهرباء والحركة (تيم أمير)</text>
    </g>
  </svg>

  <div class="footer">
    <div class="team-chip"><div class="dot" style="background:#38bdf8;"></div><span class="team-name">تيم 1 (كريم):</span><span class="team-role">حركة السيور (1 &amp; 2) + AI (YOLO &amp; OCR)</span></div>
    <div class="team-chip"><div class="dot" style="background:#a78bfa;"></div><span class="team-name">تيم 2 (رضا):</span><span class="team-role">اكتشاف وزق العلبة + بوابة الفرز + التقاط وتحسين الصور</span></div>
    <div class="team-chip"><div class="dot" style="background:#34d399;"></div><span class="team-name">تيم 3 (زياد):</span><span class="team-role">المنصة الدوارة + مكان الكاميرتين + الداشبورد والسيستم</span></div>
    <div class="team-chip"><div class="dot" style="background:#fbbf24;"></div><span class="team-name">تيم 4 (أمير):</span><span class="team-role">المايكروكنترولر (Pi 5 &amp; Mega) + الكهرباء والإضاءة + أكواد الحركة</span></div>
  </div>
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
print("Pro 3D Isometric Blueprint generated:", OUT_PNG)
