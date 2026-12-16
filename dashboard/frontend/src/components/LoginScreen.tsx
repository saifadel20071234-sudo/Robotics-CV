import React, { useState } from "react";
import { Lock, User, AlertCircle, Stethoscope, Cpu, HeartPulse, Sparkles } from "lucide-react";
import { apiRequest, setStoredToken } from "../lib/api";
import type { UserProfile } from "../types";
import { FourLoopLogo, MedicalPulseWave } from "./BentoWidgets";

interface LoginResponse {
  access_token: string;
  user: UserProfile;
}

export function LoginScreen({ onSuccess }: { onSuccess: (user: UserProfile) => void }) {
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("Admin@2026");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const res = await apiRequest<LoginResponse>("/api/v1/auth/login", {
        method: "POST",
        body: JSON.stringify({ username, password }),
      });
      setStoredToken(res.access_token);
      onSuccess(res.user);
    } catch (err) {
      setError(err instanceof Error ? err.message : "فشل تسجيل الدخول");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden p-4">
      {/* Ambient Animated Orbs matching 4 / LOOP Cobalt + Cyan + Orange */}
      <div
        aria-hidden="true"
        className="animate-float-slow pointer-events-none absolute -top-24 -right-24 h-80 w-80 rounded-full bg-blue-500/20 blur-3xl"
      />
      <div
        aria-hidden="true"
        className="animate-float-slow pointer-events-none absolute -bottom-24 -left-24 h-96 w-96 rounded-full bg-sky-400/20 blur-3xl"
        style={{ animationDelay: "1.5s" }}
      />
      <div
        aria-hidden="true"
        className="animate-float-slow pointer-events-none absolute top-1/3 left-1/4 h-56 w-56 rounded-full bg-orange-400/15 blur-3xl"
        style={{ animationDelay: "3s" }}
      />

      <div className="panel-surface animate-card-pop relative w-full max-w-md overflow-hidden rounded-3xl p-6 sm:p-8">
        {/* Top Hero: Real 4 / LOOP Logo + PharmaSort Rx */}
        <div
          aria-hidden="true"
          className="pointer-events-none relative mb-6 overflow-hidden rounded-2xl border border-blue-500/30 bg-gradient-to-br from-[#02050d] via-[#081329] to-[#0f2347] p-4 text-white shadow-xl"
        >
          <div className="flex flex-col items-center gap-3 text-center">
            <FourLoopLogo variant="hero" animated />
            <div className="flex flex-wrap items-center justify-center gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-sky-400/35 bg-sky-500/15 px-3 py-1 text-[11px] font-bold text-sky-200">
                <HeartPulse className="h-3.5 w-3.5 text-orange-400" />
                PharmaSort Rx
              </span>
              <MedicalPulseWave active />
            </div>
            <p className="inline-flex items-center gap-1.5 text-[11px] font-medium text-slate-300">
              <Sparkles className="h-3.5 w-3.5 text-orange-400" />
              منظومة الصيدلية وفحص الأدوية بالرؤية الحاسوبية — فريق 4 / LOOP
            </p>
          </div>
        </div>

        {error && (
          <div
            role="alert"
            className="animate-fade-up mb-4 flex items-center gap-2 rounded-xl border border-rose-500/40 bg-rose-500/15 p-3 text-xs text-rose-700 dark:text-rose-200"
          >
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="animate-fade-up" style={{ animationDelay: "90ms" }}>
            <label htmlFor="login-user" className="mb-1.5 block text-xs font-bold text-slate-800 dark:text-slate-200">
              اسم المستخدم
            </label>
            <div className="relative">
              <User className="pointer-events-none absolute top-3 right-3.5 h-4 w-4 text-blue-600 dark:text-sky-400" />
              <input
                id="login-user"
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="w-full rounded-xl border border-slate-300 bg-white py-2.5 pr-10 pl-3 text-sm font-medium text-slate-900 outline-none transition focus:border-blue-600 focus:ring-2 focus:ring-blue-500/20 dark:border-slate-700/80 dark:bg-slate-950/90 dark:text-white"
                required
              />
            </div>
          </div>

          <div className="animate-fade-up" style={{ animationDelay: "160ms" }}>
            <label htmlFor="login-pass" className="mb-1.5 block text-xs font-bold text-slate-800 dark:text-slate-200">
              كلمة المرور
            </label>
            <div className="relative">
              <Lock className="pointer-events-none absolute top-3 right-3.5 h-4 w-4 text-blue-600 dark:text-sky-400" />
              <input
                id="login-pass"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full rounded-xl border border-slate-300 bg-white py-2.5 pr-10 pl-3 text-sm font-medium text-slate-900 outline-none transition focus:border-blue-600 focus:ring-2 focus:ring-blue-500/20 dark:border-slate-700/80 dark:bg-slate-950/90 dark:text-white"
                required
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            style={{ animationDelay: "230ms" }}
            className="animate-fade-up w-full rounded-xl bg-gradient-to-l from-blue-700 via-blue-600 to-sky-600 py-3 text-sm font-bold text-white shadow-lg shadow-blue-600/25 transition hover:scale-[1.01] hover:opacity-95 active:scale-[0.99] disabled:opacity-50"
          >
            {loading ? "جاري التحقق والدخول..." : "دخول إلى النظام ←"}
          </button>
        </form>

        <div
          className="animate-fade-up mt-6 space-y-2.5 border-t border-slate-200 pt-5 dark:border-slate-800/80"
          style={{ animationDelay: "300ms" }}
        >
          <p className="text-[11px] font-bold text-slate-700 dark:text-slate-300">
            اختر واجهة العمل للتجربة السريعة:
          </p>
          <div className="grid grid-cols-2 gap-2.5">
            <button
              type="button"
              onClick={() => {
                setUsername("admin");
                setPassword("Admin@2026");
              }}
              className={`flex items-center gap-2 rounded-2xl border p-2.5 text-right transition hover:-translate-y-0.5 ${
                username === "admin"
                  ? "border-blue-600 bg-blue-50 text-slate-900 shadow-sm dark:border-sky-500 dark:bg-blue-950/50 dark:text-white"
                  : "border-slate-200 bg-white text-slate-800 hover:border-blue-400 dark:border-slate-800 dark:bg-slate-900/70 dark:text-slate-200"
              }`}
            >
              <Cpu className="h-4 w-4 shrink-0 text-blue-600 dark:text-sky-400" />
              <div>
                <p className="text-xs font-extrabold text-slate-900 dark:text-white">مهندس النظام</p>
                <p className="text-[10px] font-medium text-slate-600 dark:text-slate-400">مراقبة SCADA كاملة</p>
              </div>
            </button>

            <button
              type="button"
              onClick={() => {
                setUsername("pharmacist");
                setPassword("Pharma@2026");
              }}
              className={`flex items-center gap-2 rounded-2xl border p-2.5 text-right transition hover:-translate-y-0.5 ${
                username === "pharmacist"
                  ? "border-orange-500 bg-orange-50 text-slate-900 shadow-sm dark:border-orange-400 dark:bg-orange-950/30 dark:text-white"
                  : "border-slate-200 bg-white text-slate-800 hover:border-orange-400 dark:border-slate-800 dark:bg-slate-900/70 dark:text-slate-200"
              }`}
            >
              <Stethoscope className="h-4 w-4 shrink-0 text-orange-500 dark:text-orange-400" />
              <div>
                <p className="text-xs font-extrabold text-slate-900 dark:text-white">دكتور صيدلاني</p>
                <p className="text-[10px] font-medium text-slate-600 dark:text-slate-400">الصيدلية والمراجعة</p>
              </div>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
