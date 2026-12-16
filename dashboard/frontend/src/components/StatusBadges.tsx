import type { DecisionType, FailureReason, MachineStatus, ReviewStatus } from "../types";

export function formatTime(iso?: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleTimeString("ar-EG-u-nu-latn", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

export function formatDateTime(iso?: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString("ar-EG-u-nu-latn", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

export function DecisionBadge({ decision }: { decision: DecisionType }) {
  if (decision === "VALID") {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/35 bg-emerald-500/12 px-3 py-1 text-xs font-semibold text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300">
        <span className="h-2 w-2 rounded-full bg-emerald-500 dark:bg-emerald-400" />
        سليم
      </span>
    );
  }
  if (decision === "EXPIRED") {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-rose-500/35 bg-rose-500/12 px-3 py-1 text-xs font-semibold text-rose-700 dark:bg-rose-500/15 dark:text-rose-300">
        <span className="h-2 w-2 rounded-full bg-rose-500 dark:bg-rose-400" />
        منتهي
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-500/40 bg-amber-500/12 px-3 py-1 text-xs font-semibold text-amber-700 dark:bg-amber-500/15 dark:text-amber-300">
      <span className="h-2 w-2 rounded-full bg-amber-500 dark:bg-amber-400" />
      يحتاج مراجعة
    </span>
  );
}

export function MachineStatusBadge({ status }: { status: MachineStatus }) {
  const map: Record<MachineStatus, { label: string; cls: string; dot: string }> = {
    READY: {
      label: "جاهزة للتشغيل",
      cls: "border-cyan-500/35 bg-cyan-500/12 text-cyan-700 dark:text-cyan-300",
      dot: "bg-cyan-500 dark:bg-cyan-400",
    },
    RUNNING: {
      label: "قيد التشغيل المباشر",
      cls: "border-emerald-500/40 bg-emerald-500/12 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300",
      dot: "bg-emerald-500 dark:bg-emerald-400 animate-pulse",
    },
    SAFE_STOPPING: {
      label: "إيقاف آمن جارٍ",
      cls: "border-amber-500/40 bg-amber-500/12 text-amber-700 dark:bg-amber-500/15 dark:text-amber-300",
      dot: "bg-amber-500 dark:bg-amber-400 animate-pulse",
    },
    STOPPED: {
      label: "متوقفة",
      cls: "border-slate-500/40 bg-slate-500/12 text-slate-700 dark:bg-slate-800/70 dark:text-slate-200",
      dot: "bg-slate-400",
    },
    MAINTENANCE: {
      label: "وضع الصيانة",
      cls: "border-amber-500/40 bg-amber-500/12 text-amber-700 dark:bg-amber-500/15 dark:text-amber-300",
      dot: "bg-amber-500 dark:bg-amber-400",
    },
    ESTOP_ERROR: {
      label: "توقف طوارئ / عطل",
      cls: "border-rose-500/50 bg-rose-500/15 text-rose-700 dark:bg-rose-500/20 dark:text-rose-200",
      dot: "bg-rose-500 animate-ping",
    },
  };
  const cfg = map[status];
  return (
    <span className={`inline-flex items-center gap-2 rounded-full border px-3.5 py-1 text-xs font-semibold ${cfg.cls}`}>
      <span className={`h-2 w-2 rounded-full ${cfg.dot}`} />
      {cfg.label}
    </span>
  );
}

export function ReviewStatusBadge({
  status,
  manuallyCorrected,
}: {
  status: ReviewStatus;
  manuallyCorrected?: boolean;
}) {
  const labels: Record<ReviewStatus, { text: string; cls: string }> = {
    AUTO_APPROVED: { text: "معتمد آلياً", cls: "border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300" },
    PENDING_REVIEW: { text: "بانتظار المراجعة", cls: "border-amber-500/40 bg-amber-500/12 text-amber-700 dark:bg-amber-500/15 dark:text-amber-300" },
    OVERRIDDEN_VALID: { text: "مُصحّح يدوياً ← سليم", cls: "border-emerald-500/40 bg-emerald-500/12 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300" },
    CONFIRMED_EXPIRED: { text: "مؤكد ← منتهي", cls: "border-rose-500/40 bg-rose-500/12 text-rose-700 dark:bg-rose-500/15 dark:text-rose-300" },
    QUARANTINED: { text: "حجر صيدلي", cls: "border-rose-500/40 bg-rose-500/12 text-rose-700 dark:bg-rose-500/15 dark:text-rose-300" },
  };
  const cfg = labels[status];
  return (
    <span className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-0.5 text-[11px] font-semibold ${cfg.cls}`}>
      {cfg.text}
      {manuallyCorrected ? " • مُعدّل" : ""}
    </span>
  );
}

export function failureReasonLabel(reason: FailureReason): string {
  const map: Record<FailureReason, string> = {
    NONE: "سليم",
    BLURRY_IMAGE: "صورة غير واضحة",
    UNREADABLE_DATE: "تاريخ غير مقروء",
    NAME_MISMATCH: "اسم غير مطابق",
    EXPIRED_DATE: "تاريخ منتهي الصلاحية",
    LOW_CONFIDENCE: "ثقة أقل من حد الأمان",
  };
  return map[reason] || reason;
}
