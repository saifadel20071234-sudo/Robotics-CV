import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  Code2,
  Database,
  Save,
  Sliders,
  Trash2,
  UserPlus,
  Users,
} from "lucide-react";
import { apiRequest } from "../lib/api";
import type { AuditLog, StationTelemetry, SystemConfig, UserProfile, UserRole } from "../types";
import { MedicinesCatalogView } from "./MedicinesCatalogView";
import { formatDateTime } from "./StatusBadges";

export function SettingsView({
  telemetry,
  user,
  onConfigSaved,
}: {
  telemetry: StationTelemetry;
  user: UserProfile;
  onConfigSaved: () => void;
}) {
  const [config, setConfig] = useState<SystemConfig | null>(null);
  const [users, setUsers] = useState<UserProfile[]>([]);
  const [audits, setAudits] = useState<AuditLog[]>([]);
  const [protocol, setProtocol] = useState<Record<string, unknown> | null>(null);

  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [errMsg, setErrMsg] = useState<string | null>(null);

  const [newUsername, setNewUsername] = useState("");
  const [newFullName, setNewFullName] = useState("");
  const [newRole, setNewRole] = useState<UserRole>("pharmacist");
  const [newPassword, setNewPassword] = useState("");

  const isRunning =
    telemetry.machine_status === "RUNNING" || telemetry.machine_status === "SAFE_STOPPING";

  const loadAll = async () => {
    const [cfg, userList, aud, proto] = await Promise.all([
      apiRequest<SystemConfig>("/api/v1/config"),
      apiRequest<UserProfile[]>("/api/v1/users"),
      apiRequest<AuditLog[]>("/api/v1/audit-logs?limit=25"),
      apiRequest<Record<string, unknown>>("/api/v1/integrations/protocol"),
    ]);
    setConfig(cfg);
    setUsers(userList);
    setAudits(aud);
    setProtocol(proto);
  };

  useEffect(() => {
    loadAll();
  }, []);

  const saveConfig = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!config) return;
    setSaving(true);
    setMsg(null);
    setErrMsg(null);
    try {
      const payload: Record<string, unknown> = {
        confidence_threshold: config.confidence_threshold,
        near_expiry_warning_days: config.near_expiry_warning_days,
        lighting_pwm: config.lighting_pwm,
        camera_hdr_enabled: config.camera_hdr_enabled,
        max_capture_retries: config.max_capture_retries,
        image_retention_valid_days: config.image_retention_valid_days,
        image_retention_review_days: config.image_retention_review_days,
        keep_review_images_only: config.keep_review_images_only,
      };
      if (!isRunning) {
        payload.conveyor_speed_pct = config.conveyor_speed_pct;
        payload.turntable_dwell_ms = config.turntable_dwell_ms;
      }
      const updated = await apiRequest<SystemConfig>("/api/v1/config", {
        method: "PATCH",
        body: JSON.stringify(payload),
      });
      setConfig(updated);
      setMsg("تم حفظ إعدادات النظام وتوثيقها في سجل التدقيق.");
      onConfigSaved();
    } catch (err) {
      setErrMsg(err instanceof Error ? err.message : "فشل حفظ الإعدادات");
    } finally {
      setSaving(false);
    }
  };

  const runCleanup = async () => {
    const res = await apiRequest<{ deleted_files: number; storage: SystemConfig["storage"] }>(
      "/api/v1/storage/cleanup",
      { method: "POST" },
    );
    setMsg(`تم حذف ${res.deleted_files} صورة قديمة بنجاح.`);
    if (config) setConfig({ ...config, storage: res.storage });
  };

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrMsg(null);
    try {
      await apiRequest<UserProfile>("/api/v1/users", {
        method: "POST",
        body: JSON.stringify({
          username: newUsername.trim(),
          full_name: newFullName.trim(),
          role: newRole,
          password: newPassword,
        }),
      });
      setNewUsername("");
      setNewFullName("");
      setNewPassword("");
      setMsg("تم إنشاء الحساب بنجاح.");
      await loadAll();
    } catch (err) {
      setErrMsg(err instanceof Error ? err.message : "تعذر إنشاء الحساب");
    }
  };

  const handleToggleUser = async (uid: number) => {
    setErrMsg(null);
    try {
      await apiRequest(`/api/v1/users/${uid}/toggle`, { method: "PATCH" });
      await loadAll();
    } catch (err) {
      setErrMsg(err instanceof Error ? err.message : "تعذر تغيير حالة الحساب");
    }
  };

  if (!config) {
    return (
      <div className="panel-surface rounded-2xl p-8 text-center text-sm text-slate-500 dark:text-slate-400">
        جاري تحميل الإعدادات...
      </div>
    );
  }

  return (
    <div className="animate-fade-up space-y-5">
      <div className="panel-surface rounded-2xl p-4 sm:p-5">
        <h1 className="text-lg font-bold text-slate-900 dark:text-white">
          إعدادات النظام والصلاحيات والتكامل
        </h1>
        <p className="text-xs text-slate-500 dark:text-slate-400">
          ضبط حد الثقة، معايير الحركة المحمية، سياسة حفظ الصور، حسابات الفريق، وعقود الربط
        </p>
      </div>

      {msg && (
        <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/15 px-4 py-2.5 text-xs text-emerald-800 dark:text-emerald-200">
          {msg}
        </div>
      )}
      {errMsg && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/15 px-4 py-2.5 text-xs text-rose-800 dark:text-rose-200">
          {errMsg}
        </div>
      )}

      <form onSubmit={saveConfig} className="grid gap-5 lg:grid-cols-2">
        <div className="panel-surface space-y-4 rounded-2xl p-5">
          <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
            <Sliders className="h-4 w-4 text-cyan-600 dark:text-cyan-400" />
            الذكاء الاصطناعي والكاميرات والحركة
          </h2>

          <div className="grid gap-3 text-xs sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-slate-500 dark:text-slate-400">حد الثقة للتحويل للمراجعة (%)</label>
              <input
                type="number"
                min={50}
                max={99}
                step={0.5}
                value={config.confidence_threshold}
                onChange={(e) => setConfig({ ...config, confidence_threshold: Number(e.target.value) })}
                className="num-tabular w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
              />
            </div>

            <div>
              <label className="mb-1 block text-slate-500 dark:text-slate-400">شدة الإضاءة (%)</label>
              <input
                type="number"
                min={0}
                max={100}
                value={config.lighting_pwm}
                onChange={(e) => setConfig({ ...config, lighting_pwm: Number(e.target.value) })}
                className="num-tabular w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
              />
            </div>

            <div>
              <label className="mb-1 block text-slate-500 dark:text-slate-400">أقصى محاولات إعادة التصوير</label>
              <input
                type="number"
                min={0}
                max={5}
                value={config.max_capture_retries}
                onChange={(e) => setConfig({ ...config, max_capture_retries: Number(e.target.value) })}
                className="num-tabular w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
              />
            </div>

            <div>
              <label className="mb-1 block text-slate-500 dark:text-slate-400">تنبيه قرب الانتهاء (أيام)</label>
              <input
                type="number"
                min={7}
                max={365}
                value={config.near_expiry_warning_days}
                onChange={(e) => setConfig({ ...config, near_expiry_warning_days: Number(e.target.value) })}
                className="num-tabular w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
              />
            </div>
          </div>

          <label className="flex items-center gap-2 text-xs text-slate-700 dark:text-slate-300">
            <input
              type="checkbox"
              checked={config.camera_hdr_enabled}
              onChange={(e) => setConfig({ ...config, camera_hdr_enabled: e.target.checked })}
            />
            تفعيل وضع HDR التلقائي لمنع انعكاس الضوء على العلب
          </label>

          <div className="space-y-3 rounded-xl border border-amber-500/35 bg-amber-500/8 p-3.5 text-xs">
            <div className="flex items-center gap-2 font-bold text-amber-700 dark:text-amber-300">
              <AlertTriangle className="h-4 w-4" />
              إعدادات الحركة (تُقفل أثناء التشغيل لتجنب الفرز الخاطئ)
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-slate-500 dark:text-slate-400">سرعة السير (%)</label>
                <input
                  type="number"
                  min={20}
                  max={100}
                  disabled={isRunning}
                  value={config.conveyor_speed_pct}
                  onChange={(e) => setConfig({ ...config, conveyor_speed_pct: Number(e.target.value) })}
                  className="num-tabular w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900 disabled:opacity-45 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                />
              </div>
              <div>
                <label className="mb-1 block text-slate-500 dark:text-slate-400">زمن توقف المنصة الدوارة (ms)</label>
                <input
                  type="number"
                  min={150}
                  max={2000}
                  disabled={isRunning}
                  value={config.turntable_dwell_ms}
                  onChange={(e) => setConfig({ ...config, turntable_dwell_ms: Number(e.target.value) })}
                  className="num-tabular w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900 disabled:opacity-45 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                />
              </div>
            </div>
          </div>
        </div>

        <div className="panel-surface space-y-4 rounded-2xl p-5">
          <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
            <Database className="h-4 w-4 text-cyan-600 dark:text-cyan-400" />
            سياسة حفظ الصور والتخزين
          </h2>

          <div className="panel-subtle rounded-xl p-3.5 text-xs">
            <p className="text-slate-500 dark:text-slate-400">الاستهلاك الحالي لصور الفحص:</p>
            <p className="num-tabular mt-1 text-base font-bold text-cyan-600 dark:text-cyan-300">
              {config.storage.image_count} صورة ({config.storage.total_mb} MB)
            </p>
          </div>

          <div className="grid gap-3 text-xs sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-slate-500 dark:text-slate-400">حفظ صور السليم (أيام)</label>
              <input
                type="number"
                min={1}
                max={90}
                value={config.image_retention_valid_days}
                onChange={(e) => setConfig({ ...config, image_retention_valid_days: Number(e.target.value) })}
                className="num-tabular w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
              />
            </div>
            <div>
              <label className="mb-1 block text-slate-500 dark:text-slate-400">حفظ صور المراجعة والمنتهي (أيام)</label>
              <input
                type="number"
                min={1}
                max={365}
                value={config.image_retention_review_days}
                onChange={(e) => setConfig({ ...config, image_retention_review_days: Number(e.target.value) })}
                className="num-tabular w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
              />
            </div>
          </div>

          <label className="flex items-center gap-2 text-xs text-slate-700 dark:text-slate-300">
            <input
              type="checkbox"
              checked={config.keep_review_images_only}
              onChange={(e) => setConfig({ ...config, keep_review_images_only: e.target.checked })}
            />
            الاحتفاظ بالصور لحالات المراجعة/المنتهي فقط لتوفير المساحة
          </label>

          <div className="flex flex-wrap gap-2.5 pt-2">
            <button
              type="submit"
              disabled={saving}
              className="inline-flex items-center gap-1.5 rounded-xl bg-cyan-600 px-4 py-2 text-xs font-bold text-white hover:bg-cyan-500 disabled:opacity-40"
            >
              <Save className="h-4 w-4" />
              {saving ? "جاري الحفظ..." : "حفظ الإعدادات"}
            </button>
            <button
              type="button"
              onClick={runCleanup}
              className="inline-flex items-center gap-1.5 rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-2 text-xs font-bold text-rose-700 hover:bg-rose-500/20 dark:text-rose-200"
            >
              <Trash2 className="h-4 w-4" />
              تنظيف الصور القديمة الآن
            </button>
          </div>
        </div>
      </form>

      <section className="panel-surface rounded-2xl p-5">
        <h2 className="mb-3 flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
          <Users className="h-4 w-4 text-cyan-600 dark:text-cyan-400" />
          إدارة حسابات الفريق والصلاحيات
        </h2>

        <form
          onSubmit={handleCreateUser}
          className="panel-subtle mb-4 grid gap-2.5 rounded-xl p-3 text-xs sm:grid-cols-5"
        >
          <input
            type="text"
            placeholder="اسم المستخدم (dr_ahmed)"
            value={newUsername}
            onChange={(e) => setNewUsername(e.target.value)}
            className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
            required
          />
          <input
            type="text"
            placeholder="الاسم الكامل"
            value={newFullName}
            onChange={(e) => setNewFullName(e.target.value)}
            className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
            required
          />
          <select
            value={newRole}
            onChange={(e) => setNewRole(e.target.value as UserRole)}
            className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
          >
            <option value="pharmacist">دكتور صيدلاني (pharmacist)</option>
            <option value="admin">مهندس نظام (admin)</option>
          </select>
          <input
            type="password"
            placeholder="كلمة المرور (6 أحرف+)"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
            required
          />
          <button
            type="submit"
            className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-cyan-600 px-3 py-2 font-bold text-white hover:bg-cyan-500"
          >
            <UserPlus className="h-4 w-4" />
            إضافة حساب
          </button>
        </form>

        <div className="grid gap-2.5 text-xs sm:grid-cols-2 lg:grid-cols-3">
          {users.map((u) => (
            <div key={u.id} className="panel-subtle flex items-center justify-between rounded-xl p-3">
              <div>
                <p className="font-bold text-slate-900 dark:text-white">{u.full_name}</p>
                <p className="text-[11px] text-slate-500 dark:text-slate-400">
                  <span className="code-id">{u.username}</span> •{" "}
                  {u.role === "admin" ? "مهندس نظام" : "دكتور صيدلاني"}
                </p>
              </div>
              <button
                type="button"
                disabled={u.id === user.id}
                onClick={() => handleToggleUser(u.id)}
                className={`rounded-lg px-2.5 py-1 text-[11px] font-bold disabled:opacity-40 ${
                  u.is_active
                    ? "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300"
                    : "bg-rose-500/15 text-rose-700 dark:text-rose-300"
                }`}
              >
                {u.is_active ? "نشط" : "معطّل"}
              </button>
            </div>
          ))}
        </div>
      </section>

      <MedicinesCatalogView />

      <div className="grid gap-5 lg:grid-cols-2">
        <section className="panel-surface rounded-2xl p-5">
          <h2 className="mb-2 flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
            <Code2 className="h-4 w-4 text-cyan-600 dark:text-cyan-400" />
            عقود التكامل لباقي فرق المشروع
          </h2>
          <pre
            dir="ltr"
            className="code-id max-h-64 overflow-auto rounded-xl border border-slate-200 bg-slate-900 p-3 text-[11px] text-cyan-200 dark:border-slate-800 dark:bg-slate-950"
          >
            {JSON.stringify(protocol, null, 2)}
          </pre>
        </section>

        <section className="panel-surface rounded-2xl p-5">
          <h2 className="mb-2 text-sm font-bold text-slate-900 dark:text-white">سجل التدقيق الأخير</h2>
          <div className="max-h-64 space-y-2 overflow-y-auto text-xs">
            {audits.map((a) => (
              <div key={a.id} className="panel-subtle rounded-xl p-2.5">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-cyan-700 dark:text-cyan-300">
                    {a.actor_username} • {a.action_type}
                  </span>
                  <span className="num-tabular text-[10px] text-slate-500">
                    {formatDateTime(a.created_at)}
                  </span>
                </div>
                <p className="mt-1 text-slate-700 dark:text-slate-300">{a.summary}</p>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
