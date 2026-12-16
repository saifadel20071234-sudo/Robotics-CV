import type { StationTelemetry } from "../types";

/**
 * 2.5D Isometric Animated Pharmaceutical Line Twin:
 * Angled perspective Conveyor 1 -> Infrared Sensor + Pneumatic Pusher ->
 * Elevated 360° Rotary Inspection Turret with Optical Cone -> Conveyor 2 ->
 * Animated Sorting Gate & Left/Right Chutes.
 */
export function ScadaSchematic({
  telemetry,
  isDark,
}: {
  telemetry: StationTelemetry;
  isDark: boolean;
}) {
  const { stage, hardware, estop_active, active_box_name, last_inspection } = telemetry;

  const isInfeed = stage === "INFEED";
  const isInspect = stage === "INSPECT_360" || stage === "AI_OCR";
  const isExit = stage === "SORT_DECISION";
  const gateRight = hardware.sort_gate === "RIGHT";

  const bg = isDark ? "#060b16" : "#f8fafc";
  const gridColor = isDark ? "#1e293b" : "#dbe4f0";
  const beltTop = isDark ? "#15233b" : "#e2e8f0";
  const beltSide = isDark ? "#0d1729" : "#cbd5e1";
  const labelText = isDark ? "#e2e8f0" : "#1e293b";
  const mutedText = isDark ? "#94a3b8" : "#64748b";

  return (
    <div className="panel-surface animate-fade-up min-w-0 rounded-2xl p-4 sm:p-5">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-sm font-bold text-slate-900 dark:text-white">
            المحاكاة الحية ثلاثية الأبعاد 2.5D لخط الفرز
          </h2>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            تدفق العلب عبر السيور والمنصة الدوارة 360° وبوابة الفرز
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span className="panel-subtle rounded-lg px-2.5 py-1 text-slate-700 dark:text-slate-300">
            زاوية المنصة:{" "}
            <strong className="num-tabular text-cyan-600 dark:text-cyan-300">
              {hardware.turntable_angle_deg}°
            </strong>
          </span>
          <span
            className={`rounded-lg border px-2.5 py-1 font-semibold ${
              gateRight
                ? "border-rose-500/35 bg-rose-500/12 text-rose-700 dark:text-rose-300"
                : "border-emerald-500/35 bg-emerald-500/12 text-emerald-700 dark:text-emerald-300"
            }`}
          >
            {gateRight ? "مسار اليمين: عزل" : "مسار اليسار: سليم"}
          </span>
        </div>
      </div>

      <div className="w-full overflow-hidden rounded-xl border border-slate-200 dark:border-slate-800/80">
        <svg
          viewBox="0 0 860 270"
          className="h-auto w-full"
          role="img"
          aria-label="مخطط 2.5D لخط فرز الأدوية"
        >
          <defs>
            <linearGradient id="isoOpticalCone" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={stage === "AI_OCR" ? "#f59e0b" : "#06b6d4"} stopOpacity="0.45" />
              <stop offset="100%" stopColor={stage === "AI_OCR" ? "#f59e0b" : "#06b6d4"} stopOpacity="0" />
            </linearGradient>
            <pattern id="isoGrid" width="30" height="30" patternUnits="userSpaceOnUse">
              <path d="M 30 0 L 0 0 0 30" fill="none" stroke={gridColor} strokeWidth="0.6" strokeOpacity="0.6" />
            </pattern>
          </defs>

          <rect width="860" height="270" fill={bg} />
          <rect width="860" height="270" fill="url(#isoGrid)" />

          {/* 2.5D Conveyor Belt 1 (Skewed Isometric Track) */}
          <polygon points="36,158 242,108 262,152 56,202" fill={beltTop} stroke={hardware.belt1 !== "STOP" ? "#06b6d4" : "#94a3b8"} strokeWidth="1.8" />
          <polygon points="56,202 262,152 262,166 56,216" fill={beltSide} />
          <line
            x1="54"
            y1="178"
            x2="246"
            y2="132"
            stroke={hardware.belt1 !== "STOP" ? "#06b6d4" : "#94a3b8"}
            strokeWidth="2.5"
            className={hardware.belt1 !== "STOP" ? "animate-belt-flow" : ""}
          />
          <text x="132" y="132" textAnchor="middle" fill={labelText} fontSize="11" fontWeight="700">
            السير 1 (إدخال)
          </text>

          {/* IR Sensor Laser */}
          <line
            x1="226"
            y1="108"
            x2="236"
            y2="164"
            stroke={hardware.ir_infeed_triggered ? "#f59e0b" : "#94a3b8"}
            strokeWidth={hardware.ir_infeed_triggered ? "2.6" : "1.2"}
            strokeDasharray="3 3"
          />
          <circle cx="226" cy="108" r="5" fill={hardware.ir_infeed_triggered ? "#f59e0b" : "#64748b"} />

          {/* Moving Box on Infeed */}
          {isInfeed && (
            <g transform="translate(150, 134)">
              <polygon points="-22,6 16,-4 26,12 -12,22" fill="#ffffff" stroke="#06b6d4" strokeWidth="2" />
              <polygon points="-12,22 26,12 26,22 -12,32" fill="#bae6fd" />
            </g>
          )}

          {/* Elevated 2.5D 360° Turntable Pedestal */}
          <g transform="translate(405, 146)">
            <ellipse cx="0" cy="14" rx="84" ry="44" fill={beltSide} />
            <ellipse
              cx="0"
              cy="0"
              rx="84"
              ry="44"
              fill={isDark ? "#0f1c34" : "#ffffff"}
              stroke={isInspect ? "#06b6d4" : "#94a3b8"}
              strokeWidth={isInspect ? "2.6" : "1.8"}
            />
            {isInspect && (
              <ellipse
                cx="0"
                cy="0"
                rx="70"
                ry="35"
                fill="none"
                stroke={stage === "AI_OCR" ? "#f59e0b" : "#06b6d4"}
                strokeWidth="2"
                strokeDasharray="12 7"
                className="animate-spin"
                style={{ animationDuration: "3.2s" }}
              />
            )}
            <g
              transform={`scale(1, 0.52) rotate(${hardware.turntable_angle_deg})`}
              style={{ transition: "transform 0.35s cubic-bezier(0.22, 1, 0.36, 1)" }}
            >
              <line x1="-60" y1="0" x2="60" y2="0" stroke={gridColor} strokeWidth="2" />
              <line x1="0" y1="-60" x2="0" y2="60" stroke={gridColor} strokeWidth="2" />
              <circle cx="0" cy="-54" r="6" fill="#06b6d4" />
            </g>

            {/* Box on Turntable */}
            {(isInspect || isInfeed) && (
              <g transform="translate(0, -10)">
                <polygon points="-26,-4 10,-14 26,2 -10,12" fill="#ffffff" stroke={stage === "AI_OCR" ? "#f59e0b" : "#06b6d4"} strokeWidth="2" />
                <polygon points="-10,12 26,2 26,15 -10,25" fill="#cbd5e1" />
                <polygon points="-26,-4 -10,12 -10,25 -26,9" fill="#94a3b8" />
              </g>
            )}
          </g>

          {/* Overhead Camera Mount + Optical Scan Cone */}
          {isInspect && (
            <polygon points="405,36 335,146 475,146" fill="url(#isoOpticalCone)" />
          )}
          <rect x="383" y="22" width="44" height="16" rx="5" fill="#0f172a" stroke="#38bdf8" strokeWidth="1.5" />
          <circle cx="405" cy="30" r="3.5" fill="#38bdf8" />
          <text x="405" y="15" textAnchor="middle" fill="#0284c7" fontSize="11" fontWeight="700">
            منصة الفحص 360° (C920 + IMX708)
          </text>
          {active_box_name && (
            <text x="405" y="225" textAnchor="middle" fill={labelText} fontSize="11" fontWeight="700">
              قيد الفحص: {active_box_name}
            </text>
          )}

          {/* 2.5D Conveyor Belt 2 (Exit) */}
          <polygon points="498,136 672,94 692,138 518,180" fill={beltTop} stroke={hardware.belt2 !== "STOP" ? "#06b6d4" : "#94a3b8"} strokeWidth="1.8" />
          <polygon points="518,180 692,138 692,152 518,194" fill={beltSide} />
          <line
            x1="514"
            y1="158"
            x2="676"
            y2="118"
            stroke={hardware.belt2 !== "STOP" ? "#06b6d4" : "#94a3b8"}
            strokeWidth="2.5"
            className={hardware.belt2 !== "STOP" ? "animate-belt-flow" : ""}
          />
          <text x="588" y="102" textAnchor="middle" fill={labelText} fontSize="11" fontWeight="700">
            السير 2 (الفرز)
          </text>

          {isExit && (
            <g transform="translate(592, 126)">
              <polygon
                points="-22,4 14,-6 24,10 -12,20"
                fill={
                  last_inspection?.decision === "VALID"
                    ? "#10b981"
                    : last_inspection?.decision === "EXPIRED"
                      ? "#ef4444"
                      : "#f59e0b"
                }
              />
            </g>
          )}

          {/* Diverter Gate */}
          <line
            x1="686"
            y1="118"
            x2="728"
            y2={gateRight ? 168 : 76}
            stroke={gateRight ? "#ef4444" : "#10b981"}
            strokeWidth="6.5"
            strokeLinecap="round"
            style={{ transition: "all 0.3s ease" }}
          />
          <circle cx="686" cy="118" r="7" fill={isDark ? "#f8fafc" : "#0f172a"} />

          {/* Left Chute (Valid) */}
          <rect
            x="732"
            y="34"
            width="112"
            height="64"
            rx="12"
            fill={!gateRight && isExit ? (isDark ? "#064e3b" : "#d1fae5") : isDark ? "#091e1a" : "#ecfdf5"}
            stroke="#10b981"
            strokeWidth={!gateRight ? "2.4" : "1.2"}
          />
          <text x="788" y="63" textAnchor="middle" fill={isDark ? "#6ee7b7" : "#047857"} fontSize="12.5" fontWeight="700">
            سليم (يسار)
          </text>
          <text x="788" y="82" textAnchor="middle" fill={mutedText} fontSize="10">
            مخزون الصرف
          </text>

          {/* Right Chute (Expired/Review) */}
          <rect
            x="732"
            y="148"
            width="112"
            height="64"
            rx="12"
            fill={gateRight && isExit ? (isDark ? "#450a0a" : "#fee2e2") : isDark ? "#210e12" : "#fff1f2"}
            stroke="#ef4444"
            strokeWidth={gateRight ? "2.4" : "1.2"}
          />
          <text x="788" y="177" textAnchor="middle" fill={isDark ? "#fca5a5" : "#be123c"} fontSize="12.5" fontWeight="700">
            منتهي / مراجعة
          </text>
          <text x="788" y="196" textAnchor="middle" fill={mutedText} fontSize="10">
            مسار العزل
          </text>

          {estop_active && (
            <g>
              <rect x="260" y="96" width="340" height="68" rx="12" fill="#7f1d1d" fillOpacity="0.95" stroke="#f87171" strokeWidth="2" />
              <text x="430" y="126" textAnchor="middle" fill="#ffffff" fontSize="15" fontWeight="700">
                توقف طوارئ مفعل — E-STOP
              </text>
              <text x="430" y="148" textAnchor="middle" fill="#fecaca" fontSize="11">
                تم فصل تغذية المواتير والسيرفوهات بالكامل
              </text>
            </g>
          )}
        </svg>
      </div>
    </div>
  );
}
