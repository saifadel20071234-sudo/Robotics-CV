/* ==========================================================================
   PHARMASORT v3.0 — Interactive 3D Sub-Assembly Part Inspector
   Click any part -> see exact 3D shape, sub-components, exploded assembly,
   highlightable sub-parts, and animated step-by-step installation guide.
   ========================================================================== */

(function () {
  'use strict';

  const PARTS_CATALOG = {
    servo: {
      title: 'وحدة السيرفو (MG996R) + حامل الفتحة 40×20 مم + هورن 25T',
      summary:
        'تُستخدم هذه الوحدة في 3 مواضع: سيرفو 1 (آخر 8 سم من السير 1)، سيرفو 2 المُضاف (بجانب الصينية)، وسيرفو 3 (بوابة الفرز بنهاية السير 2).',
      subParts: [
        {
          id: 'bracket',
          name: 'حامل أكريليك بفتحة 40×20 مم',
          spec: 'سمك 5 مم + 4 ثقوب M3 (Ø3.2 مم)',
          role: 'يحمل جسم السيرفو بإحكام دون اهتزاز أثناء الدفع.',
        },
        {
          id: 'body',
          name: 'موتور سيرفو MG996R تروس معدن',
          spec: 'زاوية 180° (وليس Continuous) + كابل 3 أطراف',
          role: 'يوفّر عزم دوران قوي لرفع وكنس علب الدواء بسرعة.',
        },
        {
          id: 'bolts',
          name: 'طقم 4 مسامير M3 وصواميل',
          spec: 'طول 12–16 مم استانلس',
          role: 'تثبيت أذني السيرفو في الحامل لمنع دورانه.',
        },
        {
          id: 'horn',
          name: 'هورن ألومنيوم 25T + ذراع الدفع',
          spec: 'ذراع سيرفو 2 بطول 16–18 سم مغطى بفوم رفيع',
          role: 'ينقل الحركة من الترس النحاسي للعلبة دون خدشها.',
        },
      ],
      installSteps: [
        'اقطع أو اطبع الحامل بفتحة مفرّغة مقاسها 40×20 مم بالضبط مع 4 ثقوب M3 حولها.',
        'أدخل جسم السيرفو MG996R من أعلى الفتحة حتى تستقر أذنا التثبيت فوق الحامل.',
        'ثبّت الأذنين بـ 4 مسامير M3 وصواميل (تأكد من خروج السلك من الأسفل بحرية).',
        'وصّل السيرفو بالكهرباء لضبطه على زاوية الراحة (0°) أولاً، ثم ركّب الهورن المعدن 25T واربط مسماره المركزي، وغذّه من Buck Converter 5V–6V / 5A (وليس الأردوينو).',
      ],
    },
    roller: {
      title: 'وحدة البكرة (PVC 1.25 بوصة + الفلانشات + العمود 8 مم + البلي 608ZZ + الشدّاد)',
      summary:
        'تتكرر هذه الوحدة 4 مرات (بكرة قيادة وبكرة شدّ لكل سير). السنترة الدقيقة تمنع أي رفّة أو انحراف في الحزام.',
      subParts: [
        {
          id: 'pvc',
          name: 'ماسورة PVC ضغط عالي 1.25 بوصة',
          spec: 'قطر خارجي ~4.0 سم × طول مقصوص 23.2 سم',
          role: 'الأسطوانة العريضة التي يلتف حولها الحزام المطاطي بعرض 23 سم.',
        },
        {
          id: 'discs',
          name: 'فلانشتان داخليتان (Centering Discs)',
          spec: 'قطر خارجي كبس داخل الماسورة + ثقب مركزي 8 مم',
          role: 'تُسنتر عمود الـ 8 مم داخل الماسورة وتمنع الرفّة تماماً.',
        },
        {
          id: 'shaft',
          name: 'سيخ حديد مبروم صلب 8 مم',
          spec: 'طول 29 سم أملس بدون اعوجاج',
          role: 'المحور الذي ينقل العزم من الكابلنج ويدور داخل البلي.',
        },
        {
          id: 'bearings',
          name: '2 رولمان بلي 608ZZ + مسمار شدّ M5',
          spec: 'داخلي 8 مم × خارجي 22 مم + مسمار M5 طول 4–5 سم',
          role: 'يلغي الاحتكاك داخل جوانب السير، ومسمار M5 يشد البكرة داخل المجرى البيضاوي 15 مم.',
        },
      ],
      installSteps: [
        'قص ماسورة PVC مقاس 1.25 بوصة بطول 23.2 سم بدقة وبحواف متعامدة.',
        'اكبس الفلانشتين الداخليتين في طرفي الماسورة وثبّتهما بنقط إيبوكسي.',
        'أدخل العمود الـ 8 مم (29 سم) عبر الفلانشتين، واترك بروزاً متساوياً من الجانبين، ثم ثبّته بالإيبوكسي القوي مع فحص الاستقامة أثناء الدوران.',
        'اكبس البلي 608ZZ في فتحات الـ 22 مم في اللوحين الجانبيين، وأدخل طرفي العمود، ثم ركّب مسمارَي الشد M5 عند البكرة الحرة.',
      ],
    },
    motor: {
      title: 'وحدة الدفع: موتور 12V جيربوكس + زاوية L-Bracket + الكابلنج',
      summary:
        'تنقل الحركة من الموتور المثبت خارج الهيكل إلى عمود بكرة القيادة الـ 8 مم بدون أي ميلان أو إجهاد على التروس.',
      subParts: [
        {
          id: 'motor',
          name: 'موتور 12V DC بجيربوكس معدني',
          spec: 'GB37-520 (عمود 6 مم) أو JGA25-370 (عمود 4 مم) — 60–100 RPM',
          role: 'يعطي عزماً عالياً وسرعة خطية 10–15 سم/ث مع توقف فوري.',
        },
        {
          id: 'bracket',
          name: 'زاوية تثبيت معدنية L-Bracket',
          spec: 'مقاس 37 مم (للـ 520) أو 25 مم (للـ 370)',
          role: 'تثبّت الموتور بصلابة في جسم السير وتمنع دورانه مع العزم.',
        },
        {
          id: 'coupler',
          name: 'جلبة توصيل (Shaft Coupler)',
          spec: '6→8 مم (للـ 520) أو 4→8 مم (للـ 370)',
          role: 'توحّد محور الموتور مع محور البكرة الـ 8 مم بمسامير ألن زنق.',
        },
        {
          id: 'shaftEnd',
          name: 'طرف عمود بكرة القيادة (8 مم)',
          spec: 'بارز خارج رولمان البلي 608ZZ بمقدار ~2.5 سم',
          role: 'يستقبل الطرف الـ 8 مم من الكابلنج.',
        },
      ],
      installSteps: [
        'ثبّت الموتور على وجه زاوية L-Bracket باستخدام مسامير M3.',
        'أدخل الكابلنج في عمود الموتور (تأكد من تطابق القطر 6 مم للـ 520 أو 4 مم للـ 370) واربط مسمار الألن جزئياً.',
        'وصّل الطرف الآخر (8 مم) بعمود بكرة القيادة واضبط محاذاة الزاوية على اللوح الجانبي باستقامة تامة.',
        'اربط الزاوية باللوح الجانبي بمسامير M4، ثم أحكم ربط جميع مسامير الكابلنج بمفتاح الألن.',
      ],
    },
    conveyor: {
      title: 'هيكل السير كامل (اللوح الجانبي الليزر + لوح الدعم + الحزام)',
      summary:
        'يُجمّع بنظام التعشيق (Tabs & Slots) بحيث يدعم الحزام المطاطي من الأسفل ويحفظ مسار العلبة بحواف ارتفاعها 1.5 سم.',
      subParts: [
        {
          id: 'plates',
          name: 'لوحان جانبيان ليزر 5 مم',
          spec: 'طول 500×165 مم (السير 1) أو 600×161 مم (السير 2)',
          role: 'يرتفعان 15 سم فوق القاعدة + حواف جانبية مدمجة 1.5 سم لمنع سقوط العلبة.',
        },
        {
          id: 'bed',
          name: 'لوح الدعم الأفقي (Support Bed)',
          spec: 'عرض 23 سم يركب أسفل سطح الحزام بـ 1 مم عبر فتحات 5×20 مم',
          role: 'يمنع ترخيم الحزام العريض وهبوطه عند وضع علب الدواء.',
        },
        {
          id: 'rollers',
          name: 'بكرة القيادة + بكرة الشدّ بمجرى 15 مم',
          spec: 'قطر ~4.0 سم × طول 23.2 سم بين اللوحين الجانبيين',
          role: 'تدوير الحزام وضبط شدّه وتوسيطه بمسمار M5.',
        },
        {
          id: 'belt',
          name: 'حزام سير مطاطي أسود مط',
          spec: 'عرض 23 سم × سمك 1.5–2 مم (محيط ~105 أو ~125 سم)',
          role: 'السطح الناقل غير اللامع لعزل العلبة في كاميرا الرؤية الحاسوبية.',
        },
      ],
      installSteps: [
        'ركّب لسانات لوح الدعم (Support Bed) داخل فتحات 5×20 مم باللوحين الجانبيين وثبّتها بمسامير M3/M4.',
        'ركّب رولمان البلي 608ZZ وأدخل بكرة القيادة وبكرة الشدّ في مواضعها.',
        'مرّر الحزام المطاطي الملحوم حول البكرتين، واربط مسمارَي M5 بالتساوي من الجهتين.',
        'شغّل الموتور للاختبار: إذا انحرف الحزام لليمين أو اليسار، شد مسمار تلك الجهة ربع لفة حتى يثبت في المنتصف.',
      ],
    },
    transition: {
      title: 'منطقة الفرز بعد السير 2: سيرفو وسط (يمين/شمال) + قاعدتا التجميع',
      summary:
        'سيرفو 3 (MG996R) يقع في المنتصف بعد مخرج السير 2 مباشرة ليوجه العلبة يميناً أو شمالاً نحو القاعدتين السفليتين (سليم أخضر / منتهي أحمر).',
      subParts: [
        {
          id: 'lip',
          name: 'شفة انزلاق أكريليك شفاف 1.5 مم',
          spec: 'حافة مشطوفة تمتد حتى 1–2 مم قبل حافة الصينية/السير 2',
          role: 'تغلق الفجوة الميتة (28 مم) وتنقل العلبة بنعومة بفضل هبوط 2 مم.',
        },
        {
          id: 'gate',
          name: 'سيرفو الفرز الأوسط (MG996R في النص بعد السير 2)',
          spec: 'يدور يميناً (Expired / <70%) أو شمالاً (Not Expired)',
          role: 'يوجه العلبة الساقطة من نهاية السير 2 نحو إحدى القاعدتين.',
        },
        {
          id: 'greenChute',
          name: 'القاعدة السفلية اليسرى — سليم (أخضر 3 مم)',
          spec: 'مثبتة على القاعدة 140×55 سم أسفل مخرج السير 2 (يسار)',
          role: 'تستقبل العلب السليمة صالحة الاستخدام.',
        },
        {
          id: 'redChute',
          name: 'القاعدة السفلية اليمنى — منتهي (أحمر 3 مم)',
          spec: 'مثبتة على القاعدة 140×55 سم أسفل مخرج السير 2 (يمين)',
          role: 'تفصل العلب منتهية الصلاحية أو الأقل من 70% ثقة.',
        },
      ],
      installSteps: [
        'اشطف حافة قطعة الأكريليك الـ 1.5 مم بزاوية مائلة ناعمة وثبّتها عند مخرج 1 ومدخل 2.',
        'ثبّت قاعدتي التجميع (الخضراء يساراً والحمراء يميناً) فوق القاعدة الرئيسية مباشرة بعد نهاية السير 2.',
        'ثبّت سيرفو الفرز 3 في المنتصف تماماً (Z=0) بعد نهاية السير 2 في فتحة 40×20 مم واضبط ذراعه ليفتح يميناً وشمالاً بانسيابية.',
        'جرّب إسقاط علبة دواء للتحقق من سقوطها بدقة داخل القاعدة الخضراء أو الحمراء بدون ارتداد.',
      ],
    },
    electronics: {
      title: 'وحدة الكهرباء والتحكم (Pi 5 8GB + Arduino Mega 2560 + 12V 20A SMPS + E-STOP)',
      summary:
        'العتاد المركزي داخل القاعدة السفلية المغلقة (140×55×10 سم) لتشغيل الذكاء الاصطناعي محلياً (100% Standalone) وحماية السيرفوهات بزر طوارئ E-STOP.',
      subParts: [
        {
          id: 'psu',
          name: 'باور سبلاي 12V 20A SMPS + زر طوارئ E-STOP',
          spec: 'تغذية رئيسية للموتورين والصينية والإضاءة + فصل طوارئ فوري',
          role: 'يوفر تياراً ثابتاً عالي الكفاءة بدون هبوط جهد أثناء التشغيل.',
        },
        {
          id: 'buck',
          name: 'محوّل Buck Converter (5V/5A) + درايفر L298N',
          spec: 'XL4015 بمشتت ألومنيوم + L298N Dual H-Bridge',
          role: 'يغذي السيرفوهات الـ 3 بتيار يصل إلى 5A، ويدير سرعة واتجاه الموتورين.',
        },
        {
          id: 'driver',
          name: 'Raspberry Pi 5 (8GB) + Active Cooler + 27W PD',
          spec: 'Cortex-A76 + YOLOv8n + PaddleOCR + SQLite + Streamlit',
          role: 'العقل التحليلي المستقل لتشغيل الكاميرتين والـ AI والداشبورد.',
        },
        {
          id: 'mcu',
          name: 'Arduino Mega 2560 + حساس IR + Common GND',
          spec: 'متصل بـ Pi 5 عبر كابل USB Serial',
          role: 'يتحكم في المواتير، السيرفوهات، المنصة الدوارة، حساس IR، والإضاءة.',
        },
      ],
      installSteps: [
        'ثبّت باور سبلاي 12V 20A ومحوّل الـ Buck ودرايفر L298N وArduino Mega وRaspberry Pi 5 على قواعد عازلة مع مراوح التبريد داخل القاعدة.',
        'وصّل زر الطوارئ E-STOP على خط تغذية المواتير والسيرفوهات للفصل الفوري، واضبط خرج الـ Buck على 5.5V قبل توصيل السيرفوهات.',
        'وصّل كابل USB Serial بين Raspberry Pi 5 وArduino Mega 2560، وكابل CSI 22-pin للكاميرا الجانبية وUSB 3.0 لكاميرا Logitech C920.',
        'اربط الأرضي (GND) للباور سبلاي، والـ Buck، وL298N، وArduino Mega في روزتة Common GND واحدة لضمان استقرار الإشارة.',
      ],
    },
  };

  window.initPartInspector3D = function initPartInspector3D(canvasHostId) {
    const host = document.getElementById(canvasHostId);
    if (!host || typeof THREE === 'undefined') return null;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0b1220);

    const w = host.clientWidth || 520;
    const h = host.clientHeight || 400;
    const camera = new THREE.PerspectiveCamera(36, w / h, 0.2, 200);
    camera.position.set(8, 7, 13);

    let renderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true });
    } catch (e) {
      return null;
    }
    renderer.setSize(w, h, false);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    host.innerHTML = '';
    host.appendChild(renderer.domElement);

    const controls = new THREE.OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.autoRotate = true;
    controls.autoRotateSpeed = 1.1;

    scene.add(new THREE.HemisphereLight(0xf1f5f9, 0x0f172a, 0.9));
    const dir = new THREE.DirectionalLight(0xffffff, 1.1);
    dir.position.set(10, 18, 12);
    scene.add(dir);
    const rim = new THREE.DirectionalLight(0x38bdf8, 0.55);
    rim.position.set(-12, 8, -10);
    scene.add(rim);

    const grid = new THREE.GridHelper(24, 16, 0x1e3a5f, 0x132038);
    grid.position.y = -3.2;
    scene.add(grid);

    const mats = {
      acrylic: new THREE.MeshStandardMaterial({ color: 0x151922, roughness: 0.52, metalness: 0.15 }),
      servo: new THREE.MeshStandardMaterial({ color: 0x1d1f26, roughness: 0.48, metalness: 0.12 }),
      steel: new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.22, metalness: 0.9 }),
      brass: new THREE.MeshStandardMaterial({ color: 0xf59e0b, roughness: 0.3, metalness: 0.85 }),
      horn: new THREE.MeshStandardMaterial({ color: 0xdbeafe, roughness: 0.25, metalness: 0.85 }),
      pvc: new THREE.MeshStandardMaterial({ color: 0x64748b, roughness: 0.45 }),
      coupler: new THREE.MeshStandardMaterial({ color: 0x2563eb, roughness: 0.32, metalness: 0.72 }),
      motorBody: new THREE.MeshStandardMaterial({ color: 0x334155, roughness: 0.42, metalness: 0.75 }),
      gearbox: new THREE.MeshStandardMaterial({ color: 0xd1d5db, roughness: 0.3, metalness: 0.85 }),
      belt: new THREE.MeshStandardMaterial({ color: 0x11151d, roughness: 0.92 }),
      lip: new THREE.MeshPhysicalMaterial({ color: 0xe0f2fe, transparent: true, opacity: 0.65, roughness: 0.1 }),
      green: new THREE.MeshStandardMaterial({ color: 0x10b981, transparent: true, opacity: 0.82 }),
      red: new THREE.MeshStandardMaterial({ color: 0xef4444, transparent: true, opacity: 0.82 }),
      foam: new THREE.MeshStandardMaterial({ color: 0x38bdf8, roughness: 0.9 }),
      highlight: new THREE.MeshStandardMaterial({
        color: 0x38bdf8,
        emissive: 0x0284c7,
        emissiveIntensity: 0.65,
        roughness: 0.3,
      }),
    };

    const rootGroup = new THREE.Group();
    scene.add(rootGroup);

    let activeKey = 'servo';
    let explodeAmt = 0.25;
    let highlightedSubId = null;
    let partNodes = []; // { id, group, basePos, explodeVec, meshes: [{mesh, origMat}] }

    function registerNode(id, group, explodeVec) {
      const meshes = [];
      group.traverse((child) => {
        if (child.isMesh) meshes.push({ mesh: child, origMat: child.material });
      });
      partNodes.push({ id, group, basePos: group.position.clone(), explodeVec, meshes });
      rootGroup.add(group);
    }

    function clearRoot() {
      while (rootGroup.children.length > 0) rootGroup.remove(rootGroup.children[0]);
      partNodes = [];
    }

    function buildServoPart() {
      // 1. Acrylic Bracket with 40x20mm Cutout
      const brkGrp = new THREE.Group();
      const s = new THREE.Shape();
      s.moveTo(-3.2, -1.9);
      s.lineTo(3.2, -1.9);
      s.lineTo(3.2, 1.9);
      s.lineTo(-3.2, 1.9);
      s.closePath();
      const hole = new THREE.Path();
      hole.moveTo(-2.0, -1.0);
      hole.lineTo(2.0, -1.0);
      hole.lineTo(2.0, 1.0);
      hole.lineTo(-2.0, 1.0);
      hole.closePath();
      s.holes.push(hole);
      [
        [-2.45, -0.5],
        [-2.45, 0.5],
        [2.45, -0.5],
        [2.45, 0.5],
      ].forEach(([x, y]) => {
        const mh = new THREE.Path();
        mh.absarc(x, y, 0.16, 0, Math.PI * 2, true);
        s.holes.push(mh);
      });
      const brkGeo = new THREE.ExtrudeGeometry(s, { depth: 0.5, bevelEnabled: true, bevelThickness: 0.03, bevelSize: 0.03 });
      brkGeo.rotateX(Math.PI / 2);
      brkGrp.add(new THREE.Mesh(brkGeo, mats.acrylic));
      brkGrp.position.set(0, 0, 0);
      registerNode('bracket', brkGrp, new THREE.Vector3(0, -2.0, 0));

      // 2. MG996R Body + Ears + Brass Spline + PWM Cable
      const bodyGrp = new THREE.Group();
      const lower = new THREE.Mesh(new THREE.BoxGeometry(3.96, 2.2, 1.96), mats.servo);
      lower.position.y = -0.8;
      const ears = new THREE.Mesh(new THREE.BoxGeometry(5.35, 0.28, 1.96), mats.servo);
      ears.position.y = 0.32;
      const upper = new THREE.Mesh(new THREE.BoxGeometry(3.96, 0.95, 1.96), mats.servo);
      upper.position.y = 0.92;
      const dome = new THREE.Mesh(new THREE.CylinderGeometry(0.92, 0.96, 0.35, 22), mats.servo);
      dome.position.set(0.95, 1.52, 0);
      const spline = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.3, 0.45, 16), mats.brass);
      spline.position.set(0.95, 1.85, 0);
      [0x78350f, 0xdc2626, 0xf97316].forEach((c, i) => {
        const wMesh = new THREE.Mesh(new THREE.BoxGeometry(1.8, 0.14, 0.16), new THREE.MeshStandardMaterial({ color: c }));
        wMesh.position.set(-2.7, -1.4, (i - 1) * 0.22);
        bodyGrp.add(wMesh);
      });
      bodyGrp.add(lower, ears, upper, dome, spline);
      registerNode('body', bodyGrp, new THREE.Vector3(0, 0.5, 0));

      // 3. 4 x M3 Bolts & Nuts
      const boltsGrp = new THREE.Group();
      [
        [-2.45, -0.5],
        [-2.45, 0.5],
        [2.45, -0.5],
        [2.45, 0.5],
      ].forEach(([bx, bz]) => {
        const bolt = new THREE.Mesh(new THREE.CylinderGeometry(0.15, 0.15, 1.1, 10), mats.steel);
        bolt.position.set(bx, 0.65, bz);
        const head = new THREE.Mesh(new THREE.CylinderGeometry(0.26, 0.26, 0.22, 6), mats.steel);
        head.position.set(bx, 1.2, bz);
        boltsGrp.add(bolt, head);
      });
      registerNode('bolts', boltsGrp, new THREE.Vector3(0, 2.4, 2.2));

      // 4. 25T Aluminum Horn + Foam-Tipped Pusher Arm
      const hornGrp = new THREE.Group();
      hornGrp.position.set(0.95, 2.15, 0);
      const hub = new THREE.Mesh(new THREE.CylinderGeometry(0.55, 0.55, 0.42, 20), mats.horn);
      const blade = new THREE.Mesh(new THREE.BoxGeometry(5.5, 0.3, 0.85), mats.horn);
      blade.position.set(2.2, 0.05, 0);
      const foam = new THREE.Mesh(new THREE.BoxGeometry(1.4, 0.5, 1.05), mats.foam);
      foam.position.set(4.6, 0.05, 0);
      hornGrp.add(hub, blade, foam);
      registerNode('horn', hornGrp, new THREE.Vector3(0, 3.0, 0));

      camera.position.set(7.5, 6.2, 10.5);
      controls.target.set(0.5, 0.4, 0);
    }

    function buildRollerPart() {
      // 1. PVC 1.25" Pipe (12.2cm scaled -> 6.1 units so fits frame nicely)
      const pvcGrp = new THREE.Group();
      const pvc = new THREE.Mesh(new THREE.CylinderGeometry(1.5, 1.5, 6.5, 32).rotateZ(Math.PI / 2), mats.pvc);
      pvcGrp.add(pvc);
      registerNode('pvc', pvcGrp, new THREE.Vector3(0, 0, 0));

      // 2. Centering Discs
      const discGrp = new THREE.Group();
      [-3.15, 3.15].forEach((dx) => {
        const d = new THREE.Mesh(new THREE.CylinderGeometry(1.32, 1.32, 0.35, 28).rotateZ(Math.PI / 2), mats.acrylic);
        d.position.x = dx;
        discGrp.add(d);
      });
      registerNode('discs', discGrp, new THREE.Vector3(0, 1.8, 0));

      // 3. 8mm Steel Shaft
      const shaftGrp = new THREE.Group();
      const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.32, 9.6, 20).rotateZ(Math.PI / 2), mats.steel);
      shaftGrp.add(shaft);
      registerNode('shaft', shaftGrp, new THREE.Vector3(0, 3.2, 0));

      // 4. 608ZZ Bearings + M5 Tension Bolt
      const brgGrp = new THREE.Group();
      [-3.9, 3.9].forEach((bx) => {
        const b = new THREE.Mesh(new THREE.CylinderGeometry(0.85, 0.85, 0.5, 24).rotateZ(Math.PI / 2), mats.horn);
        b.position.x = bx;
        const m5 = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.18, 2.2, 10), mats.steel);
        m5.position.set(bx, 0, -1.6);
        m5.rotation.x = Math.PI / 2;
        brgGrp.add(b, m5);
      });
      registerNode('bearings', brgGrp, new THREE.Vector3(0, -2.2, 2.5));

      camera.position.set(7.5, 5.5, 11.5);
      controls.target.set(0, 0, 0);
    }

    function buildMotorPart() {
      // 1. 12V Geared Motor
      const mGrp = new THREE.Group();
      const can = new THREE.Mesh(new THREE.CylinderGeometry(1.4, 1.4, 3.4, 24).rotateZ(Math.PI / 2), mats.motorBody);
      can.position.x = -2.6;
      const gbox = new THREE.Mesh(new THREE.CylinderGeometry(1.5, 1.5, 2.0, 24).rotateZ(Math.PI / 2), mats.gearbox);
      gbox.position.x = 0.1;
      const mShaft = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.28, 1.4, 16).rotateZ(Math.PI / 2), mats.steel);
      mShaft.position.x = 1.6;
      mGrp.add(can, gbox, mShaft);
      registerNode('motor', mGrp, new THREE.Vector3(-2.6, 0, 0));

      // 2. L-Bracket
      const brkGrp = new THREE.Group();
      const vPlate = new THREE.Mesh(new THREE.BoxGeometry(0.35, 3.8, 3.6), mats.acrylic);
      vPlate.position.set(1.25, 0, 0);
      const hPlate = new THREE.Mesh(new THREE.BoxGeometry(3.2, 0.35, 3.6), mats.acrylic);
      hPlate.position.set(2.7, -1.75, 0);
      brkGrp.add(vPlate, hPlate);
      registerNode('bracket', brkGrp, new THREE.Vector3(0, -2.4, 0));

      // 3. Coupler
      const cGrp = new THREE.Group();
      const coup = new THREE.Mesh(new THREE.CylinderGeometry(0.68, 0.68, 2.0, 22).rotateZ(Math.PI / 2), mats.coupler);
      coup.position.x = 2.9;
      cGrp.add(coup);
      registerNode('coupler', cGrp, new THREE.Vector3(1.5, 1.6, 0));

      // 4. Roller Shaft End
      const sGrp = new THREE.Group();
      const sh = new THREE.Mesh(new THREE.CylinderGeometry(0.36, 0.36, 3.0, 20).rotateZ(Math.PI / 2), mats.steel);
      sh.position.x = 4.9;
      sGrp.add(sh);
      registerNode('shaftEnd', sGrp, new THREE.Vector3(3.2, 0, 0));

      camera.position.set(5.5, 5.0, 11.5);
      controls.target.set(1.0, 0, 0);
    }

    function buildConveyorPart() {
      // 1. Two Side Plates
      const pGrp = new THREE.Group();
      const pF = new THREE.Mesh(new THREE.BoxGeometry(11.0, 3.0, 0.35), mats.acrylic);
      pF.position.z = 2.4;
      const pB = new THREE.Mesh(new THREE.BoxGeometry(11.0, 3.0, 0.35), mats.acrylic);
      pB.position.z = -2.4;
      pGrp.add(pF, pB);
      registerNode('plates', pGrp, new THREE.Vector3(0, 0, 2.2));

      // 2. Support Bed
      const bGrp = new THREE.Group();
      const bed = new THREE.Mesh(new THREE.BoxGeometry(8.5, 0.3, 4.4), mats.motorBody);
      bed.position.y = 0.6;
      bGrp.add(bed);
      registerNode('bed', bGrp, new THREE.Vector3(0, -2.0, 0));

      // 3. Rollers
      const rGrp = new THREE.Group();
      [-4.2, 4.2].forEach((rx) => {
        const r = new THREE.Mesh(new THREE.CylinderGeometry(0.85, 0.85, 4.4, 24).rotateX(Math.PI / 2), mats.pvc);
        r.position.set(rx, 0.1, 0);
        rGrp.add(r);
      });
      registerNode('rollers', rGrp, new THREE.Vector3(0, 1.2, 0));

      // 4. Belt
      const beltGrp = new THREE.Group();
      const belt = new THREE.Mesh(new THREE.BoxGeometry(8.8, 1.8, 4.2), mats.belt);
      belt.position.y = 0.1;
      beltGrp.add(belt);
      registerNode('belt', beltGrp, new THREE.Vector3(0, 3.0, 0));

      camera.position.set(9.0, 6.5, 11.5);
      controls.target.set(0, 0.4, 0);
    }

    function buildTransitionPart() {
      // 1. Slip Lip
      const lGrp = new THREE.Group();
      const lip = new THREE.Mesh(new THREE.BoxGeometry(2.6, 0.14, 4.6), mats.lip);
      lip.position.set(-3.2, 1.4, 0);
      lGrp.add(lip);
      registerNode('lip', lGrp, new THREE.Vector3(-1.5, 2.2, 0));

      // 2. Center Servo 3 Diverter (at X=0, Z=0 after Conveyor 2 exit)
      const gGrp = new THREE.Group();
      const s3Body = new THREE.Mesh(new THREE.BoxGeometry(1.4, 1.2, 0.8), mats.servo);
      s3Body.position.set(0.4, 0.5, 0);
      const gate = new THREE.Mesh(new THREE.BoxGeometry(3.6, 1.3, 0.28), mats.horn);
      gate.position.set(0.0, 1.4, 0);
      gate.rotation.y = 0.55;
      gGrp.add(s3Body, gate);
      registerNode('gate', gGrp, new THREE.Vector3(0, 2.6, 0));

      // 3. Left Collection Base (Green Valid)
      const gcGrp = new THREE.Group();
      const gBin = new THREE.Mesh(new THREE.BoxGeometry(4.4, 1.1, 3.6), mats.green);
      gBin.position.set(1.5, -1.3, -2.4);
      gcGrp.add(gBin);
      registerNode('greenChute', gcGrp, new THREE.Vector3(1.5, -1.0, -2.0));

      // 4. Right Collection Base (Red Expired)
      const rcGrp = new THREE.Group();
      const rBin = new THREE.Mesh(new THREE.BoxGeometry(4.4, 1.1, 3.6), mats.red);
      rBin.position.set(1.5, -1.3, 2.4);
      rcGrp.add(rBin);
      registerNode('redChute', rcGrp, new THREE.Vector3(1.5, -1.0, 2.0));

      camera.position.set(8.5, 6.5, 11.0);
      controls.target.set(0.5, 0.2, 0);
    }

    function applyExplodeAndHighlight() {
      partNodes.forEach((n) => {
        n.group.position.copy(n.basePos).addScaledVector(n.explodeVec, explodeAmt);
        const isHi = highlightedSubId && n.id === highlightedSubId;
        n.meshes.forEach((m) => {
          m.mesh.material = isHi ? mats.highlight : m.origMat;
        });
      });
    }

    function buildElectronicsPart() {
      // 1. 12V 20A SMPS + E-STOP
      const psuGrp = new THREE.Group();
      psuGrp.position.set(-3.8, 0, -0.8);
      const psuBox = new THREE.Mesh(new THREE.BoxGeometry(3.4, 1.4, 2.2), mats.gearbox);
      const psuTerm = new THREE.Mesh(new THREE.BoxGeometry(0.4, 0.5, 1.8), mats.green);
      psuTerm.position.set(1.8, -0.2, 0);
      const estop = new THREE.Mesh(new THREE.CylinderGeometry(0.45, 0.38, 0.5, 16), mats.red);
      estop.position.set(-1.2, 0.9, 1.2);
      psuGrp.add(psuBox, psuTerm, estop);
      registerNode('psu', psuGrp, new THREE.Vector3(-2.5, 1.5, 0));

      // 2. Buck Converter 5V/5A + L298N
      const buckGrp = new THREE.Group();
      buckGrp.position.set(-0.2, 0, -1.2);
      const bPcb = new THREE.Mesh(new THREE.BoxGeometry(2.2, 0.25, 1.4), mats.coupler);
      const bCoil = new THREE.Mesh(new THREE.TorusGeometry(0.35, 0.14, 10, 20).rotateX(Math.PI / 2), mats.brass);
      bCoil.position.set(-0.4, 0.35, 0);
      const bSink = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.6, 0.7), mats.gearbox);
      bSink.position.set(0.5, 0.4, 0);
      const l298 = new THREE.Mesh(new THREE.BoxGeometry(1.4, 0.25, 1.4), mats.red);
      l298.position.set(2.2, 0, 0);
      buckGrp.add(bPcb, bCoil, bSink, l298);
      registerNode('buck', buckGrp, new THREE.Vector3(0, 2.2, -1.5));

      // 3. Raspberry Pi 5 (8GB) + Active Cooler
      const drvGrp = new THREE.Group();
      drvGrp.position.set(2.8, 0, 0.6);
      const piPcb = new THREE.Mesh(new THREE.BoxGeometry(2.6, 0.22, 1.7), mats.green);
      const piCool = new THREE.Mesh(new THREE.BoxGeometry(1.4, 0.55, 1.1), mats.gearbox);
      piCool.position.set(0, 0.38, 0);
      drvGrp.add(piPcb, piCool);
      registerNode('driver', drvGrp, new THREE.Vector3(2.0, 1.8, 0));

      // 4. Arduino Mega 2560 + Common GND Busbar
      const mcuGrp = new THREE.Group();
      mcuGrp.position.set(0.4, 0, 2.2);
      const aPcb = new THREE.Mesh(new THREE.BoxGeometry(3.4, 0.25, 1.8), mats.coupler);
      const aUsb = new THREE.Mesh(new THREE.BoxGeometry(0.6, 0.45, 0.55), mats.gearbox);
      aUsb.position.set(-1.5, 0.35, -0.4);
      const bus = new THREE.Mesh(new THREE.BoxGeometry(3.6, 0.45, 0.7), mats.servo);
      bus.position.set(-2.2, 0.1, 1.2);
      mcuGrp.add(aPcb, aUsb, bus);
      registerNode('mcu', mcuGrp, new THREE.Vector3(0, -1.5, 2.5));

      camera.position.set(7.0, 6.8, 10.5);
      controls.target.set(0, 0.2, 0);
    }

    function loadPart(key) {
      activeKey = PARTS_CATALOG[key] ? key : 'servo';
      highlightedSubId = null;
      clearRoot();
      if (activeKey === 'servo') buildServoPart();
      else if (activeKey === 'roller') buildRollerPart();
      else if (activeKey === 'motor') buildMotorPart();
      else if (activeKey === 'conveyor') buildConveyorPart();
      else if (activeKey === 'electronics') buildElectronicsPart();
      else buildTransitionPart();
      applyExplodeAndHighlight();
      controls.update();
      return PARTS_CATALOG[activeKey];
    }

    loadPart('servo');

    let rafId = 0;
    let assemblyAnimating = false;
    let animPhase = 0;

    function animate() {
      rafId = requestAnimationFrame(animate);
      if (assemblyAnimating) {
        animPhase += 0.012;
        if (animPhase >= 1) {
          explodeAmt = 0;
          assemblyAnimating = false;
        } else {
          explodeAmt = 1 - animPhase;
        }
        applyExplodeAndHighlight();
        const slider = document.getElementById('part-explode-slider');
        const valEl = document.getElementById('part-explode-val');
        if (slider) slider.value = Math.round(explodeAmt * 100);
        if (valEl) valEl.textContent = Math.round(explodeAmt * 100) + '%';
      }
      controls.update();
      renderer.render(scene, camera);
    }
    rafId = requestAnimationFrame(animate);

    function onResize() {
      const nw = host.clientWidth;
      const nh = host.clientHeight;
      if (nw > 0 && nh > 0) {
        camera.aspect = nw / nh;
        camera.updateProjectionMatrix();
        renderer.setSize(nw, nh, false);
      }
    }
    window.addEventListener('resize', onResize);
    let ro = null;
    if (typeof ResizeObserver !== 'undefined') {
      ro = new ResizeObserver(onResize);
      ro.observe(host);
    }

    return {
      selectPart(key) {
        return loadPart(key);
      },
      setExplode(pct) {
        assemblyAnimating = false;
        explodeAmt = Math.max(0, Math.min(1, pct / 100));
        applyExplodeAndHighlight();
      },
      highlightSubPart(subId) {
        highlightedSubId = highlightedSubId === subId ? null : subId;
        applyExplodeAndHighlight();
        return highlightedSubId;
      },
      playAssemblyAnimation() {
        explodeAmt = 1;
        animPhase = 0;
        assemblyAnimating = true;
      },
      getPartData(key) {
        return PARTS_CATALOG[key] || PARTS_CATALOG.servo;
      },
      destroy() {
        cancelAnimationFrame(rafId);
        window.removeEventListener('resize', onResize);
        if (ro) ro.disconnect();
        renderer.dispose();
      },
    };
  };
})();
