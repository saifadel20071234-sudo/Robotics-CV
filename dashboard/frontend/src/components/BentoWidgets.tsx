import {
  Building2,
  Calendar,
  CheckCircle2,
  FlaskConical,
  Layers,
  PackageCheck,
  ShieldAlert,
  Thermometer,
  X,
} from "lucide-react";
import type { Inspection } from "../types";
import { DecisionBadge, formatTime } from "./StatusBadges";

/** Smooth SVG Sparkline for KPI cards */
export function MiniSparkline({
  values,
  color,
  id,
}: {
  values: number[];
  color: string;
  id: string;
}) {
  const pts = values.length >= 2 ? values : [80, 86, 82, 91, 94];
  const min = Math.min(...pts);
  const max = Math.max(...pts);
  const span = Math.max(1, max - min);
  const w = 120;
  const h = 34;

  const coords = pts.map((v, idx) => {
    const x = (idx / (pts.length - 1)) * w;
    const y = h - 4 - ((v - min) / span) * (h - 8);
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  });
  const linePath = `M ${coords.join(" L ")}`;
  const areaPath = `${linePath} L ${w},${h} L 0,${h} Z`;

  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="h-8 w-full overflow-visible" aria-hidden="true">
      <defs>
        <linearGradient id={`spark-${id}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={color} stopOpacity="0.28" />
          <stop offset="100%" stopColor={color} stopOpacity="0" />
        </linearGradient>
      </defs>
      <path d={areaPath} fill={`url(#spark-${id})`} />
      <path d={linePath} fill="none" stroke={color} strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

/** Radial Arc Gauge for OCR Confidence vs Pharmaceutical Fail-Safe Threshold */
export function ConfidenceArcGauge({
  value,
  threshold,
}: {
  value: number;
  threshold: number;
}) {
  const clamped = Math.max(0, Math.min(100, value));
  const r = 42;
  const c = 2 * Math.PI * r;
  const arcLen = c * 0.75;
  const filled = (clamped / 100) * arcLen;
  const isPass = clamped > threshold;
  const color = isPass ? "#10b981" : "#f59e0b";

  return (
    <div className="relative flex h-28 w-28 shrink-0 items-center justify-center">
      <svg viewBox="0 0 100 100" className="h-full w-full -rotate-[225deg]">
        <circle
          cx="50"
          cy="50"
          r={r}
          fill="none"
          className="stroke-teal-900/10 dark:stroke-slate-800"
          strokeWidth="8"
          strokeLinecap="round"
          strokeDasharray={`${arcLen} ${c}`}
        />
        <circle
          cx="50"
          cy="50"
          r={r}
          fill="none"
          stroke={color}
          strokeWidth="8"
          strokeLinecap="round"
          strokeDasharray={`${filled} ${c}`}
          style={{ transition: "stroke-dasharray 0.55s cubic-bezier(0.22, 1, 0.36, 1)" }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center pt-1">
        <span
          className={`num-tabular text-lg font-extrabold ${
            isPass ? "text-emerald-600 dark:text-emerald-400" : "text-amber-600 dark:text-amber-400"
          }`}
        >
          {clamped.toFixed(1)}%
        </span>
        <span className="text-[10px] font-semibold text-slate-500 dark:text-slate-400">
          حد {threshold.toFixed(0)}%
        </span>
      </div>
    </div>
  );
}

/** Animated Medical ECG Pulse SVG indicator */
export function MedicalPulseWave({ active = true }: { active?: boolean }) {
  return (
    <svg viewBox="0 0 120 28" className="h-6 w-24 shrink-0" aria-hidden="true">
      <path
        d="M 2 16 L 26 16 L 34 6 L 44 25 L 54 3 L 64 21 L 72 16 L 118 16"
        fill="none"
        stroke="currentColor"
        strokeWidth="2.2"
        strokeLinecap="round"
        strokeLinejoin="round"
        className={active ? "animate-ecg-trace" : ""}
      />
    </svg>
  );
}

/** Decorative Floating Medical Capsule & Cross Illustration */
export function MedicalCapsuleAccent() {
  return (
    <svg
      viewBox="0 0 120 120"
      className="animate-float-slow pointer-events-none h-24 w-24 opacity-25"
      aria-hidden="true"
    >
      <rect x="48" y="18" width="24" height="84" rx="12" fill="white" fillOpacity="0.45" />
      <rect x="18" y="48" width="84" height="24" rx="12" fill="white" fillOpacity="0.45" />
      <circle cx="60" cy="60" r="50" fill="none" stroke="white" strokeWidth="1.5" strokeDasharray="6 6" />
    </svg>
  );
}

/** Dynamic SVG Barcode Sticker Preview for Manual Pharmacy Coding */
export function PharmacyBarcodeLabel({
  sku,
  medicineName,
  batchCode,
  expiryDate,
}: {
  sku: string;
  medicineName: string;
  batchCode: string;
  expiryDate: string;
}) {
  const seed = `${sku}-${batchCode}`;
  const bars: Array<{ x: number; w: number }> = [];
  let cursor = 10;
  for (let i = 0; i < 38; i++) {
    const ch = seed.charCodeAt(i % seed.length) + i * 7;
    const width = (ch % 3) + 1;
    const gap = (ch % 2) + 2;
    if (cursor + width < 210) {
      bars.push({ x: cursor, w: width });
      cursor += width + gap;
    }
  }

  return (
    <div className="rounded-2xl border border-teal-500/30 bg-white p-4 text-slate-900 shadow-sm">
      <div className="flex items-center justify-between border-b border-slate-200 pb-2">
        <div>
          <p className="text-xs font-extrabold text-teal-800">PharmaSort Rx Label</p>
          <p className="text-sm font-bold text-slate-900">{medicineName || "اسم الدواء"}</p>
        </div>
        <span className="rounded-md bg-teal-50 px-2 py-0.5 text-[10px] font-bold text-teal-700">
          مُكوّد صيدلياً
        </span>
      </div>

      <div className="my-2.5 flex justify-center">
        <svg viewBox="0 0 220 44" className="h-12 w-full max-w-[240px]" role="img" aria-label={`باركود ${sku}`}>
          {bars.map((b, i) => (
            <rect key={i} x={b.x} y={4} width={b.w} height={36} fill="#0f172a" />
          ))}
        </svg>
      </div>

      <div
        dir="ltr"
        className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1 border-t border-slate-100 pt-2 text-[11px] font-semibold text-slate-700"
      >
        <span className="code-id">{sku}</span>
        <span className="code-id">LOT: {batchCode || "—"}</span>
        <span className="num-tabular text-teal-700">EXP: {expiryDate || "—"}</span>
      </div>
    </div>
  );
}

/** Live Activity Ticker for the last 5 inspected boxes */
export function LiveActivityTicker({
  items,
  onSelectReview,
}: {
  items: Inspection[];
  onSelectReview: () => void;
}) {
  return (
    <div className="panel-surface rounded-2xl p-4 sm:p-5">
      <div className="mb-3 flex items-center justify-between">
        <div>
          <h2 className="text-sm font-bold text-slate-900 dark:text-white">
            سجل العمليات اللحظي (آخر 5 علب)
          </h2>
          <p className="text-[11px] text-slate-500 dark:text-slate-400">
            تدفق حي لنتائج الفرز والتحقق الدوائي
          </p>
        </div>
        <button
          type="button"
          onClick={onSelectReview}
          className="text-xs font-bold text-teal-700 hover:underline dark:text-teal-300"
        >
          مراجعة المعلق ←
        </button>
      </div>

      {items.length === 0 ? (
        <p className="py-4 text-center text-xs text-slate-500">لا توجد عمليات حديثة</p>
      ) : (
        <div className="space-y-2">
          {items.map((item, idx) => (
            <div
              key={item.id}
              className={`panel-subtle flex items-center justify-between gap-2 rounded-xl px-3 py-2 text-xs transition ${
                idx === 0 ? "ring-1 ring-teal-500/40" : ""
              }`}
            >
              <div className="flex min-w-0 items-center gap-2.5">
                <span
                  className={`h-2 w-2 shrink-0 rounded-full ${
                    item.decision === "VALID"
                      ? "bg-emerald-500"
                      : item.decision === "EXPIRED"
                        ? "bg-rose-500"
                        : "bg-amber-500"
                  }`}
                />
                <div className="min-w-0">
                  <p className="truncate font-bold text-slate-900 dark:text-white">{item.detected_name}</p>
                  <p className="text-[10px] text-slate-500 dark:text-slate-400">
                    <span className="num-tabular">{item.parsed_expiry_date || "غير مقروء"}</span> •{" "}
                    <span className="num-tabular">{formatTime(item.created_at)}</span>
                  </p>
                </div>
              </div>
              <div className="flex shrink-0 items-center gap-2">
                <span className="num-tabular text-[11px] font-bold text-slate-600 dark:text-slate-300">
                  {item.ocr_confidence.toFixed(0)}%
                </span>
                <DecisionBadge decision={item.decision} />
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

/** Authentic 4 / LOOP Transparent Team Logo — seamless over Cobalt & Glass surfaces */
export function FourLoopLogo({
  variant = "hero",
  animated = true,
}: {
  variant?: "hero" | "compact";
  animated?: boolean;
}) {
  const isCompact = variant === "compact";
  if (isCompact) {
    return (
      <div
        dir="ltr"
        className="inline-flex items-center justify-center rounded-xl bg-gradient-to-br from-[#071127] via-[#0d2149] to-[#1d4ed8] px-2.5 py-1.5 shadow-md shadow-blue-900/25 ring-1 ring-white/15"
      >
        <img
          src="./four-loop-logo.png"
          alt="4 / LOOP Team Logo"
          className="h-7 w-auto object-contain drop-shadow-[0_2px_8px_rgba(56,189,248,0.35)]"
        />
      </div>
    );
  }

  return (
    <div dir="ltr" className="relative inline-flex items-center justify-center py-1">
      {animated && (
        <span
          aria-hidden="true"
          className="pointer-events-none absolute -inset-3 rounded-full bg-gradient-to-r from-blue-600/25 via-sky-400/15 to-orange-500/25 blur-xl"
        />
      )}
      <img
        src="./four-loop-logo.png"
        alt="4 / LOOP Team Logo"
        className="relative h-20 w-auto object-contain drop-shadow-[0_10px_24px_rgba(37,99,235,0.45)] transition-transform duration-500 hover:scale-105 sm:h-24"
      />
    </div>
  );
}

/** Real-Time Split Panel: High-Contrast Crisp White Cards for VALID vs EXPIRED */
export function ClassifiedSplitPanel({
  validItems,
  expiredItems,
  onInspectItem,
  onOpenPharmacy,
}: {
  validItems: Inspection[];
  expiredItems: Inspection[];
  onInspectItem: (item: Inspection) => void;
  onOpenPharmacy: () => void;
}) {
  return (
    <section className="grid gap-5 lg:grid-cols-2">
      {/* Column 1: VALID -> Auto-added to Pharmacy Dispensable Stock */}
      <div className="panel-surface rounded-3xl border-t-4 border-t-emerald-600 p-4 sm:p-5">
        <div className="mb-3.5 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2.5">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-600 text-white shadow-sm shadow-emerald-600/25">
              <PackageCheck className="h-5 w-5" />
            </span>
            <div>
              <h2 className="text-sm font-bold text-slate-900 dark:text-white">
                أدوية سليمة — مُضافة تلقائياً لصرف الصيدلية
              </h2>
              <p className="text-[11px] font-medium text-slate-500 dark:text-slate-400">
                تُدرج فوراً في رف الصرف (FEFO) بكامل بيانات الدواء
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onOpenPharmacy}
            className="rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-[11px] font-bold text-slate-800 shadow-sm transition hover:border-blue-500 hover:text-blue-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
          >
            فتح المخزون والصرف ←
          </button>
        </div>

        {validItems.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-slate-300 p-6 text-center text-xs text-slate-500 dark:border-slate-700">
            بانتظار فرز أول دواء سليم...
          </div>
        ) : (
          <div className="space-y-2.5">
            {validItems.slice(0, 5).map((item, idx) => (
              <button
                key={item.id}
                type="button"
                onClick={() => onInspectItem(item)}
                className={`panel-subtle w-full rounded-2xl p-3 text-right transition hover:-translate-y-0.5 hover:border-blue-500/45 ${
                  idx === 0 ? "ring-1 ring-emerald-500/50" : ""
                }`}
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-extrabold text-slate-900 dark:text-white">
                        {item.detected_name}
                      </span>
                      <span className="rounded-full bg-emerald-600 px-2.5 py-0.5 text-[10px] font-bold text-white">
                        سليم • أُضيف للرف
                      </span>
                    </div>
                    <p className="mt-1 truncate text-[11px] text-slate-600 dark:text-slate-300">
                      <span className="font-bold text-blue-700 dark:text-sky-300">
                        {item.generic_name || "—"}
                      </span>
                      {item.dosage_form ? ` • ${item.dosage_form}` : ""}
                      {item.manufacturer ? ` • ${item.manufacturer}` : ""}
                    </p>
                  </div>
                  <div className="shrink-0 text-left">
                    <p className="num-tabular text-xs font-extrabold text-slate-900 dark:text-white">
                      {item.parsed_expiry_date || "—"}
                    </p>
                    <p className="num-tabular text-[10px] font-semibold text-blue-600 dark:text-sky-300">
                      ثقة {item.ocr_confidence.toFixed(1)}%
                    </p>
                  </div>
                </div>

                <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 border-t border-slate-200/80 pt-2 text-[10px] text-slate-500 dark:border-slate-800 dark:text-slate-400">
                  <span>
                    تشغيلة: <strong className="code-id text-slate-800 dark:text-slate-200">{item.batch_code || "—"}</strong>
                  </span>
                  <span>
                    المورد: <strong className="text-slate-800 dark:text-slate-200">{item.supplier_name}</strong>
                  </span>
                  <span>
                    الحفظ: <strong className="code-id text-slate-800 dark:text-slate-200">{item.storage_temp || "15-25°C"}</strong>
                  </span>
                  <span className="mr-auto font-bold text-blue-700 dark:text-sky-300">
                    عرض البطاقة ←
                  </span>
                </div>
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Column 2: EXPIRED -> Auto-added to Quarantine & Supplier Return */}
      <div className="panel-surface rounded-3xl border-t-4 border-t-rose-600 p-4 sm:p-5">
        <div className="mb-3.5 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2.5">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-rose-600 text-white shadow-sm shadow-rose-600/25">
              <ShieldAlert className="h-5 w-5" />
            </span>
            <div>
              <h2 className="text-sm font-bold text-slate-900 dark:text-white">
                أدوية منتهية الصلاحية — مُضافة تلقائياً لحجر المرتجع
              </h2>
              <p className="text-[11px] font-medium text-slate-500 dark:text-slate-400">
                تُعزل فوراً في مسار اليمين وتُجهز لإذن مرتجع المورد
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onOpenPharmacy}
            className="rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-[11px] font-bold text-slate-800 shadow-sm transition hover:border-rose-500 hover:text-rose-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
          >
            إدارة المرتجع ←
          </button>
        </div>

        {expiredItems.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-slate-300 p-6 text-center text-xs text-slate-500 dark:border-slate-700">
            لا توجد أدوية منتهية مرصودة حالياً
          </div>
        ) : (
          <div className="space-y-2.5">
            {expiredItems.slice(0, 5).map((item, idx) => (
              <button
                key={item.id}
                type="button"
                onClick={() => onInspectItem(item)}
                className={`panel-subtle w-full rounded-2xl p-3 text-right transition hover:-translate-y-0.5 hover:border-rose-500/45 ${
                  idx === 0 ? "ring-1 ring-rose-500/50" : ""
                }`}
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-extrabold text-slate-900 dark:text-white">
                        {item.detected_name}
                      </span>
                      <span className="rounded-full bg-rose-600 px-2.5 py-0.5 text-[10px] font-bold text-white">
                        منتهي • حجر مرتجع
                      </span>
                    </div>
                    <p className="mt-1 truncate text-[11px] text-slate-600 dark:text-slate-300">
                      <span className="font-bold text-blue-700 dark:text-sky-300">
                        {item.generic_name || "—"}
                      </span>
                      {item.dosage_form ? ` • ${item.dosage_form}` : ""}
                      {item.manufacturer ? ` • ${item.manufacturer}` : ""}
                    </p>
                  </div>
                  <div className="shrink-0 text-left">
                    <p className="num-tabular text-xs font-extrabold text-rose-600 dark:text-rose-400">
                      {item.parsed_expiry_date || "غير مقروء"}
                    </p>
                    <p className="num-tabular text-[10px] font-semibold text-slate-500">
                      ثقة {item.ocr_confidence.toFixed(1)}%
                    </p>
                  </div>
                </div>

                <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 border-t border-slate-200/80 pt-2 text-[10px] text-slate-500 dark:border-slate-800 dark:text-slate-400">
                  <span>
                    تشغيلة: <strong className="code-id text-slate-800 dark:text-slate-200">{item.batch_code || "—"}</strong>
                  </span>
                  <span>
                    المورد: <strong className="text-slate-800 dark:text-slate-200">{item.supplier_name}</strong>
                  </span>
                  <span>
                    مسار: <strong className="text-slate-800 dark:text-slate-200">يمين (عزل)</strong>
                  </span>
                  <span className="mr-auto font-bold text-rose-600 dark:text-rose-300">
                    عرض التفاصيل ←
                  </span>
                </div>
              </button>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}

/** Full Medicine Specification & Inspection Card Modal */
export function MedicineDetailModal({
  item,
  onClose,
}: {
  item: Inspection | null;
  onClose: () => void;
}) {
  if (!item) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-md"
      role="dialog"
      aria-modal="true"
      aria-label="بطاقة بيانات الدواء الكاملة"
      onClick={onClose}
    >
      <div
        className="panel-surface animate-card-pop max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-3xl p-5 sm:p-6"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-3 border-b border-teal-900/10 pb-4 dark:border-slate-800">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="text-lg font-extrabold text-slate-900 dark:text-white">
                {item.detected_name}
              </h3>
              <DecisionBadge decision={item.decision} />
            </div>
            <p className="mt-1 text-xs font-semibold text-teal-700 dark:text-teal-300">
              {item.generic_name || "مادة فعالة غير مسجلة"}
              {item.dosage_form ? ` • ${item.dosage_form}` : ""}
            </p>
            <p className="code-id mt-0.5 text-[11px] text-slate-500">{item.inspection_uid}</p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="إغلاق البطاقة"
            className="rounded-xl border border-slate-300/60 p-2 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Full Medicine Metadata Grid */}
        <div className="mt-4 grid grid-cols-2 gap-3 text-xs sm:grid-cols-3">
          <div className="panel-subtle rounded-2xl p-3">
            <p className="flex items-center gap-1 text-[11px] text-slate-500 dark:text-slate-400">
              <FlaskConical className="h-3.5 w-3.5 text-teal-600" /> المادة الفعالة
            </p>
            <p className="mt-1 font-bold text-slate-900 dark:text-white">
              {item.generic_name || "—"}
            </p>
          </div>

          <div className="panel-subtle rounded-2xl p-3">
            <p className="flex items-center gap-1 text-[11px] text-slate-500 dark:text-slate-400">
              <Building2 className="h-3.5 w-3.5 text-sky-600" /> الشركة المصنعة
            </p>
            <p className="mt-1 font-bold text-slate-900 dark:text-white">
              {item.manufacturer || "—"}
            </p>
          </div>

          <div className="panel-subtle rounded-2xl p-3">
            <p className="flex items-center gap-1 text-[11px] text-slate-500 dark:text-slate-400">
              <Layers className="h-3.5 w-3.5 text-indigo-600" /> الشكل الصيدلي
            </p>
            <p className="mt-1 font-bold text-slate-900 dark:text-white">
              {item.dosage_form || "—"}
            </p>
          </div>

          <div className="panel-subtle rounded-2xl p-3">
            <p className="flex items-center gap-1 text-[11px] text-slate-500 dark:text-slate-400">
              <Calendar className="h-3.5 w-3.5 text-emerald-600" /> تاريخ الصلاحية
            </p>
            <p
              className={`num-tabular mt-1 font-extrabold ${
                item.decision === "EXPIRED"
                  ? "text-rose-600 dark:text-rose-400"
                  : "text-emerald-700 dark:text-emerald-400"
              }`}
            >
              {item.parsed_expiry_date || "غير مقروء"}
            </p>
          </div>

          <div className="panel-subtle rounded-2xl p-3">
            <p className="flex items-center gap-1 text-[11px] text-slate-500 dark:text-slate-400">
              <Thermometer className="h-3.5 w-3.5 text-amber-600" /> درجة الحفظ
            </p>
            <p className="code-id mt-1 font-bold text-slate-900 dark:text-white">
              {item.storage_temp || "15-25°C"}
            </p>
          </div>

          <div className="panel-subtle rounded-2xl p-3">
            <p className="flex items-center gap-1 text-[11px] text-slate-500 dark:text-slate-400">
              <CheckCircle2 className="h-3.5 w-3.5 text-teal-600" /> التشغيلة والمورد
            </p>
            <p className="code-id mt-1 font-bold text-slate-900 dark:text-white">
              {item.batch_code || "—"}
            </p>
            <p className="text-[10px] text-slate-500">{item.supplier_name}</p>
          </div>
        </div>

        {/* Technical Inspection Details */}
        <div className="panel-subtle mt-4 grid grid-cols-2 gap-2.5 rounded-2xl p-3.5 text-xs sm:grid-cols-4">
          <div>
            <p className="text-[10px] text-slate-500">ثقة OCR</p>
            <p className="num-tabular font-bold text-teal-700 dark:text-teal-300">
              {item.ocr_confidence.toFixed(1)}%
            </p>
          </div>
          <div>
            <p className="text-[10px] text-slate-500">نوع الطباعة</p>
            <p className="code-id font-bold text-slate-800 dark:text-slate-200">{item.print_type}</p>
          </div>
          <div>
            <p className="text-[10px] text-slate-500">مسار الفرز</p>
            <p className="font-bold text-slate-800 dark:text-slate-200">
              {item.sort_lane === "LEFT" ? "اليسار (سليم للصيدلية)" : "اليمين (عزل / مرتجع)"}
            </p>
          </div>
          <div>
            <p className="text-[10px] text-slate-500">وقت الفرز</p>
            <p className="num-tabular font-bold text-slate-800 dark:text-slate-200">
              {formatTime(item.created_at)}
            </p>
          </div>
        </div>

        {item.aliases && item.aliases.length > 0 && (
          <div className="mt-3 flex flex-wrap items-center gap-1.5 text-[11px]">
            <span className="font-semibold text-slate-500">الأسماء البديلة المسجلة:</span>
            {item.aliases.map((alias) => (
              <span
                key={alias}
                className="rounded-lg bg-teal-500/10 px-2 py-0.5 font-medium text-teal-800 dark:text-teal-200"
              >
                {alias}
              </span>
            ))}
          </div>
        )}

        {(item.top_image_url || item.side_image_url) && (
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            {item.top_image_url && (
              <div className="rounded-2xl border border-slate-200 bg-slate-50 p-2 dark:border-slate-800 dark:bg-slate-950">
                <p className="mb-1 text-[10px] text-slate-500">الكاميرا العلوية ({item.best_angle_deg}°)</p>
                <img
                  src={item.top_image_url}
                  alt="الكاميرا العلوية"
                  className="h-32 w-full rounded-lg bg-slate-100 object-contain dark:bg-slate-900"
                />
              </div>
            )}
            {item.side_image_url && (
              <div className="rounded-2xl border border-slate-200 bg-slate-50 p-2 dark:border-slate-800 dark:bg-slate-950">
                <p className="mb-1 text-[10px] text-slate-500">الكاميرا الجانبية (الصلاحية)</p>
                <img
                  src={item.side_image_url}
                  alt="الكاميرا الجانبية"
                  className="h-32 w-full rounded-lg bg-slate-100 object-contain dark:bg-slate-900"
                />
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
