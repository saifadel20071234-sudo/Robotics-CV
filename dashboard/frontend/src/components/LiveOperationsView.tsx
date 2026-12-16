import { useState } from "react";
import {
  AlertTriangle,
  Box,
  Camera,
  CheckCircle2,
  Clock,
  Expand,
  Gauge,
  Sparkles,
  Timer,
  TrendingUp,
  X,
} from "lucide-react";
import { useAnimatedNumber } from "../lib/useAnimatedNumber";
import type { Inspection, OperationalStage, StationTelemetry } from "../types";
import {
  ClassifiedSplitPanel,
  ConfidenceArcGauge,
  LiveActivityTicker,
  MedicalCapsuleAccent,
  MedicalPulseWave,
  MedicineDetailModal,
  MiniSparkline,
} from "./BentoWidgets";
import { ScadaSchematic } from "./ScadaSchematic";
import { DecisionBadge, MachineStatusBadge, formatTime } from "./StatusBadges";

const STAGES: Array<{ key: OperationalStage; label: string; sub: string }> = [
  { key: "INFEED", label: "اكتشاف العلبة", sub: "التراسونيك (<14سم) + دفع" },
  { key: "INSPECT_360", label: "تصوير الزوايا", sub: "منصة 360° (صورة بصورة)" },
  { key: "AI_OCR", label: "قراءة البيانات", sub: "ONNX + RapidOCR" },
  { key: "SORT_DECISION", label: "قرار الفرز", sub: "سيرفو يمين / يسار" },
];

export function LiveOperationsView({
  telemetry,
  isDark,
  onOpenReview,
  onOpenPharmacy,
}: {
  telemetry: StationTelemetry;
  isDark: boolean;
  onOpenReview: () => void;
  onOpenPharmacy: () => void;
}) {
  const [zoomImg, setZoomImg] = useState<{ title: string; url: string } | null>(null);
  const [selectedMed, setSelectedMed] = useState<Inspection | null>(null);
  const { machine_status, stage, last_inspection, hardware, counters } = telemetry;

  const animFinished = Math.round(useAnimatedNumber(telemetry.boxes_finished));
  const animRate = Math.round(useAnimatedNumber(telemetry.throughput_per_hour));
  const animPending = Math.round(useAnimatedNumber(counters.pending_review));
  const animCycle = useAnimatedNumber(counters.avg_cycle_ms / 1000);
  const animOee = useAnimatedNumber(telemetry.oee_percent ?? 0);

  const total = counters.total || 1;
  const passRate = ((counters.valid / total) * 100).toFixed(1);
  const conf = last_inspection?.ocr_confidence ?? 0;
  const threshold = telemetry.confidence_threshold;
  const scanningNow = stage === "INSPECT_360" || stage === "AI_OCR";
  const topMeds = telemetry.top_medicines ?? [];
  const maxMedCount = Math.max(1, ...topMeds.map((m) => m.count));

  return (
    <div className="animate-fade-up space-y-5">
      {/* Row 1: Asymmetric Clinical Bento Hero (5 cols) + 4 Sparkline KPIs (7 cols) */}
      <section className="grid gap-4 lg:grid-cols-12">
        {/* Hero Clinical Bento Card */}
        <div className="hero-bento relative flex flex-col justify-between overflow-hidden rounded-3xl p-5 text-white lg:col-span-5">
          <div className="pointer-events-none absolute -top-6 -left-6 opacity-80">
            <MedicalCapsuleAccent />
          </div>

          <div className="relative space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="inline-flex items-center gap-1.5 rounded-full bg-white/15 px-3 py-1 text-[11px] font-bold text-white backdrop-blur">
                  <Sparkles className="h-3.5 w-3.5 text-orange-400" />
                  كفاءة الخط (OEE)
                </span>
                <span className="rounded-full bg-orange-500/20 px-2.5 py-0.5 text-[10px] font-extrabold text-orange-300 ring-1 ring-orange-400/30">
                  4 / LOOP • PharmaSort Rx
                </span>
              </div>
              <div className="flex items-center gap-2 text-sky-300">
                <MedicalPulseWave active={machine_status === "RUNNING"} />
                <MachineStatusBadge status={machine_status} />
              </div>
            </div>

            <div className="flex items-end justify-between gap-4 pt-1">
              <div>
                <p className="num-tabular text-4xl font-extrabold tracking-tight text-white sm:text-5xl">
                  {animOee.toFixed(1)}%
                </p>
                <p className="mt-1 text-xs text-slate-300">
                  نسبة السلامة: <strong className="num-tabular text-sky-300">{passRate}%</strong> • حد الأمان:{" "}
                  <strong className="num-tabular text-orange-300">{threshold.toFixed(0)}%</strong>
                </p>
              </div>
              <div className="rounded-2xl border border-white/15 bg-white/10 px-3.5 py-2 text-left backdrop-blur">
                <p className="text-[10px] text-sky-200">العلبة النشطة الآن</p>
                <p className="mt-0.5 text-xs font-bold text-white">
                  {telemetry.active_box_name || "جاهز للاستقبال"}
                </p>
              </div>
            </div>
          </div>

          {/* Top 3 Medicines Today inside Hero */}
          <div className="relative mt-4 space-y-2 border-t border-white/15 pt-3.5">
            <p className="text-[11px] font-bold text-sky-200">أكثر 3 أدوية تم فرزها:</p>
            {topMeds.length === 0 ? (
              <p className="text-xs text-slate-300">لا توجد بيانات بعد</p>
            ) : (
              <div className="space-y-1.5">
                {topMeds.map((m) => (
                  <div key={m.name} className="flex items-center gap-2 text-xs">
                    <span className="w-28 truncate font-semibold text-white">{m.name}</span>
                    <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-white/15">
                      <div
                        className="h-full rounded-full bg-gradient-to-r from-sky-400 to-orange-400 transition-all duration-500"
                        style={{ width: `${(m.count / maxMedCount) * 100}%` }}
                      />
                    </div>
                    <span className="num-tabular w-8 text-left text-[11px] font-bold text-sky-200">
                      {m.count}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* 4 Sparkline KPI Bento Tiles */}
        <div className="grid grid-cols-2 gap-3.5 lg:col-span-7">
          <div className="panel-surface panel-surface-interactive flex flex-col justify-between rounded-2xl p-4">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-500 dark:text-slate-400">
                العلب المفحوصة
              </span>
              <span className="rounded-xl bg-cyan-500/12 p-2 text-cyan-600 dark:text-cyan-400">
                <Box className="h-4 w-4" />
              </span>
            </div>
            <div className="my-2 flex items-baseline justify-between gap-2">
              <span className="num-tabular text-3xl font-extrabold text-slate-900 dark:text-white">
                {animFinished}
              </span>
              <span className="inline-flex items-center gap-0.5 rounded-full bg-emerald-500/12 px-2 py-0.5 text-[10px] font-bold text-emerald-700 dark:text-emerald-300">
                <TrendingUp className="h-3 w-3" />
                سليم {counters.valid}
              </span>
            </div>
            <MiniSparkline
              id="conf"
              values={telemetry.sparklines?.confidence ?? [90, 92, 95]}
              color="#06b6d4"
            />
          </div>

          <div className="panel-surface panel-surface-interactive flex flex-col justify-between rounded-2xl p-4">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-500 dark:text-slate-400">
                معدل الفرز / ساعة
              </span>
              <span className="rounded-xl bg-emerald-500/12 p-2 text-emerald-600 dark:text-emerald-400">
                <Gauge className="h-4 w-4" />
              </span>
            </div>
            <div className="my-2 flex items-baseline justify-between gap-2">
              <span className="num-tabular text-3xl font-extrabold text-emerald-600 dark:text-emerald-400">
                {animRate}
              </span>
              <span className="text-[11px] font-semibold text-slate-500 dark:text-slate-400">
                علبة / س
              </span>
            </div>
            <MiniSparkline
              id="rate"
              values={telemetry.sparklines?.confidence ?? [84, 88, 94]}
              color="#10b981"
            />
          </div>

          <div className="panel-surface panel-surface-interactive flex flex-col justify-between rounded-2xl p-4">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-500 dark:text-slate-400">
                بانتظار المراجعة
              </span>
              <span className="rounded-xl bg-amber-500/15 p-2 text-amber-600 dark:text-amber-400">
                <AlertTriangle className="h-4 w-4" />
              </span>
            </div>
            <div className="my-2 flex items-baseline justify-between gap-2">
              <span className="num-tabular text-3xl font-extrabold text-amber-600 dark:text-amber-400">
                {animPending}
              </span>
              <button
                type="button"
                onClick={onOpenReview}
                className="text-xs font-bold text-amber-600 underline decoration-amber-500/50 underline-offset-4 hover:opacity-80 dark:text-amber-300"
              >
                فحص الآن
              </button>
            </div>
            <p className="text-[11px] text-slate-500 dark:text-slate-400">
              معزولة في مسار اليمين (أمان صيدلي)
            </p>
          </div>

          <div className="panel-surface panel-surface-interactive flex flex-col justify-between rounded-2xl p-4">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-500 dark:text-slate-400">
                متوسط زمن الدورة
              </span>
              <span className="rounded-xl bg-sky-500/12 p-2 text-sky-600 dark:text-sky-400">
                <Timer className="h-4 w-4" />
              </span>
            </div>
            <div className="my-2 flex items-baseline justify-between gap-2">
              <span className="num-tabular text-3xl font-extrabold text-slate-900 dark:text-white">
                {animCycle.toFixed(2)}
              </span>
              <span className="text-[11px] font-semibold text-slate-500 dark:text-slate-400">
                ثانية / علبة
              </span>
            </div>
            <MiniSparkline
              id="cycle"
              values={telemetry.sparklines?.cycle_sec ?? [2.1, 2.0, 1.9]}
              color="#0ea5e9"
            />
          </div>
        </div>
      </section>

      {/* Row 2: 4-Stage Pipeline Stepper */}
      <section className="panel-surface rounded-2xl p-4 sm:p-5">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2 text-xs">
          <span className="font-bold text-slate-900 dark:text-white">تتبع المرحلة الحالية</span>
          <div className="flex flex-wrap items-center gap-3 text-slate-500 dark:text-slate-400">
            <span>السير 1: <strong className="text-slate-800 dark:text-slate-200">{hardware.belt1}</strong></span>
            <span>السير 2: <strong className="text-slate-800 dark:text-slate-200">{hardware.belt2}</strong></span>
            <span>السيرفو: <strong className="text-slate-800 dark:text-slate-200">{hardware.pusher_servo}</strong></span>
            <span>المنصة: <strong className="num-tabular text-cyan-600 dark:text-cyan-300">{hardware.turntable_angle_deg}°</strong></span>
          </div>
        </div>
        <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
          {STAGES.map((item, idx) => {
            const active = stage === item.key;
            return (
              <div
                key={item.key}
                className={`rounded-xl border px-3.5 py-2.5 transition-all duration-300 ${
                  active
                    ? "scale-[1.01] border-cyan-500/80 bg-cyan-500/12 shadow-md shadow-cyan-500/10"
                    : "border-slate-200 bg-slate-50 dark:border-slate-800/80 dark:bg-slate-950/60"
                }`}
              >
                <div className="flex items-center gap-2">
                  <span
                    className={`num-tabular flex h-5 w-5 items-center justify-center rounded-full text-[11px] font-bold transition ${
                      active
                        ? "bg-cyan-500 text-white dark:bg-cyan-400 dark:text-slate-950"
                        : "bg-slate-200 text-slate-600 dark:bg-slate-800 dark:text-slate-400"
                    }`}
                  >
                    {idx + 1}
                  </span>
                  <p
                    className={`text-xs font-bold ${
                      active ? "text-cyan-700 dark:text-cyan-200" : "text-slate-700 dark:text-slate-300"
                    }`}
                  >
                    {item.label}
                  </p>
                </div>
                <p className="mt-1 text-[11px] text-slate-500 dark:text-slate-400">{item.sub}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Row 3: 2.5D Isometric Stage + Live Activity Ticker (7 cols) & Radial Gauge Spotlight (5 cols) */}
      <div className="grid gap-5 xl:grid-cols-12">
        <div className="min-w-0 space-y-5 xl:col-span-7">
          <ScadaSchematic telemetry={telemetry} isDark={isDark} />
          <LiveActivityTicker
            items={telemetry.recent_inspections ?? []}
            onSelectReview={onOpenReview}
          />
        </div>

        {/* Radial Gauge & Dual-Camera Spotlight */}
        <div className="panel-surface min-w-0 rounded-2xl p-5 xl:col-span-5">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold text-slate-900 dark:text-white">آخر علبة تم فحصها</h2>
              <p className="text-[11px] text-slate-500 dark:text-slate-400">
                عداد الثقة الدائري ولقطات الكاميرتين
              </p>
            </div>
            {last_inspection && <DecisionBadge decision={last_inspection.decision} />}
          </div>

          {!last_inspection ? (
            <div className="flex h-48 items-center justify-center rounded-xl border border-dashed border-slate-300 text-xs text-slate-500 dark:border-slate-700 dark:text-slate-400">
              بانتظار فحص أول علبة...
            </div>
          ) : (
            <div className="space-y-4">
              <div className="panel-subtle flex flex-wrap items-center justify-between gap-4 rounded-2xl p-4">
                <div className="space-y-2">
                  <div>
                    <p className="text-[11px] text-slate-500 dark:text-slate-400">اسم الدواء</p>
                    <p className="text-lg font-extrabold text-slate-900 dark:text-white">
                      {last_inspection.detected_name}
                    </p>
                    <p className="code-id text-[11px] text-slate-500">
                      {last_inspection.inspection_uid}
                    </p>
                  </div>
                  <div>
                    <p className="text-[11px] text-slate-500 dark:text-slate-400">تاريخ الانتهاء</p>
                    <p className="num-tabular text-base font-bold text-slate-900 dark:text-slate-100">
                      {last_inspection.parsed_expiry_date || "غير مقروء"}
                    </p>
                    <p className="code-id text-[11px] text-slate-500 dark:text-slate-400">
                      {last_inspection.raw_ocr_text}
                    </p>
                  </div>
                </div>

                <ConfidenceArcGauge value={conf} threshold={threshold} />
              </div>

              <div className="panel-subtle rounded-xl p-3 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span>
                    المادة الفعالة:{" "}
                    <strong className="text-teal-700 dark:text-teal-300">
                      {last_inspection.generic_name || "—"}
                    </strong>
                  </span>
                  <span>
                    الشركة: <strong className="text-slate-800 dark:text-slate-200">{last_inspection.manufacturer || "—"}</strong>
                  </span>
                  <span>
                    الشكل: <strong className="text-slate-800 dark:text-slate-200">{last_inspection.dosage_form || "—"}</strong>
                  </span>
                </div>
                <div className="mt-2 flex flex-wrap items-center justify-between gap-2 border-t border-teal-900/10 pt-2 text-slate-500 dark:border-slate-800 dark:text-slate-400">
                  <span className="inline-flex items-center gap-1.5">
                    <Clock className="h-3.5 w-3.5 text-cyan-600 dark:text-cyan-400" />
                    <strong className="num-tabular text-slate-800 dark:text-slate-200">
                      {formatTime(last_inspection.created_at)}
                    </strong>
                  </span>
                  <span>
                    تشغيلة:{" "}
                    <strong className="code-id text-slate-800 dark:text-slate-200">
                      {last_inspection.batch_code || "—"}
                    </strong>
                  </span>
                  <span>
                    المورد:{" "}
                    <strong className="text-slate-800 dark:text-slate-200">
                      {last_inspection.supplier_name}
                    </strong>
                  </span>
                  <button
                    type="button"
                    onClick={() => setSelectedMed(last_inspection)}
                    className="font-bold text-teal-700 hover:underline dark:text-teal-300"
                  >
                    كل البيانات ←
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                {last_inspection.top_image_url && (
                  <button
                    type="button"
                    onClick={() =>
                      setZoomImg({
                        title: `الكاميرا العلوية — ${last_inspection.detected_name}`,
                        url: last_inspection.top_image_url!,
                      })
                    }
                    className="group relative overflow-hidden rounded-xl border border-slate-200 bg-slate-950 text-right dark:border-slate-800"
                  >
                    <div className="flex items-center justify-between border-b border-slate-800 bg-slate-900 px-2.5 py-1.5 text-[11px] font-semibold text-cyan-300">
                      <span className="flex items-center gap-1.5">
                        <Camera className="h-3 w-3" />
                        الكاميرا العلوية
                      </span>
                      <Expand className="h-3 w-3 opacity-60 group-hover:opacity-100" />
                    </div>
                    <div className="relative">
                      <img
                        src={last_inspection.top_image_url}
                        alt={`صورة علوية لعلبة ${last_inspection.detected_name}`}
                        className="h-32 w-full object-cover transition duration-300 group-hover:scale-105"
                      />
                      {scanningNow && (
                        <div className="animate-scan-beam pointer-events-none absolute inset-x-0 h-0.5 bg-cyan-400 shadow-[0_0_12px_2px_rgba(34,211,238,0.85)]" />
                      )}
                    </div>
                  </button>
                )}

                {last_inspection.side_image_url && (
                  <button
                    type="button"
                    onClick={() =>
                      setZoomImg({
                        title: `الكاميرا الجانبية الماكرو — ${last_inspection.detected_name}`,
                        url: last_inspection.side_image_url!,
                      })
                    }
                    className="group relative overflow-hidden rounded-xl border border-slate-200 bg-slate-950 text-right dark:border-slate-800"
                  >
                    <div className="flex items-center justify-between border-b border-slate-800 bg-slate-900 px-2.5 py-1.5 text-[11px] font-semibold text-cyan-300">
                      <span className="flex items-center gap-1.5">
                        <Camera className="h-3 w-3" />
                        الكاميرا الجانبية
                      </span>
                      <Expand className="h-3 w-3 opacity-60 group-hover:opacity-100" />
                    </div>
                    <div className="relative">
                      <img
                        src={last_inspection.side_image_url}
                        alt={`صورة جانبية لتاريخ صلاحية ${last_inspection.detected_name}`}
                        className="h-32 w-full object-cover transition duration-300 group-hover:scale-105"
                      />
                      {scanningNow && (
                        <div className="animate-scan-beam pointer-events-none absolute inset-x-0 h-0.5 bg-amber-400 shadow-[0_0_12px_2px_rgba(245,158,11,0.85)]" />
                      )}
                    </div>
                  </button>
                )}
              </div>

              {last_inspection.fail_safe_triggered ? (
                <div className="flex items-center gap-2 rounded-xl border border-amber-500/40 bg-amber-500/10 p-3 text-xs text-amber-800 dark:text-amber-200">
                  <AlertTriangle className="h-4 w-4 shrink-0 text-amber-500 dark:text-amber-400" />
                  <span>{last_inspection.review_reason_text}</span>
                </div>
              ) : (
                <div className="flex items-center gap-2 rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs text-emerald-800 dark:text-emerald-200">
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-400" />
                  <span>
                    {last_inspection.decision === "VALID"
                      ? "تم التحقق من الصلاحية بثقة عالية وتوجيه العلبة لمسار السليم."
                      : last_inspection.review_reason_text}
                  </span>
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Live Split: Auto-Added VALID Stock (Green) vs Auto-Isolated EXPIRED Returns (Red) */}
      <ClassifiedSplitPanel
        validItems={telemetry.recent_valid ?? []}
        expiredItems={telemetry.recent_expired ?? []}
        onInspectItem={setSelectedMed}
        onOpenPharmacy={onOpenPharmacy}
      />

      <MedicineDetailModal item={selectedMed} onClose={() => setSelectedMed(null)} />

      {zoomImg && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm"
        >
          <div className="panel-surface animate-fade-up w-full max-w-xl rounded-2xl p-4">
            <div className="mb-3 flex items-center justify-between">
              <h3 className="text-sm font-bold text-slate-900 dark:text-white">{zoomImg.title}</h3>
              <button
                type="button"
                aria-label="إغلاق"
                onClick={() => setZoomImg(null)}
                className="rounded-lg p-1 text-slate-400 hover:bg-slate-200 hover:text-slate-900 dark:hover:bg-slate-800 dark:hover:text-white"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <img src={zoomImg.url} alt={zoomImg.title} className="w-full rounded-xl border border-slate-300 dark:border-slate-800" />
          </div>
        </div>
      )}
    </div>
  );
}
