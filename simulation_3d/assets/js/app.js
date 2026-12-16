/* ==========================================================================
   PHARMASORT v3.0 — UI Application Logic, SVG Blueprints & Calculator
   ========================================================================== */

(function () {
  'use strict';

  const DATA = window.PHARMASORT_DATA;
  if (!DATA) return;

  // ---------- 1. Mobile Nav Toggle ----------
  const navToggle = document.getElementById('nav-toggle');
  const navLinks = document.getElementById('nav-links');
  if (navToggle && navLinks) {
    navToggle.addEventListener('click', () => {
      const open = navLinks.classList.toggle('open');
      navToggle.setAttribute('aria-expanded', String(open));
    });
    navLinks.querySelectorAll('a').forEach((a) => {
      a.addEventListener('click', () => {
        navLinks.classList.remove('open');
        navToggle.setAttribute('aria-expanded', 'false');
      });
    });
  }

  // ---------- 2. 3D Simulator Integration ----------
  let sim = null;
  const statusEl = document.getElementById('sim-status-text');
  const partDescEl = document.getElementById('sim-part-desc');

  if (typeof window.initPharmaSort3D === 'function') {
    sim = window.initPharmaSort3D('three-container', {
      onStatus(text) {
        if (statusEl && statusEl.textContent !== text) {
          statusEl.textContent = text;
        }
      },
    });
  }

  const playBtn = document.getElementById('btn-sim-play');
  const stepBtn = document.getElementById('btn-sim-step');
  const autoRotateBtn = document.getElementById('btn-sim-autorotate');
  const labelsBtn = document.getElementById('btn-sim-labels');
  const xrayBtn = document.getElementById('btn-sim-xray');
  const explodeSlider = document.getElementById('slider-explode');
  const explodeVal = document.getElementById('val-explode');
  const tensionSlider = document.getElementById('slider-tension');
  const tensionVal = document.getElementById('val-tension');

  if (playBtn && sim) {
    playBtn.addEventListener('click', () => {
      const next = !sim.isPlaying();
      sim.setPlaying(next);
      playBtn.textContent = next ? '⏸ إيقاف مؤقت' : '▶ تشغيل الدورة';
    });
  }

  if (stepBtn && sim) {
    stepBtn.addEventListener('click', () => {
      sim.stepForward();
      if (playBtn) playBtn.textContent = '▶ تشغيل الدورة';
    });
  }

  if (autoRotateBtn && sim) {
    let autoRot = false;
    autoRotateBtn.addEventListener('click', () => {
      autoRot = !autoRot;
      sim.setAutoRotate(autoRot);
      autoRotateBtn.classList.toggle('active', autoRot);
    });
  }

  if (labelsBtn && sim) {
    let showLabels = true;
    labelsBtn.addEventListener('click', () => {
      showLabels = !showLabels;
      sim.setShowLabels(showLabels);
      labelsBtn.classList.toggle('active', showLabels);
    });
  }

  if (xrayBtn && sim) {
    let showInterior = false;
    xrayBtn.addEventListener('click', () => {
      showInterior = !showInterior;
      sim.setShowBaseInterior(showInterior);
      xrayBtn.classList.toggle('active', showInterior);
      if (showInterior) {
        sim.setCameraPreset('electronics');
      }
    });
  }

  if (explodeSlider && sim) {
    explodeSlider.addEventListener('input', (e) => {
      const pct = Number(e.target.value);
      if (explodeVal) explodeVal.textContent = pct + '%';
      sim.setExplode(pct / 100);
    });
  }

  if (tensionSlider && sim) {
    tensionSlider.addEventListener('input', (e) => {
      const pct = Number(e.target.value);
      const mmTravel = ((pct / 100) * 15).toFixed(1);
      if (tensionVal) tensionVal.textContent = mmTravel + ' مم / 15 مم';
      sim.setTension(pct / 100);
    });
  }

  document.querySelectorAll('[data-cam-preset]').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('[data-cam-preset]').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      if (sim) sim.setCameraPreset(btn.dataset.camPreset);
    });
  });

  document.querySelectorAll('[data-sim-mat]').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('[data-sim-mat]').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      if (sim) sim.setMaterial(btn.dataset.simMat);
    });
  });

  document.querySelectorAll('[data-sim-outcome]').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('[data-sim-outcome]').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      if (sim) sim.setOutcomeMode(btn.dataset.simOutcome);
    });
  });

  document.querySelectorAll('[data-part-key]').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('[data-part-key]').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      if (sim && partDescEl) {
        partDescEl.textContent = sim.getPartDescription(btn.dataset.partKey);
      }
    });
  });

  // ---------- 3. Interactive SVG Engineering Blueprints (Updated: 140x55, 50x25, 60x25, H=15cm) ----------
  const BLUEPRINTS = {
    top: {
      caption:
        'المسقط الأفقي الكامل (140 × 55 سم): يوضح السير 1 (50 × 25 سم) وحساس IR، الصينية البيضاء الدوارة (Ø 20 سم) وعليها الكاميرتان، السير 2 (60 × 25 سم)، سيرفو الفرز الأوسط وقاعدتي التجميع، والمواتير المثبتة بالجنب.',
      svg: `
        <svg viewBox="0 0 920 350" direction="ltr" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="المسقط الأفقي الكامل 140 في 55 سم">
          <defs>
            <pattern id="grid" width="20" height="20" patternUnits="userSpaceOnUse">
              <path d="M 20 0 L 0 0 0 20" fill="none" stroke="#18243b" stroke-width="0.8"/>
            </pattern>
          </defs>
          <rect width="920" height="350" fill="#09101d"/>
          <rect width="920" height="350" fill="url(#grid)"/>
          <!-- Outer Base 140 x 55 cm -->
          <rect x="45" y="42" width="830" height="265" fill="none" stroke="#38bdf8" stroke-width="1.5" stroke-dasharray="6 4"/>
          <text x="460" y="28" fill="#7dd3fc" font-size="13" text-anchor="middle" font-family="monospace">CLOSED BASE = 140 cm × 55 cm  |  HEIGHT = 10.0 cm</text>
          <!-- Conveyor 1 (50x25cm) + IR Sensor (BOTH Cameras are on the Turntable!) -->
          <rect x="60" y="102" width="270" height="145" rx="4" fill="#1e293b" stroke="#94a3b8" stroke-width="2"/>
          <rect x="70" y="112" width="250" height="125" fill="#0f172a" stroke="#475569"/>
          <text x="195" y="168" fill="#f8fafc" font-size="12" font-weight="bold" text-anchor="middle">CONV 1 (50 × 25 cm)</text>
          <text x="195" y="188" fill="#38bdf8" font-size="10.5" text-anchor="middle">Belt 23 cm | +15.0 cm Base (25.0 cm)</text>
          <!-- Motor 1 Tucked Flush on Side Plate with Pulley -->
          <rect x="268" y="253" width="50" height="26" rx="4" fill="#475569" stroke="#cbd5e1"/>
          <circle cx="309" cy="266" r="6" fill="#2563eb"/>
          <text x="293" y="294" fill="#cbd5e1" font-size="9.5" text-anchor="middle">Motor 1 + Pulley (Side)</text>
          <!-- E-STOP + IR Sensor -->
          <circle cx="72" cy="278" r="14" fill="#dc2626" stroke="#facc15" stroke-width="3"/>
          <text x="72" y="303" fill="#fca5a5" font-size="9.5" font-weight="bold" text-anchor="middle">E-STOP</text>
          <rect x="315" y="248" width="12" height="8" fill="#2563eb"/>
          <text x="321" y="242" fill="#93c5fd" font-size="9" text-anchor="middle">IR</text>
          <!-- Servo 1 -->
          <rect x="260" y="64" width="52" height="28" rx="4" fill="#dc2626"/>
          <text x="286" y="82" fill="#fff" font-size="10" font-weight="bold" text-anchor="middle">Servo 1</text>
          <!-- Slip Lip 1 -->
          <rect x="332" y="122" width="20" height="105" fill="rgba(56,189,248,0.28)" stroke="#38bdf8" stroke-width="1.5"/>
          <text x="342" y="102" fill="#bae6fd" font-size="10" text-anchor="middle">Lip 1</text>
          <!-- OPAQUE WHITE Turntable (Ø 20cm) holding BOTH C920 & Pi Cam 3 -->
          <circle cx="412" cy="174" r="56" fill="#f8fafc" stroke="#38bdf8" stroke-width="2.5"/>
          <text x="412" y="166" fill="#0f172a" font-size="11.5" font-weight="bold" text-anchor="middle">WHITE TURNTABLE</text>
          <text x="412" y="183" fill="#0284c7" font-size="10" font-weight="bold" text-anchor="middle">Ø20 cm | Top C920 + Side Pi Cam 3</text>
          <rect x="394" y="228" width="36" height="11" rx="2" fill="#10b981"/>
          <!-- Servo 2 (ADDED) -->
          <rect x="381" y="246" width="62" height="26" rx="4" fill="#e11d48" stroke="#fda4af" stroke-width="1.5"/>
          <text x="412" y="263" fill="#fff" font-size="10" font-weight="bold" text-anchor="middle">Servo 2 (ADDED)</text>
          <!-- Slip Lip 2 -->
          <rect x="470" y="122" width="20" height="105" fill="rgba(56,189,248,0.28)" stroke="#38bdf8" stroke-width="1.5"/>
          <text x="480" y="102" fill="#bae6fd" font-size="10" text-anchor="middle">Lip 2</text>
          <!-- Conveyor 2 (60x25cm) -->
          <rect x="492" y="102" width="302" height="145" rx="4" fill="#1e293b" stroke="#94a3b8" stroke-width="2"/>
          <rect x="502" y="112" width="282" height="125" fill="#0f172a" stroke="#475569"/>
          <text x="643" y="168" fill="#f8fafc" font-size="12" font-weight="bold" text-anchor="middle">CONV 2 (60 × 25 cm)</text>
          <text x="643" y="188" fill="#34d399" font-size="10.5" text-anchor="middle">Belt 23 cm | +14.6 cm Base (24.6 cm)</text>
          <!-- Motor 2 Tucked Flush on Side Plate -->
          <rect x="724" y="253" width="50" height="26" rx="4" fill="#475569" stroke="#cbd5e1"/>
          <circle cx="765" cy="266" r="6" fill="#2563eb"/>
          <text x="749" y="294" fill="#cbd5e1" font-size="9.5" text-anchor="middle">Motor 2 + Pulley (Side)</text>
          <!-- CENTER Servo 3 AFTER Conv 2 + TWO COLLECTION BASES BELOW -->
          <rect x="810" y="160" width="28" height="28" rx="4" fill="#f59e0b"/>
          <line x1="810" y1="174" x2="788" y2="150" stroke="#fcd34d" stroke-width="4" stroke-linecap="round"/>
          <text x="845" y="178" fill="#fcd34d" font-size="10" font-weight="bold">Servo 3 (Center)</text>
          <rect x="795" y="52" width="70" height="58" rx="5" fill="rgba(16,185,129,0.28)" stroke="#10b981" stroke-width="2"/>
          <text x="830" y="84" fill="#6ee7b7" font-size="10" font-weight="bold" text-anchor="middle">BASE 1: VALID</text>
          <rect x="795" y="238" width="70" height="58" rx="5" fill="rgba(239,68,68,0.28)" stroke="#ef4444" stroke-width="2"/>
          <text x="830" y="270" fill="#fca5a5" font-size="10" font-weight="bold" text-anchor="middle">BASE 2: REJECT</text>
        </svg>`,
    },
    side: {
      caption:
        'المسقط الجانبي — نظام السلم الناعم بارتفاع السير 15 سم: القاعدة المغلقة والكهرباء (10.0 سم) ← السير 1 (+15.0 سم = 25.0 سم) ← الصينية البيضاء وعليها الكاميرتان (+14.8 سم = 24.8 سم) ← السير 2 (+14.6 سم = 24.6 سم).',
      svg: `
        <svg viewBox="0 0 920 320" direction="ltr" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="المسقط الجانبي ونظام السلم الناعم">
          <rect width="920" height="320" fill="#09101d"/>
          <line x1="40" y1="280" x2="880" y2="280" stroke="#475569" stroke-width="2"/>
          <text x="860" y="299" fill="#94a3b8" font-size="11" text-anchor="end">Table Surface (0.0 cm)</text>
          <!-- Lower Base H=10.0 cm (140x55) -->
          <rect x="55" y="210" width="810" height="70" fill="#131e33" stroke="#38bdf8" stroke-width="1.5"/>
          <text x="460" y="250" fill="#bae6fd" font-size="13" font-weight="bold" text-anchor="middle">ENCLOSED BASE &amp; ELECTRONICS (140 × 55 × 10.0 cm) — SMPS • Buck • L298N • Mega 2560 • Pi 5</text>
          <!-- Conveyor 1 H=15.0 cm above base (NO Camera on Conv 1!) -->
          <rect x="68" y="102" width="250" height="108" fill="#1e293b" stroke="#cbd5e1" stroke-width="2"/>
          <rect x="68" y="90" width="250" height="12" fill="none" stroke="#38bdf8" stroke-dasharray="4 3"/>
          <rect x="292" y="88" width="14" height="10" fill="#2563eb"/>
          <text x="299" y="79" fill="#93c5fd" font-size="9.5" font-weight="bold" text-anchor="middle">IR</text>
          <text x="193" y="75" fill="#7dd3fc" font-size="12" font-weight="bold" text-anchor="middle">Conv 1: 25.0 cm (+15.0 cm)</text>
          <text x="193" y="158" fill="#cbd5e1" font-size="11" text-anchor="middle">50 × 25 cm | Solid Side</text>
          <!-- Slip Lip 1 -->
          <line x1="318" y1="102" x2="344" y2="108" stroke="#38bdf8" stroke-width="3"/>
          <!-- OPAQUE WHITE Turntable H=14.8 cm + BOTH CAMERAS ON TURNTABLE ARCH! -->
          <rect x="345" y="107" width="122" height="9" fill="#f8fafc" stroke="#38bdf8" stroke-width="1.5"/>
          <rect x="396" y="116" width="18" height="94" fill="#475569"/>
          <rect x="382" y="34" width="48" height="18" rx="3" fill="#0f172a" stroke="#38bdf8" stroke-width="1.5"/>
          <text x="406" y="25" fill="#bae6fd" font-size="9.5" font-weight="bold" text-anchor="middle">Top C920 + Side Pi Cam 3</text>
          <line x1="406" y1="52" x2="406" y2="107" stroke="#38bdf8" stroke-dasharray="3 3"/>
          <text x="406" y="72" fill="#fde047" font-size="11.5" font-weight="bold" text-anchor="middle">White Turntable: 24.8 cm</text>
          <!-- Slip Lip 2 -->
          <line x1="467" y1="107" x2="493" y2="112" stroke="#38bdf8" stroke-width="3"/>
          <!-- Conveyor 2 H=14.6 cm above base (24.6 cm total) -->
          <rect x="494" y="112" width="295" height="98" fill="#1e293b" stroke="#cbd5e1" stroke-width="2"/>
          <rect x="494" y="100" width="295" height="12" fill="none" stroke="#34d399" stroke-dasharray="4 3"/>
          <text x="641" y="75" fill="#6ee7b7" font-size="12" font-weight="bold" text-anchor="middle">Conv 2: 24.6 cm (-2 mm)</text>
          <text x="641" y="162" fill="#cbd5e1" font-size="11" text-anchor="middle">60 × 25 cm | +14.6 cm above base</text>
          <!-- Chute -->
          <polygon points="789,112 855,210 855,217 789,120" fill="#10b981"/>
          <text x="835" y="146" fill="#6ee7b7" font-size="10.5" text-anchor="middle">Chutes (24.6→10 cm)</text>
        </svg>`,
    },
    detailA: {
      caption:
        'التفصيلة A — منطقة الانتقال السلس (بالمليمتر): إغلاق الفجوة الميتة (28 mm) بشفة أكريليك مشطوفة 1.5 mm مع خلوص 1–2 mm وهبوط 2 mm من 25.0 cm إلى 24.8 cm.',
      svg: `
        <svg viewBox="0 0 920 300" direction="ltr" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="التفصيلة A لمنطقة الانتقال السلس بالمليمتر">
          <rect width="920" height="300" fill="#09101d"/>
          <rect x="60" y="112" width="300" height="10" fill="#334155"/>
          <text x="170" y="104" fill="#cbd5e1" font-size="12" text-anchor="middle">Belt Top: 25.0 cm (250 mm)</text>
          <rect x="60" y="125" width="260" height="12" fill="#1e293b" stroke="#475569"/>
          <text x="170" y="156" fill="#94a3b8" font-size="11" text-anchor="middle">Support Bed (-1 mm gap)</text>
          <circle cx="360" cy="162" r="50" fill="#64748b" stroke="#cbd5e1" stroke-width="2"/>
          <circle cx="360" cy="162" r="10" fill="#e2e8f0"/>
          <text x="360" y="232" fill="#cbd5e1" font-size="12" text-anchor="middle">PVC Roller Ø40 mm × 23.2 cm</text>
          <rect x="275" y="54" width="96" height="56" rx="4" fill="#0284c7" stroke="#bae6fd" stroke-width="2"/>
          <text x="323" y="86" fill="#fff" font-size="12" font-weight="bold" text-anchor="middle">Medicine Box</text>
          <polygon points="360,110 492,118 492,123 360,116" fill="rgba(56,189,248,0.55)" stroke="#38bdf8" stroke-width="1.5"/>
          <text x="435" y="42" fill="#7dd3fc" font-size="12" font-weight="bold" text-anchor="middle">Smooth Acrylic Lip (1.5mm bevelled, 22cm wide)</text>
          <line x1="435" y1="48" x2="435" y2="112" stroke="#38bdf8" stroke-dasharray="3 3"/>
          <line x1="360" y1="260" x2="510" y2="260" stroke="#f59e0b" stroke-width="2"/>
          <text x="435" y="280" fill="#fcd34d" font-size="12" font-weight="bold" text-anchor="middle">Bridges ~28 mm Dead Zone</text>
          <rect x="510" y="128" width="330" height="16" fill="#475569" stroke="#38bdf8" stroke-width="2"/>
          <text x="675" y="168" fill="#6ee7b7" font-size="12" font-weight="bold" text-anchor="middle">Turntable Top: 24.8 cm (248 mm | -2 mm Drop)</text>
          <text x="515" y="96" fill="#fca5a5" font-size="11">Clearance: 1–2 mm (No snagging)</text>
        </svg>`,
    },
    detailB: {
      caption:
        'التفصيلة B — اللوح الجانبي المصمت (غير مفرغ) لتقطيع الليزر DXF: طول 500 mm للسير 1 أو 600 mm للسير 2، ارتفاع كلي 165 mm (150 + 15 mm Rail)، فتحة Ø22 mm، ومجرى شد 15 mm.',
      svg: `
        <svg viewBox="0 0 920 310" direction="ltr" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="التفصيلة B أبعاد اللوح الجانبي المصمت لتقطيع الليزر">
          <rect width="920" height="310" fill="#09101d"/>
          <rect x="80" y="65" width="760" height="190" rx="6" fill="#161d2d" stroke="#38bdf8" stroke-width="2"/>
          <line x1="80" y1="94" x2="840" y2="94" stroke="#64748b" stroke-dasharray="6 4"/>
          <text x="460" y="84" fill="#7dd3fc" font-size="12" font-weight="bold" text-anchor="middle">SOLID SIDE PLATE (NON-HOLLOWED) + INTEGRATED RAIL (+15 mm)</text>
          <rect x="200" y="108" width="44" height="11" rx="2" fill="#09101d" stroke="#94a3b8"/>
          <rect x="440" y="108" width="44" height="11" rx="2" fill="#09101d" stroke="#94a3b8"/>
          <rect x="680" y="108" width="44" height="11" rx="2" fill="#09101d" stroke="#94a3b8"/>
          <text x="462" y="136" fill="#cbd5e1" font-size="11" text-anchor="middle">Support Bed Slots (5 mm × 20 mm) — Only Functional Cutouts</text>
          <!-- Drive & Idler -->
          <circle cx="155" cy="158" r="24" fill="#09101d" stroke="#34d399" stroke-width="2.5"/>
          <text x="155" y="200" fill="#6ee7b7" font-size="11" font-weight="bold" text-anchor="middle">Drive: Ø22 mm (608ZZ)</text>
          <rect x="715" y="136" width="72" height="44" rx="22" fill="#09101d" stroke="#f59e0b" stroke-width="2.5"/>
          <circle cx="751" cy="158" r="16" fill="#334155" stroke="#fcd34d" stroke-width="1.5"/>
          <rect x="787" y="152" width="68" height="12" fill="#cbd5e1"/>
          <rect x="844" y="144" width="14" height="28" rx="2" fill="#94a3b8"/>
          <text x="750" y="200" fill="#fcd34d" font-size="11" font-weight="bold" text-anchor="middle">Slot: 15 mm + M5 Bolt</text>
          <text x="460" y="46" fill="#fff" font-size="13" font-weight="bold" text-anchor="middle">500 mm (Conv 1)  |  600 mm (Conv 2)</text>
          <text x="42" y="160" fill="#7dd3fc" font-size="12" font-weight="bold" text-anchor="middle" transform="rotate(-90 42 160)">165 mm Total (150 + 15 Rail)</text>
        </svg>`,
    },
    baseFloorplan: {
      caption:
        'المسقط الهندسي لتثبيت وتوزيع الكهرباء والتهوية داخل القاعدة (140 × 55 × 10 سم): تقسيم حراري معزول بين منطقة الباور (يسار) ومنطقة الأردوينو والـ Pi 5 (يمين) مع مروحة سحب ومروحة طرد.',
      svg: `
        <svg viewBox="0 0 920 360" direction="ltr" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="المخطط الهندسي لتثبيت الكهرباء والتهوية بالقاعدة 140 في 55 سم">
          <rect width="920" height="360" fill="#09101d"/>
          <!-- Outer Base 1400 x 550 mm -->
          <rect x="40" y="38" width="840" height="285" rx="6" fill="#0f172a" stroke="#38bdf8" stroke-width="2"/>
          <text x="460" y="25" fill="#7dd3fc" font-size="12.5" font-weight="bold" text-anchor="middle">BASE INTERIOR FLOORPLAN (1400 × 550 × 100 mm) — EXACT MOUNTING &amp; AIRFLOW</text>
          <!-- Intake Fan (Left Wall) & Exhaust Fan (Right Wall) -->
          <rect x="28" y="128" width="16" height="90" rx="3" fill="#0284c7" stroke="#bae6fd"/>
          <text x="16" y="175" fill="#7dd3fc" font-size="10" font-weight="bold" text-anchor="middle" transform="rotate(-90 16 175)">80mm INTAKE FAN</text>
          <path d="M 48 173 L 105 173" stroke="#38bdf8" stroke-width="2.5" stroke-dasharray="4 3"/>
          <rect x="876" y="96" width="16" height="90" rx="3" fill="#ea580c" stroke="#fed7aa"/>
          <text x="905" y="142" fill="#fdba74" font-size="10" font-weight="bold" text-anchor="middle" transform="rotate(-90 905 142)">80mm EXHAUST FAN</text>
          <path d="M 825 142 L 872 142" stroke="#f97316" stroke-width="2.5" stroke-dasharray="4 3"/>
          <!-- AC 220V + Fuse + E-STOP -->
          <rect x="65" y="54" width="76" height="44" rx="4" fill="#1e293b" stroke="#94a3b8"/>
          <text x="103" y="75" fill="#fff" font-size="10" font-weight="bold" text-anchor="middle">AC 220V</text>
          <text x="103" y="90" fill="#cbd5e1" font-size="9" text-anchor="middle">+ 10A Fuse</text>
          <circle cx="95" cy="285" r="20" fill="#dc2626" stroke="#facc15" stroke-width="3"/>
          <text x="95" y="289" fill="#fff" font-size="9.5" font-weight="bold" text-anchor="middle">E-STOP</text>
          <!-- Zone 1: 12V 20A SMPS -->
          <rect x="135" y="120" width="145" height="98" rx="4" fill="#334155" stroke="#cbd5e1" stroke-width="2"/>
          <text x="207" y="160" fill="#fff" font-size="12" font-weight="bold" text-anchor="middle">12V 20A SMPS</text>
          <text x="207" y="178" fill="#7dd3fc" font-size="10" text-anchor="middle">215 × 115 × 50 mm</text>
          <text x="207" y="196" fill="#cbd5e1" font-size="9.5" text-anchor="middle">X=26 cm | M4 Bolts</text>
          <!-- Zone 2: Buck 5V + L298N + Turntable Driver + Busbar -->
          <rect x="310" y="142" width="76" height="58" rx="4" fill="#1e3a8a" stroke="#60a5fa"/>
          <text x="348" y="168" fill="#fff" font-size="10.5" font-weight="bold" text-anchor="middle">Buck 5V/5A</text>
          <text x="348" y="185" fill="#bfdbfe" font-size="9" text-anchor="middle">X=50 cm</text>
          <rect x="405" y="140" width="72" height="62" rx="4" fill="#7f1d1d" stroke="#f87171"/>
          <text x="441" y="168" fill="#fff" font-size="10.5" font-weight="bold" text-anchor="middle">L298N</text>
          <text x="441" y="185" fill="#fecaca" font-size="9" text-anchor="middle">X=66 cm</text>
          <rect x="492" y="144" width="60" height="54" rx="4" fill="#581c87" stroke="#c084fc"/>
          <text x="522" y="168" fill="#fff" font-size="9.5" font-weight="bold" text-anchor="middle">TT Driver</text>
          <text x="522" y="185" fill="#e9d5ff" font-size="9" text-anchor="middle">X=80 cm</text>
          <rect x="310" y="255" width="205" height="32" rx="4" fill="#1e293b" stroke="#f59e0b"/>
          <text x="412" y="275" fill="#fcd34d" font-size="10.5" font-weight="bold" text-anchor="middle">Common GND &amp; Power Busbar (X=58 cm)</text>
          <!-- Thermal Isolation Baffle -->
          <rect x="568" y="54" width="8" height="252" fill="#f59e0b"/>
          <text x="562" y="180" fill="#fcd34d" font-size="10" font-weight="bold" text-anchor="middle" transform="rotate(-90 562 180)">THERMAL / EMI BAFFLE (X=87 cm)</text>
          <!-- Zone 3 & 4: Arduino Mega 2560 + Raspberry Pi 5 -->
          <rect x="598" y="158" width="112" height="62" rx="4" fill="#115e59" stroke="#2dd4bf" stroke-width="1.5"/>
          <text x="654" y="185" fill="#fff" font-size="11" font-weight="bold" text-anchor="middle">Arduino Mega 2560</text>
          <text x="654" y="203" fill="#99f6e4" font-size="9.5" text-anchor="middle">X=98 cm | M3 Standoffs</text>
          <rect x="730" y="72" width="115" height="72" rx="4" fill="#14532d" stroke="#4ade80" stroke-width="2"/>
          <text x="787" y="100" fill="#fff" font-size="11" font-weight="bold" text-anchor="middle">Raspberry Pi 5 (8GB)</text>
          <text x="787" y="117" fill="#86efac" font-size="9.5" text-anchor="middle">+ Active Cooler + 27W PD</text>
          <text x="787" y="133" fill="#bbf7d0" font-size="9" text-anchor="middle">X=116 cm | M2.5 Standoffs</text>
          <!-- Front Louvers -->
          <rect x="260" y="314" width="240" height="12" fill="#334155" stroke="#94a3b8"/>
          <text x="380" y="344" fill="#94a3b8" font-size="10.5" text-anchor="middle">Front Control Panel (Voltmeters 12V / 5.5V + Rocker Switch + Cooling Louvers)</text>
        </svg>`,
    },
  };

  const bpStage = document.getElementById('blueprint-stage');
  const bpCaption = document.getElementById('blueprint-caption');

  function renderBlueprint(key) {
    const bp = BLUEPRINTS[key];
    if (!bp || !bpStage || !bpCaption) return;
    bpStage.innerHTML = bp.svg;
    bpCaption.textContent = bp.caption;
  }

  document.querySelectorAll('[data-bp-tab]').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('[data-bp-tab]').forEach((b) => {
        b.classList.remove('active');
        b.setAttribute('aria-selected', 'false');
      });
      btn.classList.add('active');
      btn.setAttribute('aria-selected', 'true');
      renderBlueprint(btn.dataset.bpTab);
    });
  });
  renderBlueprint('top');

  // ---------- 4. Components Catalog with Real Photos & Lightbox ----------
  const compGrid = document.getElementById('components-grid');
  const compSearch = document.getElementById('comp-search');
  const lightbox = document.getElementById('img-lightbox');
  const lbImg = document.getElementById('lightbox-img');
  const lbTitle = document.getElementById('lightbox-title');
  const lbCap = document.getElementById('lightbox-caption');
  const lbClose = document.getElementById('lightbox-close');
  let activeCategory = 'all';

  function renderComponents() {
    if (!compGrid) return;
    const query = (compSearch ? compSearch.value : '').trim().toLowerCase();
    const filtered = DATA.components.filter((c) => {
      const catOk = activeCategory === 'all' || c.category === activeCategory;
      const textOk =
        !query ||
        c.nameAr.toLowerCase().includes(query) ||
        c.nameEn.toLowerCase().includes(query) ||
        c.benefit.toLowerCase().includes(query) ||
        c.sayToSeller.toLowerCase().includes(query);
      return catOk && textOk;
    });

    if (filtered.length === 0) {
      compGrid.innerHTML =
        '<div class="info-card" style="grid-column:1/-1;text-align:center;">لا توجد مكونات مطابقة لبحثك. جرّب مسح البحث أو اختيار «الكل».</div>';
      return;
    }

    compGrid.innerHTML = filtered
      .map(
        (c) => `
      <article class="comp-card">
        <div class="comp-media">
          <img src="${c.img}" alt="${c.nameAr}" loading="lazy">
          <span class="comp-qty-badge tabular-nums">${c.qty}</span>
          <button type="button" class="comp-zoom-btn" data-zoom-id="${c.id}">تكبير الصورة</button>
        </div>
        <div class="comp-body">
          <div class="comp-header">
            <div>
              <h3 class="comp-title">${c.nameAr}</h3>
              <span class="comp-subtitle ltr-inline">${c.nameEn}</span>
            </div>
            <span class="comp-price-pill tabular-nums">${c.priceMin}–${c.priceMax} ج.م</span>
          </div>
          <div class="comp-detail-block">
            <strong>فايدتها وبتعمل إيه؟</strong>
            <span>${c.benefit}</span>
          </div>
          <div class="comp-detail-block">
            <strong>طريقة التركيب في السير:</strong>
            <span>${c.assembly}</span>
          </div>
          <div class="comp-say-box">
            <div class="comp-say-top">
              <span>تقول للراجل إيه لما تشتري؟</span>
              <button type="button" class="copy-btn" data-copy-text="${c.sayToSeller.replace(/"/g, '&quot;')}">نسخ الجملة</button>
            </div>
            <p class="comp-say-text">«${c.sayToSeller}»</p>
          </div>
        </div>
      </article>`
      )
      .join('');
  }

  document.querySelectorAll('[data-comp-cat]').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('[data-comp-cat]').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      activeCategory = btn.dataset.compCat;
      renderComponents();
    });
  });

  if (compSearch) {
    compSearch.addEventListener('input', renderComponents);
  }

  if (compGrid) {
    compGrid.addEventListener('click', (e) => {
      const zoomBtn = e.target.closest('[data-zoom-id]');
      if (zoomBtn && lightbox) {
        const comp = DATA.components.find((c) => c.id === zoomBtn.dataset.zoomId);
        if (comp) {
          lbImg.src = comp.img;
          lbImg.alt = comp.nameAr;
          lbTitle.textContent = comp.nameAr;
          lbCap.textContent = `${comp.qty} — ${comp.priceNote} | «${comp.sayToSeller}»`;
          lightbox.showModal();
        }
        return;
      }

      const copyBtn = e.target.closest('[data-copy-text]');
      if (copyBtn) {
        const txt = copyBtn.dataset.copyText;
        if (navigator.clipboard) {
          navigator.clipboard.writeText(txt).then(() => {
            const orig = copyBtn.textContent;
            copyBtn.textContent = 'تم النسخ ✓';
            setTimeout(() => {
              copyBtn.textContent = orig;
            }, 1400);
          });
        }
      }
    });
  }

  if (lbClose && lightbox) {
    lbClose.addEventListener('click', () => lightbox.close());
    lightbox.addEventListener('click', (e) => {
      if (e.target === lightbox) lightbox.close();
    });
  }

  renderComponents();

  // ---------- 5. Workflow Cycle & Assembly Checklist ----------
  const workflowEl = document.getElementById('workflow-list');
  if (workflowEl) {
    workflowEl.innerHTML = DATA.workflowCycle
      .map(
        (w) => `
      <div class="step-card">
        <div class="step-num tabular-nums">${w.step}</div>
        <div class="step-content">
          <h3>${w.title}</h3>
          <p>${w.desc}</p>
        </div>
      </div>`
      )
      .join('');
  }

  const assemblyEl = document.getElementById('assembly-steps-list');
  const progressText = document.getElementById('assembly-progress-text');
  const STORAGE_KEY = 'pharmasort_v3_assembly_done';
  let doneSteps = {};
  try {
    doneSteps = JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}');
  } catch (e) {
    doneSteps = {};
  }

  function updateAssemblyProgress() {
    const total = DATA.assemblySteps.length;
    const count = DATA.assemblySteps.filter((s) => doneSteps[s.id]).length;
    if (progressText) {
      progressText.textContent = `أنجزت ${count} من ${total} خطوات تركيب`;
    }
  }

  if (assemblyEl) {
    assemblyEl.innerHTML = DATA.assemblySteps
      .map(
        (s, idx) => `
      <div class="step-card ${doneSteps[s.id] ? 'completed' : ''}" data-step-card="${s.id}">
        <div class="step-num tabular-nums">${idx + 1}</div>
        <div class="step-content">
          <h3>${s.title}</h3>
          <p>${s.text}</p>
          <label class="step-check-label">
            <input type="checkbox" data-step-check="${s.id}" ${doneSteps[s.id] ? 'checked' : ''}>
            <span>تم تنفيذ هذه الخطوة</span>
          </label>
        </div>
      </div>`
      )
      .join('');

    assemblyEl.addEventListener('change', (e) => {
      const cb = e.target.closest('[data-step-check]');
      if (!cb) return;
      const id = cb.dataset.stepCheck;
      doneSteps[id] = cb.checked;
      const card = assemblyEl.querySelector(`[data-step-card="${id}"]`);
      if (card) card.classList.toggle('completed', cb.checked);
      try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(doneSteps));
      } catch (err) {}
      updateAssemblyProgress();
    });
    updateAssemblyProgress();
  }

  // ---------- 6. Seven Critical Corrections ----------
  const corrGrid = document.getElementById('corrections-grid');
  if (corrGrid) {
    corrGrid.innerHTML = DATA.corrections
      .map(
        (c) => `
      <article class="correction-card ${c.type === 'electrical' ? 'electrical' : ''}">
        <span class="correction-tag tabular-nums">${
          c.type === 'electrical' ? 'تنبيه كهربائي لتيم 4 — #' + c.num : 'تصحيح هندسي حاسم #' + c.num
        }</span>
        <h3>${c.title}</h3>
        <p>${c.desc}</p>
      </article>`
      )
      .join('');
  }

  // ---------- 7. Interactive Budget & Compatibility Calculator + Suppliers ----------
  const selFrame = document.getElementById('calc-frame');
  const selMotor = document.getElementById('calc-motor');
  const selBelt = document.getElementById('calc-belt');
  const calcTotalEl = document.getElementById('calc-total-value');
  const compatNoteEl = document.getElementById('calc-compat-note');

  function updateCalculator() {
    if (!selFrame || !selMotor || !selBelt || !calcTotalEl || !compatNoteEl) return;
    const frameCost = selFrame.value === 'mdf' ? 480 : 1150;
    const motorCost = selMotor.value === '370' ? 520 : 760;
    const beltCost = selBelt.value === 'alt' ? 350 : 740;
    // Hardware + electrical baseline (PVC 23.2cm, Shafts 29cm, Bearings, Couplers, Brackets, Servos, Chutes, Fasteners)
    const fixedMin = 75 + 150 + 160 + 120 + 100 + 480 + 140 + 110; // 1,335 EGP
    const fixedMax = 95 + 185 + 200 + 140 + 120 + 540 + 190 + 150; // 1,620 EGP
    const elecSelect = document.getElementById('calc-elec');
    const includeElec = !elecSelect || elecSelect.value === 'yes';
    const elecMin = includeElec ? 835 : 0;
    const elecMax = includeElec ? 1290 : 0;
    const low = frameCost + motorCost + beltCost + fixedMin - (selBelt.value === 'pvc' ? 160 : 0) + elecMin;
    const high = frameCost + motorCost + beltCost + fixedMax + elecMax;

    calcTotalEl.textContent = `${low.toLocaleString('en-US')} – ${high.toLocaleString('en-US')} ج.م`;

    if (selMotor.value === '370') {
      compatNoteEl.textContent =
        'تنبيه التوافق لموتور JGA25-370: اطلب كابلنج 4 مم → 8 مم، وبراكت L-Bracket مقاس 25 مم، وBuck Converter 5A للسيرفوهات.';
    } else {
      compatNoteEl.textContent =
        'تنبيه التوافق لموتور GB37-520: اطلب كابلنج 6 مم → 8 مم، وبراكت L-Bracket مقاس 37 مم، وBuck Converter 5A للسيرفوهات.';
    }
  }

  const selElec = document.getElementById('calc-elec');
  [selFrame, selMotor, selBelt, selElec].forEach((el) => {
    if (el) el.addEventListener('change', updateCalculator);
  });
  updateCalculator();

  const suppliersBody = document.getElementById('suppliers-tbody');
  if (suppliersBody) {
    suppliersBody.innerHTML = DATA.suppliers
      .map(
        (s) => `
      <tr>
        <td><strong>${s.group}</strong></td>
        <td>${s.places}</td>
        <td>${s.notes}</td>
      </tr>`
      )
      .join('');
  }

  const printBtn = document.getElementById('btn-print-guide');
  if (printBtn) {
    printBtn.addEventListener('click', () => window.print());
  }

  // ---------- 8. Second 3D Studio: Part Inspector & Installation ----------
  const partTitleEl = document.getElementById('inspector-part-title');
  const partSummaryEl = document.getElementById('inspector-part-summary');
  const subPartsEl = document.getElementById('inspector-subparts');
  const installStepsEl = document.getElementById('inspector-install-steps');
  const partExplodeSlider = document.getElementById('part-explode-slider');
  const partExplodeVal = document.getElementById('part-explode-val');
  const assembleBtn = document.getElementById('btn-part-assemble');

  let partInspector = null;
  if (typeof window.initPartInspector3D === 'function') {
    partInspector = window.initPartInspector3D('part-inspector-canvas');
  }

  function renderPartDetails(meta) {
    if (!meta) return;
    if (partTitleEl) partTitleEl.textContent = meta.title;
    if (partSummaryEl) partSummaryEl.textContent = meta.summary;
    if (subPartsEl) {
      subPartsEl.innerHTML = meta.subParts
        .map(
          (sp) => `
        <button type="button" class="subpart-btn" data-subpart-id="${sp.id}">
          <strong>${sp.name}</strong>
          <small>${sp.spec}</small>
          <span>${sp.role}</span>
        </button>`
        )
        .join('');
    }
    if (installStepsEl) {
      installStepsEl.innerHTML = meta.installSteps.map((st) => `<li>${st}</li>`).join('');
    }
  }

  if (partInspector) {
    renderPartDetails(partInspector.getPartData('servo'));

    document.querySelectorAll('[data-inspect-part]').forEach((btn) => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('[data-inspect-part]').forEach((b) => b.classList.remove('active'));
        btn.classList.add('active');
        const meta = partInspector.selectPart(btn.dataset.inspectPart);
        renderPartDetails(meta);
      });
    });

    if (subPartsEl) {
      subPartsEl.addEventListener('click', (e) => {
        const btn = e.target.closest('[data-subpart-id]');
        if (!btn) return;
        const activeId = partInspector.highlightSubPart(btn.dataset.subpartId);
        subPartsEl.querySelectorAll('.subpart-btn').forEach((b) => {
          b.classList.toggle('active', b.dataset.subpartId === activeId);
        });
      });
    }

    if (partExplodeSlider) {
      partExplodeSlider.addEventListener('input', (e) => {
        const v = Number(e.target.value);
        if (partExplodeVal) partExplodeVal.textContent = v + '%';
        partInspector.setExplode(v);
      });
    }

    if (assembleBtn) {
      assembleBtn.addEventListener('click', () => {
        partInspector.playAssemblyAnimation();
      });
    }
  }

  // ---------- 9. CAD Export Studio (.STL 3D Print & .DXF Laser Cut) ----------
  const stlFilenameEl = document.getElementById('stl-filename-badge');
  const stlTitleEl = document.getElementById('stl-part-title');
  const stlDescEl = document.getElementById('stl-part-desc');
  const stlDimsEl = document.getElementById('stl-spec-dims');
  const stlMatEl = document.getElementById('stl-spec-mat');
  const stlInfillEl = document.getElementById('stl-spec-infill');
  const stlLayerEl = document.getElementById('stl-spec-layer');
  const btnDownloadStl = document.getElementById('btn-download-stl');
  const cadStatusEl = document.getElementById('cad-dl-status');

  let cadStudio = null;
  if (typeof window.initCadExportStudio === 'function') {
    cadStudio = window.initCadExportStudio('stl-preview-canvas');
  }

  function renderPrintMeta(meta) {
    if (!meta) return;
    if (stlFilenameEl) stlFilenameEl.textContent = meta.filename;
    if (stlTitleEl) stlTitleEl.textContent = meta.title;
    if (stlDescEl) stlDescEl.textContent = meta.desc;
    if (stlDimsEl) stlDimsEl.textContent = meta.dims;
    if (stlMatEl) stlMatEl.textContent = meta.material;
    if (stlInfillEl) stlInfillEl.textContent = meta.infill;
    if (stlLayerEl) stlLayerEl.textContent = `${meta.layer} • ${meta.supports}`;
  }

  if (cadStudio) {
    renderPrintMeta(cadStudio.getPartMeta('servoBracket'));

    document.querySelectorAll('[data-stl-part]').forEach((btn) => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('[data-stl-part]').forEach((b) => b.classList.remove('active'));
        btn.classList.add('active');
        const meta = cadStudio.selectPart(btn.dataset.stlPart);
        renderPrintMeta(meta);
      });
    });

    if (btnDownloadStl) {
      btnDownloadStl.addEventListener('click', () => {
        const fname = cadStudio.downloadActiveSTL();
        if (cadStatusEl) cadStatusEl.textContent = `✓ تم توليد وتحميل ملف الطباعة 3D: ${fname}`;
      });
    }

    document.querySelectorAll('[data-dxf-dl]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const fname = cadStudio.downloadDXF(btn.dataset.dxfDl);
        if (cadStatusEl) cadStatusEl.textContent = `✓ تم توليد وتحميل ملف تقطيع الليزر: ${fname}`;
      });
    });
  }
  // ---------- 10. Electronics & Pin-by-Pin Wiring Encyclopedia Rendering ----------
  const elecGrid = document.getElementById('electronics-grid');
  if (elecGrid && DATA.electricalParts) {
    elecGrid.innerHTML = DATA.electricalParts
      .map(
        (ep) => `
      <article class="info-card">
        <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:10px;margin-bottom:8px;">
          <h3 style="margin:0;font-size:1.02rem;">${ep.name}</h3>
          <span class="comp-price-pill tabular-nums">${ep.price}</span>
        </div>
        <div style="font-size:0.82rem;font-weight:700;color:var(--accent-primary);margin-bottom:6px;" class="ltr-inline">${ep.spec}</div>
        <p style="margin:0 0 8px;"><strong>الوظيفة:</strong> ${ep.role}</p>
        <p style="margin:0;font-size:0.86rem;color:var(--text-secondary);"><strong>التوصيل:</strong> ${ep.wiring}</p>
      </article>`
      )
      .join('');
  }

  const wiringDetailEl = document.getElementById('wiring-details-grid');
  if (wiringDetailEl && DATA.wiringDetails) {
    wiringDetailEl.innerHTML = DATA.wiringDetails
      .map(
        (wd) => `
      <article class="info-card">
        <h3 style="margin:0 0 8px;color:var(--accent-primary-hover);font-size:1.04rem;">${wd.name}</h3>
        <p style="margin:0 0 6px;font-size:0.88rem;"><strong>الشكل والمقاس:</strong> ${wd.shape}</p>
        <p style="margin:0 0 6px;font-size:0.86rem;" class="ltr-inline"><strong>الأطراف:</strong> ${wd.pinout}</p>
        <p style="margin:0 0 6px;font-size:0.89rem;"><strong>طريقة التوصيل بالتفصيل:</strong> ${wd.wiring}</p>
        <p style="margin:0;font-size:0.85rem;color:var(--text-secondary);"><strong>التثبيت في القاعدة:</strong> ${wd.mounting}</p>
      </article>`
      )
      .join('');
  }

  // ---------- 11. Master Architecture, 4 Teams Tasks & Tools, Safety Rules ----------
  const pillarsEl = document.getElementById('pillars-grid');
  const teamsEl = document.getElementById('teams-grid');
  const safetyEl = document.getElementById('safety-grid');
  const arch = DATA.masterArchitecture;

  if (arch) {
    if (pillarsEl) {
      pillarsEl.innerHTML = arch.hardwarePillars
        .map(
          (p) => `
        <article class="pillar-card">
          <span class="section-eyebrow" style="margin-bottom:6px;">${p.badge}</span>
          <h3 style="margin:0 0 6px;font-size:1.02rem;">${p.title}</h3>
          <ul>${p.points.map((pt) => `<li>${pt}</li>`).join('')}</ul>
        </article>`
        )
        .join('');
    }

    function renderTeams(filterKey) {
      if (!teamsEl) return;
      const list = filterKey === 'all' ? arch.teams : arch.teams.filter((t) => t.id === filterKey);
      teamsEl.innerHTML = list
        .map(
          (t) => `
        <article class="team-card" style="border-top-color:${t.color};">
          <div class="team-header">
            <h3>${t.name}</h3>
            <span class="badge badge-blue" style="color:var(--accent-primary);background:var(--accent-soft);border-color:#bae6fd;">${t.roleTitle}</span>
          </div>
          <div class="team-split">
            <div class="team-box">
              <strong>مهام الهاردوير (Hardware)</strong>
              <span>${t.hardware}</span>
            </div>
            <div class="team-box">
              <strong>مهام السوفت وير والـ AI</strong>
              <span>${t.software}</span>
            </div>
          </div>
          <div>
            <strong style="display:block;margin-bottom:6px;font-size:0.88rem;">أدوات ومكونات هذا التيم:</strong>
            <ul class="team-tools-list">${t.tools.map((tl) => `<li>${tl}</li>`).join('')}</ul>
          </div>
        </article>`
        )
        .join('');
    }

    renderTeams('all');

    document.querySelectorAll('[data-team-filter]').forEach((btn) => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('[data-team-filter]').forEach((b) => b.classList.remove('active'));
        btn.classList.add('active');
        renderTeams(btn.dataset.teamFilter);
      });
    });

    if (safetyEl) {
      safetyEl.innerHTML = arch.safetyRules
        .map(
          (sr) => `
        <article class="safety-card">
          <h3>⚠ ${sr.title}</h3>
          <p>${sr.desc}</p>
        </article>`
        )
        .join('');
    }
  }
})();
