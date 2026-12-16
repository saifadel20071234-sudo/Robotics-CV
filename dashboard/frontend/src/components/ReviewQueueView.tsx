import { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  Edit3,
  Expand,
  Eye,
  Search,
  ShieldCheck,
  Sparkles,
  X,
  XOctagon,
} from "lucide-react";
import { apiRequest } from "../lib/api";
import type { Inspection } from "../types";
import { ConfidenceArcGauge } from "./BentoWidgets";
import {
  DecisionBadge,
  ReviewStatusBadge,
  failureReasonLabel,
  formatDateTime,
  formatTime,
} from "./StatusBadges";

interface InspectionListResp {
  items: Inspection[];
  total: number;
}

const QUICK_NOTES = [
  "تمت قراءة الختم البارز بالعين المجردة وتأكيد التاريخ",
  "التاريخ واضح على العبوة رغم انعكاس الإضاءة",
  "تم تأكيد انتهاء الصلاحية من الختم الجانبي",
  "العبوة تالفة أو مطموسة — تُحوّل للحجر الصيدلي",
];

export function ReviewQueueView({
  confidenceThreshold,
  refreshSignal,
}: {
  confidenceThreshold: number;
  refreshSignal: number;
}) {
  const [filterMode, setFilterMode] = useState<"PENDING_REVIEW" | "LOW_CONF" | "EXPIRED" | "ALL">("PENDING_REVIEW");
  const [searchTerm, setSearchTerm] = useState("");
  const [items, setItems] = useState<Inspection[]>([]);
  const [totalPending, setTotalPending] = useState(0);
  const [selected, setSelected] = useState<Inspection | null>(null);
  const [loading, setLoading] = useState(true);
  const [zoomImg, setZoomImg] = useState<{ title: string; url: string } | null>(null);

  const [correctedName, setCorrectedName] = useState("");
  const [correctedExpiry, setCorrectedExpiry] = useState("");
  const [note, setNote] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const loadQueue = useCallback(async () => {
    setLoading(true);
    try {
      const p = new URLSearchParams();
      p.set("limit", "60");
      if (filterMode === "PENDING_REVIEW") {
        p.set("review_status", "PENDING_REVIEW");
      } else if (filterMode === "LOW_CONF") {
        p.set("review_status", "PENDING_REVIEW");
        p.set("decision", "REVIEW_LOW_CONFIDENCE");
      } else if (filterMode === "EXPIRED") {
        p.set("review_status", "PENDING_REVIEW");
        p.set("decision", "EXPIRED");
      }
      if (searchTerm.trim()) p.set("search", searchTerm.trim());

      const res = await apiRequest<InspectionListResp>(`/api/v1/inspections?${p.toString()}`);
      setItems(res.items);
      if (filterMode === "PENDING_REVIEW" && !searchTerm.trim()) {
        setTotalPending(res.total);
      }
      setSelected((prev) => {
        if (!res.items.length) return null;
        if (prev) {
          const found = res.items.find((x) => x.id === prev.id);
          if (found) return found;
        }
        return res.items[0];
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "تعذر تحميل قائمة المراجعة");
    } finally {
      setLoading(false);
    }
  }, [filterMode, searchTerm]);

  useEffect(() => {
    loadQueue();
  }, [loadQueue, refreshSignal]);

  useEffect(() => {
    if (selected) {
      setCorrectedName(selected.detected_name);
      setCorrectedExpiry(selected.parsed_expiry_date || "");
      setNote("");
      setError(null);
      setSuccessMsg(null);
    }
  }, [selected]);

  const submitAction = async (action: "MARK_VALID" | "CONFIRM_EXPIRED" | "QUARANTINE") => {
    if (!selected) return;
    setError(null);
    setSuccessMsg(null);

    if (note.trim().length < 3) {
      setError("يجب كتابة أو اختيار سبب المراجعة لتسجيل التعديل في سجل التدقيق.");
      return;
    }

    if (action === "MARK_VALID" && !correctedExpiry) {
      setError("ممنوع اعتماد علبة كـ «سليم» قبل إدخال وتأكيد تاريخ الصلاحية الصحيح يدوياً.");
      return;
    }

    setSubmitting(true);
    try {
      const updated = await apiRequest<Inspection>(`/api/v1/inspections/${selected.id}/review`, {
        method: "POST",
        body: JSON.stringify({
          action,
          corrected_name: correctedName.trim() || undefined,
          corrected_expiry_date: correctedExpiry || undefined,
          note: note.trim(),
        }),
      });
      setSuccessMsg(`تم اعتماد القرار (${updated.review_status}) وتسجيله باسمك في سجل التدقيق.`);
      await loadQueue();
    } catch (err) {
      setError(err instanceof Error ? err.message : "فشل حفظ المراجعة");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="animate-fade-up space-y-5">
      {/* Clinical Verification Header */}
      <section className="panel-surface rounded-2xl p-4 sm:p-5">
        <div className="flex flex-col gap-3.5 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <div className="flex flex-wrap items-center gap-2.5">
              <h1 className="text-lg font-bold text-slate-900 dark:text-white sm:text-xl">
                محطة المراجعة الصيدلانية وتصحيح القراءات
              </h1>
              <span className="num-tabular rounded-full border border-amber-500/40 bg-amber-500/15 px-3 py-0.5 text-xs font-bold text-amber-700 dark:text-amber-300">
                {totalPending || items.length} بانتظار القرار
              </span>
            </div>
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
              أي علبة ثقتها ≤{" "}
              <span className="num-tabular font-bold text-amber-600 dark:text-amber-300">
                {confidenceThreshold.toFixed(0)}%
              </span>{" "}
              تُعرض هنا للمطابقة بالعين المجردة ولا تُعتمد كـ «سليم» إلا بتسجيل التاريخ والسبب.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-1.5 text-xs">
            {(
              [
                ["PENDING_REVIEW", "المعلّق كله"],
                ["LOW_CONF", "ثقة < 70%"],
                ["EXPIRED", "منتهي الصلاحية"],
                ["ALL", "كل السجلات"],
              ] as const
            ).map(([key, label]) => (
              <button
                key={key}
                type="button"
                onClick={() => setFilterMode(key)}
                className={`rounded-xl px-3.5 py-2 font-bold transition ${
                  filterMode === key
                    ? key === "LOW_CONF"
                      ? "bg-amber-500 text-slate-950 shadow-sm"
                      : key === "EXPIRED"
                        ? "bg-rose-600 text-white shadow-sm"
                        : "bg-cyan-600 text-white shadow-sm"
                    : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-300 dark:hover:bg-slate-800"
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>
      </section>

      <div className="grid items-start gap-5 lg:grid-cols-12">
        {/* Right Column: Clean, Scannable Queue List */}
        <aside className="panel-surface flex flex-col overflow-hidden rounded-2xl lg:col-span-4">
          <div className="border-b border-slate-200 p-3 dark:border-slate-800">
            <div className="relative">
              <Search className="pointer-events-none absolute top-2.5 right-3 h-3.5 w-3.5 text-slate-400" />
              <input
                type="search"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder="بحث سريع بالدواء أو التشغيلة..."
                className="w-full rounded-xl border border-slate-300 bg-slate-50 py-1.5 pr-8 pl-3 text-xs text-slate-900 outline-none focus:border-cyan-500 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
              />
            </div>
          </div>

          {loading ? (
            <div className="p-8 text-center text-xs text-slate-500 dark:text-slate-400">
              جاري تحميل طابور المراجعة...
            </div>
          ) : items.length === 0 ? (
            <div className="flex flex-col items-center justify-center gap-2 p-10 text-center text-xs text-slate-500 dark:text-slate-400">
              <CheckCircle2 className="h-7 w-7 text-emerald-500" />
              <span>لا توجد علب مطابقة في هذا التصنيف.</span>
            </div>
          ) : (
            <div className="max-h-[760px] divide-y divide-slate-200/70 overflow-y-auto dark:divide-slate-800/70">
              {items.map((item) => {
                const isSelected = selected?.id === item.id;
                const isLowConf = item.ocr_confidence <= confidenceThreshold;
                const accentBorder =
                  item.decision === "VALID"
                    ? "border-r-emerald-500"
                    : item.decision === "EXPIRED"
                      ? "border-r-rose-500"
                      : "border-r-amber-500";

                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => setSelected(item)}
                    className={`flex w-full items-center justify-between gap-3 border-r-4 px-3.5 py-3 text-right transition ${accentBorder} ${
                      isSelected
                        ? "bg-cyan-500/10 dark:bg-cyan-500/12"
                        : "hover:bg-slate-50 dark:hover:bg-slate-800/35"
                    }`}
                  >
                    <div className="min-w-0 flex-1 space-y-1">
                      <div className="flex items-center gap-2">
                        <p className="truncate text-sm font-bold text-slate-900 dark:text-white">
                          {item.detected_name}
                        </p>
                      </div>
                      <div className="flex flex-wrap items-center gap-1.5 text-[11px] text-slate-500 dark:text-slate-400">
                        <span className="code-id">{item.batch_code || item.inspection_uid}</span>
                        <span>•</span>
                        <span className="num-tabular">{formatTime(item.created_at)}</span>
                      </div>
                      <p className="truncate text-[11px] text-slate-600 dark:text-slate-400">
                        {item.review_reason_text || failureReasonLabel(item.failure_reason)}
                      </p>
                    </div>

                    <div className="flex shrink-0 flex-col items-end gap-1.5">
                      <DecisionBadge decision={item.decision} />
                      <span
                        className={`num-tabular text-xs font-bold ${
                          isLowConf
                            ? "text-amber-600 dark:text-amber-400"
                            : "text-slate-700 dark:text-slate-300"
                        }`}
                      >
                        {item.ocr_confidence.toFixed(1)}%
                      </span>
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </aside>

        {/* Left Column: Clinical Verification Station */}
        <section className="min-w-0 lg:col-span-8">
          {!selected ? (
            <div className="panel-surface flex h-96 items-center justify-center rounded-2xl border-dashed text-sm text-slate-500 dark:text-slate-400">
              اختر علبة من القائمة لعرض الصور والقصاصات واعتماد القرار.
            </div>
          ) : (
            <div className="panel-surface space-y-4 rounded-2xl p-5">
              {/* Inspector Header + Confidence Arc */}
              <div className="flex flex-col gap-4 border-b border-slate-200 pb-4 sm:flex-row sm:items-center sm:justify-between dark:border-slate-800/80">
                <div className="space-y-2">
                  <div className="flex flex-wrap items-center gap-2.5">
                    <h2 className="text-xl font-extrabold text-slate-900 dark:text-white">
                      {selected.detected_name}
                    </h2>
                    <DecisionBadge decision={selected.decision} />
                    <ReviewStatusBadge
                      status={selected.review_status}
                      manuallyCorrected={selected.manually_corrected}
                    />
                  </div>

                  {/* Clean Metadata Chips */}
                  <div className="flex flex-wrap items-center gap-2 text-[11px]">
                    <span className="panel-subtle code-id rounded-lg px-2.5 py-1 text-cyan-700 dark:text-cyan-300">
                      {selected.inspection_uid}
                    </span>
                    <span className="panel-subtle inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-slate-600 dark:text-slate-300">
                      <Clock className="h-3 w-3 text-cyan-500" />
                      <span className="num-tabular">{formatDateTime(selected.created_at)}</span>
                    </span>
                    <span className="panel-subtle rounded-lg px-2.5 py-1 text-slate-600 dark:text-slate-300">
                      أفضل زاوية: <strong className="num-tabular text-cyan-600 dark:text-cyan-300">{selected.best_angle_deg}°</strong>
                    </span>
                    <span className="panel-subtle rounded-lg px-2.5 py-1 text-slate-600 dark:text-slate-300">
                      المورد: <strong className="text-slate-900 dark:text-white">{selected.supplier_name}</strong>
                    </span>
                  </div>
                </div>

                <div className="flex items-center gap-3 self-start sm:self-center">
                  <ConfidenceArcGauge
                    value={selected.ocr_confidence}
                    threshold={confidenceThreshold}
                  />
                </div>
              </div>

              {/* Fail-Safe Alert Banner */}
              {selected.ocr_confidence <= confidenceThreshold && (
                <div className="flex items-center gap-2.5 rounded-xl border border-amber-500/40 bg-amber-500/10 px-3.5 py-2.5 text-xs text-amber-800 dark:text-amber-200">
                  <AlertTriangle className="h-4 w-4 shrink-0 text-amber-500 dark:text-amber-400" />
                  <span>
                    <strong>تنبيه أمان صيدلي:</strong>{" "}
                    {selected.review_reason_text || failureReasonLabel(selected.failure_reason)}
                  </span>
                </div>
              )}

              {/* Evidence Cameras + Framed ROI Crops (No Clipping!) */}
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="panel-subtle overflow-hidden rounded-2xl p-3">
                  <div className="mb-2 flex items-center justify-between text-xs font-bold text-cyan-700 dark:text-cyan-300">
                    <span className="flex items-center gap-1.5">
                      <Eye className="h-3.5 w-3.5" />
                      الكاميرا العلوية (الاسم)
                    </span>
                    {selected.top_image_url && (
                      <button
                        type="button"
                        onClick={() =>
                          setZoomImg({
                            title: `الكاميرا العلوية — ${selected.detected_name}`,
                            url: selected.top_image_url!,
                          })
                        }
                        className="inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-[11px] hover:bg-cyan-500/15"
                      >
                        <Expand className="h-3 w-3" />
                        تكبير
                      </button>
                    )}
                  </div>
                  {selected.top_image_url && (
                    <img
                      src={selected.top_image_url}
                      alt="الصورة العلوية للعلبة"
                      className="h-40 w-full rounded-xl bg-slate-950 object-contain"
                    />
                  )}
                  {selected.top_roi_url && (
                    <div className="mt-2.5 rounded-xl border border-slate-200 bg-white p-2 dark:border-slate-800 dark:bg-slate-900">
                      <p className="mb-1 text-[10px] font-semibold text-slate-500 dark:text-slate-400">
                        قصاصة منطقة الاسم (ROI)
                      </p>
                      <img
                        src={selected.top_roi_url}
                        alt="قصاصة اسم الدواء"
                        className="h-12 w-full rounded object-contain"
                      />
                    </div>
                  )}
                </div>

                <div className="panel-subtle overflow-hidden rounded-2xl p-3">
                  <div className="mb-2 flex items-center justify-between text-xs font-bold text-cyan-700 dark:text-cyan-300">
                    <span className="flex items-center gap-1.5">
                      <Eye className="h-3.5 w-3.5" />
                      الكاميرا الجانبية (الصلاحية)
                    </span>
                    {selected.side_image_url && (
                      <button
                        type="button"
                        onClick={() =>
                          setZoomImg({
                            title: `الكاميرا الجانبية — ${selected.detected_name}`,
                            url: selected.side_image_url!,
                          })
                        }
                        className="inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-[11px] hover:bg-cyan-500/15"
                      >
                        <Expand className="h-3 w-3" />
                        تكبير
                      </button>
                    )}
                  </div>
                  {selected.side_image_url && (
                    <img
                      src={selected.side_image_url}
                      alt="الصورة الجانبية لتاريخ الصلاحية"
                      className="h-40 w-full rounded-xl bg-slate-950 object-contain"
                    />
                  )}
                  {selected.side_roi_url && (
                    <div className="mt-2.5 rounded-xl border border-slate-200 bg-slate-100 p-2 dark:border-slate-800 dark:bg-slate-900">
                      <p className="mb-1 text-[10px] font-semibold text-slate-500 dark:text-slate-400">
                        قصاصة تاريخ الصلاحية (OCR ROI)
                      </p>
                      <img
                        src={selected.side_roi_url}
                        alt="قصاصة تاريخ الصلاحية"
                        className="h-12 w-full rounded object-contain"
                      />
                    </div>
                  )}
                </div>
              </div>

              {/* OCR Comparison & 4-Angle Confidence Strip */}
              <div className="grid gap-3 sm:grid-cols-12">
                <div className="panel-subtle grid grid-cols-3 gap-3 rounded-xl p-3 text-xs sm:col-span-6">
                  <div>
                    <p className="text-[11px] text-slate-500 dark:text-slate-400">النص المقروء</p>
                    <p className="code-id mt-1 font-bold text-slate-900 dark:text-white">
                      {selected.raw_ocr_text}
                    </p>
                  </div>
                  <div>
                    <p className="text-[11px] text-slate-500 dark:text-slate-400">التاريخ المطابق</p>
                    <p className="num-tabular mt-1 font-bold text-slate-900 dark:text-white">
                      {selected.parsed_expiry_date || "غير مقروء"}
                    </p>
                  </div>
                  <div>
                    <p className="text-[11px] text-slate-500 dark:text-slate-400">التشغيلة / السبب</p>
                    <p className="mt-1 truncate font-semibold text-amber-600 dark:text-amber-300">
                      {failureReasonLabel(selected.failure_reason)}
                    </p>
                  </div>
                </div>

                <div className="panel-subtle flex flex-col justify-center rounded-xl p-3 text-xs sm:col-span-6">
                  <p className="mb-2 text-[11px] text-slate-500 dark:text-slate-400">
                    مقارنة ثقة الزوايا الـ4 على المنصة الدوارة
                  </p>
                  <div className="grid grid-cols-4 gap-2">
                    {Object.entries(selected.angle_scores).map(([deg, sc]) => {
                      const isBest = Number(deg) === selected.best_angle_deg;
                      return (
                        <div
                          key={deg}
                          className={`rounded-lg border px-2 py-1.5 text-center ${
                            isBest
                              ? "border-cyan-500/60 bg-cyan-500/15"
                              : "border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-950"
                          }`}
                        >
                          <p className="num-tabular text-[10px] text-slate-500 dark:text-slate-400">
                            {deg}°
                          </p>
                          <p
                            className={`num-tabular text-xs font-bold ${
                              isBest
                                ? "text-cyan-700 dark:text-cyan-300"
                                : "text-slate-700 dark:text-slate-300"
                            }`}
                          >
                            {Number(sc).toFixed(0)}%
                          </p>
                        </div>
                      );
                    })}
                  </div>
                </div>
              </div>

              {/* Clinical Correction & Final Sign-off Card */}
              <div className="rounded-2xl border border-cyan-500/25 bg-cyan-500/[0.04] p-4 space-y-3 dark:bg-slate-950/75">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
                    <Edit3 className="h-4 w-4 text-cyan-600 dark:text-cyan-400" />
                    اعتماد القرار الصيدلي والتصحيح اليدوي
                  </h3>
                  <span className="inline-flex items-center gap-1 text-[11px] text-slate-500 dark:text-slate-400">
                    <Sparkles className="h-3 w-3 text-cyan-500" />
                    يُوثّق تلقائياً في سجل التدقيق
                  </span>
                </div>

                {error && (
                  <div role="alert" className="rounded-xl border border-rose-500/40 bg-rose-500/15 p-2.5 text-xs text-rose-700 dark:text-rose-200">
                    {error}
                  </div>
                )}
                {successMsg && (
                  <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/15 p-2.5 text-xs text-emerald-700 dark:text-emerald-200">
                    {successMsg}
                  </div>
                )}

                <div className="grid gap-3 sm:grid-cols-2">
                  <div>
                    <label htmlFor="rev-name" className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-400">
                      اسم الدواء المصحّح
                    </label>
                    <input
                      id="rev-name"
                      type="text"
                      value={correctedName}
                      onChange={(e) => setCorrectedName(e.target.value)}
                      className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 outline-none focus:border-cyan-500 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
                    />
                  </div>
                  <div>
                    <label htmlFor="rev-exp" className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-400">
                      تاريخ الانتهاء الصحيح (مطلوب لاعتماد سليم)
                    </label>
                    <input
                      id="rev-exp"
                      type="date"
                      value={correctedExpiry}
                      onChange={(e) => setCorrectedExpiry(e.target.value)}
                      className="num-tabular w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 outline-none focus:border-cyan-500 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
                    />
                  </div>
                </div>

                {/* Quick Note Templates for Doctors */}
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="text-[11px] text-slate-500 dark:text-slate-400">ملاحظة سريعة:</span>
                    {QUICK_NOTES.map((tpl) => (
                      <button
                        key={tpl}
                        type="button"
                        onClick={() => setNote(tpl)}
                        className="rounded-lg border border-slate-300 bg-white px-2 py-0.5 text-[11px] text-slate-700 transition hover:border-cyan-500 hover:text-cyan-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:text-cyan-300"
                      >
                        {tpl}
                      </button>
                    ))}
                  </div>
                  <textarea
                    id="rev-note"
                    rows={2}
                    value={note}
                    onChange={(e) => setNote(e.target.value)}
                    placeholder="اكتب سبب المراجعة أو اختر من الملاحظات السريعة أعلاه..."
                    className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 outline-none focus:border-cyan-500 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
                  />
                </div>

                <div className="flex flex-wrap gap-2.5 pt-1">
                  <button
                    type="button"
                    disabled={submitting}
                    onClick={() => submitAction("MARK_VALID")}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2.5 text-xs font-bold text-white shadow-sm transition hover:bg-emerald-500 disabled:opacity-50"
                  >
                    <CheckCircle2 className="h-4 w-4" />
                    تصحيح واعتماد كـ سليم
                  </button>
                  <button
                    type="button"
                    disabled={submitting}
                    onClick={() => submitAction("CONFIRM_EXPIRED")}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-rose-600 px-4 py-2.5 text-xs font-bold text-white shadow-sm transition hover:bg-rose-500 disabled:opacity-50"
                  >
                    <XOctagon className="h-4 w-4" />
                    تأكيد كـ منتهي
                  </button>
                  <button
                    type="button"
                    disabled={submitting}
                    onClick={() => submitAction("QUARANTINE")}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-amber-500/45 bg-amber-500/15 px-4 py-2.5 text-xs font-bold text-amber-800 transition hover:bg-amber-500/25 disabled:opacity-50 dark:text-amber-200"
                  >
                    <ShieldCheck className="h-4 w-4" />
                    تحويل للحجر الصيدلي
                  </button>
                </div>

                {selected.reviewed_by && (
                  <p className="border-t border-slate-200 pt-2 text-[11px] text-slate-500 dark:border-slate-800 dark:text-slate-400">
                    آخر مراجعة بواسطة <strong className="text-slate-800 dark:text-slate-200">{selected.reviewed_by}</strong> في{" "}
                    <span className="num-tabular">{formatDateTime(selected.reviewed_at)}</span> — {selected.review_note}
                  </p>
                )}
              </div>
            </div>
          )}
        </section>
      </div>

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
