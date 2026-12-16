/** Static Showcase API client for GitHub Pages (loads real 44-medicine dataset from ./showcase/data.json). */

import type {
  AuditLog,
  HardwareEvent,
  Inspection,
  Medicine,
  PharmacyInventoryResponse,
  StationTelemetry,
  SystemConfig,
  UserProfile,
} from "../types";

interface ShowcaseDb {
  medicines: Array<Medicine & { storage_temp: string }>;
  inspections: Array<Inspection & { dispensed?: boolean }>;
  recalls: Array<{
    id: number;
    batch_code: string;
    medicine_name: string;
    reason: string;
    issued_by: string;
    created_at: string;
  }>;
  hardware_events: HardwareEvent[];
  audit_logs: AuditLog[];
  config: Record<string, string>;
}

const USERS: Record<string, { password: string; profile: UserProfile }> = {
  admin: {
    password: "Admin@2026",
    profile: {
      id: 1,
      username: "admin",
      full_name: "زياد — مهندس النظام (4 / LOOP)",
      role: "admin",
      is_active: true,
    },
  },
  pharmacist: {
    password: "Pharma@2026",
    profile: {
      id: 2,
      username: "pharmacist",
      full_name: "د. سارة — صيدلي مسؤول المراجعة",
      role: "pharmacist",
      is_active: true,
    },
  },
};

const STORAGE_KEY = "pharmasort_showcase_db_v1";
const USER_KEY = "pharmasort_showcase_user";
let memDb: ShowcaseDb | null = null;

async function getDb(): Promise<ShowcaseDb> {
  if (memDb) return memDb;
  const cached = localStorage.getItem(STORAGE_KEY);
  if (cached) {
    try {
      memDb = JSON.parse(cached) as ShowcaseDb;
      return memDb;
    } catch {
      localStorage.removeItem(STORAGE_KEY);
    }
  }
  const resp = await fetch("./showcase/data.json");
  if (!resp.ok) throw new Error("تعذر تحميل بيانات العرض الثابتة");
  memDb = (await resp.json()) as ShowcaseDb;
  saveDb();
  return memDb;
}

function saveDb(): void {
  if (!memDb) return;
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(memDb));
  } catch {
    // ignore storage quota limits
  }
}

function enrichItem(
  db: ShowcaseDb,
  item: Inspection & { dispensed?: boolean },
): Inspection & { dispensed?: boolean } {
  const med =
    db.medicines.find((m) => m.id === item.medicine_id) ||
    db.medicines.find((m) => m.trade_name.toLowerCase() === item.detected_name.toLowerCase());
  return {
    ...item,
    generic_name: med?.generic_name ?? item.generic_name ?? "",
    manufacturer: med?.manufacturer ?? item.manufacturer ?? "",
    dosage_form: med?.dosage_form ?? item.dosage_form ?? "",
    storage_temp: med?.storage_temp ?? item.storage_temp ?? "15-25°C",
    aliases: med?.aliases ?? item.aliases ?? [],
  };
}

function buildTelemetry(db: ShowcaseDb): StationTelemetry {
  const nowIso = new Date().toISOString();
  const sorted = [...db.inspections].sort((a, b) => b.id - a.id).map((i) => enrichItem(db, i));
  const total = sorted.length;
  const valid = sorted.filter((i) => i.decision === "VALID").length;
  const expired = sorted.filter((i) => i.decision === "EXPIRED").length;
  const review = sorted.filter((i) => i.decision === "REVIEW_LOW_CONFIDENCE").length;
  const pending = sorted.filter((i) => i.review_status === "PENDING_REVIEW").length;
  const avgCycle =
    total > 0 ? Math.round(sorted.reduce((acc, i) => acc + i.cycle_time_ms, 0) / total) : 1950;
  const threshold = Number(db.config.confidence_threshold ?? "70");

  const medCounts = new Map<string, { count: number; sumConf: number }>();
  for (const i of sorted) {
    const cur = medCounts.get(i.detected_name) || { count: 0, sumConf: 0 };
    cur.count += 1;
    cur.sumConf += i.ocr_confidence;
    medCounts.set(i.detected_name, cur);
  }
  const topMedicines = [...medCounts.entries()]
    .sort((a, b) => b[1].count - a[1].count)
    .slice(0, 3)
    .map(([name, s]) => ({
      name,
      count: s.count,
      avg_conf: Number((s.sumConf / s.count).toFixed(1)),
    }));

  const recentEight = sorted.slice(0, 8).reverse();
  return {
    machine_status: "READY",
    stage: "IDLE",
    safe_stop_pending: false,
    estop_active: false,
    active_box_uid: sorted[0]?.inspection_uid ?? null,
    active_box_name: sorted[0]?.detected_name ?? null,
    boxes_entered: total,
    boxes_finished: total,
    throughput_per_hour: total,
    oee_percent: total > 0 ? Number(((valid / total) * 98).toFixed(1)) : 0,
    confidence_threshold: threshold,
    sim_speed_multiplier: 1.0,
    counters: {
      total,
      valid,
      expired,
      review,
      pending_review: pending,
      avg_cycle_ms: avgCycle,
    },
    top_medicines: topMedicines,
    sparklines: {
      confidence: recentEight.map((r) => Number(r.ocr_confidence.toFixed(1))),
      cycle_sec: recentEight.map((r) => Number((r.cycle_time_ms / 1000).toFixed(2))),
    },
    recent_inspections: sorted.slice(0, 5),
    recent_valid: sorted.filter((i) => i.decision === "VALID").slice(0, 6),
    recent_expired: sorted.filter((i) => i.decision === "EXPIRED").slice(0, 6),
    hardware: {
      mode: db.config.hardware_mode || "hardware_edge",
      arduino_connected: true,
      arduino_port: "/dev/ttyACM0 (GitHub Showcase)",
      arduino_last_seen_at: nowIso,
      cam_top_status: "ONLINE",
      cam_top_model: "Logitech C920 Pro HD (USB 3.0)",
      cam_top_last_seen_at: nowIso,
      cam_side_status: "ONLINE",
      cam_side_model: "RPi Camera Module 3 (IMX708 Macro)",
      cam_side_last_seen_at: nowIso,
      lighting_pwm: Number(db.config.lighting_pwm ?? "85"),
      lighting_status: "ON",
      lighting_last_seen_at: nowIso,
      ir_infeed_triggered: false,
      ir_infeed_last_seen_at: nowIso,
      ir_exit_triggered: false,
      ir_exit_last_seen_at: nowIso,
      belt1: "STOP",
      belt2: "STOP",
      conveyor_speed_pct: Number(db.config.conveyor_speed_pct ?? "75"),
      pusher_servo: "IDLE",
      turntable_angle_deg: 0,
      turntable_rotating: false,
      sort_gate: "LEFT",
      motors_last_seen_at: nowIso,
    },
    rpi5: {
      connected: true,
      cpu_percent: 24.5,
      memory_percent: 38.2,
      memory_used_gb: 3.1,
      memory_total_gb: 8.0,
      disk_percent: 22.0,
      cpu_temp_c: 47.2,
      last_seen_at: nowIso,
    },
    last_inspection: sorted[0] ?? null,
    last_updated_at: nowIso,
  };
}

function buildInventory(db: ShowcaseDb): PharmacyInventoryResponse {
  const nearDays = Number(db.config.near_expiry_warning_days ?? "60");
  const today = new Date();
  const todayIso = today.toISOString().slice(0, 10);
  const nearIso = new Date(today.getTime() + nearDays * 86400_000).toISOString().slice(0, 10);

  const validItems = db.inspections.filter((i) => i.decision === "VALID" && !i.dispensed);
  const stockMap = new Map<string, PharmacyInventoryResponse["shelf_stock"][number]>();
  for (const item of validItems) {
    const en = enrichItem(db, item);
    const exp = en.parsed_expiry_date;
    const days = exp ? Math.round((new Date(exp).getTime() - today.getTime()) / 86400_000) : null;
    const cur = stockMap.get(en.detected_name);
    if (!cur) {
      stockMap.set(en.detected_name, {
        medicine_name: en.detected_name,
        valid_boxes: 1,
        earliest_expiry: exp,
        latest_expiry: exp,
        primary_supplier: en.supplier_name,
        days_to_earliest: days,
        latest_batch_code: en.batch_code,
        latest_added_at: en.created_at,
        avg_confidence: en.ocr_confidence,
        print_type: en.print_type,
        generic_name: en.generic_name,
        manufacturer: en.manufacturer,
        dosage_form: en.dosage_form,
        storage_temp: en.storage_temp,
      });
    } else {
      cur.valid_boxes += 1;
      if (exp && (!cur.earliest_expiry || exp < cur.earliest_expiry)) {
        cur.earliest_expiry = exp;
        cur.days_to_earliest = days;
      }
      if (exp && (!cur.latest_expiry || exp > cur.latest_expiry)) {
        cur.latest_expiry = exp;
      }
    }
  }
  const shelfStock = [...stockMap.values()].sort((a, b) =>
    (a.earliest_expiry || "9999").localeCompare(b.earliest_expiry || "9999"),
  );

  const retMap = new Map<string, PharmacyInventoryResponse["quarantined_returns"][number]>();
  for (const item of db.inspections.filter((i) => i.decision !== "VALID")) {
    const en = enrichItem(db, item);
    const key = `${en.detected_name}|${en.batch_code}|${en.supplier_name}|${en.decision}`;
    const cur = retMap.get(key);
    if (!cur) {
      retMap.set(key, {
        medicine_name: en.detected_name,
        batch_code: en.batch_code,
        supplier_name: en.supplier_name,
        parsed_expiry_date: en.parsed_expiry_date,
        decision: en.decision,
        review_reason_text: en.review_reason_text,
        box_count: 1,
        latest_added_at: en.created_at,
        avg_confidence: en.ocr_confidence,
        print_type: en.print_type,
        generic_name: en.generic_name,
        manufacturer: en.manufacturer,
        dosage_form: en.dosage_form,
        storage_temp: en.storage_temp,
      });
    } else {
      cur.box_count += 1;
    }
  }

  const supMap = new Map<string, PharmacyInventoryResponse["supplier_stats"][number]>();
  for (const item of db.inspections) {
    const cur = supMap.get(item.supplier_name) || {
      supplier_name: item.supplier_name,
      total_boxes: 0,
      valid_boxes: 0,
      expired_boxes: 0,
      review_boxes: 0,
      near_expiry_boxes: 0,
    };
    cur.total_boxes += 1;
    if (item.decision === "VALID") cur.valid_boxes += 1;
    else if (item.decision === "EXPIRED") cur.expired_boxes += 1;
    else cur.review_boxes += 1;
    if (item.parsed_expiry_date && item.parsed_expiry_date > todayIso && item.parsed_expiry_date <= nearIso) {
      cur.near_expiry_boxes += 1;
    }
    supMap.set(item.supplier_name, cur);
  }

  const nearCount = validItems.filter(
    (i) => i.parsed_expiry_date && i.parsed_expiry_date > todayIso && i.parsed_expiry_date <= nearIso,
  ).length;

  return {
    summary: {
      total_dispensable: validItems.length,
      near_expiry_count: nearCount,
      return_queue_count: db.inspections.filter((i) => i.decision !== "VALID").length,
      active_recalls_count: db.recalls.length,
      near_expiry_warning_days: nearDays,
    },
    shelf_stock: shelfStock,
    quarantined_returns: [...retMap.values()],
    supplier_stats: [...supMap.values()].sort((a, b) => b.total_boxes - a.total_boxes),
    recalls: db.recalls,
  };
}

export async function showcaseApiRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  const db = await getDb();
  const method = (options.method || "GET").toUpperCase();
  const url = new URL(path, "http://showcase.local");
  const p = url.pathname;
  const body = options.body && typeof options.body === "string" ? JSON.parse(options.body) : {};

  if (p === "/api/v1/auth/login" && method === "POST") {
    const u = USERS[String(body.username || "").trim()];
    if (!u || u.password !== body.password) {
      throw new Error("اسم المستخدم أو كلمة المرور غير صحيحة");
    }
    localStorage.setItem(USER_KEY, u.profile.username);
    return { access_token: `showcase-${u.profile.username}`, user: u.profile } as T;
  }

  if (p === "/api/v1/auth/me") {
    const uname = localStorage.getItem(USER_KEY);
    if (!uname || !USERS[uname]) throw new Error("غير مصرح");
    return USERS[uname].profile as T;
  }

  if (p === "/api/v1/auth/logout") {
    localStorage.removeItem(USER_KEY);
    return undefined as T;
  }

  if (p === "/api/v1/station/telemetry") return buildTelemetry(db) as T;

  if (p === "/api/v1/inspections") {
    const search = (url.searchParams.get("search") || "").trim().toLowerCase();
    const dec = url.searchParams.get("decision");
    const rev = url.searchParams.get("review_status");
    const minC = url.searchParams.get("min_confidence");
    const maxC = url.searchParams.get("max_confidence");
    const limit = Number(url.searchParams.get("limit") || "25");
    const offset = Number(url.searchParams.get("offset") || "0");

    let list = [...db.inspections].sort((a, b) => b.id - a.id).map((i) => enrichItem(db, i));
    if (search) {
      list = list.filter((i) =>
        `${i.detected_name} ${i.batch_code} ${i.inspection_uid} ${i.parsed_expiry_date || ""}`
          .toLowerCase()
          .includes(search),
      );
    }
    if (dec && dec !== "ALL") list = list.filter((i) => i.decision === dec);
    if (rev && rev !== "ALL") list = list.filter((i) => i.review_status === rev);
    if (minC) list = list.filter((i) => i.ocr_confidence >= Number(minC));
    if (maxC) list = list.filter((i) => i.ocr_confidence <= Number(maxC));
    return { items: list.slice(offset, offset + limit), total: list.length, limit, offset } as T;
  }

  if (p.startsWith("/api/v1/inspections/") && p.endsWith("/review") && method === "POST") {
    const id = Number(p.split("/")[4]);
    const item = db.inspections.find((i) => i.id === id);
    if (!item) throw new Error("العنصر غير موجود");
    if (body.action === "APPROVE_VALID") {
      item.decision = "VALID";
      item.sort_lane = "LEFT";
      item.review_status = "OVERRIDDEN_VALID";
      item.manually_corrected = true;
      if (body.corrected_expiry_date) item.parsed_expiry_date = body.corrected_expiry_date;
      if (body.corrected_name) item.detected_name = body.corrected_name;
    } else {
      item.decision = "EXPIRED";
      item.sort_lane = "RIGHT";
      item.review_status = "CONFIRMED_EXPIRED";
    }
    item.review_note = body.note;
    item.reviewed_at = new Date().toISOString();
    saveDb();
    return enrichItem(db, item) as T;
  }

  if (p === "/api/v1/analytics/summary") {
    const nearDays = Number(db.config.near_expiry_warning_days ?? "60");
    const todayIso = new Date().toISOString().slice(0, 10);
    const nearIso = new Date(Date.now() + nearDays * 86400_000).toISOString().slice(0, 10);
    const all = db.inspections.map((i) => enrichItem(db, i));
    const total = all.length;
    const valid = all.filter((i) => i.decision === "VALID").length;
    const expired = all.filter((i) => i.decision === "EXPIRED").length;
    const review = all.filter((i) => i.decision === "REVIEW_LOW_CONFIDENCE").length;

    const nearMap = new Map<string, any>();
    for (const i of all.filter(
      (x) => !x.dispensed && x.parsed_expiry_date && x.parsed_expiry_date > todayIso && x.parsed_expiry_date <= nearIso,
    )) {
      const k = `${i.detected_name.toLowerCase()}|${i.batch_code}|${i.parsed_expiry_date}`;
      const cur = nearMap.get(k);
      if (!cur) {
        nearMap.set(k, {
          id: i.id,
          inspection_uid: i.inspection_uid,
          detected_name: i.detected_name,
          batch_code: i.batch_code,
          parsed_expiry_date: i.parsed_expiry_date,
          ocr_confidence: i.ocr_confidence,
          box_count: 1,
          print_type: i.print_type,
          supplier_name: i.supplier_name,
          generic_name: i.generic_name,
          dosage_form: i.dosage_form,
          manufacturer: i.manufacturer,
        });
      } else {
        cur.box_count += 1;
      }
    }

    const byMed = new Map<string, any>();
    const byPrint = new Map<string, any>();
    const byReason = new Map<string, number>();
    const byDay = new Map<string, any>();
    const byAngle = new Map<number, any>();
    for (const i of all) {
      const m = byMed.get(i.detected_name) || { name: i.detected_name, total: 0, sum: 0, valid_count: 0, expired_count: 0, review_count: 0, retries: 0 };
      m.total += 1;
      m.sum += i.ocr_confidence;
      if (i.decision === "VALID") m.valid_count += 1;
      else if (i.decision === "EXPIRED") m.expired_count += 1;
      else m.review_count += 1;
      byMed.set(i.detected_name, m);

      const pt = byPrint.get(i.print_type) || { print_type: i.print_type, total: 0, sum: 0, retries: 0 };
      pt.total += 1;
      pt.sum += i.ocr_confidence;
      byPrint.set(i.print_type, pt);

      if (i.failure_reason !== "NONE") byReason.set(i.failure_reason, (byReason.get(i.failure_reason) || 0) + 1);
      const day = i.created_at.slice(0, 10);
      const dy = byDay.get(day) || { day, total: 0, valid_count: 0, expired_count: 0, review_count: 0 };
      dy.total += 1;
      if (i.decision === "VALID") dy.valid_count += 1;
      else if (i.decision === "EXPIRED") dy.expired_count += 1;
      else dy.review_count += 1;
      byDay.set(day, dy);

      const an = byAngle.get(i.best_angle_deg) || { angle: i.best_angle_deg, wins: 0, sum: 0 };
      an.wins += 1;
      an.sum += i.ocr_confidence;
      byAngle.set(i.best_angle_deg, an);
    }

    return {
      kpis: {
        total,
        valid,
        expired,
        review,
        avg_ocr_confidence: total ? Number((all.reduce((a, b) => a + b.ocr_confidence, 0) / total).toFixed(1)) : 0,
        avg_cycle_time_ms: total ? Math.round(all.reduce((a, b) => a + b.cycle_time_ms, 0) / total) : 0,
        total_retries: 0,
        manual_corrections: all.filter((i) => i.manually_corrected).length,
        near_expiry_warning_days: nearDays,
      },
      by_medicine: [...byMed.values()].slice(0, 10).map((m) => ({ ...m, avg_confidence: Number((m.sum / m.total).toFixed(1)) })),
      by_print_type: [...byPrint.values()].map((pt) => ({ ...pt, avg_confidence: Number((pt.sum / pt.total).toFixed(1)) })),
      by_angle: [...byAngle.values()].map((a) => ({ ...a, avg_confidence: Number((a.sum / a.wins).toFixed(1)) })),
      recent_series: [...all].slice(-20).map((i) => ({ uid: i.inspection_uid, name: i.detected_name, confidence: i.ocr_confidence, cycle_ms: i.cycle_time_ms, decision: i.decision })),
      failure_reasons: [...byReason.entries()].map(([reason, count]) => ({ reason, count })),
      timeline: [...byDay.values()],
      near_expiry_alerts: [...nearMap.values()],
    } as T;
  }

  if (p === "/api/v1/pharmacy/inventory") return buildInventory(db) as T;

  if (p === "/api/v1/pharmacy/manual-code" && method === "POST") {
    const qty = Number(body.quantity || 1);
    const sku = (body.internal_sku || `PH-${new Date().toISOString().slice(2, 10).replace(/-/g, "")}-${Math.random().toString(16).slice(2, 8).toUpperCase()}`).toUpperCase();
    const nowIso = new Date().toISOString();
    let med = db.medicines.find((m) => m.trade_name.toLowerCase() === String(body.medicine_name).trim().toLowerCase());
    if (!med) {
      med = {
        id: Math.max(0, ...db.medicines.map((m) => m.id)) + 1,
        trade_name: body.medicine_name.trim(),
        generic_name: body.generic_name || "Generic Formula",
        aliases: [],
        manufacturer: "تكويد يدوي صيدلي",
        dosage_form: "Pack",
        print_type: body.print_type || "inkjet",
        storage_temp: "15-25°C",
        total_scanned: qty,
        total_valid: qty,
        total_expired: 0,
        created_at: nowIso,
      };
      db.medicines.push(med);
    }
    const todayIso = nowIso.slice(0, 10);
    const isExp = body.expiry_date <= todayIso;
    let nextId = Math.max(0, ...db.inspections.map((i) => i.id)) + 1;
    const uids: string[] = [];
    for (let i = 0; i < qty; i += 1) {
      const uid = `PH-MAN-${nextId}`;
      uids.push(uid);
      db.inspections.push({
        id: nextId++,
        inspection_uid: uid,
        medicine_id: med.id,
        detected_name: med.trade_name,
        raw_ocr_text: `MAN:${sku} EXP:${body.expiry_date}`,
        parsed_expiry_date: body.expiry_date,
        expiry_year_month: body.expiry_date.slice(0, 7),
        print_type: body.print_type || "inkjet",
        ocr_confidence: 100,
        yolo_confidence: 100,
        best_angle_deg: 0,
        retry_count: 0,
        decision: isExp ? "EXPIRED" : "VALID",
        sort_lane: isExp ? "RIGHT" : "LEFT",
        fail_safe_triggered: false,
        failure_reason: isExp ? "EXPIRED_DATE" : "NONE",
        review_reason_text: isExp ? "تاريخ الصلاحية منتهي" : "",
        review_status: "AUTO_APPROVED",
        reviewed_by: "pharmacist",
        reviewed_at: nowIso,
        review_note: `SKU: ${sku}`,
        manually_corrected: false,
        cycle_time_ms: 0,
        top_image_url: null,
        side_image_url: null,
        top_roi_url: null,
        side_roi_url: null,
        angle_scores: {},
        batch_code: String(body.batch_code || "").toUpperCase(),
        supplier_name: body.supplier_name || "المتحدة للصيادلة",
        source_mode: "hardware_edge",
        created_at: nowIso,
        dispensed: false,
      });
    }
    saveDb();
    return {
      sku,
      medicine_name: med.trade_name,
      batch_code: String(body.batch_code || "").toUpperCase(),
      expiry_date: body.expiry_date,
      supplier_name: body.supplier_name || "المتحدة للصيادلة",
      quantity: qty,
      decision: isExp ? "EXPIRED" : "VALID",
      created_uids: uids,
    } as T;
  }

  if (p === "/api/v1/pharmacy/stock" && method === "PATCH") {
    const oldName = String(body.current_medicine_name || "").toLowerCase();
    const rows = db.inspections.filter((i) => i.detected_name.toLowerCase() === oldName && i.decision === "VALID" && !i.dispensed);
    if (rows.length === 0) throw new Error("لم يتم العثور على الصنف");
    const med = db.medicines.find((m) => m.trade_name.toLowerCase() === oldName);
    if (med) {
      med.trade_name = body.medicine_name;
      if (body.generic_name) med.generic_name = body.generic_name;
      if (body.manufacturer) med.manufacturer = body.manufacturer;
      if (body.dosage_form) med.dosage_form = body.dosage_form;
      if (body.storage_temp) med.storage_temp = body.storage_temp;
    }
    for (const r of rows) {
      r.detected_name = body.medicine_name;
      if (body.batch_code) r.batch_code = String(body.batch_code).toUpperCase();
      if (body.expiry_date) r.parsed_expiry_date = body.expiry_date;
      if (body.supplier_name) r.supplier_name = body.supplier_name;
    }
    if (body.quantity && body.quantity < rows.length) {
      const toRemove = new Set(rows.slice(body.quantity).map((r) => r.id));
      db.inspections = db.inspections.filter((i) => !toRemove.has(i.id));
    }
    saveDb();
    return { medicine_name: body.medicine_name, quantity: body.quantity || rows.length, updated: true } as T;
  }

  if (p === "/api/v1/pharmacy/stock" && method === "DELETE") {
    const name = (url.searchParams.get("medicine_name") || "").toLowerCase();
    const scope = url.searchParams.get("scope") || "valid";
    const before = db.inspections.length;
    db.inspections = db.inspections.filter((i) => {
      if (i.detected_name.toLowerCase() !== name) return true;
      if (scope === "valid") return !(i.decision === "VALID" && !i.dispensed);
      if (scope === "returns") return i.decision === "VALID";
      return false;
    });
    saveDb();
    return { medicine_name: url.searchParams.get("medicine_name") || "", deleted_count: before - db.inspections.length } as T;
  }

  if (p === "/api/v1/pharmacy/dispense" && method === "POST") {
    const med = (url.searchParams.get("medicine_name") || "").toLowerCase();
    const candidate = db.inspections.find((i) => i.detected_name.toLowerCase() === med && i.decision === "VALID" && !i.dispensed);
    if (!candidate) throw new Error("لا توجد عبوات صالحة متاحة للصرف");
    candidate.dispensed = true;
    saveDb();
    return {
      dispensed_uid: candidate.inspection_uid,
      medicine_name: candidate.detected_name,
      batch_code: candidate.batch_code,
      expiry_date: candidate.parsed_expiry_date,
    } as T;
  }

  if (p === "/api/v1/pharmacy/recalls" && method === "POST") {
    const nextId = Math.max(0, ...db.recalls.map((r) => r.id)) + 1;
    const rec = { id: nextId, ...body, created_at: new Date().toISOString() };
    db.recalls.unshift(rec);
    saveDb();
    return rec as T;
  }

  if (p.startsWith("/api/v1/pharmacy/recalls/") && method === "DELETE") {
    const id = Number(p.split("/").pop());
    db.recalls = db.recalls.filter((r) => r.id !== id);
    saveDb();
    return undefined as T;
  }

  if (p === "/api/v1/medicines" && method === "GET") return db.medicines as T;
  if (p === "/api/v1/medicines" && method === "POST") {
    const nextId = Math.max(0, ...db.medicines.map((m) => m.id)) + 1;
    const m: Medicine = {
      id: nextId,
      ...body,
      storage_temp: body.storage_temp || "15-25°C",
      total_scanned: 0,
      total_valid: 0,
      total_expired: 0,
      created_at: new Date().toISOString(),
    };
    db.medicines.push(m);
    saveDb();
    return m as T;
  }
  if (p.startsWith("/api/v1/medicines/") && p.endsWith("/aliases") && method === "PATCH") {
    const id = Number(p.split("/")[4]);
    const med = db.medicines.find((m) => m.id === id);
    if (med) med.aliases = body.aliases || [];
    saveDb();
    return med as T;
  }

  if (p === "/api/v1/reports/schedule" && method === "PATCH") {
    db.config.report_interval_hours = String(body.report_interval_hours || 8);
    saveDb();
    return { report_interval_hours: Number(db.config.report_interval_hours) } as T;
  }

  if (p === "/api/v1/reports/periodic") {
    const hours = Number(url.searchParams.get("hours") || "0");
    const cutoff = hours ? new Date(Date.now() - hours * 3600_000).toISOString() : "";
    const filtered = cutoff ? db.inspections.filter((i) => i.created_at >= cutoff) : db.inspections;
    return {
      period: { hours: hours || null, date_from: cutoff || null, date_to: null, generated_at: new Date().toISOString(), saved_schedule_hours: Number(db.config.report_interval_hours || "8") },
      summary: {
        total: filtered.length,
        valid: filtered.filter((i) => i.decision === "VALID").length,
        expired: filtered.filter((i) => i.decision === "EXPIRED").length,
        review: filtered.filter((i) => i.decision === "REVIEW_LOW_CONFIDENCE").length,
        dispensed: filtered.filter((i) => i.dispensed).length,
        manual_coded: filtered.filter((i) => i.inspection_uid.startsWith("PH-MAN-")).length,
        manual_corrections: filtered.filter((i) => i.manually_corrected).length,
        avg_confidence: filtered.length ? Number((filtered.reduce((a, b) => a + b.ocr_confidence, 0) / filtered.length).toFixed(1)) : 0,
      },
      top_medicines: [],
      by_supplier: [],
    } as T;
  }

  if (p === "/api/v1/hardware/events") return db.hardware_events as T;
  if (p === "/api/v1/audit-logs") return db.audit_logs as T;
  if (p === "/api/v1/users") return Object.values(USERS).map((u) => u.profile) as T;
  if (p === "/api/v1/integrations/protocol") return { baud_rate: 115200, mode: "GitHub Pages Showcase" } as T;
  if (p === "/api/v1/config") {
    if (method === "PATCH") {
      Object.entries(body).forEach(([k, v]) => {
        db.config[k] = String(v);
      });
      saveDb();
    }
    const cfg: SystemConfig = {
      confidence_threshold: Number(db.config.confidence_threshold ?? "70"),
      near_expiry_warning_days: Number(db.config.near_expiry_warning_days ?? "60"),
      lighting_pwm: Number(db.config.lighting_pwm ?? "85"),
      camera_hdr_enabled: db.config.camera_hdr_enabled !== "false",
      max_capture_retries: Number(db.config.max_capture_retries ?? "2"),
      hardware_mode: db.config.hardware_mode ?? "hardware_edge",
      conveyor_speed_pct: Number(db.config.conveyor_speed_pct ?? "75"),
      turntable_dwell_ms: Number(db.config.turntable_dwell_ms ?? "450"),
      image_retention_valid_days: Number(db.config.image_retention_valid_days ?? "7"),
      image_retention_review_days: Number(db.config.image_retention_review_days ?? "30"),
      keep_review_images_only: db.config.keep_review_images_only === "true",
      storage: { image_count: 88, total_mb: 8.14 },
    };
    return cfg as T;
  }

  throw new Error(`مسار غير مدعوم في وضع العرض: ${p}`);
}

export async function showcaseDownloadReport(
  _path: string,
  fallbackFilename: string,
): Promise<void> {
  const db = await getDb();
  const rows = [
    ["UID", "Medicine", "Generic", "Batch", "Expiry", "Decision", "Supplier"].join(","),
    ...db.inspections.map((i) => {
      const en = enrichItem(db, i);
      return [en.inspection_uid, en.detected_name, en.generic_name || "", en.batch_code, en.parsed_expiry_date || "", en.decision, en.supplier_name]
        .map((v) => `"${String(v).replace(/"/g, '""')}"`)
        .join(",");
    }),
  ].join("\n");
  const blob = new Blob(["\uFEFF" + rows], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = fallbackFilename.endsWith(".csv") ? fallbackFilename : `${fallbackFilename}.csv`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
