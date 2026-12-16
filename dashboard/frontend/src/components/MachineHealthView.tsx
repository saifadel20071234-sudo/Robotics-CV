import { useEffect, useState } from "react";
import {
  Activity,
  AlertOctagon,
  Camera,
  Cpu,
  HardDrive,
  Lightbulb,
  Radio,
  Thermometer,
} from "lucide-react";
import { apiRequest } from "../lib/api";
import type { HardwareEvent, StationTelemetry } from "../types";
import { formatDateTime } from "./StatusBadges";

export function MachineHealthView({ telemetry }: { telemetry: StationTelemetry }) {
  const [events, setEvents] = useState<HardwareEvent[]>([]);

  useEffect(() => {
    apiRequest<HardwareEvent[]>("/api/v1/hardware/events?limit=40")
      .then(setEvents)
      .catch(() => {});
  }, [telemetry.last_updated_at]);

  const { hardware, rpi5 } = telemetry;
  const hasFault =
    telemetry.estop_active ||
    telemetry.machine_status === "ESTOP_ERROR" ||
    hardware.cam_side_status !== "ONLINE" ||
    hardware.cam_top_status !== "ONLINE";

  const componentCards = [
    {
      title: "Raspberry Pi 5 (8GB)",
      status: rpi5.connected ? "متصل" : "منقطع",
      ok: rpi5.connected,
      detail: `المعالج ${rpi5.cpu_percent}% • الحرارة ${rpi5.cpu_temp_c}°C`,
      lastSeen: rpi5.last_seen_at,
      icon: Cpu,
    },
    {
      title: "Arduino Mega 2560",
      status: hardware.arduino_connected ? "متصل" : "منقطع",
      ok: hardware.arduino_connected,
      detail: `منفذ ${hardware.arduino_port} • (${hardware.mode})`,
      lastSeen: hardware.arduino_last_seen_at,
      icon: Radio,
    },
    {
      title: "الكاميرا العلوية (C920)",
      status: hardware.cam_top_status === "ONLINE" ? "متصلة" : hardware.cam_top_status,
      ok: hardware.cam_top_status === "ONLINE",
      detail: hardware.cam_top_model,
      lastSeen: hardware.cam_top_last_seen_at,
      icon: Camera,
    },
    {
      title: "الكاميرا الجانبية (IMX708)",
      status: hardware.cam_side_status === "ONLINE" ? "متصلة" : hardware.cam_side_status,
      ok: hardware.cam_side_status === "ONLINE",
      detail: hardware.cam_side_model,
      lastSeen: hardware.cam_side_last_seen_at,
      icon: Camera,
    },
    {
      title: "إضاءة الفحص (LED Ring)",
      status: `${hardware.lighting_status} (${hardware.lighting_pwm}%)`,
      ok: hardware.lighting_status === "ON",
      detail: "إضاءة متجانسة مانعة للانعكاس",
      lastSeen: hardware.lighting_last_seen_at,
      icon: Lightbulb,
    },
    {
      title: "الحساسات والمواتير",
      status: telemetry.estop_active ? "مفصولة" : "تعمل طبيعياً",
      ok: !telemetry.estop_active,
      detail: `سير1: ${hardware.belt1} • سير2: ${hardware.belt2} • المنصة: ${hardware.turntable_angle_deg}°`,
      lastSeen: hardware.motors_last_seen_at,
      icon: Activity,
    },
  ];

  const rpiMeters = [
    { label: "استهلاك المعالج (CPU)", value: `${rpi5.cpu_percent}%`, pct: rpi5.cpu_percent, icon: Cpu, color: "bg-cyan-500 dark:bg-cyan-400" },
    { label: "الذاكرة العشوائية (RAM)", value: `${rpi5.memory_percent}%`, pct: rpi5.memory_percent, icon: Activity, color: "bg-emerald-500 dark:bg-emerald-400" },
    { label: "حرارة المعالج", value: `${rpi5.cpu_temp_c}°C`, pct: Math.min(100, (rpi5.cpu_temp_c / 85) * 100), icon: Thermometer, color: rpi5.cpu_temp_c > 70 ? "bg-rose-500" : "bg-amber-500 dark:bg-amber-400" },
    { label: "التخزين (SSD / SD)", value: `${rpi5.disk_percent}%`, pct: rpi5.disk_percent, icon: HardDrive, color: "bg-sky-500 dark:bg-sky-400" },
  ];

  return (
    <div className="animate-fade-up space-y-5">
      <div className="panel-surface rounded-2xl p-5">
        <h1 className="text-lg font-bold text-slate-900 dark:text-white">
          مراقبة حالة الماكينة وموارد المعالجة
        </h1>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          عرض لحظي لاتصال Raspberry Pi 5 وArduino Mega والكاميرتين والحساسات مع آخر وقت اتصال وسجل الأعطال
        </p>
      </div>

      {hasFault && (
        <div
          role="alert"
          className="flex items-center gap-3 rounded-2xl border border-rose-500/50 bg-rose-500/15 p-4 text-sm text-rose-800 dark:text-rose-100"
        >
          <AlertOctagon className="h-5 w-5 shrink-0 text-rose-500 dark:text-rose-400" />
          <div>
            <p className="font-bold">تنبيه عطل أو تفعيل طوارئ في الماكينة</p>
            <p className="text-xs text-rose-700 dark:text-rose-200/80">
              الكاميرا الجانبية: {hardware.cam_side_status} | حالة E-Stop: {telemetry.estop_active ? "مفعل" : "سليم"}
            </p>
          </div>
        </div>
      )}

      <section className="grid gap-3.5 sm:grid-cols-2 lg:grid-cols-4">
        {rpiMeters.map((m) => {
          const Icon = m.icon;
          return (
            <div key={m.label} className="panel-surface panel-surface-interactive rounded-2xl p-4">
              <div className="flex items-center justify-between text-xs">
                <span className="flex items-center gap-1.5 text-slate-500 dark:text-slate-400">
                  <Icon className="h-3.5 w-3.5 text-cyan-600 dark:text-cyan-400" />
                  {m.label}
                </span>
                <strong className="num-tabular text-sm text-slate-900 dark:text-white">{m.value}</strong>
              </div>
              <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
                <div
                  className={`h-full rounded-full transition-all duration-500 ${m.color}`}
                  style={{ width: `${Math.min(100, m.pct)}%` }}
                />
              </div>
            </div>
          );
        })}
      </section>

      <section className="grid gap-3.5 sm:grid-cols-2 lg:grid-cols-3">
        {componentCards.map((c) => {
          const Icon = c.icon;
          return (
            <div
              key={c.title}
              className={`panel-surface panel-surface-interactive rounded-2xl p-4 ${
                !c.ok ? "border-rose-500/50 bg-rose-500/10" : ""
              }`}
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Icon className={`h-4 w-4 ${c.ok ? "text-cyan-600 dark:text-cyan-400" : "text-rose-500"}`} />
                  <h2 className="text-sm font-bold text-slate-900 dark:text-white">{c.title}</h2>
                </div>
                <span
                  className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                    c.ok
                      ? "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300"
                      : "bg-rose-500/20 text-rose-700 dark:text-rose-300"
                  }`}
                >
                  <span className={`h-1.5 w-1.5 rounded-full ${c.ok ? "bg-emerald-500" : "bg-rose-500"}`} />
                  {c.status}
                </span>
              </div>
              <p className="mt-2 text-xs text-slate-600 dark:text-slate-300">{c.detail}</p>
              <p className="mt-2 text-[11px] text-slate-500 dark:text-slate-400">
                آخر اتصال: <span className="num-tabular text-slate-700 dark:text-slate-300">{formatDateTime(c.lastSeen)}</span>
              </p>
            </div>
          );
        })}
      </section>

      <section className="panel-surface rounded-2xl p-5">
        <h2 className="mb-3 text-sm font-bold text-slate-900 dark:text-white">
          سجل الأعطال والأحداث (السياق قبل المشكلة وبعدها)
        </h2>
        <div className="space-y-2.5">
          {events.map((ev) => (
            <div
              key={ev.id}
              className={`rounded-xl border p-3.5 text-xs ${
                ev.severity === "CRITICAL"
                  ? "border-rose-500/40 bg-rose-500/10"
                  : ev.severity === "WARNING"
                    ? "border-amber-500/35 bg-amber-500/10"
                    : "panel-subtle"
              }`}
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-bold text-slate-900 dark:text-white">
                  <span className="code-id ml-1.5 text-cyan-600 dark:text-cyan-300">[{ev.component}]</span>
                  {ev.message}
                </span>
                <span className="num-tabular text-[11px] text-slate-500 dark:text-slate-400">
                  {formatDateTime(ev.created_at)}
                </span>
              </div>
              {(ev.before_context || ev.after_context) && (
                <div className="mt-2 grid gap-2 border-t border-slate-200 pt-2 text-[11px] sm:grid-cols-2 dark:border-slate-800/70">
                  <p className="text-slate-700 dark:text-slate-300">
                    <strong className="text-slate-500 dark:text-slate-400">قبل الحدث:</strong> {ev.before_context || "—"}
                  </p>
                  <p className="text-slate-700 dark:text-slate-300">
                    <strong className="text-slate-500 dark:text-slate-400">بعد الحدث:</strong> {ev.after_context || "—"}
                  </p>
                </div>
              )}
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
