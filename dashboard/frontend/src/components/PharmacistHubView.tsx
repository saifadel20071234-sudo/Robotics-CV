import { useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Clock,
  ShieldCheck,
  Stethoscope,
} from "lucide-react";
import { apiRequest } from "../lib/api";
import { useAnimatedNumber } from "../lib/useAnimatedNumber";
import type { AnalyticsSummary, Inspection, StationTelemetry } from "../types";
import {
  ClassifiedSplitPanel,
  LiveActivityTicker,
  MedicalCapsuleAccent,
  MedicalPulseWave,
  MedicineDetailModal,
  MiniSparkline,
} from "./BentoWidgets";
import { DecisionBadge, MachineStatusBadge, formatTime } from "./StatusBadges";

export function PharmacistHubView({
  telemetry,
  onOpenReview,
  onOpenLogs,
  onOpenPharmacy,
}: {
  telemetry: StationTelemetry;
  onOpenReview: () => void;
  onOpenLogs: () => void;
  onOpenPharmacy: () => void;
}) {
  const [urgentItems, setUrgentItems] = useState<Inspection[]>([]);
  const [nearAlerts, setNearAlerts] = useState<AnalyticsSummary["near_expiry_alerts"]>([]);
  const [selectedMed, setSelectedMed] = useState<Inspection | null>(null);

  useEffect(() => {
    apiRequest<{ items: Inspection[] }>("/api/v1/inspections?review_status=PENDING_REVIEW&limit=4")
      .then((res) => setUrgentItems(res.items))
      .catch(() => {});
    apiRequest<AnalyticsSummary>("/api/v1/analytics/summary?range=all")
      .then((res) => setNearAlerts(res.near_expiry_alerts.slice(0, 4)))
      .catch(() => {});
  }, [telemetry.last_updated_at]);

  const total = telemetry.counters.total || 1;
  const passRate = (telemetry.counters.valid / total) * 100;
  const animPass = useAnimatedNumber(passRate);
  const animPending = Math.round(useAnimatedNumber(telemetry.counters.pending_review));
  const animExpired = Math.round(useAnimatedNumber(telemetry.counters.expired));

  const ringCircumference = 2 * Math.PI * 36;
  const ringOffset = ringCircumference - (Math.min(100, animPass) / 100) * ringCircumference;
  const last = telemetry.last_inspection;

  return (
    <div className="animate-fade-up space-y-5">
      {/* Clinical Bento Hero + KPIs */}
      <section className="grid gap-4 lg:grid-cols-12">
        <div className="hero-bento relative flex flex-col justify-between overflow-hidden rounded-3xl p-5 text-white lg:col-span-5">
          <div className="pointer-events-none absolute -top-6 -left-6 opacity-80">
            <MedicalCapsuleAccent />
          </div>
          <div className="relative flex items-start justify-between gap-3">
            <div className="flex items-start gap-3">
              <div className="relative flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl border border-sky-400/35 bg-white/10 text-sky-300 backdrop-blur">
                <span className="animate-radar-ring pointer-events-none absolute inset-0 rounded-2xl border border-orange-400/50" />
                <Stethoscope className="h-6 w-6" />
              </div>
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <h1 className="text-lg font-bold text-white">لوحة الدكتور الصيدلاني</h1>
                  <span className="rounded-md bg-orange-500/20 px-2 py-0.5 text-[10px] font-bold text-orange-300 ring-1 ring-orange-400/30">
                    4 / LOOP
                  </span>
                </div>
                <div className="mt-1 flex items-center gap-2 text-sky-200">
                  <span className="whitespace-nowrap text-xs text-slate-300">الرقابة الدوائية</span>
                  <MedicalPulseWave active={telemetry.machine_status === "RUNNING"} />
                </div>
              </div>
            </div>
            <MachineStatusBadge status={telemetry.machine_status} />
          </div>

          <div className="relative mt-4 flex items-center justify-between gap-4 border-t border-white/15 pt-4">
            <div>
              <p className="text-xs text-sky-200">نسبة السلامة الدوائية</p>
              <p className="num-tabular mt-0.5 text-4xl font-extrabold text-white">
                {animPass.toFixed(1)}%
              </p>
              <p className="mt-1 text-[11px] text-slate-300">
                من إجمالي <span className="num-tabular font-bold text-orange-300">{telemetry.counters.total}</span> علبة
              </p>
            </div>
            <svg width="84" height="84" className="-rotate-90 shrink-0">
              <circle cx="42" cy="42" r="36" stroke="rgba(255,255,255,0.16)" strokeWidth="7" fill="none" />
              <circle
                cx="42"
                cy="42"
                r="36"
                stroke="#38bdf8"
                strokeWidth="7"
                fill="none"
                strokeLinecap="round"
                strokeDasharray={ringCircumference}
                strokeDashoffset={ringOffset}
                style={{ transition: "stroke-dashoffset 0.5s ease" }}
              />
            </svg>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-3 lg:col-span-7">
          <div className="panel-surface panel-surface-interactive flex flex-col justify-between rounded-2xl border-t-4 border-t-amber-500 p-4">
            <p className="text-xs font-semibold text-slate-500 dark:text-slate-400">علب بانتظار قرارك</p>
            <p className="num-tabular my-2 text-3xl font-extrabold text-amber-600 dark:text-amber-400">
              {animPending}
            </p>
            <button
              type="button"
              onClick={onOpenReview}
              className="inline-flex items-center gap-1 text-xs font-bold text-slate-900 underline decoration-amber-500 underline-offset-4 hover:text-amber-600 dark:text-amber-300"
            >
              مراجعة وتصحيح الآن <ArrowLeft className="h-3.5 w-3.5" />
            </button>
          </div>

          <div className="panel-surface panel-surface-interactive flex flex-col justify-between rounded-2xl border-t-4 border-t-rose-600 p-4">
            <p className="text-xs font-semibold text-slate-500 dark:text-slate-400">منتهي الصلاحية معزول</p>
            <p className="num-tabular my-2 text-3xl font-extrabold text-rose-600 dark:text-rose-400">
              {animExpired}
            </p>
            <MiniSparkline
              id="pharma-conf"
              values={telemetry.sparklines?.confidence ?? [88, 92, 95]}
              color="#e11d48"
            />
          </div>

          <div className="panel-surface panel-surface-interactive flex flex-col justify-between rounded-2xl border-t-4 border-t-blue-600 p-4">
            <p className="text-xs font-semibold text-slate-500 dark:text-slate-400">تنبيهات قرب الانتهاء</p>
            <p className="num-tabular my-2 text-3xl font-extrabold text-blue-700 dark:text-sky-400">
              {nearAlerts.length}
            </p>
            <div className="flex items-center justify-between gap-2">
              <button
                type="button"
                onClick={onOpenPharmacy}
                className="inline-flex items-center gap-1 text-xs font-bold text-blue-700 hover:underline dark:text-sky-300"
              >
                التكويد والمخزون <ArrowLeft className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                onClick={onOpenLogs}
                className="text-[11px] font-bold text-slate-600 hover:underline dark:text-slate-400"
              >
                التقارير
              </button>
            </div>
          </div>
        </div>
      </section>

      <div className="grid gap-5 lg:grid-cols-12">
        <div className="space-y-5 lg:col-span-7">
          <section className="panel-surface rounded-2xl p-5">
            <div className="mb-4 flex items-center justify-between">
              <div>
                <h2 className="text-sm font-bold text-slate-900 dark:text-white">علب تحتاج اعتماد أو تصحيح صيدلي</h2>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  العلب التي لم تتجاوز حد الثقة ({telemetry.confidence_threshold.toFixed(0)}%) أو منتهية الصلاحية
                </p>
              </div>
              <button
                type="button"
                onClick={onOpenReview}
                className="rounded-xl border border-amber-500/40 bg-amber-500/15 px-3 py-1.5 text-xs font-bold text-amber-800 hover:bg-amber-500/25 dark:text-amber-200"
              >
                عرض الكل
              </button>
            </div>

            {urgentItems.length === 0 ? (
              <div className="flex h-40 flex-col items-center justify-center gap-2 rounded-xl border border-dashed border-slate-300 text-xs text-slate-500 dark:border-slate-700 dark:text-slate-400">
                <CheckCircle2 className="h-6 w-6 text-emerald-500 dark:text-emerald-400" />
                <span>لا توجد علب معلّقة حالياً — جميع التشغيلات مراجعة.</span>
              </div>
            ) : (
              <div className="space-y-2.5">
                {urgentItems.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    onClick={onOpenReview}
                    className="panel-subtle flex w-full items-center justify-between gap-3 rounded-xl p-3 text-right transition hover:border-amber-500/40"
                  >
                    <div className="flex min-w-0 items-center gap-3">
                      {item.side_roi_url && (
                        <img
                          src={item.side_roi_url}
                          alt={item.detected_name}
                          className="h-12 w-24 shrink-0 rounded-lg border border-slate-300 object-cover dark:border-slate-700"
                        />
                      )}
                      <div className="min-w-0">
                        <p className="truncate text-sm font-bold text-slate-900 dark:text-white">
                          {item.detected_name}
                        </p>
                        <p className="mt-0.5 truncate text-[11px] text-amber-700 dark:text-amber-300">
                          {item.review_reason_text}
                        </p>
                      </div>
                    </div>
                    <div className="shrink-0 text-left">
                      <DecisionBadge decision={item.decision} />
                      <p className="num-tabular mt-1 text-xs font-semibold text-slate-500 dark:text-slate-400">
                        ثقة: {item.ocr_confidence.toFixed(1)}%
                      </p>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </section>

          <LiveActivityTicker
            items={telemetry.recent_inspections ?? []}
            onSelectReview={onOpenReview}
          />
        </div>

        <div className="space-y-5 lg:col-span-5">
          <section className="panel-surface rounded-2xl p-5">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-sm font-bold text-slate-900 dark:text-white">آخر علبة مفحوصة على الخط</h2>
              {last && <DecisionBadge decision={last.decision} />}
            </div>
            {last ? (
              <div className="space-y-3 text-xs">
                <div className="panel-subtle grid grid-cols-2 gap-3 rounded-xl p-3">
                  <div>
                    <p className="text-slate-500 dark:text-slate-400">الدواء والمادة الفعالة</p>
                    <p className="mt-0.5 text-sm font-bold text-slate-900 dark:text-white">{last.detected_name}</p>
                    <p className="text-[11px] font-semibold text-teal-700 dark:text-teal-300">
                      {last.generic_name || "—"} {last.dosage_form ? `• ${last.dosage_form}` : ""}
                    </p>
                  </div>
                  <div>
                    <p className="text-slate-500 dark:text-slate-400">تاريخ الانتهاء</p>
                    <p className="num-tabular mt-0.5 text-sm font-bold text-slate-900 dark:text-slate-100">
                      {last.parsed_expiry_date || "غير مقروء"}
                    </p>
                    <p className="code-id text-[10px] text-slate-500">LOT: {last.batch_code || "—"}</p>
                  </div>
                  <div>
                    <p className="text-slate-500 dark:text-slate-400">الشركة المصنعة والحفظ</p>
                    <p className="mt-0.5 font-semibold text-slate-800 dark:text-slate-200">
                      {last.manufacturer || "—"}
                    </p>
                    <p className="code-id text-[10px] text-slate-500">{last.storage_temp || "15-25°C"}</p>
                  </div>
                  <div>
                    <p className="text-slate-500 dark:text-slate-400">المورد / الثقة</p>
                    <p className="mt-0.5 font-semibold text-slate-800 dark:text-slate-200">
                      {last.supplier_name}
                    </p>
                    <p className="num-tabular text-[11px] font-bold text-cyan-600 dark:text-cyan-300">
                      ثقة: {last.ocr_confidence.toFixed(1)}% • <Clock className="inline h-3 w-3" /> {formatTime(last.created_at)}
                    </p>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => setSelectedMed(last)}
                  className="w-full rounded-xl border border-teal-500/35 bg-teal-500/10 py-2 text-xs font-bold text-teal-800 transition hover:bg-teal-500/20 dark:text-teal-200"
                >
                  عرض بطاقة بيانات الدواء الكاملة ←
                </button>
                {last.side_roi_url && (
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-2 dark:border-slate-800 dark:bg-slate-950">
                    <p className="mb-1 text-[10px] text-slate-500 dark:text-slate-400">قصاصة تاريخ الصلاحية:</p>
                    <img
                      src={last.side_roi_url}
                      alt="قصاصة تاريخ الصلاحية"
                      className="h-14 w-full rounded bg-slate-100 object-contain"
                    />
                  </div>
                )}
              </div>
            ) : (
              <p className="text-xs text-slate-500 dark:text-slate-400">لا توجد بيانات حديثة.</p>
            )}
          </section>

          <section className="panel-surface rounded-2xl p-5">
            <h2 className="mb-3 flex items-center gap-2 text-sm font-bold text-amber-600 dark:text-amber-300">
              <AlertTriangle className="h-4 w-4" />
              أدوية تقترب من انتهاء الصلاحية
            </h2>
            {nearAlerts.length === 0 ? (
              <div className="flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
                <ShieldCheck className="h-4 w-4 text-emerald-500 dark:text-emerald-400" />
                <span>لا توجد تشغيلات قريبة من الانتهاء حالياً.</span>
              </div>
            ) : (
              <div className="space-y-2 text-xs">
                {nearAlerts.map((a) => (
                  <div
                    key={`${a.detected_name}-${a.batch_code}-${a.parsed_expiry_date}`}
                    className="panel-subtle flex items-center justify-between gap-2 rounded-xl px-3 py-2"
                  >
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <p className="truncate font-bold text-slate-900 dark:text-white">{a.detected_name}</p>
                        <span className="num-tabular rounded-full bg-amber-500/20 px-2 py-0.5 text-[10px] font-extrabold text-amber-800 dark:text-amber-300">
                          {a.box_count} علبة
                        </span>
                      </div>
                      <p className="truncate text-[10px] text-slate-500 dark:text-slate-400">
                        <span className="code-id">{a.batch_code || a.inspection_uid}</span>
                        {a.dosage_form ? ` • ${a.dosage_form}` : ""}
                      </p>
                    </div>
                    <span className="num-tabular shrink-0 font-bold text-amber-600 dark:text-amber-300">
                      {a.parsed_expiry_date}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </section>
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
    </div>
  );
}
