/* ==========================================================================
   PHARMASORT v3.0 — Studio CAD 3D Simulator (Three.js)
   - Opaque Matte White Turntable (Ø 20 cm, H = 14.8 cm above base)
   - BOTH Cameras on the Turntable Arch ONLY (Top Logitech C920 + Side Pi Cam 3)
   - Fixed Servo Sweep Directions (Servo 1 & 2 sweep across belt +X; Servo 3 centers & deflects L/R)
   - Compact Side-Mounted Motors bolted flush to side plates + Coaxial Coupler
   - Solid Side Plates (non-hollowed)
   - Hyper-Detailed Labeled 3D Electronics inside 140×55×10cm Base on Brass Standoffs
   ========================================================================== */

(function () {
  'use strict';

  const PART_INFO = {
    all: 'النظام الكامل بمقياس 1:1 سم: السير 1 (50×25) ← الصينية البيضاء الدوارة وعليها الكاميرتان ← السير 2 (60×25) ← سيرفو الفرز الأوسط وقاعدتا التجميع، وفوق القاعدة الكهربائية (140×55×10 سم).',
    conv1:
      'السير 1 (50×25 سم): ألواح جانبية مصمتة بارتفاع 15 سم فوق القاعدة، حساس IR عند نقطة الوقوف، وموتور GB37-520 مثبت مباشرة على الجنب ومتحد المحور مع البكرة.',
    conv2:
      'السير 2 (60×25 سم): ألواح جانبية مصمتة بارتفاع 14.6 سم فوق القاعدة، ينتهي عند سيرفو الفرز الأوسط الذي يوجه العلبة يميناً أو شمالاً نحو القاعدتين السفليتين.',
    turntable:
      'الصينية الدوارة البيضاء (Ø 20 سم، غير شفافة): ارتفاع 14.8 سم فوق القاعدة وتحمل وحدها الكاميرتين (Logitech C920 من أعلى + Pi Camera Module 3 من الجنب) لكشف 4 زوايا 360°.',
    rollers:
      'البكرات والأعمدة: مواسير PVC 1.25 بوصة (23.2 سم) بفلانشتين داخليتين وعمود 8 مم (29 سم) داخل بلي 608ZZ مع كابلنج مباشر على الجنب.',
    motors:
      'المواتير المثبتة بالجنب: 2 موتور 12V GB37-520 مثبتان مباشرة على لوح الجنب بزاوية L-Bracket وبمحاذاة كاملة مع عمود البكرة عبر الكابلنج.',
    servos:
      'السيرفوهات الـ 3 (MG996R): سيرفو 1 وسيرفو 2 يلفان للأمام عبر السير والصينية باتجاه +X (لا يفتحان للخارج)، وسيرفو 3 في المنتصف بعد السير 2 يميناً وشمالاً.',
    lips:
      'شفتا الانزلاق وقاعدتا الفرز: شفتان 1.5 مم مشطوفتان لسد فجوة الـ 28 مم + قاعدتا تجميع بعد السير 2 (يسار: سليم أخضر / يمين: منتهي أحمر).',
    tensioner:
      'نظام الشدّاد (M5 Tensioner): مجرى بيضاوي 15 مم في نهاية البكرة الحرة مع مسمار M5 وصامولة لضبط استقامة الحزام العريض (23 سم).',
    electronics:
      'قاعدة الكهرباء والتهوية (140×55×10 سم): جميع المكونات مُسمّاة ومثبتة على فواصل نحاسية (12V 20A SMPS، E-STOP، Buck 5V/5A، L298N، TT Driver، Arduino Mega 2560، Raspberry Pi 5، ومروحتا تهوية).',
  };

  function createBeltTexture() {
    const canvas = document.createElement('canvas');
    canvas.width = 512;
    canvas.height = 256;
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = '#151922';
    ctx.fillRect(0, 0, 512, 256);
    ctx.fillStyle = '#202634';
    for (let x = 0; x < 512; x += 20) {
      ctx.fillRect(x, 0, 7, 256);
    }
    ctx.fillStyle = 'rgba(255,255,255,0.035)';
    for (let y = 0; y < 256; y += 8) {
      ctx.fillRect(0, y, 512, 1);
    }
    const tex = new THREE.CanvasTexture(canvas);
    tex.wrapS = THREE.RepeatWrapping;
    tex.wrapT = THREE.RepeatWrapping;
    tex.repeat.set(6, 2);
    return tex;
  }

  // Opaque Matte White Turntable Texture (non-transparent white surface with clean calibration ticks)
  function createWhiteTurntableTexture() {
    const canvas = document.createElement('canvas');
    canvas.width = 512;
    canvas.height = 512;
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = '#f8fafc';
    ctx.fillRect(0, 0, 512, 512);

    ctx.strokeStyle = '#cbd5e1';
    ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.arc(256, 256, 244, 0, Math.PI * 2);
    ctx.stroke();

    ctx.strokeStyle = '#94a3b8';
    ctx.lineWidth = 3;
    for (let i = 0; i < 12; i++) {
      const a = (i * Math.PI) / 6;
      ctx.beginPath();
      ctx.moveTo(256 + Math.cos(a) * 205, 256 + Math.sin(a) * 205);
      ctx.lineTo(256 + Math.cos(a) * 240, 256 + Math.sin(a) * 240);
      ctx.stroke();
    }
    // Subtle dark center crosshair so rotation is clearly visible
    ctx.strokeStyle = '#64748b';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(226, 256);
    ctx.lineTo(286, 256);
    ctx.moveTo(256, 226);
    ctx.lineTo(256, 286);
    ctx.stroke();

    return new THREE.CanvasTexture(canvas);
  }

  function createBoxLabelTexture(isExpired) {
    const canvas = document.createElement('canvas');
    canvas.width = 256;
    canvas.height = 160;
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, 256, 160);
    ctx.fillStyle = isExpired ? '#dc2626' : '#059669';
    ctx.fillRect(0, 0, 256, 44);
    ctx.fillStyle = '#ffffff';
    ctx.font = 'bold 23px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText(isExpired ? 'EXP: 01/24' : 'EXP: 12/28', 128, 30);
    ctx.fillStyle = '#0f172a';
    ctx.font = 'bold 26px sans-serif';
    ctx.fillText('PHARMA BOX', 128, 92);
    ctx.fillStyle = '#475569';
    ctx.font = 'bold 15px monospace';
    ctx.fillText(isExpired ? 'REJECT -> RED' : 'VALID -> GREEN', 128, 128);
    return new THREE.CanvasTexture(canvas);
  }

  function createVoltDisplayTexture(text, color) {
    const canvas = document.createElement('canvas');
    canvas.width = 128;
    canvas.height = 64;
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = '#05080f';
    ctx.fillRect(0, 0, 128, 64);
    ctx.fillStyle = color;
    ctx.font = 'bold 34px monospace';
    ctx.textAlign = 'center';
    ctx.fillText(text, 64, 44);
    return new THREE.CanvasTexture(canvas);
  }

  function createPcbSilkscreenTexture(bg, accent, title, sub) {
    const canvas = document.createElement('canvas');
    canvas.width = 512;
    canvas.height = 320;
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, 512, 320);
    ctx.strokeStyle = accent;
    ctx.lineWidth = 8;
    ctx.strokeRect(8, 8, 496, 304);
    // Gold mounting pads in 4 corners
    ctx.fillStyle = '#facc15';
    [
      [26, 26],
      [486, 26],
      [26, 294],
      [486, 294],
    ].forEach(([px, py]) => {
      ctx.beginPath();
      ctx.arc(px, py, 12, 0, Math.PI * 2);
      ctx.fill();
    });
    // Silkscreen text
    ctx.fillStyle = '#ffffff';
    ctx.font = 'bold 38px monospace';
    ctx.textAlign = 'center';
    ctx.fillText(title, 256, 150);
    ctx.fillStyle = accent;
    ctx.font = 'bold 26px monospace';
    ctx.fillText(sub, 256, 200);
    return new THREE.CanvasTexture(canvas);
  }

  function createSmpsTexture() {
    const canvas = document.createElement('canvas');
    canvas.width = 512;
    canvas.height = 256;
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = '#cbd5e1';
    ctx.fillRect(0, 0, 512, 256);
    // Honeycomb perforation vents
    ctx.fillStyle = '#334155';
    for (let x = 28; x < 340; x += 22) {
      for (let y = 26; y < 230; y += 22) {
        ctx.beginPath();
        ctx.arc(x, y, 6, 0, Math.PI * 2);
        ctx.fill();
      }
    }
    ctx.fillStyle = '#0f172a';
    ctx.fillRect(350, 40, 140, 176);
    ctx.fillStyle = '#38bdf8';
    ctx.font = 'bold 28px monospace';
    ctx.textAlign = 'center';
    ctx.fillText('12V 20A', 420, 115);
    ctx.fillStyle = '#f8fafc';
    ctx.font = 'bold 22px monospace';
    ctx.fillText('SMPS 240W', 420, 155);
    return new THREE.CanvasTexture(canvas);
  }

  function createCalloutSprite(title, sub, borderColor) {
    const canvas = document.createElement('canvas');
    canvas.width = 400;
    canvas.height = 98;
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = 'rgba(11, 18, 32, 0.92)';
    ctx.strokeStyle = borderColor || 'rgba(56, 189, 248, 0.8)';
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.roundRect(4, 4, 392, 90, 14);
    ctx.fill();
    ctx.stroke();

    ctx.direction = 'rtl';
    ctx.fillStyle = '#f8fafc';
    ctx.font = 'bold 22px Cairo, Tahoma, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText(title, 200, 42);

    ctx.fillStyle = '#7dd3fc';
    ctx.font = 'bold 18px Cairo, Tahoma, sans-serif';
    ctx.fillText(sub, 200, 74);

    const tex = new THREE.CanvasTexture(canvas);
    const mat = new THREE.SpriteMaterial({ map: tex, transparent: true, depthTest: false });
    const sprite = new THREE.Sprite(mat);
    sprite.scale.set(18.5, 4.6, 1);
    return sprite;
  }

  function createSmallTagSprite(text, bgHex) {
    const canvas = document.createElement('canvas');
    canvas.width = 300;
    canvas.height = 68;
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = bgHex || 'rgba(15, 23, 42, 0.94)';
    ctx.strokeStyle = '#38bdf8';
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.roundRect(4, 4, 292, 60, 10);
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = '#ffffff';
    ctx.font = 'bold 24px monospace';
    ctx.textAlign = 'center';
    ctx.fillText(text, 150, 42);
    const tex = new THREE.CanvasTexture(canvas);
    const sprite = new THREE.Sprite(
      new THREE.SpriteMaterial({ map: tex, transparent: true, depthTest: false })
    );
    sprite.scale.set(12.5, 2.8, 1);
    return sprite;
  }

  // SOLID Side Plate (non-hollowed)
  function createSidePlateGeometry(length, bodyHeight, railHeight, thickness) {
    const totalH = bodyHeight + railHeight;
    const halfL = length / 2;
    const r = 1.6;
    const shape = new THREE.Shape();

    shape.moveTo(-halfL + r, 0);
    shape.lineTo(halfL - r, 0);
    shape.quadraticCurveTo(halfL, 0, halfL, r);
    shape.lineTo(halfL, totalH - 0.8);
    shape.quadraticCurveTo(halfL, totalH, halfL - 0.8, totalH);
    shape.lineTo(-halfL + 0.8, totalH);
    shape.quadraticCurveTo(-halfL, totalH, -halfL, totalH - 0.8);
    shape.lineTo(-halfL, r);
    shape.quadraticCurveTo(-halfL, 0, -halfL + r, 0);

    const rollerCenterY = bodyHeight - 2.0;
    const driveX = halfL - 3.2;
    const idlerX = -halfL + 3.2;

    const driveHole = new THREE.Path();
    driveHole.absarc(driveX, rollerCenterY, 1.1, 0, Math.PI * 2, true);
    shape.holes.push(driveHole);

    const slotHalfSpan = 0.75;
    const slotR = 1.1;
    const slotHole = new THREE.Path();
    slotHole.moveTo(idlerX - slotHalfSpan, rollerCenterY - slotR);
    slotHole.lineTo(idlerX + slotHalfSpan, rollerCenterY - slotR);
    slotHole.absarc(idlerX + slotHalfSpan, rollerCenterY, slotR, -Math.PI / 2, Math.PI / 2, false);
    slotHole.lineTo(idlerX - slotHalfSpan, rollerCenterY + slotR);
    slotHole.absarc(idlerX - slotHalfSpan, rollerCenterY, slotR, Math.PI / 2, (Math.PI * 3) / 2, false);
    shape.holes.push(slotHole);

    [-length * 0.28, 0, length * 0.28].forEach((sx) => {
      const tabHole = new THREE.Path();
      const ty = bodyHeight - 0.85;
      tabHole.moveTo(sx - 1.0, ty);
      tabHole.lineTo(sx + 1.0, ty);
      tabHole.lineTo(sx + 1.0, ty + 0.5);
      tabHole.lineTo(sx - 1.0, ty + 0.5);
      tabHole.closePath();
      shape.holes.push(tabHole);
    });

    const geo = new THREE.ExtrudeGeometry(shape, {
      depth: thickness,
      bevelEnabled: true,
      bevelThickness: 0.04,
      bevelSize: 0.04,
      bevelSegments: 2,
      curveSegments: 24,
    });
    geo.translate(0, 0, -thickness / 2);
    return geo;
  }

  function makeWireCurve(points, radius, material) {
    const curve = new THREE.CatmullRomCurve3(points.map((p) => new THREE.Vector3(p[0], p[1], p[2])));
    const geo = new THREE.TubeGeometry(curve, 32, radius, 8, false);
    return new THREE.Mesh(geo, material);
  }

  window.initPharmaSort3D = function initPharmaSort3D(containerId, uiHooks) {
    const container = document.getElementById(containerId);
    if (!container || typeof THREE === 'undefined') {
      return null;
    }

    const state = {
      playing: true,
      autoRotate: false,
      showLabels: true,
      showBaseInterior: false,
      materialMode: 'acrylic',
      explode: 0,
      tension: 0.55,
      boxOutcomeMode: 'alternate',
      nextIsExpired: false,
      cycleTime: 0,
    };

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0d1526);

    const width = container.clientWidth || 720;
    const height = container.clientHeight || 540;

    const camera = new THREE.PerspectiveCamera(38, width / height, 0.5, 600);
    camera.position.set(18, 72, 134);

    let renderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
    } catch (e) {
      container.innerHTML =
        '<div style="padding:32px;color:#cbd5e1;text-align:center;">تعذر تفعيل WebGL على هذا المتصفح، يمكنك مراجعة المخططات الهندسية أدناه.</div>';
      return null;
    }
    renderer.setSize(width, height, false);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    container.innerHTML = '';
    container.appendChild(renderer.domElement);

    const controls = new THREE.OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.06;
    controls.target.set(0, 17, 0);
    controls.minDistance = 28;
    controls.maxDistance = 225;
    controls.maxPolarAngle = Math.PI / 2 - 0.02;

    // Bright CAD Studio Lighting
    const hemiLight = new THREE.HemisphereLight(0xf8fafc, 0x1e293b, 0.92);
    scene.add(hemiLight);

    const keyLight = new THREE.DirectionalLight(0xffffff, 1.3);
    keyLight.position.set(45, 110, 82);
    keyLight.castShadow = true;
    keyLight.shadow.mapSize.set(2048, 2048);
    keyLight.shadow.camera.near = 10;
    keyLight.shadow.camera.far = 280;
    keyLight.shadow.camera.left = -95;
    keyLight.shadow.camera.right = 95;
    keyLight.shadow.camera.top = 75;
    keyLight.shadow.camera.bottom = -75;
    scene.add(keyLight);

    const fillLight = new THREE.DirectionalLight(0x7dd3fc, 0.55);
    fillLight.position.set(-75, 55, -55);
    scene.add(fillLight);

    const tableMesh = new THREE.Mesh(
      new THREE.PlaneGeometry(250, 160),
      new THREE.MeshStandardMaterial({ color: 0x111a2b, roughness: 0.85, metalness: 0.08 })
    );
    tableMesh.rotation.x = -Math.PI / 2;
    tableMesh.receiveShadow = true;
    scene.add(tableMesh);

    const grid = new THREE.GridHelper(220, 44, 0x254975, 0x172844);
    grid.position.y = 0.02;
    scene.add(grid);

    const mats = {
      frame: new THREE.MeshStandardMaterial({ color: 0x181d27, roughness: 0.48, metalness: 0.16 }),
      supportBed: new THREE.MeshStandardMaterial({ color: 0x232a38, roughness: 0.7, metalness: 0.1 }),
      baseShell: new THREE.MeshStandardMaterial({
        color: 0x1e293b,
        roughness: 0.58,
        metalness: 0.25,
        transparent: false,
        opacity: 1,
      }),
      baseTopDeck: new THREE.MeshStandardMaterial({
        color: 0x263449,
        roughness: 0.48,
        metalness: 0.28,
        transparent: false,
        opacity: 1,
      }),
      baffle: new THREE.MeshStandardMaterial({ color: 0xf59e0b, transparent: true, opacity: 0.6, roughness: 0.4 }),
      aluminumTrim: new THREE.MeshStandardMaterial({ color: 0xcbd5e1, roughness: 0.28, metalness: 0.85 }),
      pvc: new THREE.MeshStandardMaterial({ color: 0x64748b, roughness: 0.45, metalness: 0.06 }),
      centeringDisc: new THREE.MeshStandardMaterial({ color: 0x0f172a, roughness: 0.65 }),
      steel: new THREE.MeshStandardMaterial({ color: 0xf1f5f9, roughness: 0.2, metalness: 0.92 }),
      bearingOuter: new THREE.MeshStandardMaterial({ color: 0xdbe2ea, roughness: 0.26, metalness: 0.88 }),
      bearingShield: new THREE.MeshStandardMaterial({ color: 0x64748b, roughness: 0.35, metalness: 0.82 }),
      coupler: new THREE.MeshStandardMaterial({ color: 0x2563eb, roughness: 0.28, metalness: 0.78 }),
      motorBody: new THREE.MeshStandardMaterial({ color: 0x334155, roughness: 0.42, metalness: 0.74 }),
      motorGearbox: new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.25, metalness: 0.88 }),
      brass: new THREE.MeshStandardMaterial({ color: 0xf59e0b, roughness: 0.32, metalness: 0.86 }),
      copper: new THREE.MeshStandardMaterial({ color: 0xd97706, roughness: 0.35, metalness: 0.75 }),
      bracket: new THREE.MeshStandardMaterial({ color: 0x0f172a, roughness: 0.5, metalness: 0.5 }),
      servoBody: new THREE.MeshStandardMaterial({ color: 0x18181b, roughness: 0.48, metalness: 0.15 }),
      servoHorn: new THREE.MeshStandardMaterial({ color: 0xf1f5f9, roughness: 0.24, metalness: 0.86 }),
      foamTip: new THREE.MeshStandardMaterial({ color: 0x38bdf8, roughness: 0.9 }),
      slipLip: new THREE.MeshPhysicalMaterial({
        color: 0xe0f2fe,
        transparent: true,
        opacity: 0.62,
        roughness: 0.08,
        metalness: 0.05,
      }),
      chuteGreen: new THREE.MeshStandardMaterial({
        color: 0x10b981,
        transparent: true,
        opacity: 0.85,
        roughness: 0.24,
      }),
      chuteRed: new THREE.MeshStandardMaterial({
        color: 0xef4444,
        transparent: true,
        opacity: 0.85,
        roughness: 0.24,
      }),
      // OPAQUE WHITE TURNTABLE (Non-transparent as requested!)
      turntableDisc: new THREE.MeshStandardMaterial({
        map: createWhiteTurntableTexture(),
        color: 0xffffff,
        transparent: false,
        opacity: 1.0,
        roughness: 0.42,
        metalness: 0.06,
      }),
      belt1: new THREE.MeshStandardMaterial({ map: createBeltTexture(), roughness: 0.9, metalness: 0.02 }),
      belt2: new THREE.MeshStandardMaterial({ map: createBeltTexture(), roughness: 0.9, metalness: 0.02 }),
      wireRed: new THREE.MeshStandardMaterial({ color: 0xef4444, roughness: 0.5 }),
      wireBlack: new THREE.MeshStandardMaterial({ color: 0x1f2937, roughness: 0.6 }),
      wireOrange: new THREE.MeshStandardMaterial({ color: 0xf97316, roughness: 0.5 }),
      wireSignal: new THREE.MeshStandardMaterial({ color: 0x38bdf8, roughness: 0.45 }),
      pcbBlue: new THREE.MeshStandardMaterial({ color: 0x1d4ed8, roughness: 0.45, metalness: 0.2 }),
    };

    const explodables = [];
    function registerExplode(obj, offsetVec) {
      explodables.push({ obj, base: obj.position.clone(), offset: offsetVec });
    }

    // =========================================================================
    // 1. ENCLOSED BASE (140 x 55 x 10.0 cm) + LABELED DETAILED HARDWARE
    // =========================================================================
    const baseGroup = new THREE.Group();
    const baseW = 140;
    const baseD = 55;

    [
      [-64, -23],
      [64, -23],
      [-64, 23],
      [64, 23],
    ].forEach(([fx, fz]) => {
      const foot = new THREE.Mesh(new THREE.CylinderGeometry(1.8, 2.0, 0.4, 20), mats.servoBody);
      foot.position.set(fx, 0.2, fz);
      baseGroup.add(foot);
    });

    const floorPlate = new THREE.Mesh(new THREE.BoxGeometry(baseW, 0.5, baseD), mats.baseShell);
    floorPlate.position.set(0, 0.65, 0);
    floorPlate.receiveShadow = true;
    baseGroup.add(floorPlate);

    const frontWall = new THREE.Mesh(new THREE.BoxGeometry(baseW, 8.7, 0.5), mats.baseShell);
    frontWall.position.set(0, 5.25, baseD / 2 - 0.25);
    const backWall = new THREE.Mesh(new THREE.BoxGeometry(baseW, 8.7, 0.5), mats.baseShell);
    backWall.position.set(0, 5.25, -baseD / 2 + 0.25);
    const leftWall = new THREE.Mesh(new THREE.BoxGeometry(0.5, 8.7, baseD - 1), mats.baseShell);
    leftWall.position.set(-baseW / 2 + 0.25, 5.25, 0);
    const rightWall = new THREE.Mesh(new THREE.BoxGeometry(0.5, 8.7, baseD - 1), mats.baseShell);
    rightWall.position.set(baseW / 2 - 0.25, 5.25, 0);
    baseGroup.add(frontWall, backWall, leftWall, rightWall);

    const topDeck = new THREE.Mesh(new THREE.BoxGeometry(baseW + 0.5, 0.4, baseD + 0.5), mats.baseTopDeck);
    topDeck.position.set(0, 9.8, 0);
    topDeck.receiveShadow = true;
    baseGroup.add(topDeck);

    [
      [-69.5, -27.0],
      [69.5, -27.0],
      [-69.5, 27.0],
      [69.5, 27.0],
    ].forEach(([px, pz]) => {
      const pillar = new THREE.Mesh(new THREE.BoxGeometry(1.1, 9.2, 1.1), mats.aluminumTrim);
      pillar.position.set(px, 5.0, pz);
      baseGroup.add(pillar);
    });

    // Side 80mm Cooling Fans (Intake Left / Exhaust Right)
    const fanSpinners = [];
    function buildCoolingFan(xPos, zPos, rotY, isIntake) {
      const fGrp = new THREE.Group();
      fGrp.position.set(xPos, 5.2, zPos);
      fGrp.rotation.y = rotY;
      const frame = new THREE.Mesh(new THREE.BoxGeometry(7.6, 7.6, 1.4), mats.servoBody);
      const ring = new THREE.Mesh(
        new THREE.CylinderGeometry(3.4, 3.4, 1.5, 24).rotateX(Math.PI / 2),
        mats.aluminumTrim
      );
      const rotor = new THREE.Group();
      for (let i = 0; i < 5; i++) {
        const blade = new THREE.Mesh(
          new THREE.BoxGeometry(0.9, 2.8, 0.2),
          new THREE.MeshStandardMaterial({ color: isIntake ? 0x38bdf8 : 0xf97316 })
        );
        const ang = (i * Math.PI * 2) / 5;
        blade.position.set(Math.cos(ang) * 1.5, Math.sin(ang) * 1.5, 0);
        blade.rotation.z = ang + 0.35;
        rotor.add(blade);
      }
      rotor.position.z = 0.2;
      fanSpinners.push(rotor);
      fGrp.add(frame, ring, rotor);
      baseGroup.add(fGrp);
    }
    buildCoolingFan(-69.8, 0, Math.PI / 2, true);
    buildCoolingFan(69.8, -6, -Math.PI / 2, false);

    // Front Panel
    const frontPanel = new THREE.Mesh(new THREE.BoxGeometry(40, 6.4, 0.4), mats.frame);
    frontPanel.position.set(-10, 5.0, baseD / 2 + 0.15);
    baseGroup.add(frontPanel);

    const pwrSwitch = new THREE.Mesh(
      new THREE.BoxGeometry(2.4, 1.6, 0.4),
      new THREE.MeshBasicMaterial({ color: 0x10b981 })
    );
    pwrSwitch.position.set(-26, 5.0, baseD / 2 + 0.35);

    const volt12Screen = new THREE.Mesh(
      new THREE.PlaneGeometry(4.4, 2.2),
      new THREE.MeshBasicMaterial({ map: createVoltDisplayTexture('12.0V', '#38bdf8') })
    );
    volt12Screen.position.set(-19, 5.8, baseD / 2 + 0.38);

    const volt5Screen = new THREE.Mesh(
      new THREE.PlaneGeometry(4.4, 2.2),
      new THREE.MeshBasicMaterial({ map: createVoltDisplayTexture('5.5V', '#fb923c') })
    );
    volt5Screen.position.set(-19, 3.4, baseD / 2 + 0.38);

    baseGroup.add(pwrSwitch, volt12Screen, volt5Screen);

    for (let i = 0; i < 8; i++) {
      const vent = new THREE.Mesh(new THREE.BoxGeometry(0.9, 4.4, 0.22), mats.aluminumTrim);
      vent.position.set(-12 + i * 2.0, 5.0, baseD / 2 + 0.32);
      baseGroup.add(vent);
    }

    // E-STOP Button
    const estopGroup = new THREE.Group();
    estopGroup.position.set(-60, 10.0, 22.0);
    const estopBox = new THREE.Mesh(new THREE.BoxGeometry(5.2, 2.2, 5.2), mats.servoBody);
    estopBox.position.y = 1.1;
    const estopYellow = new THREE.Mesh(
      new THREE.CylinderGeometry(2.1, 2.2, 0.4, 24),
      new THREE.MeshStandardMaterial({ color: 0xfacc15, roughness: 0.4 })
    );
    estopYellow.position.y = 2.3;
    const estopRedBtn = new THREE.Mesh(
      new THREE.CylinderGeometry(1.5, 1.2, 1.1, 24),
      new THREE.MeshStandardMaterial({ color: 0xdc2626, roughness: 0.3 })
    );
    estopRedBtn.position.y = 3.0;
    estopGroup.add(estopBox, estopYellow, estopRedBtn);
    baseGroup.add(estopGroup);

    // -------------------------------------------------------------------------
    // HYPER-DETAILED LABELED ELECTRONICS INSIDE 140x55x10cm BASE
    // -------------------------------------------------------------------------
    const electronicsGroup = new THREE.Group();

    function addStandoffs(grp, dx, dz) {
      [
        [-dx, -dz],
        [dx, -dz],
        [-dx, dz],
        [dx, dz],
      ].forEach(([sx, sz]) => {
        const st = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.22, 1.0, 6), mats.brass);
        st.position.set(sx, -0.5, sz);
        grp.add(st);
      });
    }

    // AC 220V Inlet + Fuse
    const acInlet = new THREE.Mesh(new THREE.BoxGeometry(4.5, 3.2, 4.0), mats.servoBody);
    acInlet.position.set(-62, 2.5, -18);
    const acTag = createSmallTagSprite('AC 220V + FUSE', '#1e293b');
    acTag.position.set(-62, 6.4, -18);
    electronicsGroup.add(acInlet, acTag);

    // 12V 20A SMPS
    const psuGroup = new THREE.Group();
    psuGroup.position.set(-44, 3.5, 4);
    const psuBody = new THREE.Mesh(
      new THREE.BoxGeometry(21.5, 5.0, 11.5),
      new THREE.MeshStandardMaterial({ map: createSmpsTexture(), roughness: 0.35, metalness: 0.7 })
    );
    const psuTerm = new THREE.Mesh(new THREE.BoxGeometry(2.0, 1.8, 10.0), mats.chuteGreen);
    psuTerm.position.set(11.0, -0.8, 0);
    const psuTag = createSmallTagSprite('12V 20A SMPS', '#0f172a');
    psuTag.position.set(0, 4.6, 0);
    psuGroup.add(psuBody, psuTerm, psuTag);
    electronicsGroup.add(psuGroup);

    // Buck Converter 5V/5A (XL4015)
    const buckGroup = new THREE.Group();
    buckGroup.position.set(-20, 1.9, 10);
    addStandoffs(buckGroup, 3.6, 2.1);
    const buckPcb = new THREE.Mesh(
      new THREE.BoxGeometry(8.5, 0.4, 5.2),
      new THREE.MeshStandardMaterial({
        map: createPcbSilkscreenTexture('#1e3a8a', '#60a5fa', 'BUCK 5V/5A', 'XL4015'),
      })
    );
    const buckCoil = new THREE.Mesh(
      new THREE.TorusGeometry(1.0, 0.42, 12, 24).rotateX(Math.PI / 2),
      mats.copper
    );
    buckCoil.position.set(-1.8, 0.9, 0);
    const buckSink = new THREE.Mesh(new THREE.BoxGeometry(2.4, 1.8, 2.4), mats.aluminumTrim);
    buckSink.position.set(1.2, 1.1, -0.6);
    const buckTag = createSmallTagSprite('BUCK 5V / 5A', '#172554');
    buckTag.position.set(0, 5.2, 0);
    buckGroup.add(buckPcb, buckCoil, buckSink, buckTag);
    electronicsGroup.add(buckGroup);

    // L298N Motor Driver
    const l298Group = new THREE.Group();
    l298Group.position.set(-4, 1.9, 10);
    addStandoffs(l298Group, 2.9, 2.9);
    const l298Pcb = new THREE.Mesh(
      new THREE.BoxGeometry(6.8, 0.4, 6.8),
      new THREE.MeshStandardMaterial({
        map: createPcbSilkscreenTexture('#991b1b', '#fca5a5', 'L298N', 'DUAL MOTOR'),
      })
    );
    const l298Sink = new THREE.Mesh(new THREE.BoxGeometry(3.8, 2.8, 2.0), mats.servoBody);
    l298Sink.position.set(0, 1.6, -1.6);
    const l298Tag = createSmallTagSprite('L298N DRIVER', '#7f1d1d');
    l298Tag.position.set(0, 5.4, 0);
    l298Group.add(l298Pcb, l298Sink, l298Tag);
    electronicsGroup.add(l298Group);

    // Turntable Driver
    const ttDrvGroup = new THREE.Group();
    ttDrvGroup.position.set(10, 1.9, 10);
    addStandoffs(ttDrvGroup, 2.3, 2.3);
    const ttDrvPcb = new THREE.Mesh(
      new THREE.BoxGeometry(5.6, 0.4, 5.6),
      new THREE.MeshStandardMaterial({
        map: createPcbSilkscreenTexture('#6b21a8', '#e9d5ff', 'TT DRV', 'TURNTABLE'),
      })
    );
    const ttTag = createSmallTagSprite('TT DRIVER', '#581c87');
    ttTag.position.set(0, 5.0, 0);
    ttDrvGroup.add(ttDrvPcb, ttTag);
    electronicsGroup.add(ttDrvGroup);

    // Thermal Isolation Baffle
    const thermalBaffle = new THREE.Mesh(new THREE.BoxGeometry(0.5, 7.2, 46), mats.baffle);
    thermalBaffle.position.set(17, 4.5, 0);
    const bafTag = createSmallTagSprite('THERMAL BAFFLE', '#78350f');
    bafTag.position.set(17, 8.2, -16);
    electronicsGroup.add(thermalBaffle, bafTag);

    // Arduino Mega 2560
    const ardGroup = new THREE.Group();
    ardGroup.position.set(28, 1.9, 10);
    addStandoffs(ardGroup, 4.8, 2.4);
    const ardPcb = new THREE.Mesh(
      new THREE.BoxGeometry(11.2, 0.4, 5.8),
      new THREE.MeshStandardMaterial({
        map: createPcbSilkscreenTexture('#0f766e', '#5eead4', 'ARDUINO', 'MEGA 2560'),
      })
    );
    const ardUsb = new THREE.Mesh(new THREE.BoxGeometry(1.8, 1.3, 1.6), mats.aluminumTrim);
    ardUsb.position.set(-4.8, 0.85, -1.5);
    const ardMegaHeader = new THREE.Mesh(new THREE.BoxGeometry(1.2, 0.7, 4.8), mats.servoBody);
    ardMegaHeader.position.set(4.5, 0.55, 0);
    const ardTag = createSmallTagSprite('ARDUINO MEGA 2560', '#115e59');
    ardTag.position.set(0, 5.2, 0);
    ardGroup.add(ardPcb, ardUsb, ardMegaHeader, ardTag);
    electronicsGroup.add(ardGroup);

    // Raspberry Pi 5 (8GB) + Active Cooler
    const piGroup = new THREE.Group();
    piGroup.position.set(46, 1.9, -6);
    addStandoffs(piGroup, 4.0, 2.5);
    const piPcb = new THREE.Mesh(
      new THREE.BoxGeometry(9.0, 0.4, 6.0),
      new THREE.MeshStandardMaterial({
        map: createPcbSilkscreenTexture('#15803d', '#86efac', 'RPi 5', '8GB RAM'),
      })
    );
    const piCooler = new THREE.Mesh(new THREE.BoxGeometry(5.6, 1.4, 4.2), mats.aluminumTrim);
    piCooler.position.set(-0.5, 0.9, 0);
    const piFan = new THREE.Mesh(new THREE.CylinderGeometry(1.5, 1.5, 0.3, 20), mats.servoBody);
    piFan.position.set(0.2, 1.65, 0);
    const piUsbPorts = new THREE.Mesh(new THREE.BoxGeometry(1.6, 1.5, 4.8), mats.aluminumTrim);
    piUsbPorts.position.set(3.8, 0.95, 0);
    const piTag = createSmallTagSprite('RASPBERRY PI 5 (8GB)', '#14532d');
    piTag.position.set(0, 5.6, 0);
    piGroup.add(piPcb, piCooler, piFan, piUsbPorts, piTag);
    electronicsGroup.add(piGroup);

    // Common GND Busbar
    const busGroup = new THREE.Group();
    busGroup.position.set(-12, 1.5, 20);
    const busBar = new THREE.Mesh(new THREE.BoxGeometry(18.0, 1.4, 2.6), mats.servoBody);
    for (let i = -7; i <= 7; i += 2) {
      const screw = new THREE.Mesh(new THREE.CylinderGeometry(0.35, 0.35, 0.6, 10), mats.brass);
      screw.position.set(i, 0.8, 0);
      busGroup.add(screw);
    }
    const busTag = createSmallTagSprite('COMMON GND BUSBAR', '#0f172a');
    busTag.position.set(0, 4.4, 0);
    busGroup.add(busBar, busTag);
    electronicsGroup.add(busGroup);

    // Wiring Harnesses
    electronicsGroup.add(
      makeWireCurve([[-60, 2.5, -16], [-56, 2.5, 4], [-54, 3.0, 4]], 0.24, mats.wireBlack),
      makeWireCurve([[-33, 3.0, 6], [-60, 3.0, 20], [-60, 9.8, 22]], 0.22, mats.wireRed),
      makeWireCurve([[-33, 2.8, 4], [-28, 1.8, 10], [-24, 1.6, 10]], 0.22, mats.wireRed),
      makeWireCurve([[-33, 2.8, 5], [-12, 1.8, 15], [-4, 1.8, 13]], 0.22, mats.wireRed),
      makeWireCurve([[-4, 1.8, 13], [10, 1.8, 13]], 0.2, mats.wireRed),
      makeWireCurve([[-33, 2.2, 8], [-18, 1.6, 20], [-4, 1.6, 20], [28, 1.6, 14], [46, 1.6, -2]], 0.2, mats.wireBlack),
      makeWireCurve([[-6.5, 1.8, 10], [-18, 2.8, 16], [-22.2, 10.0, 15.5], [-22.2, 23.0, 16.5]], 0.18, mats.wireRed),
      makeWireCurve([[0, 1.8, 10], [32, 2.2, 16], [58.8, 10.0, 15.5], [58.8, 22.6, 16.5]], 0.18, mats.wireRed),
      makeWireCurve([[-16, 1.6, 10], [-22, 2.2, -6], [-25, 10.0, -15.5], [-25, 22.0, -15.5]], 0.18, mats.wireOrange),
      makeWireCurve([[-16, 1.6, 9], [-8.5, 2.2, -10], [-8.5, 10.0, -17.5], [-8.5, 22.0, -17.5]], 0.18, mats.wireOrange),
      makeWireCurve([[-16, 1.6, 8], [32, 2.2, -12], [65.5, 10.0, 0], [65.5, 21.0, 0]], 0.18, mats.wireOrange),
      makeWireCurve([[23, 2.1, 8.5], [34, 2.2, 0], [42, 2.1, -6]], 0.22, mats.wireSignal),
      makeWireCurve([[44, 1.8, -3], [16, 3.0, 4], [-8.5, 10.2, 12.2]], 0.16, mats.wireOrange)
    );

    electronicsGroup.visible = false;
    baseGroup.add(electronicsGroup);
    scene.add(baseGroup);

    // =========================================================================
    // 2. CONVEYORS (SOLID PLATES + COMPACT SIDE-MOUNTED MOTORS DIRECTLY ON SIDE)
    // =========================================================================
    function buildConveyor(opts) {
      const { length, topY, centerX, beltMat } = opts;
      const group = new THREE.Group();
      const baseTopY = 10.0;
      const bodyHeight = topY - baseTopY;
      const railHeight = 1.5;
      const plateThickness = 0.5;
      const innerWidth = 24.0;
      const halfSpanZ = innerWidth / 2 + plateThickness / 2; // 12.25cm
      const rollerRadius = 2.0;
      const rollerY = topY - rollerRadius;
      const driveX = centerX + length / 2 - 3.2;
      const idlerX = centerX - length / 2 + 3.2;

      const plateGeo = createSidePlateGeometry(length, bodyHeight, railHeight, plateThickness);

      const sideFront = new THREE.Mesh(plateGeo, mats.frame);
      sideFront.position.set(centerX, baseTopY, halfSpanZ);
      sideFront.castShadow = true;
      sideFront.receiveShadow = true;
      group.add(sideFront);
      registerExplode(sideFront, new THREE.Vector3(0, 0, 11));

      const sideBack = new THREE.Mesh(plateGeo, mats.frame);
      sideBack.position.set(centerX, baseTopY, -halfSpanZ);
      sideBack.castShadow = true;
      sideBack.receiveShadow = true;
      group.add(sideBack);
      registerExplode(sideBack, new THREE.Vector3(0, 0, -11));

      [-length * 0.3, length * 0.3].forEach((bx) => {
        const brace = new THREE.Mesh(new THREE.BoxGeometry(1.8, 0.5, innerWidth), mats.frame);
        brace.position.set(centerX + bx, baseTopY + 0.3, 0);
        group.add(brace);
      });

      const endPlate = new THREE.Mesh(
        new THREE.BoxGeometry(0.5, bodyHeight - 0.8, innerWidth),
        mats.frame
      );
      endPlate.position.set(centerX - length / 2 + 0.25, baseTopY + (bodyHeight - 0.8) / 2, 0);
      group.add(endPlate);
      registerExplode(endPlate, new THREE.Vector3(-6, 0, 0));

      const bedLen = length - 8.0;
      const bedMesh = new THREE.Mesh(new THREE.BoxGeometry(bedLen, 0.5, 23.2), mats.supportBed);
      bedMesh.position.set(centerX, topY - 0.55, 0);
      group.add(bedMesh);
      registerExplode(bedMesh, new THREE.Vector3(0, -4, 0));

      function makeRollerAssembly(xPos, isIdler) {
        const rGroup = new THREE.Group();
        rGroup.position.set(xPos, rollerY, 0);

        const spinGroup = new THREE.Group();
        const pvcMesh = new THREE.Mesh(
          new THREE.CylinderGeometry(rollerRadius, rollerRadius, 23.2, 32).rotateX(Math.PI / 2),
          mats.pvc
        );
        pvcMesh.castShadow = true;
        spinGroup.add(pvcMesh);

        const discGeo = new THREE.CylinderGeometry(1.74, 1.74, 0.5, 28).rotateX(Math.PI / 2);
        const discF = new THREE.Mesh(discGeo, mats.centeringDisc);
        discF.position.z = 11.45;
        const discB = new THREE.Mesh(discGeo, mats.centeringDisc);
        discB.position.z = -11.45;
        spinGroup.add(discF, discB);

        const shaftLen = isIdler ? 26.2 : 27.6;
        const shaftMesh = new THREE.Mesh(
          new THREE.CylinderGeometry(0.4, 0.4, shaftLen, 20).rotateX(Math.PI / 2),
          mats.steel
        );
        if (!isIdler) shaftMesh.position.z = 0.7;
        spinGroup.add(shaftMesh);

        rGroup.add(spinGroup);

        [halfSpanZ, -halfSpanZ].forEach((bz) => {
          const bGroup = new THREE.Group();
          bGroup.position.z = bz;
          const outer = new THREE.Mesh(
            new THREE.CylinderGeometry(1.08, 1.08, 0.7, 24).rotateX(Math.PI / 2),
            mats.bearingOuter
          );
          const shield = new THREE.Mesh(
            new THREE.CylinderGeometry(0.88, 0.88, 0.72, 24).rotateX(Math.PI / 2),
            mats.bearingShield
          );
          const inner = new THREE.Mesh(
            new THREE.CylinderGeometry(0.55, 0.55, 0.74, 20).rotateX(Math.PI / 2),
            mats.bearingOuter
          );
          bGroup.add(outer, shield, inner);
          rGroup.add(bGroup);
          registerExplode(bGroup, new THREE.Vector3(0, 0, bz > 0 ? 14 : -14));
        });

        if (isIdler) {
          [halfSpanZ - 0.6, -halfSpanZ + 0.6].forEach((tz) => {
            const bolt = new THREE.Group();
            bolt.position.set(-2.2, 0, tz);
            const rod = new THREE.Mesh(
              new THREE.CylinderGeometry(0.24, 0.24, 4.6, 12).rotateZ(Math.PI / 2),
              mats.steel
            );
            const hex = new THREE.Mesh(
              new THREE.CylinderGeometry(0.45, 0.45, 0.45, 6).rotateZ(Math.PI / 2),
              mats.steel
            );
            hex.position.x = -2.3;
            bolt.add(rod, hex);
            rGroup.add(bolt);
            registerExplode(bolt, new THREE.Vector3(-5.5, 0, tz > 0 ? 8 : -8));
          });
        }

        group.add(rGroup);
        return { rGroup, spinGroup, baseX: xPos };
      }

      const driveRoller = makeRollerAssembly(driveX, false);
      const idlerRoller = makeRollerAssembly(idlerX, true);

      // Conveyor Belt (23.0 cm)
      const beltGroup = new THREE.Group();
      const spanLen = driveX - idlerX;
      const topBelt = new THREE.Mesh(new THREE.BoxGeometry(spanLen, 0.22, 23.0), beltMat);
      topBelt.position.set((driveX + idlerX) / 2, topY - 0.08, 0);
      topBelt.receiveShadow = true;

      const botBelt = new THREE.Mesh(new THREE.BoxGeometry(spanLen, 0.22, 23.0), beltMat);
      botBelt.position.set((driveX + idlerX) / 2, rollerY - rollerRadius - 0.08, 0);

      const wrapDrive = new THREE.Mesh(
        new THREE.CylinderGeometry(rollerRadius + 0.12, rollerRadius + 0.12, 23.0, 28, 1, false, 0, Math.PI).rotateX(
          Math.PI / 2
        ),
        beltMat
      );
      wrapDrive.position.set(driveX, rollerY, 0);

      const wrapIdler = new THREE.Mesh(
        new THREE.CylinderGeometry(
          rollerRadius + 0.12,
          rollerRadius + 0.12,
          23.0,
          28,
          1,
          false,
          Math.PI,
          Math.PI
        ).rotateX(Math.PI / 2),
        beltMat
      );
      wrapIdler.position.set(idlerX, rollerY, 0);

      beltGroup.add(topBelt, botBelt, wrapDrive, wrapIdler);
      group.add(beltGroup);
      registerExplode(beltGroup, new THREE.Vector3(0, 7.5, 0));

      // COMPACT SIDE-MOUNTED MOTOR BOLTED FLUSH TO SIDE PLATE + PULLEY/COUPLER AT DRIVE ROLLER
      const motorUnit = new THREE.Group();
      motorUnit.position.set(driveX, rollerY, halfSpanZ + 0.25);

      // Compact L-Bracket bolted directly to outer face of Side Plate (with M4 bolts)
      const sideFlange = new THREE.Mesh(new THREE.BoxGeometry(6.8, 4.4, 0.35), mats.bracket);
      sideFlange.position.set(-2.2, 0, 0.2);
      const motorMountFace = new THREE.Mesh(new THREE.BoxGeometry(0.35, 4.4, 4.6), mats.bracket);
      motorMountFace.position.set(-5.4, 0, 2.4);
      motorUnit.add(sideFlange, motorMountFace);
      registerExplode(sideFlange, new THREE.Vector3(0, 0, 12));
      registerExplode(motorMountFace, new THREE.Vector3(0, 0, 12));

      // Motor body tucked parallel right along the side plate (X: -5.6 -> -12.2, Z = +2.4)
      const gearbox = new THREE.Mesh(
        new THREE.CylinderGeometry(1.85, 1.85, 2.5, 24).rotateZ(Math.PI / 2),
        mats.motorGearbox
      );
      gearbox.position.set(-6.8, 0, 2.4);
      const motorCan = new THREE.Mesh(
        new THREE.CylinderGeometry(1.72, 1.72, 4.0, 24).rotateZ(Math.PI / 2),
        mats.motorBody
      );
      motorCan.position.set(-10.0, 0, 2.4);
      const motorShaft = new THREE.Mesh(
        new THREE.CylinderGeometry(0.3, 0.3, 1.6, 14).rotateZ(Math.PI / 2),
        mats.steel
      );
      motorShaft.position.set(-4.6, 0, 2.4);
      motorUnit.add(gearbox, motorCan, motorShaft);
      registerExplode(gearbox, new THREE.Vector3(0, 0, 15));
      registerExplode(motorCan, new THREE.Vector3(0, 0, 15));
      registerExplode(motorShaft, new THREE.Vector3(0, 0, 15));

      // Drive Pulley on Motor Shaft + Driven Pulley on 8mm Roller Shaft + Timing Drive Belt!
      const pulleySpinMotor = new THREE.Mesh(
        new THREE.CylinderGeometry(0.95, 0.95, 0.9, 20).rotateX(Math.PI / 2),
        mats.coupler
      );
      pulleySpinMotor.position.set(-4.0, 0, 2.4);
      const pulleySpinRoller = new THREE.Mesh(
        new THREE.CylinderGeometry(1.15, 1.15, 0.9, 20).rotateX(Math.PI / 2),
        mats.coupler
      );
      pulleySpinRoller.position.set(0, 0, 1.8);
      // Connecting Timing Belt loop between Motor Pulley and Roller Pulley
      const timingTop = new THREE.Mesh(new THREE.BoxGeometry(4.2, 0.2, 0.7), mats.servoBody);
      timingTop.position.set(-2.0, 0.95, 2.1);
      const timingBot = new THREE.Mesh(new THREE.BoxGeometry(4.2, 0.2, 0.7), mats.servoBody);
      timingBot.position.set(-2.0, -0.95, 2.1);
      motorUnit.add(pulleySpinMotor, pulleySpinRoller, timingTop, timingBot);

      group.add(motorUnit);
      scene.add(group);

      return {
        group,
        idlerRoller,
        driveRoller,
        pulleySpinMotor,
        pulleySpinRoller,
        topY,
      };
    }

    const conv1 = buildConveyor({
      length: 50.0,
      topY: 25.0,
      centerX: -44.0,
      beltMat: mats.belt1,
    });

    const conv2 = buildConveyor({
      length: 60.0,
      topY: 24.6,
      centerX: 32.0,
      beltMat: mats.belt2,
    });

    // =========================================================================
    // 3. IR SENSOR ON CONVEYOR 1 ONLY (NO Camera on Conv 1 — BOTH Cameras on Turntable!)
    // =========================================================================
    const irSensorGroup = new THREE.Group();
    irSensorGroup.position.set(-25.0, 26.8, 12.6);
    const irPcb = new THREE.Mesh(new THREE.BoxGeometry(3.2, 1.4, 0.4), mats.pcbBlue);
    const irEmit = new THREE.Mesh(
      new THREE.CylinderGeometry(0.28, 0.28, 0.8, 12).rotateX(Math.PI / 2),
      mats.servoBody
    );
    irEmit.position.set(-0.5, 0, -0.5);
    const irRecv = new THREE.Mesh(
      new THREE.CylinderGeometry(0.28, 0.28, 0.8, 12).rotateX(Math.PI / 2),
      mats.slipLip
    );
    irRecv.position.set(0.5, 0, -0.5);
    const irLedMat = new THREE.MeshBasicMaterial({ color: 0x10b981 });
    const irStatusLed = new THREE.Mesh(new THREE.SphereGeometry(0.28, 10, 10), irLedMat);
    irStatusLed.position.set(0, 0.85, 0);
    irSensorGroup.add(irPcb, irEmit, irRecv, irStatusLed);
    scene.add(irSensorGroup);

    // =========================================================================
    // 4. SLIP LIPS 1 & 2
    // =========================================================================
    const lipGeo = new THREE.BoxGeometry(4.4, 0.18, 21.5);
    const lip1 = new THREE.Mesh(lipGeo, mats.slipLip);
    lip1.position.set(-19.5, 24.95, 0);
    lip1.rotation.z = -0.05;
    scene.add(lip1);
    registerExplode(lip1, new THREE.Vector3(0, 6, 0));

    const lip2 = new THREE.Mesh(lipGeo, mats.slipLip);
    lip2.position.set(2.8, 24.72, 0);
    lip2.rotation.z = -0.05;
    scene.add(lip2);
    registerExplode(lip2, new THREE.Vector3(0, 6, 0));

    // =========================================================================
    // 5. OPAQUE WHITE TURNTABLE (Ø 20 cm, H = 24.8 cm) + BOTH CAMERAS ON TURNTABLE
    // =========================================================================
    const turntableGroup = new THREE.Group();
    turntableGroup.position.set(-8.5, 10.0, 0);

    const ttBasePlate = new THREE.Mesh(new THREE.CylinderGeometry(4.8, 5.4, 1.4, 24), mats.frame);
    ttBasePlate.position.y = 0.7;
    const ttStem = new THREE.Mesh(new THREE.CylinderGeometry(1.6, 2.0, 13.2, 24), mats.motorBody);
    ttStem.position.y = 8.0;
    const ttDisc = new THREE.Mesh(new THREE.CylinderGeometry(10.0, 10.0, 0.45, 48), mats.turntableDisc);
    ttDisc.position.y = 14.6; // 10.0 + 14.6 + 0.22 = 24.8 cm!
    ttDisc.castShadow = true;
    ttDisc.receiveShadow = true;

    const ttHub = new THREE.Mesh(new THREE.CylinderGeometry(1.4, 1.4, 0.5, 24), mats.aluminumTrim);
    ttHub.position.y = 14.65;
    ttDisc.add(ttHub);

    // Camera Arch over Turntable holding BOTH Cameras
    const ttPostF = new THREE.Mesh(new THREE.BoxGeometry(1.4, 29.0, 1.4), mats.frame);
    ttPostF.position.set(0, 14.5, 14.2);
    const ttPostB = new THREE.Mesh(new THREE.BoxGeometry(1.4, 29.0, 1.4), mats.frame);
    ttPostB.position.set(0, 14.5, -14.2);
    const ttTopBar = new THREE.Mesh(new THREE.BoxGeometry(2.4, 1.2, 29.8), mats.frame);
    ttTopBar.position.set(0, 29.0, 0);

    // Camera 1 (Top): Logitech C920/C922 Pro HD directly above Turntable
    const ttCamTop = new THREE.Mesh(new THREE.BoxGeometry(2.4, 1.8, 5.4), mats.servoBody);
    ttCamTop.position.set(0, 27.6, 0);
    const ttCamLens = new THREE.Mesh(new THREE.CylinderGeometry(0.95, 0.85, 0.9, 20), mats.motorGearbox);
    ttCamLens.position.set(0, 26.4, 0);
    const ttCamBlueLed = new THREE.Mesh(
      new THREE.BoxGeometry(0.25, 0.25, 1.8),
      new THREE.MeshBasicMaterial({ color: 0x38bdf8 })
    );
    ttCamBlueLed.position.set(1.25, 27.6, 0);

    // Camera 2 (Side/Angled): Raspberry Pi Camera Module 3 (12MP IMX708) on Turntable post
    const ttCamSide = new THREE.Mesh(new THREE.BoxGeometry(2.6, 2.5, 0.6), mats.chuteGreen);
    ttCamSide.position.set(0, 19.5, 12.6);
    ttCamSide.rotation.x = 0.25;
    const ttSideLens = new THREE.Mesh(
      new THREE.CylinderGeometry(0.65, 0.65, 0.9, 16).rotateX(Math.PI / 2),
      mats.servoBody
    );
    ttSideLens.position.set(0, 19.5, 11.9);
    ttSideLens.rotation.x = 0.25;

    const ttLed = new THREE.Mesh(
      new THREE.BoxGeometry(1.0, 0.35, 22.0),
      new THREE.MeshBasicMaterial({ color: 0xf8fafc })
    );
    ttLed.position.set(1.6, 28.3, 0);

    turntableGroup.add(
      ttBasePlate,
      ttStem,
      ttDisc,
      ttPostF,
      ttPostB,
      ttTopBar,
      ttCamTop,
      ttCamLens,
      ttCamBlueLed,
      ttCamSide,
      ttSideLens,
      ttLed
    );
    scene.add(turntableGroup);

    // =========================================================================
    // 6. SERVOS (CORRECTED ROTATION DIRECTIONS: sweep INWARD across belt +X!)
    // =========================================================================
    function createAcrylicServoBracketGeo() {
      const s = new THREE.Shape();
      s.moveTo(-3.6, -2.2);
      s.lineTo(3.6, -2.2);
      s.lineTo(3.6, 2.2);
      s.lineTo(-3.6, 2.2);
      s.closePath();
      const cutout = new THREE.Path();
      cutout.moveTo(-2.05, -1.05);
      cutout.lineTo(2.05, -1.05);
      cutout.lineTo(2.05, 1.05);
      cutout.lineTo(-2.05, 1.05);
      cutout.closePath();
      s.holes.push(cutout);
      [
        [-2.5, -0.5],
        [-2.5, 0.5],
        [2.5, -0.5],
        [2.5, 0.5],
      ].forEach(([hx, hy]) => {
        const mh = new THREE.Path();
        mh.absarc(hx, hy, 0.16, 0, Math.PI * 2, true);
        s.holes.push(mh);
      });
      const geo = new THREE.ExtrudeGeometry(s, {
        depth: 0.5,
        bevelEnabled: true,
        bevelThickness: 0.03,
        bevelSize: 0.03,
      });
      geo.rotateX(Math.PI / 2);
      geo.translate(0, 0.25, 0);
      return geo;
    }

    const servoBracketGeo = createAcrylicServoBracketGeo();

    function createServoAssembly(x, y, z, armLen, withFoam, riserH, isCenterDiverter) {
      const sGroup = new THREE.Group();
      sGroup.position.set(x, y, z);

      if (riserH > 0) {
        const legL = new THREE.Mesh(new THREE.BoxGeometry(0.5, riserH, 4.4), mats.frame);
        legL.position.set(-3.35, -riserH / 2 + 0.6, 0);
        const legR = new THREE.Mesh(new THREE.BoxGeometry(0.5, riserH, 4.4), mats.frame);
        legR.position.set(3.35, -riserH / 2 + 0.6, 0);
        const legBack = new THREE.Mesh(new THREE.BoxGeometry(7.2, riserH, 0.5), mats.frame);
        legBack.position.set(0, -riserH / 2 + 0.6, z < 0 ? -1.95 : 1.95);
        sGroup.add(legL, legR, legBack);
      }

      const bracketPlate = new THREE.Mesh(servoBracketGeo, mats.frame);
      bracketPlate.position.set(0, 0.85, 0);
      bracketPlate.castShadow = true;
      sGroup.add(bracketPlate);

      const bodyLower = new THREE.Mesh(new THREE.BoxGeometry(3.96, 2.2, 1.96), mats.servoBody);
      bodyLower.position.set(0, -0.1, 0);
      const flangeEars = new THREE.Mesh(new THREE.BoxGeometry(5.45, 0.28, 1.96), mats.servoBody);
      flangeEars.position.set(0, 1.02, 0);
      [
        [-2.5, -0.5],
        [-2.5, 0.5],
        [2.5, -0.5],
        [2.5, 0.5],
      ].forEach(([bx, bz]) => {
        const bolt = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.18, 0.9, 8), mats.steel);
        bolt.position.set(bx, 0.95, bz);
        sGroup.add(bolt);
      });
      const bodyUpper = new THREE.Mesh(new THREE.BoxGeometry(3.96, 0.95, 1.96), mats.servoBody);
      bodyUpper.position.set(0, 1.62, 0);
      const gearDome = new THREE.Mesh(new THREE.CylinderGeometry(0.92, 0.96, 0.35, 22), mats.servoBody);
      gearDome.position.set(0.95, 2.22, 0);
      const brassSpline = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.3, 0.45, 16), mats.brass);
      brassSpline.position.set(0.95, 2.52, 0);

      [0x78350f, 0xdc2626, 0xf97316].forEach((wc, idx) => {
        const wire = new THREE.Mesh(
          new THREE.BoxGeometry(1.6, 0.14, 0.16),
          new THREE.MeshStandardMaterial({ color: wc, roughness: 0.6 })
        );
        wire.position.set(-2.5, -0.85, (idx - 1) * 0.22);
        sGroup.add(wire);
      });

      sGroup.add(bodyLower, flangeEars, bodyUpper, gearDome, brassSpline);

      const pivot = new THREE.Group();
      pivot.position.set(0.95, 2.68, 0);

      const hub = new THREE.Mesh(new THREE.CylinderGeometry(0.55, 0.55, 0.42, 20), mats.servoHorn);
      const centerScrew = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.2, 0.48, 12), mats.steel);
      const hornBlade = new THREE.Mesh(new THREE.BoxGeometry(3.2, 0.28, 0.72), mats.servoHorn);
      hornBlade.position.set(1.1, 0, 0);
      pivot.add(hub, centerScrew, hornBlade);

      if (isCenterDiverter) {
        // Central Sorting Paddle after Conveyor 2 exit
        const flap = new THREE.Mesh(new THREE.BoxGeometry(12.5, 4.2, 0.45), mats.aluminumTrim);
        flap.position.set(-5.8, 1.6, 0);
        pivot.add(flap);
      } else {
        const arm = new THREE.Mesh(new THREE.BoxGeometry(armLen, 0.36, 1.05), mats.aluminumTrim);
        arm.position.set(armLen / 2 + 0.3, 0.28, 0);
        pivot.add(arm);

        if (withFoam) {
          const foam = new THREE.Mesh(new THREE.BoxGeometry(2.8, 0.68, 1.35), mats.foamTip);
          foam.position.set(armLen - 0.6, 0.28, 0);
          pivot.add(foam);
        }
      }

      sGroup.add(pivot);
      scene.add(sGroup);
      registerExplode(sGroup, new THREE.Vector3(0, 5.5, z > 0 ? 6 : z < 0 ? -6 : 0));
      return { sGroup, pivot };
    }

    const servo1 = createServoAssembly(-25.0, 24.5, -15.5, 17.5, false, 13.0, false);
    servo1.pivot.rotation.y = Math.PI;

    const servo2 = createServoAssembly(-8.5, 24.3, -17.5, 21.0, true, 12.8, false);
    servo2.pivot.rotation.y = Math.PI;

    const servo3 = createServoAssembly(65.5, 20.8, 0, 12.5, false, 9.3, true);
    servo3.pivot.rotation.y = 0;

    // =========================================================================
    // 7. TWO COLLECTION BASES BELOW CONVEYOR 2 EXIT
    // =========================================================================
    function buildCollectionBase(zCenter, mat, accentHex) {
      const binGroup = new THREE.Group();
      binGroup.position.set(62.5, 10.0, zCenter);

      const trayFloor = new THREE.Mesh(new THREE.BoxGeometry(13.5, 0.5, 14.0), mat);
      trayFloor.position.y = 0.25;
      const wFront = new THREE.Mesh(new THREE.BoxGeometry(13.5, 4.2, 0.4), mat);
      wFront.position.set(0, 2.3, 6.8);
      const wBack = new THREE.Mesh(new THREE.BoxGeometry(13.5, 4.2, 0.4), mat);
      wBack.position.set(0, 2.3, -6.8);
      const wOuter = new THREE.Mesh(new THREE.BoxGeometry(0.4, 4.2, 13.6), mat);
      wOuter.position.set(6.55, 2.3, 0);
      const wInner = new THREE.Mesh(new THREE.BoxGeometry(0.4, 2.2, 13.6), mat);
      wInner.position.set(-6.55, 1.3, 0);

      const ramp = new THREE.Mesh(new THREE.BoxGeometry(7.0, 0.35, 11.5), mat);
      ramp.position.set(-3.2, 7.6, zCenter > 0 ? -1.8 : 1.8);
      ramp.rotation.z = -0.68;
      ramp.rotation.y = zCenter > 0 ? -0.35 : 0.35;

      const rim = new THREE.Mesh(
        new THREE.BoxGeometry(13.6, 0.35, 0.45),
        new THREE.MeshBasicMaterial({ color: accentHex })
      );
      rim.position.set(0, 4.5, zCenter > 0 ? 6.8 : -6.8);

      binGroup.add(trayFloor, wFront, wBack, wOuter, wInner, ramp, rim);
      scene.add(binGroup);
      registerExplode(binGroup, new THREE.Vector3(5, 2, zCenter > 0 ? 5 : -5));
      return binGroup;
    }

    buildCollectionBase(-18.5, mats.chuteGreen, 0x34d399);
    buildCollectionBase(18.5, mats.chuteRed, 0xf87171);

    // =========================================================================
    // 8. 3D METRIC DIMENSION CALLOUTS
    // =========================================================================
    const labelsGroup = new THREE.Group();
    const lConv1 = createCalloutSprite('السير 1: 50 × 25 سم', 'ارتفاع 15 سم • موتور بالجنب + IR');
    lConv1.position.set(-44, 34, 0);
    const lTT = createCalloutSprite('الصينية البيضاء: قطر 20 سم', 'عليها الكاميرتان C920 + Pi Cam 3');
    lTT.position.set(-8.5, 45, 0);
    const lConv2 = createCalloutSprite('السير 2: 60 × 25 سم', 'ارتفاع 14.6 سم • جوانب مصمتة');
    lConv2.position.set(32, 33.5, 0);
    const lBase = createCalloutSprite('القاعدة والكهرباء والتهوية', '140 × 55 × 10 سم • بوردات مُسمّاة');
    lBase.position.set(0, 5.2, 31);
    const lChute = createCalloutSprite('سيرفو وسط + قاعدتا الفرز', 'سيرفو يمين/شمال ← قاعدتان تحت');
    lChute.position.set(60, 31, 0);

    labelsGroup.add(lConv1, lTT, lConv2, lBase, lChute);
    scene.add(labelsGroup);

    // =========================================================================
    // 9. ANIMATED MEDICINE BOX
    // =========================================================================
    const validTex = createBoxLabelTexture(false);
    const expiredTex = createBoxLabelTexture(true);
    const boxMat = new THREE.MeshStandardMaterial({ map: validTex, roughness: 0.42 });
    const medBox = new THREE.Mesh(new THREE.BoxGeometry(6.4, 3.2, 4.4), boxMat);
    medBox.castShadow = true;
    scene.add(medBox);

    function setNextBoxAppearance() {
      if (state.boxOutcomeMode === 'valid') state.nextIsExpired = false;
      else if (state.boxOutcomeMode === 'expired') state.nextIsExpired = true;
      else state.nextIsExpired = !state.nextIsExpired;
      boxMat.map = state.nextIsExpired ? expiredTex : validTex;
      boxMat.needsUpdate = true;
    }

    const PRESETS = {
      iso: { pos: [18, 72, 134], target: [0, 17, 0] },
      top: { pos: [0, 165, 0.1], target: [0, 16, 0] },
      side: { pos: [0, 22, 125], target: [0, 17, 0] },
      detailA: { pos: [-8, 36, 36], target: [-10, 24, 0] },
      detailB: { pos: [-30, 34, 48], target: [-24, 22, 14] },
      electronics: { pos: [0, 62, 74], target: [0, 4, 4] },
    };

    function applyCameraPreset(key) {
      const p = PRESETS[key];
      if (!p) return;
      camera.position.set(p.pos[0], p.pos[1], p.pos[2]);
      controls.target.set(p.target[0], p.target[1], p.target[2]);
      controls.update();
    }

    function updateMaterialMode(mode) {
      state.materialMode = mode;
      if (mode === 'mdf') {
        mats.frame.color.setHex(0x4f3827);
        mats.frame.roughness = 0.88;
        mats.frame.metalness = 0.04;
        mats.supportBed.color.setHex(0x614632);
      } else {
        mats.frame.color.setHex(0x181d27);
        mats.frame.roughness = 0.48;
        mats.frame.metalness = 0.16;
        mats.supportBed.color.setHex(0x232a38);
      }
      mats.frame.needsUpdate = true;
      mats.supportBed.needsUpdate = true;
    }

    function updateTension(val) {
      state.tension = val;
      const shiftX = (0.5 - val) * 1.5;
      conv1.idlerRoller.rGroup.position.x = conv1.idlerRoller.baseX + shiftX;
      conv2.idlerRoller.rGroup.position.x = conv2.idlerRoller.baseX + shiftX;
    }

    function updateExplode(val) {
      state.explode = val;
      for (let i = 0; i < explodables.length; i++) {
        const item = explodables[i];
        item.obj.position.copy(item.base).addScaledVector(item.offset, val);
      }
      if (val > 0.01) updateTension(state.tension);
    }

    const CYCLE_DURATION = 12.0;

    function updateSimulation(dt) {
      if (state.playing) {
        state.cycleTime += dt;
        if (state.cycleTime >= CYCLE_DURATION) {
          state.cycleTime = 0;
          setNextBoxAppearance();
        }
      }

      const t = state.cycleTime;
      let statusLabel = '';

      // Correct resting orientations:
      // Servo 1 & 2 (at Z < 0): arm points along -X (Math.PI). To sweep across +Z belt toward +X, INCREASE rotation.y!
      let s1Angle = Math.PI;
      let s2Angle = Math.PI;
      let s3Angle = 0;
      let ttAngle = 0;
      let belt1Moving = false;
      let belt2Moving = false;

      if (t < 2.8) {
        const p = Math.min(t / 2.2, 1);
        medBox.position.set(-64.0 + p * 39.0, 26.6, 0);
        medBox.rotation.set(0, 0, 0);
        belt1Moving = p < 1;
        irLedMat.color.setHex(p >= 0.92 ? 0xef4444 : 0x10b981);
        statusLabel =
          p < 0.92
            ? '1/5: إدخال العلبة على السير 1 (50×25 سم • الموتور يدير البكرة من الجنب)'
            : '2/5: حساس IR اكتشف العلبة وأوقف السير 1 أمام سيرفو الزق';
      } else if (t < 4.5) {
        irLedMat.color.setHex(0xef4444);
        const p = (t - 2.8) / 1.7;
        const push = Math.sin(Math.min(p * 1.35, 1) * Math.PI);
        // Sweep INWARD across +Z belt toward +X!
        s1Angle = Math.PI + push * (Math.PI * 0.62);
        const moveP = Math.min(p * 1.25, 1);
        medBox.position.set(-25.0 + moveP * 16.5, 26.6 - moveP * 0.2, 0);
        medBox.rotation.set(0, 0, 0);
        statusLabel = '2/5: سيرفو 1 يدفع العلبة فوق شفة 1 نحو المنصة الدوارة (-2 مم)';
      } else if (t < 6.6) {
        irLedMat.color.setHex(0x10b981);
        const p = (t - 4.5) / 2.1;
        ttAngle = p * Math.PI * 2;
        medBox.position.set(-8.5, 26.4, 0);
        medBox.rotation.set(0, ttAngle, 0);
        statusLabel = '3/5: دوران الصينية البيضاء 360° أمام الكاميرتين (C920 + Pi Cam 3)';
      } else if (t < 8.2) {
        const p = (t - 6.6) / 1.6;
        const push = Math.sin(Math.min(p * 1.35, 1) * Math.PI);
        // Sweep INWARD across +Z Turntable toward +X Conveyor 2!
        s2Angle = Math.PI + push * (Math.PI * 0.62);
        const moveP = Math.min(p * 1.25, 1);
        medBox.position.set(-8.5 + moveP * 17.5, 26.4 - moveP * 0.2, 0);
        medBox.rotation.set(0, 0, 0);
        belt2Moving = true;
        statusLabel = '4/5: سيرفو 2 يخرج العلبة فوق شفة 2 نحو السير 2 (-2 مم)';
      } else if (t < 10.6) {
        const p = (t - 8.2) / 2.4;
        belt2Moving = true;
        medBox.position.set(9.0 + p * 49.0, 26.2, 0);
        // If Valid (-Z left bin), swing flap tip toward +Z (+0.62 rad) to deflect box to -Z!
        // If Expired (+Z right bin), swing flap tip toward -Z (-0.62 rad) to deflect box to +Z!
        s3Angle = state.nextIsExpired ? -0.62 : 0.62;
        statusLabel = state.nextIsExpired
          ? '5/5: سيرفو الفرز الأوسط يوجه العلبة لليمين (أحمر — منتهي / < 70%)'
          : '5/5: سيرفو الفرز الأوسط يوجه العلبة لليسار (أخضر — سليم)';
      } else {
        const p = (t - 10.6) / 1.4;
        const zSign = state.nextIsExpired ? 1 : -1;
        s3Angle = state.nextIsExpired ? -0.62 : 0.62;
        medBox.position.set(58.0 + p * 4.5, 26.2 - p * 14.2, zSign * (2.0 + p * 16.5));
        medBox.rotation.set(0, -zSign * 0.35, -0.55);
        statusLabel = state.nextIsExpired
          ? 'النتيجة: سقوط العلبة في القاعدة الحمراء السفلية (منتهي الصلاحية)'
          : 'النتيجة: سقوط العلبة في القاعدة الخضراء السفلية (سليم)';
      }

      servo1.pivot.rotation.y = s1Angle;
      servo2.pivot.rotation.y = s2Angle;
      servo3.pivot.rotation.y = s3Angle;
      ttDisc.rotation.y = ttAngle;

      if (belt1Moving && state.playing) {
        mats.belt1.map.offset.x -= dt * 0.65;
        conv1.driveRoller.spinGroup.rotation.z -= dt * 2.5;
        conv1.idlerRoller.spinGroup.rotation.z -= dt * 2.5;
        conv1.pulleySpinMotor.rotation.z -= dt * 3.0;
        conv1.pulleySpinRoller.rotation.z -= dt * 2.5;
      }
      if (belt2Moving && state.playing) {
        mats.belt2.map.offset.x -= dt * 0.65;
        conv2.driveRoller.spinGroup.rotation.z -= dt * 2.5;
        conv2.idlerRoller.spinGroup.rotation.z -= dt * 2.5;
        conv2.pulleySpinMotor.rotation.z -= dt * 3.0;
        conv2.pulleySpinRoller.rotation.z -= dt * 2.5;
      }

      for (let i = 0; i < fanSpinners.length; i++) {
        fanSpinners[i].rotation.z += dt * 7.5;
      }

      if (uiHooks && typeof uiHooks.onStatus === 'function') {
        uiHooks.onStatus(statusLabel);
      }
    }

    let lastTime = performance.now();
    let rafId = 0;

    function animate(now) {
      rafId = requestAnimationFrame(animate);
      const dt = Math.min((now - lastTime) / 1000, 0.05);
      lastTime = now;

      updateSimulation(dt);
      controls.autoRotate = state.autoRotate;
      controls.autoRotateSpeed = 1.25;
      controls.update();
      renderer.render(scene, camera);
    }

    rafId = requestAnimationFrame(animate);

    function onResize() {
      const w = container.clientWidth;
      const h = container.clientHeight;
      if (w > 0 && h > 0) {
        camera.aspect = w / h;
        camera.updateProjectionMatrix();
        renderer.setSize(w, h, false);
      }
    }
    window.addEventListener('resize', onResize);
    let resizeObserver = null;
    if (typeof ResizeObserver !== 'undefined') {
      resizeObserver = new ResizeObserver(onResize);
      resizeObserver.observe(container);
    }

    return {
      setPlaying(flag) {
        state.playing = !!flag;
      },
      isPlaying() {
        return state.playing;
      },
      stepForward() {
        state.playing = false;
        state.cycleTime = (state.cycleTime + 1.8) % CYCLE_DURATION;
        updateSimulation(0);
      },
      setAutoRotate(flag) {
        state.autoRotate = !!flag;
      },
      setShowLabels(flag) {
        state.showLabels = !!flag;
        labelsGroup.visible = state.showLabels;
      },
      setShowBaseInterior(flag) {
        state.showBaseInterior = !!flag;
        electronicsGroup.visible = state.showBaseInterior;
        mats.baseShell.transparent = state.showBaseInterior;
        mats.baseShell.opacity = state.showBaseInterior ? 0.14 : 1;
        mats.baseShell.needsUpdate = true;
        mats.baseTopDeck.transparent = state.showBaseInterior;
        mats.baseTopDeck.opacity = state.showBaseInterior ? 0.12 : 1;
        mats.baseTopDeck.needsUpdate = true;
      },
      setMaterial(mode) {
        updateMaterialMode(mode);
      },
      setExplode(val) {
        updateExplode(val);
      },
      setTension(val) {
        updateTension(val);
      },
      setOutcomeMode(mode) {
        state.boxOutcomeMode = mode;
        setNextBoxAppearance();
      },
      setCameraPreset(key) {
        applyCameraPreset(key);
      },
      getPartDescription(key) {
        return PART_INFO[key] || PART_INFO.all;
      },
      destroy() {
        cancelAnimationFrame(rafId);
        window.removeEventListener('resize', onResize);
        if (resizeObserver) resizeObserver.disconnect();
        renderer.dispose();
      },
    };
  };
})();
