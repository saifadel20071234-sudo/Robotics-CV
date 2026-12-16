import { useCallback, useEffect, useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AlertTriangle, Calendar, RefreshCw } from "lucide-react";
import { apiRequest } from "../lib/api";
import type { AnalyticsSummary } from "../types";
import { failureReasonLabel } from "./StatusBadges";

export function AnalyticsView({ isDark }: { isDark: boolean }) {
  const [rangePreset, setRangePreset] = useState<"today" | "week" | "all" | "custom">("all");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [decisionFilter, setDecisionFilter] = useState("ALL");
  const [data, setData] = useState<AnalyticsSummary | null>(null);
  const [loading, setLoading] = useState(true);

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      params.set("range", rangePreset);
      if (rangePreset === "custom") {
        if (dateFrom) params.set("date_from", dateFrom);
        if (dateTo) params.set("date_to", dateTo);
      }
      if (decisionFilter !== "ALL") params.set("decision", decisionFilter);
      const res = await apiRequest<AnalyticsSummary>(`/api/v1/analytics/summary?${params.toString()}`);
      setData(res);
    } finally {
      setLoading(false);
    }
  }, [rangePreset, dateFrom, dateTo, decisionFilter]);

  useEffect(() => {
    loadAnalytics();
  }, [loadAnalytics]);

  const outcomePie = data
    ? [
        { name: "سليم", value: data.kpis.valid, color: "#10B981" },
        { name: "منتهي", value: data.kpis.expired, color: "#EF4444" },
        { name: "مراجعة", value: data.kpis.review, color: "#F59E0B" },
      ].filter((d) => d.value > 0)
    : [];

  const passRate =
    data && data.kpis.total > 0 ? ((data.kpis.valid / data.kpis.total) * 100).toFixed(1) : "0.0";
  const maxFailure = data ? Math.max(1, ...data.failure_reasons.map((f) => f.count)) : 1;

  const gridStroke = isDark ? "#1e293b" : "#e2e8f0";
  const axisColor = isDark ? "#94a3b8" : "#64748b";
  const tooltipStyle = {
    backgroundColor: isDark ? "#0c1424" : "#ffffff",
    borderColor: isDark ? "#334155" : "#cbd5e1",
    borderRadius: "10px",
    color: isDark ? "#f8fafc" : "#0f172a",
  };

  return (
    <div className="animate-fade-up space-y-5">
      <section className="panel-surface rounded-2xl p-4 sm:p-5">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <h1 className="text-lg font-bold text-slate-900 dark:text-white">
              إحصائيات الإنتاج وجودة القراءة
            </h1>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              تحليل توزيع النتائج، أداء زوايا المنصة الـ4، دقة كل دواء، وأسباب الفشل المتكررة
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-xs">
            {(
              [
                ["today", "اليوم"],
                ["week", "هذا الأسبوع"],
                ["all", "كل الفترات"],
                ["custom", "فترة مخصصة"],
              ] as const
            ).map(([key, label]) => (
              <button
                key={key}
                type="button"
                onClick={() => setRangePreset(key)}
                className={`rounded-xl px-3 py-1.5 font-bold transition ${
                  rangePreset === key
                    ? "bg-cyan-600 text-white"
                    : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-300"
                }`}
              >
                {label}
              </button>
            ))}

            <select
              aria-label="تصفية حسب النتيجة"
              value={decisionFilter}
              onChange={(e) => setDecisionFilter(e.target.value)}
              className="rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-slate-800 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-200"
            >
              <option value="ALL">كل النتائج</option>
              <option value="VALID">سليم فقط</option>
              <option value="EXPIRED">منتهي فقط</option>
              <option value="REVIEW_LOW_CONFIDENCE">مراجعة فقط</option>
            </select>

            <button
              type="button"
              onClick={loadAnalytics}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-slate-700 hover:text-slate-950 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-300 dark:hover:text-white"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              تحديث
            </button>
          </div>
        </div>

        {rangePreset === "custom" && (
          <div className="mt-3 flex flex-wrap items-center gap-3 border-t border-slate-200 pt-3 text-xs dark:border-slate-800">
            <Calendar className="h-4 w-4 text-cyan-600 dark:text-cyan-400" />
            <label className="flex items-center gap-2 text-slate-700 dark:text-slate-300">
              من:
              <input
                type="date"
                value={dateFrom}
                onChange={(e) => setDateFrom(e.target.value)}
                className="num-tabular rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
              />
            </label>
            <label className="flex items-center gap-2 text-slate-700 dark:text-slate-300">
              إلى:
              <input
                type="date"
                value={dateTo}
                onChange={(e) => setDateTo(e.target.value)}
                className="num-tabular rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
              />
            </label>
          </div>
        )}
      </section>

      {loading || !data ? (
        <div className="panel-surface rounded-2xl p-10 text-center text-sm text-slate-500 dark:text-slate-400">
          جاري تحليل البيانات...
        </div>
      ) : (
        <>
          <section className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
            <div className="panel-surface rounded-2xl p-4">
              <p className="text-xs text-slate-500 dark:text-slate-400">إجمالي المفحوص</p>
              <p className="num-tabular mt-1 text-2xl font-bold text-slate-900 dark:text-white">{data.kpis.total}</p>
            </div>
            <div className="panel-surface rounded-2xl border-t-2 border-t-emerald-500/70 p-4">
              <p className="text-xs text-emerald-600 dark:text-emerald-300">سليم</p>
              <p className="num-tabular mt-1 text-2xl font-bold text-emerald-600 dark:text-emerald-400">{data.kpis.valid}</p>
            </div>
            <div className="panel-surface rounded-2xl border-t-2 border-t-rose-500/70 p-4">
              <p className="text-xs text-rose-600 dark:text-rose-300">منتهي</p>
              <p className="num-tabular mt-1 text-2xl font-bold text-rose-600 dark:text-rose-400">{data.kpis.expired}</p>
            </div>
            <div className="panel-surface rounded-2xl border-t-2 border-t-amber-500/70 p-4">
              <p className="text-xs text-amber-600 dark:text-amber-300">مراجعة</p>
              <p className="num-tabular mt-1 text-2xl font-bold text-amber-600 dark:text-amber-400">{data.kpis.review}</p>
            </div>
            <div className="panel-surface rounded-2xl p-4">
              <p className="text-xs text-slate-500 dark:text-slate-400">متوسط زمن الفحص</p>
              <p className="num-tabular mt-1 text-2xl font-bold text-cyan-600 dark:text-cyan-400">
                {(data.kpis.avg_cycle_time_ms / 1000).toFixed(2)}s
              </p>
            </div>
            <div className="panel-surface rounded-2xl p-4">
              <p className="text-xs text-slate-500 dark:text-slate-400">إعادة التصوير</p>
              <p className="num-tabular mt-1 text-2xl font-bold text-slate-900 dark:text-slate-100">
                {data.kpis.total_retries}
              </p>
            </div>
          </section>

          <div className="grid gap-5 lg:grid-cols-12">
            <div className="panel-surface rounded-2xl p-5 lg:col-span-4">
              <h2 className="mb-1 text-sm font-bold text-slate-900 dark:text-white">توزيع نتائج الفرز</h2>
              <p className="mb-3 text-xs text-slate-500 dark:text-slate-400">نسبة العلب السليمة إلى المعزولة</p>
              <div className="relative h-56">
                {outcomePie.length === 0 ? (
                  <div className="flex h-full items-center justify-center text-xs text-slate-500">
                    لا توجد بيانات
                  </div>
                ) : (
                  <>
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={outcomePie}
                          dataKey="value"
                          nameKey="name"
                          innerRadius={60}
                          outerRadius={86}
                          paddingAngle={3}
                        >
                          {outcomePie.map((entry) => (
                            <Cell key={entry.name} fill={entry.color} />
                          ))}
                        </Pie>
                        <Tooltip contentStyle={tooltipStyle} />
                      </PieChart>
                    </ResponsiveContainer>
                    <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
                      <span className="num-tabular text-2xl font-bold text-slate-900 dark:text-white">{passRate}%</span>
                      <span className="text-[11px] text-slate-500 dark:text-slate-400">نسبة السليم</span>
                    </div>
                  </>
                )}
              </div>
              <div className="mt-2 flex flex-wrap justify-center gap-4 text-xs">
                {outcomePie.map((e) => (
                  <span key={e.name} className="inline-flex items-center gap-1.5 text-slate-700 dark:text-slate-300">
                    <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: e.color }} />
                    {e.name}: <strong className="num-tabular">{e.value}</strong>
                  </span>
                ))}
              </div>
            </div>

            <div className="panel-surface rounded-2xl p-5 lg:col-span-8">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-sm font-bold text-slate-900 dark:text-white">منحنى ثقة القراءة لآخر الفحوصات</h2>
                  <p className="text-xs text-slate-500 dark:text-slate-400">مع خط الأمان الصيدلي عند 70%</p>
                </div>
                <span className="num-tabular rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-1 text-xs font-semibold text-cyan-700 dark:text-cyan-300">
                  المتوسط العام: {data.kpis.avg_ocr_confidence}%
                </span>
              </div>
              <div className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={data.recent_series}>
                    <defs>
                      <linearGradient id="confArea" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#06b6d4" stopOpacity={0.38} />
                        <stop offset="95%" stopColor="#06b6d4" stopOpacity={0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
                    <XAxis dataKey="name" stroke={axisColor} fontSize={10} />
                    <YAxis domain={[35, 100]} stroke={axisColor} fontSize={11} />
                    <Tooltip contentStyle={tooltipStyle} />
                    <ReferenceLine y={70} stroke="#f59e0b" strokeDasharray="4 4" label={{ value: "70%", fill: "#f59e0b", fontSize: 11 }} />
                    <Area
                      type="monotone"
                      dataKey="confidence"
                      name="نسبة الثقة %"
                      stroke="#0891b2"
                      strokeWidth={2.5}
                      fill="url(#confArea)"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="grid gap-5 lg:grid-cols-12">
            <div className="panel-surface rounded-2xl p-5 lg:col-span-5">
              <h2 className="mb-1 text-sm font-bold text-slate-900 dark:text-white">أداء زوايا المنصة الدوارة (360°)</h2>
              <p className="mb-3 text-xs text-slate-500 dark:text-slate-400">متوسط الثقة المحققة في كل زاوية التقاط</p>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.by_angle.map((a) => ({ ...a, angleLabel: `${a.angle}°` }))}>
                    <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
                    <XAxis dataKey="angleLabel" stroke={axisColor} fontSize={11} />
                    <YAxis domain={[0, 100]} stroke={axisColor} fontSize={11} />
                    <Tooltip contentStyle={tooltipStyle} />
                    <Bar dataKey="avg_confidence" name="متوسط الثقة %" fill="#0ea5e9" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="panel-surface rounded-2xl p-5 lg:col-span-7">
              <h2 className="mb-1 text-sm font-bold text-slate-900 dark:text-white">الإنتاج اليومي حسب القرار</h2>
              <p className="mb-3 text-xs text-slate-500 dark:text-slate-400">توزيع السليم والمنتهي والمراجعة عبر الأيام</p>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.timeline}>
                    <CartesianGrid strokeDasharray="3 3" stroke={gridStroke} />
                    <XAxis dataKey="day" stroke={axisColor} fontSize={11} />
                    <YAxis stroke={axisColor} fontSize={11} />
                    <Tooltip contentStyle={tooltipStyle} />
                    <Bar dataKey="valid_count" name="سليم" stackId="a" fill="#10B981" />
                    <Bar dataKey="expired_count" name="منتهي" stackId="a" fill="#EF4444" />
                    <Bar dataKey="review_count" name="مراجعة" stackId="a" fill="#F59E0B" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="grid gap-5 lg:grid-cols-12">
            <div className="panel-surface rounded-2xl p-5 lg:col-span-7">
              <h2 className="mb-3 text-sm font-bold text-slate-900 dark:text-white">دقة القراءة حسب اسم الدواء</h2>
              <div className="overflow-x-auto">
                <table className="w-full text-right text-xs">
                  <thead className="border-b border-slate-200 text-slate-500 dark:border-slate-800 dark:text-slate-400">
                    <tr>
                      <th className="py-2">الدواء</th>
                      <th className="py-2">العدد</th>
                      <th className="py-2">متوسط الثقة</th>
                      <th className="py-2">سليم / منتهي / مراجعة</th>
                      <th className="py-2">إعادة تصوير</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200/70 dark:divide-slate-800/70">
                    {data.by_medicine.map((m) => (
                      <tr key={m.name}>
                        <td className="py-2.5 font-bold text-slate-900 dark:text-white">{m.name}</td>
                        <td className="num-tabular py-2.5 text-slate-700 dark:text-slate-200">{m.total}</td>
                        <td className="num-tabular py-2.5 font-semibold text-cyan-600 dark:text-cyan-300">{m.avg_confidence}%</td>
                        <td className="num-tabular py-2.5">
                          <span className="text-emerald-600 dark:text-emerald-400">{m.valid_count}</span> /{" "}
                          <span className="text-rose-600 dark:text-rose-400">{m.expired_count}</span> /{" "}
                          <span className="text-amber-600 dark:text-amber-400">{m.review_count}</span>
                        </td>
                        <td className="num-tabular py-2.5 text-slate-600 dark:text-slate-300">{m.retries}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="space-y-5 lg:col-span-5">
              <div className="panel-surface rounded-2xl p-5">
                <h2 className="mb-3 text-sm font-bold text-slate-900 dark:text-white">دقة القراءة حسب نوع الطباعة</h2>
                <div className="space-y-2.5 text-xs">
                  {data.by_print_type.map((p) => (
                    <div
                      key={p.print_type}
                      className="panel-subtle flex items-center justify-between rounded-xl px-3.5 py-2.5"
                    >
                      <div>
                        <p className="font-bold uppercase text-slate-900 dark:text-white">{p.print_type}</p>
                        <p className="text-[11px] text-slate-500 dark:text-slate-400">
                          العلب: <span className="num-tabular">{p.total}</span>
                        </p>
                      </div>
                      <div className="text-left">
                        <p className="num-tabular font-bold text-cyan-600 dark:text-cyan-300">{p.avg_confidence}%</p>
                        <p className="text-[11px] text-slate-500 dark:text-slate-400">
                          إعادة تصوير: <span className="num-tabular">{p.retries}</span>
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="panel-surface rounded-2xl p-5">
                <h2 className="mb-3 text-sm font-bold text-slate-900 dark:text-white">أكثر أسباب الفشل والمراجعة تكراراً</h2>
                {data.failure_reasons.length === 0 ? (
                  <p className="text-xs text-slate-500 dark:text-slate-400">لا توجد حالات فشل مسجلة.</p>
                ) : (
                  <div className="space-y-3 text-xs">
                    {data.failure_reasons.map((fr) => (
                      <div key={fr.reason} className="space-y-1">
                        <div className="flex items-center justify-between">
                          <span className="font-semibold text-amber-700 dark:text-amber-200">
                            {failureReasonLabel(fr.reason)}
                          </span>
                          <span className="num-tabular font-bold text-amber-600 dark:text-amber-400">{fr.count}</span>
                        </div>
                        <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
                          <div
                            className="h-full rounded-full bg-amber-500 dark:bg-amber-400"
                            style={{ width: `${(fr.count / maxFailure) * 100}%` }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>

          {data.near_expiry_alerts.length > 0 && (
            <section className="panel-surface rounded-2xl border-amber-500/30 p-5">
              <h2 className="mb-3 flex items-center gap-2 text-sm font-bold text-amber-700 dark:text-amber-300">
                <AlertTriangle className="h-4 w-4" />
                تنبيهات الأدوية القريبة من الانتهاء (مجمّعة حسب الدواء والتشغيلة خلال{" "}
                <span className="num-tabular">{data.kpis.near_expiry_warning_days}</span> يوماً)
              </h2>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {data.near_expiry_alerts.map((a) => (
                  <div key={`${a.detected_name}-${a.batch_code}-${a.parsed_expiry_date}`} className="panel-subtle rounded-2xl p-3.5 text-xs">
                    <div className="flex items-start justify-between gap-2">
                      <div className="min-w-0">
                        <p className="truncate font-extrabold text-slate-900 dark:text-white">{a.detected_name}</p>
                        <p className="mt-0.5 truncate text-[11px] font-semibold text-blue-700 dark:text-sky-300">
                          {a.generic_name || "—"} {a.dosage_form ? `• ${a.dosage_form}` : ""}
                        </p>
                      </div>
                      <span className="num-tabular shrink-0 rounded-full bg-amber-500 px-2.5 py-0.5 text-[11px] font-extrabold text-slate-950">
                        {a.box_count} علبة
                      </span>
                    </div>
                    <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 border-t border-slate-200/70 pt-2 text-[11px] dark:border-slate-800">
                      <span className="text-amber-700 dark:text-amber-300">
                        انتهاء: <strong className="num-tabular">{a.parsed_expiry_date}</strong>
                      </span>
                      <span className="code-id text-slate-600 dark:text-slate-300">
                        {a.batch_code || a.inspection_uid}
                      </span>
                    </div>
                    {(a.manufacturer || a.print_type) && (
                      <p className="mt-1 text-[10px] text-slate-500">
                        {a.manufacturer || "—"} {a.print_type ? `• ${a.print_type}` : ""}
                        {a.supplier_name ? ` • ${a.supplier_name}` : ""}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            </section>
          )}
        </>
      )}
    </div>
  );
}
