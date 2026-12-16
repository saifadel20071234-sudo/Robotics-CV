/* ==========================================================================
   PHARMASORT v3.0 — Real Parametric 3D-Print (.STL) & Laser-Cut (.DXF) Studio
   Generates genuine downloadable .STL meshes (in mm) & AutoCAD .DXF files,
   plus a live 3D print-bed preview in Three.js.
   ========================================================================== */

(function () {
  'use strict';

  const PRINT_PARTS = {
    servoBracket: {
      filename: 'MG996R_Servo_Bracket_40x20mm.stl',
      title: 'حامل سيرفو MG996R بفتحة 40×20 مم',
      dims: '64 × 38 × 6 مم + أجنحة تثبيت',
      material: 'PLA+ أو PETG',
      infill: '35% – 40%',
      layer: '0.20 مم',
      supports: 'بدون دعامات (Flat on Bed)',
      desc: 'حامل خارجي جاهز للطباعة 3D بفتحة مفرّغة 40×20 مم و4 ثقوب M3 (Ø 3.2 مم) لاستيعاب السيرفوهات الـ 3 أو التثبيت على القاعدة.',
    },
    centeringDisc: {
      filename: 'PVC_Centering_Disc_1.25in_8mm.stl',
      title: 'فلانشة سنترة داخلية لمواسير PVC (Ø 8 مم)',
      dims: 'قطر داخلي كبس 35.5 مم • شفة 38 مم • ثقب 8.0 مم',
      material: 'PLA+ أو PETG',
      infill: '50% (لصلابة المحور)',
      layer: '0.16 – 0.20 مم',
      supports: 'بدون دعامات',
      desc: 'تُطبع 8 قطع (2 لكل ماسورة من الـ 4) وتدخل كبس داخل ماسورة 1.25 بوصة لسنترة العمود الصلب 8 مم بدون أي رفّة.',
    },
    tensionBlock: {
      filename: 'Idler_Tensioner_Block_608ZZ.stl',
      title: 'بلوك شدّاد البلي 608ZZ بمسمار M5',
      dims: '34 × 28 × 10 مم • تجويف بلي Ø 22.1 مم',
      material: 'PETG أو PLA+',
      infill: '60%',
      layer: '0.20 مم',
      supports: 'بدون دعامات',
      desc: 'غطاء/حامل منزلق لبلي 608ZZ يركب في نهاية البكرة الحرة ويستقبل دفعة مسمار الشد M5 لتوزيع الضغط بالتساوي.',
    },
    pusherArm: {
      filename: 'Servo2_Pusher_Arm_220mm.stl',
      title: 'ذراع دفع سيرفو 2 (طول 220 مم) + قاعدة فوم',
      dims: '220 × 20 × 4 مم (يناسب عرض السير 25 سم)',
      material: 'PLA+ خفيف الوزن',
      infill: '25%',
      layer: '0.20 مم',
      supports: 'بدون دعامات',
      desc: 'ذراع خفيف لسيرفو 2 بطول 220 مم (22 سم) ليغطي عرض السير 25 سم مع رأس عريض للصق الفوم لمنع الانزلاق العنيف.',
    },
  };

  // Build exact millimeter-scale Three.js geometries for preview & real ASCII STL export
  function buildPrintableGeometry(key) {
    if (key === 'servoBracket') {
      const s = new THREE.Shape();
      s.moveTo(-32, -19);
      s.lineTo(32, -19);
      s.lineTo(32, 19);
      s.lineTo(-32, 19);
      s.closePath();

      const slot = new THREE.Path();
      slot.moveTo(-20, -10);
      slot.lineTo(20, -10);
      slot.lineTo(20, 10);
      slot.lineTo(-20, 10);
      slot.closePath();
      s.holes.push(slot);

      [
        [-24.5, -5],
        [-24.5, 5],
        [24.5, -5],
        [24.5, 5],
      ].forEach(([x, y]) => {
        const h = new THREE.Path();
        h.absarc(x, y, 1.6, 0, Math.PI * 2, true);
        s.holes.push(h);
      });

      const geo = new THREE.ExtrudeGeometry(s, { depth: 6, bevelEnabled: false, curveSegments: 24 });
      geo.rotateX(-Math.PI / 2);
      return geo;
    }

    if (key === 'centeringDisc') {
      const s = new THREE.Shape();
      s.absarc(0, 0, 17.75, 0, Math.PI * 2, false);
      const bore = new THREE.Path();
      bore.absarc(0, 0, 4.0, 0, Math.PI * 2, true);
      s.holes.push(bore);
      const geo = new THREE.ExtrudeGeometry(s, { depth: 8, bevelEnabled: false, curveSegments: 48 });
      geo.rotateX(-Math.PI / 2);
      return geo;
    }

    if (key === 'tensionBlock') {
      const s = new THREE.Shape();
      s.moveTo(-17, -14);
      s.lineTo(17, -14);
      s.lineTo(17, 14);
      s.lineTo(-17, 14);
      s.closePath();
      const brg = new THREE.Path();
      brg.absarc(0, 0, 11.05, 0, Math.PI * 2, true);
      s.holes.push(brg);
      const geo = new THREE.ExtrudeGeometry(s, { depth: 10, bevelEnabled: false, curveSegments: 40 });
      geo.rotateX(-Math.PI / 2);
      return geo;
    }

    // pusherArm (220mm x 20mm x 4mm with wider foam tip for 25cm wide conveyor)
    const s = new THREE.Shape();
    s.moveTo(-110, -8);
    s.lineTo(88, -8);
    s.lineTo(110, -14);
    s.lineTo(110, 14);
    s.lineTo(88, 8);
    s.lineTo(-110, 8);
    s.closePath();
    const centerHole = new THREE.Path();
    centerHole.absarc(-98, 0, 2.0, 0, Math.PI * 2, true);
    s.holes.push(centerHole);
    const geo = new THREE.ExtrudeGeometry(s, { depth: 4, bevelEnabled: false, curveSegments: 24 });
    geo.rotateX(-Math.PI / 2);
    return geo;
  }

  // Convert Three.js Geometry to Standard ASCII STL string (in mm!)
  function geometryToASCIISTL(geometry, solidName) {
    const g = geometry.index ? geometry.toNonIndexed() : geometry.clone();
    const pos = g.attributes.position;
    const vA = new THREE.Vector3();
    const vB = new THREE.Vector3();
    const vC = new THREE.Vector3();
    const cb = new THREE.Vector3();
    const ab = new THREE.Vector3();

    let out = `solid ${solidName}\n`;
    for (let i = 0; i < pos.count; i += 3) {
      vA.fromBufferAttribute(pos, i);
      vB.fromBufferAttribute(pos, i + 1);
      vC.fromBufferAttribute(pos, i + 2);
      cb.subVectors(vC, vB);
      ab.subVectors(vA, vB);
      cb.cross(ab).normalize();
      out += `  facet normal ${cb.x.toFixed(5)} ${cb.y.toFixed(5)} ${cb.z.toFixed(5)}\n`;
      out += `    outer loop\n`;
      out += `      vertex ${vA.x.toFixed(4)} ${vA.y.toFixed(4)} ${vA.z.toFixed(4)}\n`;
      out += `      vertex ${vB.x.toFixed(4)} ${vB.y.toFixed(4)} ${vB.z.toFixed(4)}\n`;
      out += `      vertex ${vC.x.toFixed(4)} ${vC.y.toFixed(4)} ${vC.z.toFixed(4)}\n`;
      out += `    endloop\n`;
      out += `  endfacet\n`;
    }
    out += `endsolid ${solidName}\n`;
    return out;
  }

  // Valid AutoCAD R12 DXF Generator (units: millimeters)
  function dxfLine(x1, y1, x2, y2, layer) {
    return `0\nLINE\n8\n${layer}\n10\n${x1}\n20\n${y1}\n30\n0\n11\n${x2}\n21\n${y2}\n31\n0\n`;
  }
  function dxfRect(x, y, w, h, layer) {
    return (
      dxfLine(x, y, x + w, y, layer) +
      dxfLine(x + w, y, x + w, y + h, layer) +
      dxfLine(x + w, y + h, x, y + h, layer) +
      dxfLine(x, y + h, x, y, layer)
    );
  }
  function dxfCircle(cx, cy, r, layer) {
    return `0\nCIRCLE\n8\n${layer}\n10\n${cx}\n20\n${cy}\n30\n0\n40\n${r}\n`;
  }
  function dxfArc(cx, cy, r, startDeg, endDeg, layer) {
    return `0\nARC\n8\n${layer}\n10\n${cx}\n20\n${cy}\n30\n0\n40\n${r}\n50\n${startDeg}\n51\n${endDeg}\n`;
  }
  function wrapDXF(entitiesStr) {
    return `0\nSECTION\n2\nHEADER\n9\n$INSUNITS\n70\n4\n0\nENDSEC\n0\nSECTION\n2\nENTITIES\n${entitiesStr}0\nENDSEC\n0\nEOF\n`;
  }

  function generateDXF(dxfKey) {
    let ents = '';
    if (dxfKey === 'conv1' || dxfKey === 'conv2') {
      const L = dxfKey === 'conv1' ? 500 : 600;
      const H = dxfKey === 'conv1' ? 165 : 161; // 150+15 or 146+15
      const rollerY = dxfKey === 'conv1' ? 130 : 126;
      ents += dxfRect(0, 0, L, H, 'CUT_OUTER');
      // Drive hole Ø22mm (r=11)
      ents += dxfCircle(32, rollerY, 11, 'CUT_INNER');
      // Idler 15mm travel oval slot (center x=L-32, r=11, halfSpan=7.5)
      const ix = L - 32;
      ents += dxfLine(ix - 7.5, rollerY - 11, ix + 7.5, rollerY - 11, 'CUT_INNER');
      ents += dxfLine(ix - 7.5, rollerY + 11, ix + 7.5, rollerY + 11, 'CUT_INNER');
      ents += dxfArc(ix + 7.5, rollerY, 11, 270, 90, 'CUT_INNER');
      ents += dxfArc(ix - 7.5, rollerY, 11, 90, 270, 'CUT_INNER');
      // 3 x Support Bed Slots (20 x 5 mm)
      [L * 0.25, L * 0.5, L * 0.75].forEach((sx) => {
        ents += dxfRect(sx - 10, rollerY + 10, 20, 5, 'CUT_INNER');
      });
      return {
        filename: `Conveyor${dxfKey === 'conv1' ? '1' : '2'}_SidePlate_${L}x${H}mm.dxf`,
        content: wrapDXF(ents),
      };
    }

    if (dxfKey === 'centeringDisc') {
      // Two discs side-by-side (Ø35.5mm outer, Ø8.0mm bore)
      ents += dxfCircle(25, 25, 17.75, 'CUT_OUTER');
      ents += dxfCircle(25, 25, 4.0, 'CUT_INNER');
      ents += dxfCircle(70, 25, 17.75, 'CUT_OUTER');
      ents += dxfCircle(70, 25, 4.0, 'CUT_INNER');
      return { filename: 'PVC_Centering_Discs_35.5mm_Bore8mm.dxf', content: wrapDXF(ents) };
    }

    if (dxfKey === 'baseLayout') {
      // 1400 x 550 mm Electronics Base Floorplan with Zone Baffle & Fan Cutouts
      ents += dxfRect(0, 0, 1400, 550, 'CUT_OUTER');
      // 12V 20A SMPS Footprint (215 x 115 mm) at (150, 220)
      ents += dxfRect(150, 220, 215, 115, 'MOUNT_GUIDES');
      // Buck Converter (85 x 52 mm) & L298N (68 x 68 mm)
      ents += dxfRect(460, 140, 85, 52, 'MOUNT_GUIDES');
      ents += dxfRect(620, 140, 68, 68, 'MOUNT_GUIDES');
      // Thermal Isolation Baffle Line at X=870 mm
      ents += dxfLine(870, 40, 870, 510, 'BAFFLE_LINE');
      // Arduino Mega 2560 (102 x 54 mm) & Raspberry Pi 5 (85 x 56 mm)
      ents += dxfRect(940, 140, 102, 54, 'MOUNT_GUIDES');
      ents += dxfRect(1120, 300, 85, 56, 'MOUNT_GUIDES');
      // 80mm Fan Cutout Markers on Left & Right Walls
      ents += dxfCircle(20, 275, 38, 'FAN_CUT');
      ents += dxfCircle(1380, 335, 38, 'FAN_CUT');
      return { filename: 'Base_Electronics_Layout_1400x550mm.dxf', content: wrapDXF(ents) };
    }

    // servoBracket DXF (72 x 44 mm + 40x20mm slot + 4x M3 holes)
    ents += dxfRect(0, 0, 64, 38, 'CUT_OUTER');
    ents += dxfRect(12, 9, 40, 20, 'CUT_INNER');
    [
      [7.5, 14],
      [7.5, 24],
      [56.5, 14],
      [56.5, 24],
    ].forEach(([hx, hy]) => {
      ents += dxfCircle(hx, hy, 1.6, 'CUT_INNER');
    });
    return { filename: 'Servo_MG996R_Bracket_40x20mm.dxf', content: wrapDXF(ents) };
  }

  function downloadTextFile(filename, content, mime) {
    const blob = new Blob([content], { type: mime || 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  window.initCadExportStudio = function initCadExportStudio(canvasHostId) {
    const host = document.getElementById(canvasHostId);
    if (!host || typeof THREE === 'undefined') return null;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x09101d);

    const w = host.clientWidth || 500;
    const h = host.clientHeight || 360;
    const camera = new THREE.PerspectiveCamera(36, w / h, 1, 1000);
    camera.position.set(70, 65, 95);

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
    controls.autoRotateSpeed = 1.4;

    scene.add(new THREE.HemisphereLight(0xf1f5f9, 0x0f172a, 0.85));
    const dl = new THREE.DirectionalLight(0xffffff, 1.1);
    dl.position.set(80, 140, 90);
    scene.add(dl);

    // 220 x 220 mm 3D Printer Build Plate Grid
    const bedGrid = new THREE.GridHelper(220, 22, 0x0284c7, 0x1e293b);
    scene.add(bedGrid);
    const bedPlate = new THREE.Mesh(
      new THREE.BoxGeometry(220, 2, 220),
      new THREE.MeshStandardMaterial({ color: 0x111827, roughness: 0.7 })
    );
    bedPlate.position.y = -1.1;
    scene.add(bedPlate);

    const printMat = new THREE.MeshStandardMaterial({
      color: 0x0ea5e9,
      roughness: 0.35,
      metalness: 0.1,
    });

    let activeKey = 'servoBracket';
    let currentMesh = null;
    let currentGeo = null;

    function loadPrintPart(key) {
      activeKey = PRINT_PARTS[key] ? key : 'servoBracket';
      if (currentMesh) scene.remove(currentMesh);
      if (currentGeo) currentGeo.dispose();

      currentGeo = buildPrintableGeometry(activeKey);
      currentMesh = new THREE.Mesh(currentGeo, printMat);
      scene.add(currentMesh);

      if (activeKey === 'pusherArm') {
        camera.position.set(110, 95, 145);
      } else {
        camera.position.set(60, 52, 75);
      }
      controls.target.set(0, 4, 0);
      controls.update();
      return PRINT_PARTS[activeKey];
    }

    loadPrintPart('servoBracket');

    let rafId = 0;
    function animate() {
      rafId = requestAnimationFrame(animate);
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
        return loadPrintPart(key);
      },
      downloadActiveSTL() {
        const meta = PRINT_PARTS[activeKey];
        const stlText = geometryToASCIISTL(currentGeo, activeKey);
        downloadTextFile(meta.filename, stlText, 'model/stl');
        return meta.filename;
      },
      downloadDXF(dxfKey) {
        const dxf = generateDXF(dxfKey);
        downloadTextFile(dxf.filename, dxf.content, 'application/dxf');
        return dxf.filename;
      },
      getPartMeta(key) {
        return PRINT_PARTS[key] || PRINT_PARTS.servoBracket;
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
