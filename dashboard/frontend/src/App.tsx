import React, { useEffect, useMemo, useRef, useState } from "react";
import {
  Activity,
  BarChart3,
  ClipboardCheck,
  Cpu,
  FileSearch,
  HeartPulse,
  LogOut,
  Maximize2,
  Minimize2,
  Moon,
  Package,
  Pill,
  Settings,
  Stethoscope,
  Sun,
  Volume2,
  VolumeX,
  Wifi,
  WifiOff,
} from "lucide-react";
import { AnalyticsView } from "./components/AnalyticsView";
import { FourLoopLogo, MedicalPulseWave } from "./components/BentoWidgets";
import { InspectionLogView } from "./components/InspectionLogView";
import { LiveOperationsView } from "./components/LiveOperationsView";
import { LoginScreen } from "./components/LoginScreen";
import { MachineHealthView } from "./components/MachineHealthView";
import { MedicinesCatalogView } from "./components/MedicinesCatalogView";
import { PharmacistHubView } from "./components/PharmacistHubView";
import { PharmacyInventoryView } from "./components/PharmacyInventoryView";
import { ReviewQueueView } from "./components/ReviewQueueView";
import { SettingsView } from "./components/SettingsView";
import { formatTime } from "./components/StatusBadges";
import { apiRequest, getStoredToken, isShowcaseMode, setStoredToken } from "./lib/api";
import { playAlertTone } from "./lib/soundAlerts";
import type { StationTelemetry, UserProfile } from "./types";

type TabId =
  | "live"
  | "pharma_hub"
  | "pharmacy"
  | "review"
  | "analytics"
  | "health"
  | "logs"
  | "medicines"
  | "settings";

interface NavItem {
  id: TabId;
  label: string;
  shortLabel: string;
  icon: React.ComponentType<{ className?: string }>;
}

const ADMIN_TABS: NavItem[] = [
  { id: "live", label: "مركز المراقبة SCADA", shortLabel: "المراقبة", icon: Activity },
  { id: "pharmacy", label: "الصيدلية والتكويد", shortLabel: "الصيدلية", icon: Package },
  { id: "review", label: "مراجعة العلب", shortLabel: "المراجعة", icon: ClipboardCheck },
  { id: "analytics", label: "التحليلات المتقدمة", shortLabel: "التحليلات", icon: BarChart3 },
  { id: "health", label: "حالة الماكينة", shortLabel: "الماكينة", icon: Cpu },
  { id: "logs", label: "التقارير الدورية والسجل", shortLabel: "التقارير", icon: FileSearch },
  { id: "settings", label: "الإعدادات والصلاحيات", shortLabel: "الإعدادات", icon: Settings },
];

const PHARMACIST_TABS: NavItem[] = [
  { id: "pharma_hub", label: "لوحة الصيدلي", shortLabel: "الرئيسية", icon: Stethoscope },
  { id: "pharmacy", label: "الصيدلية والتكويد", shortLabel: "الصيدلية", icon: Package },
  { id: "review", label: "مراجعة العلب", shortLabel: "المراجعة", icon: ClipboardCheck },
  { id: "analytics", label: "جودة الإنتاج", shortLabel: "الجودة", icon: BarChart3 },
  { id: "logs", label: "التقارير الدورية والسجل", shortLabel: "التقارير", icon: FileSearch },
  { id: "medicines", label: "كتالوج الأدوية", shortLabel: "الأدوية", icon: Pill },
];

export function App() {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [authChecked, setAuthChecked] = useState(false);
  const [activeTab, setActiveTab] = useState<TabId>("live");

  const [theme, setTheme] = useState<"dark" | "light">(() => {
    const saved = localStorage.getItem("pharmasort_theme");
    return saved === "dark" ? "dark" : "light";
  });

  const [telemetry, setTelemetry] = useState<StationTelemetry | null>(null);
  const [wsConnected, setWsConnected] = useState(false);
  const [lastReceivedAt, setLastReceivedAt] = useState<number>(Date.now());
  const [isStale, setIsStale] = useState(false);
  const [soundEnabled, setSoundEnabled] = useState(true);
  const [presentationMode, setPresentationMode] = useState(false);
  const [reviewRefreshSignal, setReviewRefreshSignal] = useState(0);
  const [showIntroSplash, setShowIntroSplash] = useState(false);

  const prevInspectionIdRef = useRef<number | null>(null);
  const prevStatusRef = useRef<string | null>(null);

  const isDark = theme === "dark";

  useEffect(() => {
    const root = document.documentElement;
    if (isDark) {
      root.classList.add("dark");
    } else {
      root.classList.remove("dark");
    }
    localStorage.setItem("pharmasort_theme", theme);
  }, [theme, isDark]);

  const navTabs = useMemo(
    () => (user?.role === "pharmacist" ? PHARMACIST_TABS : ADMIN_TABS),
    [user?.role],
  );

  useEffect(() => {
    apiRequest<UserProfile>("/api/v1/auth/me")
      .then((u) => {
        setUser(u);
        setActiveTab(u.role === "pharmacist" ? "pharma_hub" : "live");
      })
      .catch(() => setUser(null))
      .finally(() => setAuthChecked(true));
  }, []);

  useEffect(() => {
    const timer = setInterval(() => {
      setIsStale(Date.now() - lastReceivedAt > 7000);
    }, 1500);
    return () => clearInterval(timer);
  }, [lastReceivedAt]);

  useEffect(() => {
    if (!user) return;
    let closed = false;
    let ws: WebSocket | null = null;
    let reconnectTimer: number | undefined;

    const applyTelemetry = (data: StationTelemetry) => {
      setTelemetry(data);
      setLastReceivedAt(Date.now());
      setIsStale(false);

      const newId = data.last_inspection?.id ?? null;
      if (newId && prevInspectionIdRef.current !== null && newId !== prevInspectionIdRef.current) {
        setReviewRefreshSignal((n) => n + 1);
        if (soundEnabled && data.last_inspection?.decision === "REVIEW_LOW_CONFIDENCE") {
          playAlertTone("review");
        }
      }
      prevInspectionIdRef.current = newId;

      if (
        soundEnabled &&
        prevStatusRef.current === "RUNNING" &&
        (data.machine_status === "STOPPED" || data.machine_status === "ESTOP_ERROR")
      ) {
        playAlertTone("fault");
      }
      prevStatusRef.current = data.machine_status;
    };

    apiRequest<StationTelemetry>("/api/v1/station/telemetry")
      .then(applyTelemetry)
      .catch(() => {});

    if (isShowcaseMode()) {
      setWsConnected(true);
      const poll = window.setInterval(() => {
        apiRequest<StationTelemetry>("/api/v1/station/telemetry")
          .then(applyTelemetry)
          .catch(() => {});
      }, 3000);
      return () => {
        closed = true;
        window.clearInterval(poll);
      };
    }

    const connectWs = () => {
      if (closed) return;
      const proto = window.location.protocol === "https:" ? "wss" : "ws";
      const token = getStoredToken();
      const qs = token ? `?token=${encodeURIComponent(token)}` : "";
      ws = new WebSocket(`${proto}://${window.location.host}/ws/telemetry${qs}`);

      ws.onopen = () => setWsConnected(true);
      ws.onmessage = (evt) => {
        try {
          const parsed = JSON.parse(evt.data);
          if (parsed?.data) applyTelemetry(parsed.data as StationTelemetry);
        } catch {
          // ignore malformed frames
        }
      };
      ws.onclose = () => {
        setWsConnected(false);
        if (!closed) {
          reconnectTimer = window.setTimeout(connectWs, 2500);
        }
      };
    };

    connectWs();
    return () => {
      closed = true;
      if (reconnectTimer) clearTimeout(reconnectTimer);
      ws?.close();
    };
  }, [user, soundEnabled]);

  const handleLoginSuccess = (u: UserProfile) => {
    setUser(u);
    setActiveTab(u.role === "pharmacist" ? "pharma_hub" : "live");
    setShowIntroSplash(true);
  };

  useEffect(() => {
    if (!showIntroSplash) return;
    const t = window.setTimeout(() => setShowIntroSplash(false), 1450);
    return () => clearTimeout(t);
  }, [showIntroSplash]);

  const handleLogout = async () => {
    await apiRequest("/api/v1/auth/logout", { method: "POST" }).catch(() => {});
    setStoredToken(null);
    setUser(null);
    setTelemetry(null);
  };

  if (!authChecked) {
    return (
      <div className="flex min-h-screen items-center justify-center text-sm text-slate-500 dark:text-slate-400">
        جاري تهيئة منظومة PharmaSort v3.0...
      </div>
    );
  }

  if (!user) {
    return <LoginScreen onSuccess={handleLoginSuccess} />;
  }

  const isAdmin = user.role === "admin";
  const pendingCount = telemetry?.counters.pending_review ?? 0;

  return (
    <div className="min-h-screen overflow-x-clip pb-20 lg:flex lg:pb-0">
      {/* Post-Login Animated 4 / LOOP Entrance Splash */}
      {showIntroSplash && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/85 p-6 backdrop-blur-xl"
          role="status"
          aria-label="ترحيب الدخول"
        >
          <div className="animate-card-pop relative flex w-full max-w-md flex-col items-center rounded-3xl border border-cyan-400/30 bg-gradient-to-br from-slate-900/95 via-[#071a2f] to-[#0a2d36] p-8 text-center text-white shadow-2xl shadow-teal-500/20">
            <div className="mb-5">
              <FourLoopLogo variant="hero" animated />
            </div>
            <div className="mb-2 flex items-center gap-2 text-emerald-300">
              <span className="h-2 w-2 animate-ping rounded-full bg-emerald-400" />
              <span className="text-xs font-bold">
                {user.role === "pharmacist" ? "مساحة الدكتور الصيدلاني" : "مركز المراقبة الهندسية SCADA"}
              </span>
            </div>
            <h2 className="text-xl font-extrabold text-white">أهلاً بك، {user.full_name}</h2>
            <p className="mt-1 text-xs text-slate-300">
              جاري تهيئة البث المباشر وربط الصيدلية الذكية — PharmaSort Rx
            </p>
            <div className="mt-4 flex justify-center">
              <MedicalPulseWave active />
            </div>
            <div className="mt-5 h-1.5 w-full overflow-hidden rounded-full bg-white/10">
              <div className="animate-splash-progress h-full w-full rounded-full bg-gradient-to-r from-blue-500 via-teal-400 to-orange-500" />
            </div>
            <button
              type="button"
              onClick={() => setShowIntroSplash(false)}
              className="mt-4 rounded-xl border border-white/15 bg-white/5 px-4 py-1.5 text-[11px] font-semibold text-slate-300 transition hover:bg-white/15 hover:text-white"
            >
              دخول فوري ←
            </button>
          </div>
        </div>
      )}

      {/* Apple Frosted Medical Glass Sidebar */}
      {!presentationMode && (
        <aside
          className="glass-chrome hidden lg:flex lg:w-64 lg:shrink-0 lg:flex-col lg:justify-between lg:border-l lg:border-slate-200/80 lg:p-4 dark:lg:border-slate-800/80"
          style={{ backgroundColor: "var(--bg-sidebar)" }}
        >
          <div className="space-y-6">
            <div className="space-y-2.5 px-1">
              <div className="flex items-center justify-between gap-2">
                <FourLoopLogo variant="compact" animated={false} />
                <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-blue-600 to-sky-500 text-white shadow-sm shadow-blue-600/25">
                  <HeartPulse className="h-5 w-5" />
                </div>
              </div>
              <div>
                <p className="text-sm font-extrabold text-slate-900 dark:text-white">
                  PharmaSort Rx <span className="text-[11px] font-bold text-blue-600 dark:text-sky-400">• 4 / LOOP</span>
                </p>
                <span
                  className={`mt-1 inline-block rounded-md px-2 py-0.5 text-[10px] font-bold ${
                    isAdmin
                      ? "bg-blue-600/12 text-blue-800 dark:text-sky-300"
                      : "bg-slate-900 text-white dark:bg-sky-500/20 dark:text-sky-200"
                  }`}
                >
                  {isAdmin ? "إدارة المحطة والهندسة" : "مساحة الدكتور الصيدلاني"}
                </span>
              </div>
            </div>

            <nav aria-label="القائمة الرئيسية" className="space-y-1.5">
              {navTabs.map((t) => {
                const Icon = t.icon;
                const active = activeTab === t.id;
                return (
                  <button
                    key={t.id}
                    type="button"
                    onClick={() => setActiveTab(t.id)}
                    className={`flex w-full items-center justify-between rounded-2xl px-3.5 py-2.5 text-xs font-bold transition-all ${
                      active
                        ? "bg-gradient-to-l from-blue-700 via-blue-600 to-sky-600 text-white shadow-md shadow-blue-600/25"
                        : "text-slate-700 hover:bg-blue-500/10 hover:text-blue-800 dark:text-slate-300 dark:hover:bg-white/5 dark:hover:text-white"
                    }`}
                  >
                    <span className="flex items-center gap-2.5">
                      <Icon className="h-4 w-4" />
                      <span>{t.label}</span>
                    </span>
                    {t.id === "review" && pendingCount > 0 && (
                      <span
                        className={`num-tabular rounded-full px-2 py-0.5 text-[10px] font-bold ${
                          active
                            ? "bg-white/25 text-white"
                            : "bg-amber-400 text-slate-950"
                        }`}
                      >
                        {pendingCount}
                      </span>
                    )}
                  </button>
                );
              })}
            </nav>
          </div>

          <div className="space-y-3 border-t border-slate-200/80 pt-4 text-xs dark:border-slate-800/80">
            {isAdmin && telemetry && (
              <div className="panel-subtle rounded-2xl p-3 text-[11px] text-slate-600 dark:text-slate-400">
                <div className="flex items-center justify-between">
                  <span>RPi 5 CPU</span>
                  <span className="num-tabular font-bold text-teal-700 dark:text-teal-300">
                    {telemetry.rpi5.cpu_percent}%
                  </span>
                </div>
                <div className="mt-1 flex items-center justify-between">
                  <span>حرارة المعالج</span>
                  <span className="num-tabular font-bold text-slate-800 dark:text-slate-200">
                    {telemetry.rpi5.cpu_temp_c}°C
                  </span>
                </div>
              </div>
            )}

            <div className="panel-subtle flex items-center justify-between rounded-2xl px-3 py-2.5">
              <div className="min-w-0">
                <p className="truncate text-xs font-bold text-slate-900 dark:text-white">{user.full_name}</p>
                <p className="code-id text-[10px] text-slate-500 dark:text-slate-400">{user.username}</p>
              </div>
              <button
                type="button"
                onClick={handleLogout}
                title="تسجيل الخروج"
                className="rounded-lg p-1.5 text-slate-500 hover:bg-rose-500/15 hover:text-rose-600 dark:text-slate-400 dark:hover:text-rose-400"
              >
                <LogOut className="h-4 w-4" />
              </button>
            </div>
          </div>
        </aside>
      )}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header
          className="glass-chrome sticky top-0 z-30 border-b border-teal-900/10 dark:border-slate-800/80"
          style={{ backgroundColor: "var(--bg-header)" }}
        >
          <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-2.5 px-4 py-3 sm:px-6">
            <div className="flex items-center gap-2.5">
              <HeartPulse className={`h-5 w-5 text-teal-600 dark:text-teal-400 ${presentationMode ? "" : "lg:hidden"}`} />
              <span className={`text-sm font-bold text-slate-900 dark:text-white ${presentationMode ? "" : "lg:hidden"}`}>
                PharmaSort Rx
              </span>
              <span className="hidden text-xs font-bold text-teal-900/80 dark:text-slate-300 lg:inline">
                {navTabs.find((n) => n.id === activeTab)?.label}
              </span>
            </div>

            <div className="flex flex-wrap items-center gap-2 text-xs">
              <div
                className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 font-semibold ${
                  wsConnected && !isStale
                    ? "border-emerald-500/35 bg-emerald-500/12 text-emerald-800 dark:text-emerald-300"
                    : "border-rose-500/50 bg-rose-500/15 text-rose-700 dark:text-rose-200"
                }`}
              >
                {wsConnected && !isStale ? (
                  <Wifi className="h-3.5 w-3.5" />
                ) : (
                  <WifiOff className="h-3.5 w-3.5" />
                )}
                <span>
                  {wsConnected && !isStale ? (
                    <>
                      بث مباشر • آخر تحديث{" "}
                      <span className="num-tabular">{formatTime(telemetry?.last_updated_at)}</span>
                    </>
                  ) : (
                    "انقطع التحديث المباشر — البيانات قديمة"
                  )}
                </span>
              </div>

              <button
                type="button"
                onClick={() => setTheme((t) => (t === "dark" ? "light" : "dark"))}
                title={isDark ? "التبديل إلى الوضع الفاتح" : "التبديل إلى الوضع الداكن"}
                className="inline-flex items-center gap-1.5 rounded-xl border border-teal-900/10 bg-white/75 px-2.5 py-2 text-xs font-semibold text-slate-700 shadow-sm transition hover:border-teal-500 dark:border-slate-800 dark:bg-slate-900/80 dark:text-slate-200"
              >
                {isDark ? <Sun className="h-3.5 w-3.5 text-amber-400" /> : <Moon className="h-3.5 w-3.5 text-teal-700" />}
                <span className="hidden sm:inline">{isDark ? "وضع فاتح" : "وضع داكن"}</span>
              </button>

              <button
                type="button"
                onClick={() => setPresentationMode((v) => !v)}
                title={presentationMode ? "إظهار القائمة الجانبية" : "وضع العرض الكامل"}
                className="hidden items-center gap-1.5 rounded-xl border border-teal-900/10 bg-white/75 px-2.5 py-2 text-xs font-semibold text-slate-700 shadow-sm hover:border-teal-500 dark:border-slate-800 dark:bg-slate-900/80 dark:text-slate-300 dark:hover:text-white lg:inline-flex"
              >
                {presentationMode ? <Minimize2 className="h-3.5 w-3.5" /> : <Maximize2 className="h-3.5 w-3.5" />}
                <span>{presentationMode ? "إنهاء وضع العرض" : "وضع العرض"}</span>
              </button>

              <button
                type="button"
                onClick={() => setSoundEnabled((v) => !v)}
                title={soundEnabled ? "كتم التنبيهات الصوتية" : "تفعيل التنبيهات الصوتية"}
                className="rounded-xl border border-teal-900/10 bg-white/75 p-2 text-slate-600 shadow-sm hover:border-teal-500 dark:border-slate-800 dark:bg-slate-900/80 dark:text-slate-300 dark:hover:text-white"
              >
                {soundEnabled ? <Volume2 className="h-4 w-4 text-teal-600 dark:text-teal-400" /> : <VolumeX className="h-4 w-4" />}
              </button>

              <button
                type="button"
                onClick={handleLogout}
                className="inline-flex items-center gap-1 rounded-xl border border-teal-900/10 bg-white/75 px-2.5 py-2 text-xs font-semibold text-slate-700 hover:text-rose-500 dark:border-slate-800 dark:bg-slate-900/80 dark:text-slate-300 lg:hidden"
              >
                <LogOut className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-5 sm:px-6">
          {!telemetry ? (
            <div className="panel-surface rounded-2xl p-10 text-center text-sm text-slate-500 dark:text-slate-400">
              جاري الاتصال بمحطة PharmaSort...
            </div>
          ) : (
            <>
              {activeTab === "live" && isAdmin && (
                <LiveOperationsView
                  telemetry={telemetry}
                  isDark={isDark}
                  onOpenReview={() => setActiveTab("review")}
                  onOpenPharmacy={() => setActiveTab("pharmacy")}
                />
              )}
              {activeTab === "pharma_hub" && (
                <PharmacistHubView
                  telemetry={telemetry}
                  onOpenReview={() => setActiveTab("review")}
                  onOpenLogs={() => setActiveTab("logs")}
                  onOpenPharmacy={() => setActiveTab("pharmacy")}
                />
              )}
              {activeTab === "pharmacy" && <PharmacyInventoryView telemetry={telemetry} />}
              {activeTab === "review" && (
                <ReviewQueueView
                  confidenceThreshold={telemetry.confidence_threshold}
                  refreshSignal={reviewRefreshSignal}
                />
              )}
              {activeTab === "analytics" && <AnalyticsView isDark={isDark} />}
              {activeTab === "health" && isAdmin && (
                <MachineHealthView telemetry={telemetry} />
              )}
              {activeTab === "logs" && <InspectionLogView />}
              {activeTab === "medicines" && <MedicinesCatalogView />}
              {activeTab === "settings" && isAdmin && (
                <SettingsView
                  telemetry={telemetry}
                  user={user}
                  onConfigSaved={() => {
                    apiRequest<StationTelemetry>("/api/v1/station/telemetry").then(setTelemetry);
                  }}
                />
              )}
            </>
          )}
        </main>
      </div>

      {/* Scrollable Glass Mobile Bottom Navigation */}
      <nav
        aria-label="التنقل على الهاتف"
        className="glass-chrome fixed inset-x-0 bottom-0 z-40 flex overflow-x-auto border-t border-teal-900/10 bg-white/85 px-1.5 py-1.5 dark:border-slate-800 dark:bg-[#070D19]/90 lg:hidden"
      >
        {navTabs.map((t) => {
          const Icon = t.icon;
          const active = activeTab === t.id;
          return (
            <button
              key={t.id}
              type="button"
              onClick={() => setActiveTab(t.id)}
              className={`flex min-w-[60px] flex-1 flex-col items-center justify-center gap-0.5 rounded-xl py-1 text-[10px] font-bold transition ${
                active
                  ? "bg-teal-500/15 text-teal-700 dark:text-teal-300"
                  : "text-slate-500 dark:text-slate-400"
              }`}
            >
              <Icon className="h-4 w-4" />
              <span className="max-w-full truncate px-1">{t.shortLabel}</span>
            </button>
          );
        })}
      </nav>
    </div>
  );
}

export default App;
