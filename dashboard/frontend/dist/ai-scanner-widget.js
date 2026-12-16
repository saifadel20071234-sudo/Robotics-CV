/* PharmaSort v3.0 — Integrated Live Camera & Photo AI Scanner Widget (v2 Bulletproof) */
(function () {
  "use strict";

  const TOKEN_KEY = "pharmasort_jwt";
  const CAM_PREF_KEY = "pharmasort_preferred_cam";
  const BUILTIN_CAM_RE = /(integrated|built[\-\s]?in|hp\s+wide\s+vision|internal|facetime|laptop)/i;
  let stream = null;
  let topBlob = null;
  let sideBlob = null;
  let topPreviewUrl = null;
  let sidePreviewUrl = null;
  let activeTab = "camera";
  let isInspecting = false;
  let autoMode = false;
  let autoTimer = null;
  let prevSample = null;
  let stableTicks = 0;
  let baselineEnergy = null;
  let lastAutoScanAt = 0;

  function getToken() {
    return window.localStorage.getItem(TOKEN_KEY);
  }

  function dataUrlToBlob(dataUrl) {
    const parts = dataUrl.split(",");
    const mimeMatch = parts[0].match(/:(.*?);/);
    const mime = mimeMatch ? mimeMatch[1] : "image/jpeg";
    const binary = window.atob(parts[1]);
    const len = binary.length;
    const bytes = new Uint8Array(len);
    for (let i = 0; i < len; i++) {
      bytes[i] = binary.charCodeAt(i);
    }
    return new Blob([bytes], { type: mime });
  }

  function setStatus(msg, color) {
    const el = document.getElementById("ps-ai-status-msg");
    if (!el) return;
    el.style.color = color || "#38bdf8";
    el.textContent = msg;
  }

  function triggerShutterFlash() {
    const flash = document.getElementById("ps-ai-flash");
    if (!flash) return;
    flash.style.opacity = "0.75";
    setTimeout(() => {
      flash.style.opacity = "0";
    }, 160);
  }

  function injectStyles() {
    if (document.getElementById("ps-ai-widget-styles")) return;
    const style = document.createElement("style");
    style.id = "ps-ai-widget-styles";
    style.textContent = `
      #ps-ai-fab {
        position: fixed;
        bottom: 24px;
        left: 24px;
        z-index: 9990;
        display: none;
        align-items: center;
        gap: 10px;
        padding: 12px 20px;
        border-radius: 999px;
        border: 1px solid rgba(56, 189, 248, 0.45);
        background: linear-gradient(135deg, #0284c7 0%, #0d9488 100%);
        color: #ffffff;
        font-family: "IBM Plex Sans Arabic", "Inter", sans-serif;
        font-size: 14px;
        font-weight: 700;
        cursor: pointer;
        box-shadow: 0 12px 32px rgba(2, 132, 199, 0.42);
        transition: transform 0.18s ease, box-shadow 0.18s ease;
      }
      #ps-ai-fab:hover {
        transform: translateY(-2px);
        box-shadow: 0 16px 36px rgba(13, 148, 136, 0.5);
      }
      #ps-ai-backdrop {
        position: fixed;
        inset: 0;
        z-index: 9995;
        background: rgba(2, 6, 23, 0.8);
        backdrop-filter: blur(8px);
        display: none;
        align-items: center;
        justify-content: center;
        padding: 16px;
        direction: rtl;
        font-family: "IBM Plex Sans Arabic", "Inter", sans-serif;
      }
      #ps-ai-modal {
        width: 100%;
        max-width: 900px;
        max-height: 92vh;
        overflow-y: auto;
        border-radius: 24px;
        border: 1px solid rgba(56, 189, 248, 0.25);
        background: #0f172a;
        color: #f8fafc;
        box-shadow: 0 25px 70px rgba(0, 0, 0, 0.65);
        padding: 22px;
      }
      .ps-ai-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
      .ps-ai-tabs { display: flex; gap: 8px; margin: 12px 0; }
      .ps-ai-tab {
        padding: 8px 16px; border-radius: 12px; font-weight: 700; font-size: 13px;
        border: 1px solid rgba(148, 163, 184, 0.25); background: rgba(30, 41, 59, 0.7);
        color: #cbd5e1; cursor: pointer;
      }
      .ps-ai-tab.active {
        background: linear-gradient(135deg, #0284c7, #0d9488);
        color: #fff; border-color: transparent;
      }
      .ps-ai-video-wrap {
        position: relative; width: 100%; border-radius: 16px; overflow: hidden;
        background: #020617; border: 1px solid rgba(148, 163, 184, 0.25);
        aspect-ratio: 16 / 9; max-height: 360px; display: flex; align-items: center; justify-content: center;
      }
      .ps-ai-video-wrap video { width: 100%; height: 100%; object-fit: cover; display: block; }
      .ps-ai-guide {
        position: absolute; inset: 14% 16%; border: 2px dashed rgba(52, 211, 153, 0.85);
        border-radius: 14px; pointer-events: none;
      }
      #ps-ai-flash {
        position: absolute; inset: 0; background: #ffffff; opacity: 0;
        pointer-events: none; transition: opacity 0.16s ease;
      }
      .ps-ai-btn {
        padding: 9px 14px; border-radius: 12px; font-weight: 700; font-size: 13px;
        border: 1px solid rgba(148, 163, 184, 0.25); background: #1e293b; color: #f8fafc;
        cursor: pointer; transition: transform 0.12s ease, opacity 0.15s ease;
      }
      .ps-ai-btn:active:not(:disabled) { transform: scale(0.97); }
      .ps-ai-btn:disabled { opacity: 0.4; cursor: not-allowed; }
      .ps-ai-btn.primary { background: linear-gradient(135deg, #0284c7, #0d9488); border-color: transparent; }
      .ps-ai-btn.emerald { background: #059669; border-color: transparent; }
      .ps-ai-btn.amber { background: #d97706; border-color: transparent; }
      .ps-ai-btn.violet { background: linear-gradient(135deg, #7c3aed, #2563eb); border-color: transparent; }
      .ps-ai-grid2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; margin-top: 12px; }
      .ps-ai-slot {
        border-radius: 14px; border: 1px dashed rgba(148, 163, 184, 0.35);
        background: rgba(15, 23, 42, 0.85); padding: 10px; text-align: center;
      }
      .ps-ai-slot.captured { border-color: rgba(52, 211, 153, 0.75); border-style: solid; }
      .ps-ai-slot img { width: 100%; height: 125px; object-fit: cover; border-radius: 10px; margin-top: 6px; }
      .ps-ai-result {
        margin-top: 14px; border-radius: 16px; padding: 16px;
        border: 1px solid rgba(56, 189, 248, 0.35); background: rgba(15, 23, 42, 0.95);
      }
      .ps-ai-badge {
        display: inline-block; padding: 4px 12px; border-radius: 999px; font-size: 12px; font-weight: 800;
      }
      .ps-ai-badge.valid { background: rgba(16, 185, 129, 0.2); color: #34d399; border: 1px solid rgba(16, 185, 129, 0.4); }
      .ps-ai-badge.expired { background: rgba(239, 68, 68, 0.2); color: #f87171; border: 1px solid rgba(239, 68, 68, 0.4); }
      .ps-ai-badge.review { background: rgba(245, 158, 11, 0.2); color: #fbbf24; border: 1px solid rgba(245, 158, 11, 0.4); }
      .ps-ai-kv { display: grid; grid-template-columns: repeat(auto-fit, minmax(145px, 1fr)); gap: 8px; margin-top: 12px; }
      .ps-ai-kv-box { background: rgba(30, 41, 59, 0.75); border-radius: 10px; padding: 8px 10px; font-size: 12px; }
      .ps-ai-kv-box span { display: block; color: #94a3b8; font-size: 11px; }
      .ps-ai-kv-box strong { font-size: 13px; color: #f8fafc; }
    `;
    document.head.appendChild(style);
  }

  function buildUI() {
    if (document.getElementById("ps-ai-fab")) return;

    const fab = document.createElement("button");
    fab.id = "ps-ai-fab";
    fab.type = "button";
    fab.innerHTML = `<span>📷</span><span>فحص حي بالـ AI والكاميرا</span>`;
    fab.onclick = openModal;
    document.body.appendChild(fab);

    const backdrop = document.createElement("div");
    backdrop.id = "ps-ai-backdrop";
    backdrop.innerHTML = `
      <div id="ps-ai-modal" role="dialog" aria-modal="true">
        <div class="ps-ai-row">
          <div>
            <h2 style="margin:0;font-size:18px;font-weight:800;">🔬 الفحص الحي بالذكاء الاصطناعي (ONNX + RapidOCR + OpenCV)</h2>
            <p id="ps-ai-engine-meta" style="margin:4px 0 0;font-size:12px;color:#94a3b8;">جاري التحقق من محرك الذكاء الاصطناعي...</p>
          </div>
          <button type="button" id="ps-ai-close" class="ps-ai-btn">إغلاق ✕</button>
        </div>

        <div class="ps-ai-tabs">
          <button type="button" class="ps-ai-tab active" data-tab="camera">📷 كاميرا مباشرة (Webcam / USB)</button>
          <button type="button" class="ps-ai-tab" data-tab="upload">📁 رفع صور من الجهاز</button>
        </div>

        <div id="ps-ai-pane-camera">
          <div class="ps-ai-row" style="margin-bottom:10px;">
            <select id="ps-ai-cam-select" class="ps-ai-btn" style="min-width:200px;"></select>
            <div style="display:flex;gap:8px;flex-wrap:wrap;">
              <button type="button" id="ps-ai-start-cam" class="ps-ai-btn primary">تشغيل الكاميرا</button>
              <button type="button" id="ps-ai-cap-top" class="ps-ai-btn emerald" disabled>📸 1) التقاط وش العلبة</button>
              <button type="button" id="ps-ai-cap-side" class="ps-ai-btn amber" disabled>📸 2) التقاط جنب التاريخ</button>
              <button type="button" id="ps-ai-quick-scan" class="ps-ai-btn violet" disabled>⚡ التقط وافحص فوراً</button>
              <button type="button" id="ps-ai-auto-toggle" class="ps-ai-btn" disabled>🤖 وضع تلقائي: متوقف</button>
            </div>
          </div>
          <div class="ps-ai-video-wrap">
            <video id="ps-ai-video" autoplay playsinline muted></video>
            <div class="ps-ai-guide"></div>
            <div id="ps-ai-flash"></div>
            <span id="ps-ai-cam-hint" style="position:absolute;bottom:10px;background:rgba(2,6,23,0.8);padding:5px 14px;border-radius:999px;font-size:12px;color:#e2e8f0;">
              جاري تجهيز الكاميرا...
            </span>
          </div>
        </div>

        <div id="ps-ai-pane-upload" style="display:none;">
          <div class="ps-ai-grid2">
            <label class="ps-ai-slot" style="cursor:pointer;">
              <div style="font-weight:700;font-size:13px;">1) صورة وش العلبة (إلزامي)</div>
              <input id="ps-ai-file-top" type="file" accept="image/*" style="margin-top:8px;font-size:12px;max-width:100%;" />
            </label>
            <label class="ps-ai-slot" style="cursor:pointer;">
              <div style="font-weight:700;font-size:13px;">2) صورة جنب التاريخ (اختياري)</div>
              <input id="ps-ai-file-side" type="file" accept="image/*" style="margin-top:8px;font-size:12px;max-width:100%;" />
            </label>
          </div>
        </div>

        <div id="ps-ai-status-msg" style="margin-top:10px;font-size:13px;font-weight:700;min-height:20px;color:#38bdf8;"></div>

        <div class="ps-ai-grid2">
          <div id="ps-ai-slot-top" class="ps-ai-slot">
            <div style="font-size:12px;font-weight:700;color:#38bdf8;">صورة وش العلبة (Top)</div>
            <div id="ps-ai-prev-top" style="font-size:11px;color:#64748b;margin-top:8px;">لم يتم الالتقاط بعد</div>
          </div>
          <div id="ps-ai-slot-side" class="ps-ai-slot">
            <div style="font-size:12px;font-weight:700;color:#fbbf24;">صورة جنب التاريخ (Side / EXP)</div>
            <div id="ps-ai-prev-side" style="font-size:11px;color:#64748b;margin-top:8px;">اختياري — لو فارغة يتم الفحص من صورة الوش</div>
          </div>
        </div>

        <div class="ps-ai-row" style="margin-top:14px;">
          <label style="display:flex;align-items:center;gap:8px;font-size:12px;color:#cbd5e1;cursor:pointer;">
            <input type="checkbox" id="ps-ai-fallback-chk" />
            تفعيل fallback الداتاسيت (وضع الديمو فقط لو التاريخ المحفور مش واضح)
          </label>
          <div style="display:flex;gap:8px;">
            <button type="button" id="ps-ai-clear" class="ps-ai-btn">مسح الصور</button>
            <button type="button" id="ps-ai-run" class="ps-ai-btn primary" disabled>🚀 فحص وتسجيل بالـ AI الآن</button>
          </div>
        </div>

        <div id="ps-ai-result-box" class="ps-ai-result" style="display:none;"></div>
      </div>
    `;
    document.body.appendChild(backdrop);

    document.getElementById("ps-ai-close").onclick = closeModal;
    backdrop.addEventListener("click", (e) => {
      if (e.target === backdrop) closeModal();
    });

    backdrop.querySelectorAll(".ps-ai-tab").forEach((btn) => {
      btn.onclick = () => {
        activeTab = btn.getAttribute("data-tab");
        backdrop.querySelectorAll(".ps-ai-tab").forEach((b) => b.classList.toggle("active", b === btn));
        document.getElementById("ps-ai-pane-camera").style.display = activeTab === "camera" ? "block" : "none";
        document.getElementById("ps-ai-pane-upload").style.display = activeTab === "upload" ? "block" : "none";
      };
    });

    document.getElementById("ps-ai-cam-select").onchange = (e) => {
      if (e.target && e.target.value) {
        window.localStorage.setItem(CAM_PREF_KEY, e.target.value);
      }
      startCamera();
    };
    document.getElementById("ps-ai-start-cam").onclick = startCamera;
    document.getElementById("ps-ai-cap-top").onclick = () => captureFrame("top");
    document.getElementById("ps-ai-cap-side").onclick = () => captureFrame("side");
    document.getElementById("ps-ai-quick-scan").onclick = async () => {
      const ok = captureFrame("top");
      if (ok) await runAiInspection();
    };
    document.getElementById("ps-ai-auto-toggle").onclick = toggleAutoMode;
    document.getElementById("ps-ai-clear").onclick = clearCaptures;
    document.getElementById("ps-ai-run").onclick = runAiInspection;

    document.getElementById("ps-ai-file-top").onchange = (e) => {
      const f = e.target.files && e.target.files[0];
      if (f) {
        setCapturedBlob("top", f);
        setStatus("✅ تم تحميل صورة وش العلبة — اضغط «فحص وتسجيل بالـ AI الآن»", "#34d399");
      }
    };
    document.getElementById("ps-ai-file-side").onchange = (e) => {
      const f = e.target.files && e.target.files[0];
      if (f) {
        setCapturedBlob("side", f);
        setStatus("✅ تم تحميل صورة جنب التاريخ", "#34d399");
      }
    };

    document.addEventListener("keydown", (e) => {
      const bd = document.getElementById("ps-ai-backdrop");
      if (!bd || bd.style.display !== "flex") return;
      if (e.key === "Escape") {
        closeModal();
      } else if (e.code === "Space" && activeTab === "camera" && stream && !isInspecting) {
        if (document.activeElement && ["INPUT", "SELECT", "TEXTAREA"].includes(document.activeElement.tagName)) return;
        e.preventDefault();
        if (!topBlob) {
          captureFrame("top");
        } else if (!sideBlob) {
          captureFrame("side");
        } else {
          runAiInspection();
        }
      }
    });
  }

  function setCapturedBlob(which, blob) {
    const url = URL.createObjectURL(blob);
    if (which === "top") {
      if (topPreviewUrl) URL.revokeObjectURL(topPreviewUrl);
      topBlob = blob;
      topPreviewUrl = url;
      document.getElementById("ps-ai-prev-top").innerHTML = `<img src="${url}" alt="Top" />`;
      document.getElementById("ps-ai-slot-top").classList.add("captured");
    } else {
      if (sidePreviewUrl) URL.revokeObjectURL(sidePreviewUrl);
      sideBlob = blob;
      sidePreviewUrl = url;
      document.getElementById("ps-ai-prev-side").innerHTML = `<img src="${url}" alt="Side" />`;
      document.getElementById("ps-ai-slot-side").classList.add("captured");
    }
    document.getElementById("ps-ai-run").disabled = !topBlob || isInspecting;
  }

  function clearCaptures() {
    topBlob = null;
    sideBlob = null;
    document.getElementById("ps-ai-prev-top").textContent = "لم يتم الالتقاط بعد";
    document.getElementById("ps-ai-prev-side").textContent = "اختياري — لو فارغة يتم الفحص من صورة الوش";
    document.getElementById("ps-ai-slot-top").classList.remove("captured");
    document.getElementById("ps-ai-slot-side").classList.remove("captured");
    document.getElementById("ps-ai-run").disabled = true;
    setStatus("", "#38bdf8");
    document.getElementById("ps-ai-result-box").style.display = "none";
  }

  async function refreshCameraList(keepSelected) {
    const sel = document.getElementById("ps-ai-cam-select");
    const savedPref = window.localStorage.getItem(CAM_PREF_KEY) || "";
    const prev = keepSelected ? (sel.value || savedPref) : savedPref;
    if (!navigator.mediaDevices || !navigator.mediaDevices.enumerateDevices) return;
    try {
      const devices = await navigator.mediaDevices.enumerateDevices();
      const cams = devices.filter((d) => d.kind === "videoinput");
      // Always prioritize external USB cameras ahead of built-in laptop cameras
      cams.sort((a, b) => {
        const aBuiltIn = BUILTIN_CAM_RE.test(a.label || "") ? 1 : 0;
        const bBuiltIn = BUILTIN_CAM_RE.test(b.label || "") ? 1 : 0;
        return aBuiltIn - bBuiltIn;
      });
      sel.innerHTML = cams.length
        ? cams
            .map((c, i) => {
              const isExt = c.label && !BUILTIN_CAM_RE.test(c.label);
              const tag = isExt ? "🔌 " : "💻 ";
              return `<option value="${c.deviceId || ""}">${tag}${c.label || "كاميرا " + (i + 1)}</option>`;
            })
            .join("")
        : `<option value="">الكاميرا الافتراضية</option>`;
      if (prev && Array.from(sel.options).some((o) => o.value === prev)) {
        sel.value = prev;
      } else if (cams.length > 0 && cams[0].deviceId) {
        sel.value = cams[0].deviceId;
      }
    } catch {
      sel.innerHTML = `<option value="">الكاميرا الافتراضية</option>`;
    }
  }

  function setCaptureButtonsEnabled(enabled) {
    document.getElementById("ps-ai-cap-top").disabled = !enabled;
    document.getElementById("ps-ai-cap-side").disabled = !enabled;
    document.getElementById("ps-ai-quick-scan").disabled = !enabled;
    document.getElementById("ps-ai-auto-toggle").disabled = !enabled;
    if (!enabled) stopAutoMode();
  }

  function sampleCenterGray(video) {
    const sw = 64;
    const sh = 48;
    const c = document.createElement("canvas");
    c.width = sw;
    c.height = sh;
    const ctx = c.getContext("2d", { willReadFrequently: true });
    const vw = video.videoWidth;
    const vh = video.videoHeight;
    // Sample central 56% box matching the green guide overlay
    ctx.drawImage(video, vw * 0.22, vh * 0.22, vw * 0.56, vh * 0.56, 0, 0, sw, sh);
    const data = ctx.getImageData(0, 0, sw, sh).data;
    const gray = new Uint8Array(sw * sh);
    let edgeSum = 0;
    for (let i = 0; i < sw * sh; i++) {
      gray[i] = (data[i * 4] * 3 + data[i * 4 + 1] * 6 + data[i * 4 + 2]) / 10;
      if (i > 0 && i % sw !== 0) {
        edgeSum += Math.abs(gray[i] - gray[i - 1]);
      }
    }
    return { gray, edgeEnergy: edgeSum / (sw * sh) };
  }

  function frameDiffMean(a, b) {
    let sum = 0;
    for (let i = 0; i < a.length; i++) sum += Math.abs(a[i] - b[i]);
    return sum / a.length;
  }

  function stopAutoMode() {
    autoMode = false;
    if (autoTimer) {
      clearInterval(autoTimer);
      autoTimer = null;
    }
    prevSample = null;
    stableTicks = 0;
    baselineEnergy = null;
    const btn = document.getElementById("ps-ai-auto-toggle");
    if (btn) {
      btn.textContent = "🤖 وضع تلقائي: متوقف";
      btn.className = "ps-ai-btn";
    }
  }

  function toggleAutoMode() {
    if (autoMode) {
      stopAutoMode();
      setStatus("تم إيقاف الالتقاط التلقائي — يمكنك الالتقاط يدوياً في أي وقت.", "#94a3b8");
      return;
    }
    const video = document.getElementById("ps-ai-video");
    if (!video || !stream || !video.videoWidth) {
      setStatus("⚠️ شغّل الكاميرا أولاً لتفعيل الوضع التلقائي.", "#fbbf24");
      return;
    }
    autoMode = true;
    prevSample = sampleCenterGray(video);
    baselineEnergy = prevSample.edgeEnergy;
    stableTicks = 0;
    const btn = document.getElementById("ps-ai-auto-toggle");
    btn.textContent = "🤖 وضع تلقائي: شغال ✅";
    btn.className = "ps-ai-btn emerald";
    setStatus("🤖 الوضع التلقائي شغّال — حط أي علبة دواء قدام الإطار الأخضر وثبّتها ثانية واحدة هتتلقط وتتفحص لوحدها!", "#34d399");

    autoTimer = setInterval(async () => {
      if (!autoMode || isInspecting || !stream) return;
      const v = document.getElementById("ps-ai-video");
      if (!v || !v.videoWidth) return;
      const now = Date.now();
      if (now - lastAutoScanAt < 5000) return;

      const cur = sampleCenterGray(v);
      const diff = prevSample ? frameDiffMean(cur.gray, prevSample.gray) : 99;
      prevSample = cur;

      // Box detected when center has clear texture/edges (above blank background) AND held steady
      const hasBox = cur.edgeEnergy >= Math.max(6.5, (baselineEnergy || 0) * 1.18);
      if (hasBox && diff < 6.0) {
        stableTicks += 1;
        if (stableTicks >= 3) {
          stableTicks = 0;
          lastAutoScanAt = Date.now();
          sideBlob = null;
          const ok = captureFrame("top");
          if (ok) await runAiInspection();
        }
      } else {
        stableTicks = 0;
        if (!hasBox && diff < 3.0) {
          baselineEnergy = cur.edgeEnergy;
        }
      }
    }, 350);
  }

  async function waitForVideoReady(video, timeoutMs) {
    if (video.readyState >= 2 && video.videoWidth > 0 && video.videoHeight > 0) return true;
    return await new Promise((resolve) => {
      let done = false;
      const finish = (ok) => {
        if (done) return;
        done = true;
        video.removeEventListener("loadedmetadata", onReady);
        video.removeEventListener("loadeddata", onReady);
        video.removeEventListener("playing", onReady);
        clearInterval(poll);
        clearTimeout(timer);
        resolve(ok);
      };
      const onReady = () => {
        if (video.videoWidth > 0 && video.videoHeight > 0) finish(true);
      };
      video.addEventListener("loadedmetadata", onReady);
      video.addEventListener("loadeddata", onReady);
      video.addEventListener("playing", onReady);
      const poll = setInterval(onReady, 120);
      const timer = setTimeout(() => finish(video.videoWidth > 0), timeoutMs || 4000);
    });
  }

  async function startCamera() {
    stopCamera();
    setCaptureButtonsEnabled(false);
    const sel = document.getElementById("ps-ai-cam-select");
    const deviceId = sel ? sel.value : "";
    const hint = document.getElementById("ps-ai-cam-hint");
    hint.textContent = "⏳ جاري تشغيل الكاميرا...";
    setStatus("⏳ جاري فتح الكاميرا...", "#38bdf8");

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setStatus("❌ المتصفح لا يدعم فتح الكاميرا هنا — يمكنك استخدام تاب «رفع صور من الجهاز».", "#f87171");
      hint.textContent = "استخدم تاب رفع الصور";
      return;
    }

    // Give Windows MediaFoundation 300ms to release any previous camera handle cleanly
    await new Promise((r) => setTimeout(r, 300));

    // Try native camera resolution first (avoids 1280x720 rejection/lock on 480p USB2.0 webcams)
    const attempts = [];
    if (deviceId) {
      attempts.push({ video: { deviceId: { exact: deviceId } }, audio: false });
      attempts.push({ video: { deviceId: { ideal: deviceId } }, audio: false });
    }
    attempts.push({ video: true, audio: false });

    let lastErr = null;
    for (let i = 0; i < attempts.length; i++) {
      try {
        stream = await navigator.mediaDevices.getUserMedia(attempts[i]);
        break;
      } catch (err) {
        lastErr = err;
        await new Promise((r) => setTimeout(r, 350));
      }
    }

    if (!stream) {
      const errText = lastErr && lastErr.message ? lastErr.message : String(lastErr || "Unknown error");
      const inUseHint = /in use|notreadable/i.test(errText)
        ? " — ويندوز راجع خطأ تعريف/بورت (0xC00D3704) على الكاميرا الخارجية USB2.0! الحل: افصل سلك الـ USB بتاع الكاميرا ووصّله في بورت USB تاني على اللابتوب مباشرة (بدون Hub) واضغط «تشغيل الكاميرا»."
        : " — تأكد من توصيل الكاميرا ومنح الإذن للمتصفح.";
      setStatus("❌ تعذر فتح الكاميرا: " + errText + inUseHint, "#f87171");
      hint.textContent = "افصل الكاميرا ووصّلها في بورت USB تاني ثم اضغط تشغيل الكاميرا";
      return;
    }

    try {
      const video = document.getElementById("ps-ai-video");
      video.srcObject = stream;
      try {
        await video.play();
      } catch {
        // autoplay may already start via attribute
      }
      const ready = await waitForVideoReady(video, 4500);
      if (!ready) {
        setStatus("⚠️ الكاميرا اتفتحت لكن الفيديو لم يرسل فريمات بعد — جرب اختيار كاميرا أخرى أو اضغط تشغيل الكاميرا مرة أخرى.", "#fbbf24");
        hint.textContent = "في انتظار إشارة الفيديو...";
        return;
      }
      setCaptureButtonsEnabled(true);
      hint.textContent = `🟢 الكاميرا جاهزة (${video.videoWidth}×${video.videoHeight}) — اضغط التقاط أو مفتاح SPACE`;
      setStatus("✅ الكاميرا شغالة — اضغط «1) التقاط وش العلبة» أو «⚡ التقط وافحص فوراً»", "#34d399");
      await refreshCameraList(true);
    } catch (err) {
      setStatus("❌ خطأ أثناء عرض الفيديو: " + (err && err.message ? err.message : err), "#f87171");
    }
  }

  function stopCamera() {
    stopAutoMode();
    if (stream) {
      stream.getTracks().forEach((t) => t.stop());
      stream = null;
    }
    const video = document.getElementById("ps-ai-video");
    if (video) video.srcObject = null;
    setCaptureButtonsEnabled(false);
  }

  function captureFrame(which) {
    const video = document.getElementById("ps-ai-video");
    if (!video || !stream) {
      setStatus("⚠️ شغّل الكاميرا الأول قبل الالتقاط!", "#fbbf24");
      return false;
    }
    const w = video.videoWidth || 0;
    const h = video.videoHeight || 0;
    if (w < 16 || h < 16) {
      setStatus("⚠️ الكاميرا لسه بتحمّل الصورة، استنى ثانية وجرب تاني.", "#fbbf24");
      return false;
    }
    try {
      const canvas = document.createElement("canvas");
      canvas.width = w;
      canvas.height = h;
      const ctx = canvas.getContext("2d");
      ctx.drawImage(video, 0, 0, w, h);
      const dataUrl = canvas.toDataURL("image/jpeg", 0.92);
      if (!dataUrl || dataUrl.length < 100) {
        setStatus("❌ فشل التقاط الفريم من الكاميرا — جرب مرة أخرى.", "#f87171");
        return false;
      }
      const blob = dataUrlToBlob(dataUrl);
      setCapturedBlob(which, blob);
      triggerShutterFlash();
      if (which === "top") {
        setStatus(`✅ تم التقاط وش العلبة (${w}×${h}) — التقط جنب التاريخ أو اضغط «فحص وتسجيل بالـ AI الآن»`, "#34d399");
      } else {
        setStatus(`✅ تم التقاط جنب التاريخ (${w}×${h}) — اضغط «🚀 فحص وتسجيل بالـ AI الآن»`, "#34d399");
      }
      return true;
    } catch (err) {
      setStatus("❌ خطأ أثناء الالتقاط: " + (err && err.message ? err.message : err), "#f87171");
      return false;
    }
  }

  async function loadEngineStatus() {
    const metaEl = document.getElementById("ps-ai-engine-meta");
    const token = getToken();
    if (!token) return;
    try {
      const resp = await fetch("/api/v1/ai/status", {
        headers: { Authorization: "Bearer " + token },
      });
      if (!resp.ok) throw new Error("HTTP " + resp.status);
      const data = await resp.json();
      metaEl.style.color = data.ready ? "#34d399" : "#fbbf24";
      metaEl.textContent = data.ready
        ? "✅ المحرك جاهز: EfficientNet-B0 ONNX + RapidOCR (عربي/إنجليزي) + OpenCV Glare/Deskew/Scharr + قاعدة أمان 70%"
        : "⚠️ ملف الموديل drug_classifier.onnx غير موجود في مجلد artifacts/";
    } catch {
      metaEl.textContent = "جاهز لاستقبال الفحص الحي عبر /api/v1/ai/inspect-upload";
    }
  }

  async function runAiInspection() {
    const token = getToken();
    const resBox = document.getElementById("ps-ai-result-box");
    if (!token) {
      setStatus("⚠️ يرجى تسجيل الدخول في الداشبورد أولاً.", "#f87171");
      return;
    }
    if (!topBlob) {
      setStatus("⚠️ التقط صورة وش العلبة أولاً!", "#fbbf24");
      return;
    }

    isInspecting = true;
    const runBtn = document.getElementById("ps-ai-run");
    runBtn.disabled = true;
    document.getElementById("ps-ai-quick-scan").disabled = true;
    setStatus("⏳ جاري تشغيل OpenCV + ONNX + RapidOCR (أول مرة ممكن تاخد ~8 ثواني لتحميل الموديلات وبعدها ثانية واحدة)...", "#38bdf8");
    resBox.style.display = "none";

    try {
      const fd = new FormData();
      fd.append("top_image", topBlob, "top.jpg");
      if (sideBlob) fd.append("side_image", sideBlob, "side.jpg");
      fd.append("allow_batch_fallback", document.getElementById("ps-ai-fallback-chk").checked ? "true" : "false");

      const resp = await fetch("/api/v1/ai/inspect-upload", {
        method: "POST",
        headers: { Authorization: "Bearer " + token },
        body: fd,
      });
      const data = await resp.json();
      if (!resp.ok) {
        throw new Error((data && (data.detail || (data.error && data.error.message))) || ("HTTP " + resp.status));
      }

      const d = data.ai_details;
      const insp = data.inspection;
      const status = d.expiry.status;
      const badgeCls = status === "VALID" ? "valid" : status === "EXPIRED" ? "expired" : "review";
      const badgeText =
        status === "VALID"
          ? "✅ سليم — مسار الشمال (LEFT)"
          : status === "EXPIRED"
          ? "⛔ منتهي الصلاحية — مسار اليمين (RIGHT)"
          : "⚠️ مراجعة يدوية (< 70%) — مسار اليمين (RIGHT)";

      const extraAlerts = [];
      if (d.expiry.is_near_expiry) extraAlerts.push("⚠️ تنبيه: قرب انتهاء الصلاحية");
      if (d.expiry.is_recalled_batch) extraAlerts.push("🚨 تحذير: تشغيلة مسحوبة من السوق (RECALLED)");

      resBox.innerHTML = `
        <div class="ps-ai-row">
          <div>
            <div style="font-size:18px;font-weight:800;">💊 اسم الدواء: ${d.drug.english_name}${d.drug.arabic_name && d.drug.arabic_name !== d.drug.english_name ? " — " + d.drug.arabic_name : ""}</div>
            <div style="font-size:13px;color:#38bdf8;margin-top:3px;">🧪 المادة الفعالة: <strong>${d.drug.active_ingredient}</strong></div>
            <div style="font-size:12px;color:#cbd5e1;margin-top:2px;">📦 النوع والتركيز: <strong>${d.drug.category}</strong> <span style="color:#64748b;">(${d.drug.recognition_method})</span></div>
          </div>
          <span class="ps-ai-badge ${badgeCls}">${badgeText}</span>
        </div>
        ${extraAlerts.length ? `<div style="margin-top:8px;color:#fbbf24;font-weight:700;font-size:12px;">${extraAlerts.join(" | ")}</div>` : ""}
        <div class="ps-ai-kv">
          <div class="ps-ai-kv-box"><span>تاريخ الصلاحية (EXP)</span><strong>${d.expiry.expiry_date || "غير مقروء"}</strong></div>
          <div class="ps-ai-kv-box"><span>تاريخ الإنتاج (MFG)</span><strong>${d.expiry.mfg_date || "—"}</strong></div>
          <div class="ps-ai-kv-box"><span>الأيام المتبقية</span><strong>${d.expiry.days_remaining ?? "—"}</strong></div>
          <div class="ps-ai-kv-box"><span>ثقة الـ OCR</span><strong>${(d.expiry.ocr_confidence * 100).toFixed(1)}%</strong></div>
          <div class="ps-ai-kv-box"><span>ثقة التصنيف</span><strong>${(d.drug.confidence * 100).toFixed(1)}%</strong></div>
          <div class="ps-ai-kv-box"><span>رقم التشغيلة (Batch)</span><strong>${d.expiry.batch_number || "—"}</strong></div>
          <div class="ps-ai-kv-box"><span>السعر المقروء</span><strong>${d.expiry.price_egp ? d.expiry.price_egp + " ج.م" : "—"}</strong></div>
          <div class="ps-ai-kv-box"><span>زمن المعالجة</span><strong>${d.telemetry.ai_latency_ms.toFixed(0)} ms</strong></div>
        </div>
        <div class="ps-ai-row" style="margin-top:10px;">
          <div style="font-size:12px;color:#34d399;">
            ✔ تم التسجيل تلقائياً في قاعدة البيانات وتحديث الداشبورد لايف (UID: ${insp.inspection_uid})
          </div>
          ${!d.drug.is_known_catalog_drug ? `<button type="button" id="ps-ai-enroll-btn" class="ps-ai-btn amber">⭐ تسجيل "${d.drug.english_name}" في الكتالوج (بدون إعادة تدريب)</button>` : ""}
        </div>
      `;
      resBox.style.display = "block";
      const enrollBtn = document.getElementById("ps-ai-enroll-btn");
      if (enrollBtn) {
        enrollBtn.onclick = async () => {
          enrollBtn.disabled = true;
          enrollBtn.textContent = "⏳ جاري التسجيل...";
          try {
            const efd = new FormData();
            efd.append("top_image", topBlob, "top.jpg");
            efd.append("english_name", d.drug.english_name || "");
            efd.append("arabic_name", d.drug.arabic_name || d.drug.english_name || "");
            const er = await fetch("/api/v1/ai/enroll-prototype", {
              method: "POST",
              headers: { Authorization: "Bearer " + token },
              body: efd,
            });
            const ed = await er.json();
            if (!er.ok) throw new Error(ed.detail || ("HTTP " + er.status));
            enrollBtn.textContent = `✅ تم حفظ "${ed.english_name}" في الكتالوج!`;
            enrollBtn.className = "ps-ai-btn emerald";
          } catch (e) {
            enrollBtn.disabled = false;
            enrollBtn.textContent = "❌ فشل الحفظ — حاول تاني";
          }
        };
      }
      resBox.scrollIntoView({ behavior: "smooth", block: "nearest" });
      setStatus("✅ تم الفحص والتسجيل بنجاح في الداشبورد!", "#34d399");
    } catch (err) {
      setStatus("❌ فشل الفحص: " + (err && err.message ? err.message : err), "#f87171");
    } finally {
      isInspecting = false;
      runBtn.disabled = !topBlob;
      if (stream) document.getElementById("ps-ai-quick-scan").disabled = false;
    }
  }

  function openModal() {
    document.getElementById("ps-ai-backdrop").style.display = "flex";
    loadEngineStatus();
    refreshCameraList(false).then(() => {
      if (activeTab === "camera" && !stream) {
        startCamera();
      }
    });
  }

  function closeModal() {
    stopCamera();
    document.getElementById("ps-ai-backdrop").style.display = "none";
  }

  function syncFabVisibility() {
    const fab = document.getElementById("ps-ai-fab");
    if (!fab) return;
    fab.style.display = getToken() ? "inline-flex" : "none";
  }

  function init() {
    injectStyles();
    buildUI();
    syncFabVisibility();
    setInterval(syncFabVisibility, 1200);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
