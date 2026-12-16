import { useCallback, useEffect, useState } from "react";
import { CalendarClock, CheckCircle2, Download, Eye, Save, Search, X } from "lucide-react";
import { apiRequest, downloadReport } from "../lib/api";
import type { Inspection } from "../types";
import { DecisionBadge, ReviewStatusBadge, formatDateTime } from "./StatusBadges";

interface InspectionListResp {
  items: Inspection[];
  total: number;
}

interface PeriodicReportResp {
  period: {
    hours: number | null;
    date_from: string | null;
    date_to: string | null;
    generated_at: string;
    saved_schedule_hours: number;
  };
  summary: {
    total: number;
    valid: number;
    expired: number;
    review: number;
    dispensed: number;
    manual_coded: number;
    manual_corrections: number;
    avg_confidence: number;
  };
  top_medicines: Array<{ name: string; total: number; valid_count: number; isolated_count: number }>;
  by_supplier: Array<{ supplier_name: string; total: number; valid_count: number; isolated_count: number }>;
}

const INTERVAL_PRESETS = [
  { hours: 1, label: "آخر ساعة" },
  { hours: 6, label: "آخر 6 ساعات" },
  { hours: 12, label: "آخر 12 ساعة" },
  { hours: 24, label: "آخر 24 ساعة" },
  { hours: 168, label: "آخر أسبوع" },
  { hours: 720, label: "آخر 30 يوماً" },
];

export function InspectionLogView() {
  const [search, setSearch] = useState("");
  const [decision, setDecision] = useState("ALL");
  const [reviewStatus, setReviewStatus] = useState("ALL");
  const [confRange, setConfRange] = useState<"ALL" | "LOW" | "MID" | "HIGH">("ALL");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");

  // Periodic Custom-Interval Report State
  const [periodHours, setPeriodHours] = useState<number>(24);
  const [customHoursInput, setCustomHoursInput] = useState<string>("24");
  const [periodicReport, setPeriodicReport] = useState<PeriodicReportResp | null>(null);
  const [scheduleMsg, setScheduleMsg] = useState<string | null>(null);
  const [exportErr, setExportErr] = useState<string | null>(null);

  const [items, setItems] = useState<Inspection[]>([]);
  const [total, setTotal] = useState(0);
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(true);
  const [previewItem, setPreviewItem] = useState<Inspection | null>(null);
  const limit = 20;

  const loadPeriodicReport = useCallback(async () => {
    try {
      const p = new URLSearchParams();
      if (dateFrom || dateTo) {
        if (dateFrom) p.set("date_from", dateFrom);
        if (dateTo) p.set("date_to", dateTo);
      } else {
        p.set("hours", String(periodHours));
      }
      const res = await apiRequest<PeriodicReportResp>(`/api/v1/reports/periodic?${p.toString()}`);
      setPeriodicReport(res);
    } catch {
      // ignore transient periodic fetch error
    }
  }, [periodHours, dateFrom, dateTo]);

  useEffect(() => {
    loadPeriodicReport();
  }, [loadPeriodicReport]);

  const buildQueryString = useCallback(
    (includePagination: boolean) => {
      const p = new URLSearchParams();
      if (search.trim()) p.set("search", search.trim());
      if (decision !== "ALL") p.set("decision", decision);
      if (reviewStatus !== "ALL") p.set("review_status", reviewStatus);
      if (confRange === "LOW") p.set("max_confidence", "70");
      if (confRange === "MID") {
        p.set("min_confidence", "70.1");
        p.set("max_confidence", "90");
      }
      if (confRange === "HIGH") p.set("min_confidence", "90.1");
      if (dateFrom) p.set("date_from", dateFrom);
      if (dateTo) p.set("date_to", dateTo);
      if (!dateFrom && !dateTo && !includePagination) {
        p.set("hours", String(periodHours));
      }
      if (includePagination) {
        p.set("limit", String(limit));
        p.set("offset", String(offset));
      }
      return p.toString();
    },
    [search, decision, reviewStatus, confRange, dateFrom, dateTo, periodHours, offset],
  );

  const loadRows = useCallback(async () => {
    setLoading(true);
    try {
      const res = await apiRequest<InspectionListResp>(
        `/api/v1/inspections?${buildQueryString(true)}`,
      );
      setItems(res.items);
      setTotal(res.total);
    } finally {
      setLoading(false);
    }
  }, [buildQueryString]);

  useEffect(() => {
    loadRows();
  }, [loadRows]);

  const handleExport = async (fmt: "csv" | "xlsx" | "pdf") => {
    setExportErr(null);
    try {
      const qs = buildQueryString(false);
      await downloadReport(`/api/v1/reports/export?format=${fmt}&${qs}`, `pharmasort_report.${fmt}`);
    } catch (err) {
      setExportErr(err instanceof Error ? err.message : "تعذر تصدير التقرير");
    }
  };

  const saveSchedule = async () => {
    setScheduleMsg(null);
    const hrs = Math.max(1, Math.min(720, Number(customHoursInput) || 24));
    setPeriodHours(hrs);
    try {
      await apiRequest("/api/v1/reports/schedule", {
        method: "PATCH",
        body: JSON.stringify({ report_interval_hours: hrs }),
      });
      setScheduleMsg(`تم تثبيت دورية التقرير كل ${hrs} ساعة بنجاح.`);
      await loadPeriodicReport();
    } catch (err) {
      setExportErr(err instanceof Error ? err.message : "تعذر حفظ الجدول");
    }
  };

  return (
    <div className="animate-fade-up space-y-5">
      {/* Custom-Interval Periodic Report Studio */}
      <section className="panel-surface rounded-3xl p-5">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex items-start gap-2.5">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-teal-500/15 text-teal-700 dark:text-teal-300">
              <CalendarClock className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-slate-900 dark:text-white">
                التقارير الدورية المخصصة وسجل الفحوصات
              </h1>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                اختر المدة التي تناسبك (بالساعات أو الأيام أو من تاريخ لتاريخ) لاستخراج وتصدير التقرير
              </p>
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => handleExport("csv")}
              className="inline-flex items-center gap-1.5 rounded-xl border border-teal-900/15 bg-white/80 px-3 py-2 text-xs font-bold text-slate-700 hover:border-teal-500 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-200"
            >
              <Download className="h-3.5 w-3.5 text-teal-600 dark:text-teal-400" />
              CSV
            </button>
            <button
              type="button"
              onClick={() => handleExport("xlsx")}
              className="inline-flex items-center gap-1.5 rounded-xl border border-emerald-500/40 bg-emerald-500/12 px-3 py-2 text-xs font-bold text-emerald-800 hover:bg-emerald-500/20 dark:text-emerald-300"
            >
              <Download className="h-3.5 w-3.5" />
              Excel
            </button>
            <button
              type="button"
              onClick={() => handleExport("pdf")}
              className="inline-flex items-center gap-1.5 rounded-xl border border-rose-500/40 bg-rose-500/12 px-3 py-2 text-xs font-bold text-rose-800 hover:bg-rose-500/20 dark:text-rose-300"
            >
              <Download className="h-3.5 w-3.5" />
              تقرير PDF للمدة
            </button>
          </div>
        </div>

        {/* Interval Selector + Custom Hours Input */}
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-teal-900/10 pt-4 text-xs dark:border-slate-800">
          <div className="flex flex-wrap items-center gap-1.5">
            {INTERVAL_PRESETS.map((p) => (
              <button
                key={p.hours}
                type="button"
                onClick={() => {
                  setDateFrom("");
                  setDateTo("");
                  setPeriodHours(p.hours);
                  setCustomHoursInput(String(p.hours));
                }}
                className={`rounded-xl px-3 py-1.5 font-bold transition ${
                  !dateFrom && !dateTo && periodHours === p.hours
                    ? "bg-gradient-to-l from-teal-600 to-sky-600 text-white shadow-sm"
                    : "panel-subtle text-slate-700 hover:border-teal-500/40 dark:text-slate-300"
                }`}
              >
                {p.label}
              </button>
            ))}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span className="text-slate-500 dark:text-slate-400">كل (ساعة مخصصة):</span>
            <input
              type="number"
              min={1}
              max={720}
              value={customHoursInput}
              onChange={(e) => {
                setCustomHoursInput(e.target.value);
                const val = Number(e.target.value);
                if (val >= 1 && val <= 720) {
                  setDateFrom("");
                  setDateTo("");
                  setPeriodHours(val);
                }
              }}
              className="num-tabular w-20 rounded-xl border border-teal-900/15 bg-white px-2.5 py-1.5 text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
            />
            <button
              type="button"
              onClick={saveSchedule}
              className="inline-flex items-center gap-1 rounded-xl bg-teal-600 px-3 py-1.5 font-bold text-white hover:bg-teal-500"
            >
              <Save className="h-3.5 w-3.5" />
              حفظ الدورية
            </button>
          </div>
        </div>

        {scheduleMsg && (
          <div className="mt-3 flex items-center gap-2 rounded-xl border border-emerald-500/40 bg-emerald-500/12 px-3 py-2 text-xs text-emerald-800 dark:text-emerald-200">
            <CheckCircle2 className="h-4 w-4" />
            <span>{scheduleMsg}</span>
          </div>
        )}
        {exportErr && (
          <div className="mt-3 rounded-xl border border-rose-500/40 bg-rose-500/12 px-3 py-2 text-xs text-rose-700 dark:text-rose-200">
            {exportErr}
          </div>
        )}

        {/* Periodic Report Live Summary Strip */}
        {periodicReport && (
          <div className="mt-4 grid grid-cols-2 gap-2.5 sm:grid-cols-3 lg:grid-cols-6">
            <div className="panel-subtle rounded-2xl p-3">
              <p className="text-[11px] text-slate-500 dark:text-slate-400">إجمالي الفترة</p>
              <p className="num-tabular mt-1 text-xl font-extrabold text-slate-900 dark:text-white">
                {periodicReport.summary.total}
              </p>
            </div>
            <div className="panel-subtle rounded-2xl p-3">
              <p className="text-[11px] text-emerald-700 dark:text-emerald-300">سليم</p>
              <p className="num-tabular mt-1 text-xl font-extrabold text-emerald-600 dark:text-emerald-400">
                {periodicReport.summary.valid}
              </p>
            </div>
            <div className="panel-subtle rounded-2xl p-3">
              <p className="text-[11px] text-rose-700 dark:text-rose-300">منتهي</p>
              <p className="num-tabular mt-1 text-xl font-extrabold text-rose-600 dark:text-rose-400">
                {periodicReport.summary.expired}
              </p>
            </div>
            <div className="panel-subtle rounded-2xl p-3">
              <p className="text-[11px] text-amber-700 dark:text-amber-300">مراجعة</p>
              <p className="num-tabular mt-1 text-xl font-extrabold text-amber-600 dark:text-amber-400">
                {periodicReport.summary.review}
              </p>
            </div>
            <div className="panel-subtle rounded-2xl p-3">
              <p className="text-[11px] text-teal-700 dark:text-teal-300">صرف FEFO</p>
              <p className="num-tabular mt-1 text-xl font-extrabold text-teal-700 dark:text-teal-300">
                {periodicReport.summary.dispensed}
              </p>
            </div>
            <div className="panel-subtle rounded-2xl p-3">
              <p className="text-[11px] text-sky-700 dark:text-sky-300">تكويد يدوي</p>
              <p className="num-tabular mt-1 text-xl font-extrabold text-sky-700 dark:text-sky-300">
                {periodicReport.summary.manual_coded}
              </p>
            </div>
          </div>
        )}
      </section>

      {/* Search & Filters */}
      <section className="panel-surface rounded-3xl p-4 sm:p-5">
        <div className="mb-3 flex items-center justify-between text-xs">
          <span className="font-bold text-slate-900 dark:text-white">البحث في السجل التفصيلي</span>
          <span className="text-slate-500 dark:text-slate-400">
            النتائج المطابقة: <strong className="num-tabular text-slate-900 dark:text-white">{total}</strong>
          </span>
        </div>

        <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-7">
          <div className="relative sm:col-span-2">
            <Search className="pointer-events-none absolute top-2.5 right-3 h-4 w-4 text-slate-400" />
            <input
              type="search"
              value={search}
              onChange={(e) => {
                setOffset(0);
                setSearch(e.target.value);
              }}
              placeholder="ابحث باسم الدواء، التاريخ، التشغيلة، أو رقم العملية..."
              className="w-full rounded-xl border border-teal-900/15 bg-white/85 py-2 pr-9 pl-3 text-xs text-slate-900 outline-none focus:border-teal-500 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
            />
          </div>

          <select
            aria-label="النتيجة"
            value={decision}
            onChange={(e) => {
              setOffset(0);
              setDecision(e.target.value);
            }}
            className="rounded-xl border border-teal-900/15 bg-white/85 px-2.5 py-2 text-xs text-slate-800 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-200"
          >
            <option value="ALL">النتيجة: الكل</option>
            <option value="VALID">سليم</option>
            <option value="EXPIRED">منتهي</option>
            <option value="REVIEW_LOW_CONFIDENCE">يحتاج مراجعة</option>
          </select>

          <select
            aria-label="نطاق الثقة"
            value={confRange}
            onChange={(e) => {
              setOffset(0);
              setConfRange(e.target.value as "ALL" | "LOW" | "MID" | "HIGH");
            }}
            className="rounded-xl border border-teal-900/15 bg-white/85 px-2.5 py-2 text-xs text-slate-800 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-200"
          >
            <option value="ALL">الثقة: الكل</option>
            <option value="LOW">70% فأقل</option>
            <option value="MID">70% إلى 90%</option>
            <option value="HIGH">أعلى من 90%</option>
          </select>

          <select
            aria-label="حالة المراجعة"
            value={reviewStatus}
            onChange={(e) => {
              setOffset(0);
              setReviewStatus(e.target.value);
            }}
            className="rounded-xl border border-teal-900/15 bg-white/85 px-2.5 py-2 text-xs text-slate-800 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-200"
          >
            <option value="ALL">المراجعة: الكل</option>
            <option value="PENDING_REVIEW">بانتظار المراجعة</option>
            <option value="OVERRIDDEN_VALID">مُعدّل يدوياً ← سليم</option>
            <option value="CONFIRMED_EXPIRED">مؤكد ← منتهي</option>
            <option value="AUTO_APPROVED">معتمد آلياً</option>
          </select>

          <div className="flex gap-2 sm:col-span-2">
            <input
              type="date"
              aria-label="من تاريخ"
              value={dateFrom}
              onChange={(e) => {
                setOffset(0);
                setDateFrom(e.target.value);
              }}
              className="num-tabular min-w-0 flex-1 rounded-xl border border-teal-900/15 bg-white/85 px-2.5 py-2 text-[11px] text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
            />
            <input
              type="date"
              aria-label="إلى تاريخ"
              value={dateTo}
              onChange={(e) => {
                setOffset(0);
                setDateTo(e.target.value);
              }}
              className="num-tabular min-w-0 flex-1 rounded-xl border border-teal-900/15 bg-white/85 px-2.5 py-2 text-[11px] text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
            />
          </div>
        </div>
      </section>

      <section className="panel-surface overflow-hidden rounded-3xl">
        <div className="overflow-x-auto">
          <table className="w-full text-right text-xs">
            <thead className="border-b border-teal-900/10 bg-teal-500/[0.04] text-slate-500 dark:border-slate-800 dark:bg-slate-950/60 dark:text-slate-400">
              <tr>
                <th className="px-4 py-3">رقم العملية</th>
                <th className="px-4 py-3">الدواء</th>
                <th className="px-4 py-3">الصلاحية المقروءة</th>
                <th className="px-4 py-3">الثقة</th>
                <th className="px-4 py-3">القرار</th>
                <th className="px-4 py-3">المراجعة</th>
                <th className="px-4 py-3">التاريخ والوقت</th>
                <th className="px-4 py-3">الصور</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-teal-900/10 dark:divide-slate-800/70">
              {loading ? (
                <tr>
                  <td colSpan={8} className="px-4 py-8 text-center text-slate-500 dark:text-slate-400">
                    جاري التحميل...
                  </td>
                </tr>
              ) : items.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-4 py-8 text-center text-slate-500 dark:text-slate-400">
                    لا توجد سجلات مطابقة.
                  </td>
                </tr>
              ) : (
                items.map((row) => (
                  <tr key={row.id} className="hover:bg-teal-500/[0.04] dark:hover:bg-slate-800/30">
                    <td className="code-id px-4 py-3 text-teal-700 dark:text-teal-300">{row.inspection_uid}</td>
                    <td className="px-4 py-3">
                      <p className="font-bold text-slate-900 dark:text-white">{row.detected_name}</p>
                      <p className="code-id text-[10px] text-slate-500 dark:text-slate-400">{row.batch_code || "—"}</p>
                    </td>
                    <td className="px-4 py-3">
                      <p className="num-tabular font-semibold text-slate-900 dark:text-white">
                        {row.parsed_expiry_date || "غير مقروء"}
                      </p>
                      <p className="code-id text-[10px] text-slate-500 dark:text-slate-400">{row.raw_ocr_text}</p>
                    </td>
                    <td className="num-tabular px-4 py-3 font-bold text-slate-800 dark:text-slate-200">
                      {row.ocr_confidence.toFixed(1)}%
                    </td>
                    <td className="px-4 py-3">
                      <DecisionBadge decision={row.decision} />
                    </td>
                    <td className="px-4 py-3">
                      <ReviewStatusBadge
                        status={row.review_status}
                        manuallyCorrected={row.manually_corrected}
                      />
                    </td>
                    <td className="num-tabular px-4 py-3 text-[11px] text-slate-500 dark:text-slate-400">
                      {formatDateTime(row.created_at)}
                    </td>
                    <td className="px-4 py-3">
                      {row.top_image_url || row.side_image_url ? (
                        <button
                          type="button"
                          onClick={() => setPreviewItem(row)}
                          className="inline-flex items-center gap-1 rounded-lg border border-teal-900/15 bg-white px-2.5 py-1 text-[11px] text-teal-700 hover:border-teal-500 dark:border-slate-700 dark:bg-slate-950 dark:text-teal-300"
                        >
                          <Eye className="h-3.5 w-3.5" />
                          معاينة
                        </button>
                      ) : (
                        <span className="text-[11px] text-slate-400">يدوي / مُنظّف</span>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        <div className="flex items-center justify-between border-t border-teal-900/10 px-4 py-3 text-xs text-slate-500 dark:border-slate-800 dark:text-slate-400">
          <span>
            عرض <strong className="num-tabular text-slate-900 dark:text-slate-200">{items.length}</strong> من{" "}
            <strong className="num-tabular text-slate-900 dark:text-slate-200">{total}</strong>
          </span>
          <div className="flex gap-2">
            <button
              type="button"
              disabled={offset === 0}
              onClick={() => setOffset(Math.max(0, offset - limit))}
              className="rounded-lg border border-teal-900/15 bg-white px-3 py-1 text-slate-800 disabled:opacity-40 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-200"
            >
              السابق
            </button>
            <button
              type="button"
              disabled={offset + limit >= total}
              onClick={() => setOffset(offset + limit)}
              className="rounded-lg border border-teal-900/15 bg-white px-3 py-1 text-slate-800 disabled:opacity-40 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-200"
            >
              التالي
            </button>
          </div>
        </div>
      </section>

      {previewItem && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm"
        >
          <div className="panel-surface animate-fade-up w-full max-w-2xl rounded-3xl p-5">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-base font-bold text-slate-900 dark:text-white">
                صور الفحص — {previewItem.detected_name}{" "}
                <span className="code-id text-xs text-teal-600 dark:text-teal-300">({previewItem.inspection_uid})</span>
              </h2>
              <button
                type="button"
                aria-label="إغلاق"
                onClick={() => setPreviewItem(null)}
                className="rounded-lg p-1 text-slate-400 hover:bg-slate-200 hover:text-slate-900 dark:hover:bg-slate-800 dark:hover:text-white"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              {previewItem.top_image_url && (
                <img
                  src={previewItem.top_image_url}
                  alt="الكاميرا العلوية"
                  className="w-full rounded-xl border border-slate-300 dark:border-slate-800"
                />
              )}
              {previewItem.side_image_url && (
                <img
                  src={previewItem.side_image_url}
                  alt="الكاميرا الجانبية"
                  className="w-full rounded-xl border border-slate-300 dark:border-slate-800"
                />
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
