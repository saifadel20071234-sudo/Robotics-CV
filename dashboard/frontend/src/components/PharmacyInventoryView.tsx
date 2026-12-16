import React, { useEffect, useState } from "react";
import {
  AlertOctagon,
  ArchiveRestore,
  Barcode,
  Building2,
  CheckCircle2,
  FileDown,
  PackageCheck,
  Pencil,
  Plus,
  Printer,
  Search,
  ShieldAlert,
  ShoppingBag,
  Trash2,
  X,
} from "lucide-react";
import { apiRequest, downloadReport } from "../lib/api";
import { useAnimatedNumber } from "../lib/useAnimatedNumber";
import type { PharmacyInventoryResponse, StationTelemetry } from "../types";
import { PharmacyBarcodeLabel } from "./BentoWidgets";
import { DecisionBadge } from "./StatusBadges";

export function PharmacyInventoryView({ telemetry }: { telemetry?: StationTelemetry | null }) {
  const [data, setData] = useState<PharmacyInventoryResponse | null>(null);
  const [subTab, setSubTab] = useState<"stock" | "manual_code" | "suppliers" | "recalls">("stock");
  const [loading, setLoading] = useState(true);
  const [stockSearch, setStockSearch] = useState("");
  const [banner, setBanner] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  // Manual Coding state
  const [manMed, setManMed] = useState("Panadol Extra");
  const [manGeneric, setManGeneric] = useState("Paracetamol 500mg");
  const [manBatch, setManBatch] = useState("EG-2026-M101");
  const [manExpiry, setManExpiry] = useState("2028-06-30");
  const [manSupplier, setManSupplier] = useState("المتحدة للصيادلة");
  const [manPrintType, setManPrintType] = useState<"inkjet" | "debossed" | "laser">("inkjet");
  const [manQty, setManQty] = useState(5);
  const [manSku, setManSku] = useState("");
  const [manBusy, setManBusy] = useState(false);
  const [generatedLabel, setGeneratedLabel] = useState<{
    sku: string;
    medicine_name: string;
    batch_code: string;
    expiry_date: string;
    quantity: number;
    decision: string;
  } | null>(null);

  // Edit Stock modal state
  const [editingItem, setEditingItem] = useState<{
    currentName: string;
    medicineName: string;
    genericName: string;
    manufacturer: string;
    dosageForm: string;
    storageTemp: string;
    batchCode: string;
    expiryDate: string;
    supplierName: string;
    quantity: number;
  } | null>(null);
  const [editBusy, setEditBusy] = useState(false);

  // Recalls state
  const [batchCode, setBatchCode] = useState("");
  const [medName, setMedName] = useState("Augmentin 1g");
  const [reason, setReason] = useState("");
  const issuedBy = "هيئة الدواء المصرية";

  const loadData = async (silent = false) => {
    if (!silent) setLoading(true);
    try {
      const res = await apiRequest<PharmacyInventoryResponse>("/api/v1/pharmacy/inventory");
      setData(res);
    } catch (error) {
      if (!silent) setErr(error instanceof Error ? error.message : "تعذر تحميل بيانات الصيدلية");
    } finally {
      if (!silent) setLoading(false);
    }
  };

  useEffect(() => {
    loadData(false);
  }, []);

  useEffect(() => {
    if (telemetry?.counters.total) {
      loadData(true);
    }
  }, [telemetry?.counters.total]);

  const handleQuickDispense = async (medicineName: string) => {
    setErr(null);
    setBanner(null);
    try {
      const res = await apiRequest<{
        dispensed_uid: string;
        medicine_name: string;
        batch_code: string;
        expiry_date: string | null;
      }>(`/api/v1/pharmacy/dispense?medicine_name=${encodeURIComponent(medicineName)}`, {
        method: "POST",
      });
      setBanner(
        `تم صرف 1 عبوة (${res.medicine_name}) بنظام FEFO — تشغيلة ${res.batch_code} (انتهاء ${res.expiry_date || "—"})`,
      );
      await loadData();
    } catch (error) {
      setErr(error instanceof Error ? error.message : "تعذر الصرف");
    }
  };

  const handleManualCodeSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr(null);
    setBanner(null);
    setManBusy(true);
    try {
      const res = await apiRequest<{
        sku: string;
        medicine_name: string;
        batch_code: string;
        expiry_date: string;
        quantity: number;
        decision: string;
      }>("/api/v1/pharmacy/manual-code", {
        method: "POST",
        body: JSON.stringify({
          medicine_name: manMed.trim(),
          generic_name: manGeneric.trim(),
          batch_code: manBatch.trim(),
          expiry_date: manExpiry,
          supplier_name: manSupplier.trim(),
          print_type: manPrintType,
          quantity: manQty,
          internal_sku: manSku.trim() || undefined,
        }),
      });
      setGeneratedLabel(res);
      setBanner(
        `تم التكويد اليدوي لـ ${res.quantity} عبوة من ${res.medicine_name} بكود الصيدلية ${res.sku}.`,
      );
      await loadData();
    } catch (error) {
      setErr(error instanceof Error ? error.message : "تعذر إتمام التكويد اليدوي");
    } finally {
      setManBusy(false);
    }
  };

  const addRecall = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr(null);
    try {
      await apiRequest("/api/v1/pharmacy/recalls", {
        method: "POST",
        body: JSON.stringify({
          batch_code: batchCode.trim(),
          medicine_name: medName.trim(),
          reason: reason.trim(),
          issued_by: issuedBy,
        }),
      });
      setBatchCode("");
      setReason("");
      await loadData();
    } catch (error) {
      setErr(error instanceof Error ? error.message : "تعذر تسجيل التشغيلة");
    }
  };

  const removeRecall = async (id: number) => {
    setErr(null);
    try {
      await apiRequest(`/api/v1/pharmacy/recalls/${id}`, { method: "DELETE" });
      await loadData();
    } catch (error) {
      setErr(error instanceof Error ? error.message : "تعذر حذف منشور السحب");
    }
  };

  const handleEditStockSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingItem) return;
    setErr(null);
    setBanner(null);
    setEditBusy(true);
    try {
      await apiRequest("/api/v1/pharmacy/stock", {
        method: "PATCH",
        body: JSON.stringify({
          current_medicine_name: editingItem.currentName,
          medicine_name: editingItem.medicineName.trim(),
          generic_name: editingItem.genericName.trim(),
          manufacturer: editingItem.manufacturer.trim(),
          dosage_form: editingItem.dosageForm.trim(),
          storage_temp: editingItem.storageTemp.trim(),
          batch_code: editingItem.batchCode.trim(),
          expiry_date: editingItem.expiryDate || null,
          supplier_name: editingItem.supplierName.trim(),
          quantity: editingItem.quantity,
        }),
      });
      setBanner(`تم تعديل بيانات الصنف "${editingItem.medicineName}" والكمية (${editingItem.quantity} عبوة) بنجاح.`);
      setEditingItem(null);
      await loadData(false);
    } catch (error) {
      setErr(error instanceof Error ? error.message : "تعذر تعديل بيانات الصنف");
    } finally {
      setEditBusy(false);
    }
  };

  const handleDeleteStock = async (
    medicineName: string,
    scope: "valid" | "returns",
    batch?: string,
  ) => {
    setErr(null);
    setBanner(null);
    try {
      const qs = new URLSearchParams({ medicine_name: medicineName, scope });
      if (batch) qs.set("batch_code", batch);
      const res = await apiRequest<{ medicine_name: string; deleted_count: number }>(
        `/api/v1/pharmacy/stock?${qs.toString()}`,
        { method: "DELETE" },
      );
      setBanner(`تم حذف ${res.deleted_count} عبوة من "${res.medicine_name}" بنجاح.`);
      await loadData(false);
    } catch (error) {
      setErr(error instanceof Error ? error.message : "تعذر حذف الصنف");
    }
  };

  const animDisp = Math.round(useAnimatedNumber(data?.summary.total_dispensable ?? 0));
  const animNear = Math.round(useAnimatedNumber(data?.summary.near_expiry_count ?? 0));
  const animRet = Math.round(useAnimatedNumber(data?.summary.return_queue_count ?? 0));
  const animRec = Math.round(useAnimatedNumber(data?.summary.active_recalls_count ?? 0));

  const filteredStock = (data?.shelf_stock ?? []).filter((s) =>
    s.medicine_name.toLowerCase().includes(stockSearch.trim().toLowerCase()),
  );

  return (
    <div className="animate-fade-up space-y-5">
      <section className="panel-surface rounded-3xl p-5">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h1 className="text-lg font-bold text-slate-900 dark:text-white">
              منظومة الصيدلية — الصرف، التكويد اليدوي، والمرتجع
            </h1>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              صرف FEFO للأرصدة، تكويد يدوي مع ملصق باركود للعبوات غير المكوّدة، ومنشورات السحب
            </p>
          </div>
          <div className="flex flex-wrap gap-1.5 text-xs">
            {(
              [
                ["stock", "المخزون والصرف"],
                ["manual_code", "التكويد اليدوي والباركود"],
                ["suppliers", "المرتجع والموردون"],
                ["recalls", "منشورات السحب (EDA)"],
              ] as const
            ).map(([k, label]) => (
              <button
                key={k}
                type="button"
                onClick={() => setSubTab(k)}
                className={`rounded-xl px-3.5 py-2 font-bold transition ${
                  subTab === k
                    ? "bg-gradient-to-l from-teal-600 to-sky-600 text-white shadow-md shadow-teal-600/20"
                    : "panel-subtle text-slate-700 hover:border-teal-500/40 dark:text-slate-300"
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>
      </section>

      {banner && (
        <div className="flex items-center gap-2 rounded-2xl border border-emerald-500/40 bg-emerald-500/12 px-4 py-3 text-xs font-semibold text-emerald-800 dark:text-emerald-200">
          <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-400" />
          <span>{banner}</span>
        </div>
      )}

      {err && (
        <div className="rounded-2xl border border-rose-500/40 bg-rose-500/12 px-4 py-3 text-xs text-rose-700 dark:text-rose-200">
          {err}
        </div>
      )}

      <section className="grid grid-cols-2 gap-3.5 lg:grid-cols-4">
        <div className="panel-surface panel-surface-interactive rounded-2xl border-t-2 border-t-emerald-500/80 p-4">
          <div className="flex items-center justify-between">
            <span className="text-xs text-slate-500 dark:text-slate-400">مخزون صالح للصرف</span>
            <PackageCheck className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
          </div>
          <p className="num-tabular mt-2 text-3xl font-bold text-emerald-600 dark:text-emerald-400">
            {animDisp}
          </p>
          <p className="mt-1 text-[11px] text-slate-500">عبوة معتمدة على الرف</p>
        </div>

        <div className="panel-surface panel-surface-interactive rounded-2xl border-t-2 border-t-amber-500/80 p-4">
          <div className="flex items-center justify-between">
            <span className="text-xs text-slate-500 dark:text-slate-400">قريبة الانتهاء</span>
            <ShieldAlert className="h-4 w-4 text-amber-500 dark:text-amber-400" />
          </div>
          <p className="num-tabular mt-2 text-3xl font-bold text-amber-600 dark:text-amber-400">
            {animNear}
          </p>
          <p className="mt-1 text-[11px] text-slate-500">
            خلال {data?.summary.near_expiry_warning_days ?? 60} يوماً (أولوية FEFO)
          </p>
        </div>

        <div className="panel-surface panel-surface-interactive rounded-2xl border-t-2 border-t-rose-500/80 p-4">
          <div className="flex items-center justify-between">
            <span className="text-xs text-slate-500 dark:text-slate-400">مرتجع للمخازن</span>
            <ArchiveRestore className="h-4 w-4 text-rose-500 dark:text-rose-400" />
          </div>
          <p className="num-tabular mt-2 text-3xl font-bold text-rose-600 dark:text-rose-400">
            {animRet}
          </p>
          <p className="mt-1 text-[11px] text-slate-500">منتهي / حجر مراجعة</p>
        </div>

        <div className="panel-surface panel-surface-interactive rounded-2xl border-t-2 border-t-teal-500/80 p-4">
          <div className="flex items-center justify-between">
            <span className="text-xs text-slate-500 dark:text-slate-400">منشورات سحب نشطة</span>
            <AlertOctagon className="h-4 w-4 text-teal-600 dark:text-teal-400" />
          </div>
          <p className="num-tabular mt-2 text-3xl font-bold text-teal-700 dark:text-teal-300">
            {animRec}
          </p>
          <p className="mt-1 text-[11px] text-slate-500">تُعزل تلقائياً أثناء الفرز</p>
        </div>
      </section>

      {loading || !data ? (
        <div className="panel-surface rounded-2xl p-10 text-center text-sm text-slate-500 dark:text-slate-400">
          جاري تحميل بيانات الصيدلية...
        </div>
      ) : subTab === "stock" ? (
        <section className="panel-surface overflow-hidden rounded-3xl">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-teal-900/10 px-5 py-3.5 dark:border-slate-800">
            <h2 className="text-sm font-bold text-slate-900 dark:text-white">
              أرصدة الرف الجاهزة للصرف (مرتبة بالأقرب انتهاءً FEFO)
            </h2>
            <div className="relative w-full sm:w-64">
              <Search className="pointer-events-none absolute top-2.5 right-3 h-3.5 w-3.5 text-slate-400" />
              <input
                type="search"
                value={stockSearch}
                onChange={(e) => setStockSearch(e.target.value)}
                placeholder="ابحث عن دواء للصرف..."
                className="w-full rounded-xl border border-teal-900/15 bg-white/80 py-1.5 pr-8 pl-3 text-xs text-slate-900 outline-none focus:border-teal-500 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
              />
            </div>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-right text-xs">
              <thead className="border-b border-teal-900/10 bg-teal-500/[0.04] text-slate-600 dark:border-slate-800 dark:bg-slate-950/60 dark:text-slate-400">
                <tr>
                  <th className="px-4 py-3">الدواء وبياناته الكاملة</th>
                  <th className="px-4 py-3">التشغيلة والحفظ</th>
                  <th className="px-4 py-3">الكمية المتاحة</th>
                  <th className="px-4 py-3">أقرب انتهاء</th>
                  <th className="px-4 py-3">المتبقي</th>
                  <th className="px-4 py-3">المورد</th>
                  <th className="px-4 py-3">إجراءات (صرف / تعديل / حذف)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-teal-900/10 dark:divide-slate-800/70">
                {filteredStock.map((s) => {
                  const days = s.days_to_earliest;
                  const near = days !== null && days <= data.summary.near_expiry_warning_days;
                  return (
                    <tr key={s.medicine_name} className="hover:bg-teal-500/[0.04] dark:hover:bg-slate-800/30">
                      <td className="px-4 py-3">
                        <p className="font-bold text-slate-900 dark:text-white">{s.medicine_name}</p>
                        <p className="mt-0.5 text-[11px] font-semibold text-teal-700 dark:text-teal-300">
                          {s.generic_name || "—"}
                        </p>
                        <p className="text-[10px] text-slate-500 dark:text-slate-400">
                          {s.manufacturer || "—"} {s.dosage_form ? `• ${s.dosage_form}` : ""}
                        </p>
                      </td>
                      <td className="px-4 py-3">
                        <p className="code-id font-semibold text-slate-700 dark:text-slate-200">
                          {s.latest_batch_code || "—"}
                        </p>
                        <p className="code-id text-[10px] text-slate-500">
                          {s.storage_temp || "15-25°C"} {s.print_type ? `• ${s.print_type}` : ""}
                        </p>
                      </td>
                      <td className="num-tabular px-4 py-3 font-bold text-emerald-700 dark:text-emerald-400">
                        {s.valid_boxes} عبوة
                      </td>
                      <td className="num-tabular px-4 py-3 text-slate-700 dark:text-slate-200">
                        {s.earliest_expiry || "—"}
                      </td>
                      <td className="px-4 py-3">
                        {days !== null ? (
                          <span
                            className={`num-tabular rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                              near
                                ? "bg-amber-500/15 text-amber-800 dark:text-amber-300"
                                : "bg-emerald-500/15 text-emerald-800 dark:text-emerald-300"
                            }`}
                          >
                            {days} يوم
                          </span>
                        ) : (
                          "—"
                        )}
                      </td>
                      <td className="px-4 py-3 text-slate-600 dark:text-slate-300">{s.primary_supplier}</td>
                      <td className="px-4 py-3">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => handleQuickDispense(s.medicine_name)}
                            className="inline-flex items-center gap-1 rounded-xl bg-emerald-600 px-2.5 py-1.5 text-[11px] font-bold text-white shadow-sm transition hover:bg-emerald-500"
                          >
                            <ShoppingBag className="h-3 w-3" />
                            صرف
                          </button>
                          <button
                            type="button"
                            title="تعديل بيانات الصنف"
                            onClick={() =>
                              setEditingItem({
                                currentName: s.medicine_name,
                                medicineName: s.medicine_name,
                                genericName: s.generic_name || "",
                                manufacturer: s.manufacturer || "",
                                dosageForm: s.dosage_form || "",
                                storageTemp: s.storage_temp || "15-25°C",
                                batchCode: s.latest_batch_code || "",
                                expiryDate: s.earliest_expiry || "",
                                supplierName: s.primary_supplier || "المتحدة للصيادلة",
                                quantity: s.valid_boxes,
                              })
                            }
                            className="inline-flex items-center gap-1 rounded-xl border border-blue-500/40 bg-blue-500/10 px-2.5 py-1.5 text-[11px] font-bold text-blue-700 hover:bg-blue-500/20 dark:text-sky-300"
                          >
                            <Pencil className="h-3 w-3" />
                            تعديل
                          </button>
                          <button
                            type="button"
                            title="حذف الصنف"
                            onClick={() => handleDeleteStock(s.medicine_name, "valid")}
                            className="inline-flex items-center gap-1 rounded-xl border border-rose-500/40 bg-rose-500/10 px-2 py-1.5 text-[11px] font-bold text-rose-700 hover:bg-rose-500/20 dark:text-rose-300"
                          >
                            <Trash2 className="h-3 w-3" />
                            حذف
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>
      ) : subTab === "manual_code" ? (
        <div className="grid gap-5 lg:grid-cols-12">
          <form onSubmit={handleManualCodeSubmit} className="panel-surface space-y-4 rounded-3xl p-5 lg:col-span-7">
            <div className="flex items-center gap-2.5">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-teal-500/15 text-teal-700 dark:text-teal-300">
                <Barcode className="h-5 w-5" />
              </div>
              <div>
                <h2 className="text-sm font-bold text-slate-900 dark:text-white">
                  التكويد اليدوي وتسجيل عبوات جديدة
                </h2>
                <p className="text-[11px] text-slate-500 dark:text-slate-400">
                  إدخال يدوي للعبوات بدون باركود وإصدار ملصق صيدلية داخلي (SKU)
                </p>
              </div>
            </div>

            <div className="grid gap-3 text-xs sm:grid-cols-2">
              <div>
                <label className="mb-1 block font-semibold text-slate-600 dark:text-slate-400">
                  الاسم التجاري للدواء
                </label>
                <input
                  type="text"
                  value={manMed}
                  onChange={(e) => setManMed(e.target.value)}
                  className="w-full rounded-xl border border-teal-900/15 bg-white/85 px-3 py-2 text-slate-900 outline-none focus:border-teal-500 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                  required
                />
              </div>

              <div>
                <label className="mb-1 block font-semibold text-slate-600 dark:text-slate-400">
                  المادة الفعالة
                </label>
                <input
                  type="text"
                  value={manGeneric}
                  onChange={(e) => setManGeneric(e.target.value)}
                  className="w-full rounded-xl border border-teal-900/15 bg-white/85 px-3 py-2 text-slate-900 outline-none focus:border-teal-500 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                />
              </div>

              <div>
                <label className="mb-1 block font-semibold text-slate-600 dark:text-slate-400">
                  رقم التشغيلة (Batch / Lot)
                </label>
                <input
                  type="text"
                  value={manBatch}
                  onChange={(e) => setManBatch(e.target.value)}
                  className="code-id w-full rounded-xl border border-teal-900/15 bg-white/85 px-3 py-2 text-slate-900 outline-none focus:border-teal-500 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                  required
                />
              </div>

              <div>
                <label className="mb-1 block font-semibold text-slate-600 dark:text-slate-400">
                  تاريخ الانتهاء
                </label>
                <input
                  type="date"
                  value={manExpiry}
                  onChange={(e) => setManExpiry(e.target.value)}
                  className="num-tabular w-full rounded-xl border border-teal-900/15 bg-white/85 px-3 py-2 text-slate-900 outline-none focus:border-teal-500 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                  required
                />
              </div>

              <div>
                <label className="mb-1 block font-semibold text-slate-600 dark:text-slate-400">
                  المخزن / المورد
                </label>
                <select
                  value={manSupplier}
                  onChange={(e) => setManSupplier(e.target.value)}
                  className="w-full rounded-xl border border-teal-900/15 bg-white/85 px-3 py-2 text-slate-900 outline-none focus:border-teal-500 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                >
                  <option value="المتحدة للصيادلة">المتحدة للصيادلة</option>
                  <option value="ابن سينا فارما">ابن سينا فارما</option>
                  <option value="فارما أوفرسيز">فارما أوفرسيز</option>
                  <option value="مالتي فارما">مالتي فارما</option>
                </select>
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="mb-1 block font-semibold text-slate-600 dark:text-slate-400">
                    الكمية (1-50)
                  </label>
                  <input
                    type="number"
                    min={1}
                    max={50}
                    value={manQty}
                    onChange={(e) => setManQty(Number(e.target.value))}
                    className="num-tabular w-full rounded-xl border border-teal-900/15 bg-white/85 px-3 py-2 text-slate-900 outline-none focus:border-teal-500 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                    required
                  />
                </div>
                <div>
                  <label className="mb-1 block font-semibold text-slate-600 dark:text-slate-400">
                    الطباعة
                  </label>
                  <select
                    value={manPrintType}
                    onChange={(e) => setManPrintType(e.target.value as "inkjet" | "debossed" | "laser")}
                    className="w-full rounded-xl border border-teal-900/15 bg-white/85 px-2.5 py-2 text-slate-900 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                  >
                    <option value="inkjet">inkjet</option>
                    <option value="debossed">debossed</option>
                    <option value="laser">laser</option>
                  </select>
                </div>
              </div>

              <div className="sm:col-span-2">
                <label className="mb-1 block font-semibold text-slate-600 dark:text-slate-400">
                  كود صيدلية مخصص (اختياري — يُولّد تلقائياً إذا تُرك فارغاً)
                </label>
                <input
                  type="text"
                  value={manSku}
                  onChange={(e) => setManSku(e.target.value)}
                  placeholder="مثال: PH-2026-0041"
                  className="code-id w-full rounded-xl border border-teal-900/15 bg-white/85 px-3 py-2 text-slate-900 outline-none focus:border-teal-500 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={manBusy}
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-l from-teal-600 to-sky-600 px-5 py-2.5 text-xs font-bold text-white shadow-md shadow-teal-600/25 transition hover:opacity-95 disabled:opacity-50"
            >
              <Barcode className="h-4 w-4" />
              {manBusy ? "جاري التكويد والتسجيل..." : "تكويد وإضافة للمخزون الآن"}
            </button>
          </form>

          {/* Live Barcode Label Preview */}
          <div className="panel-surface flex flex-col justify-between space-y-4 rounded-3xl p-5 lg:col-span-5">
            <div>
              <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                معاينة ملصق الباركود الصيدلي
              </h3>
              <p className="text-[11px] text-slate-500 dark:text-slate-400">
                يظهر فوراً بعد التكويد أو للمعاينة المباشرة قبل الطباعة
              </p>
            </div>

            <div id="printable-rx-label">
              <PharmacyBarcodeLabel
                sku={generatedLabel?.sku || manSku.trim().toUpperCase() || "PH-PREVIEW-001"}
                medicineName={generatedLabel?.medicine_name || manMed}
                batchCode={generatedLabel?.batch_code || manBatch}
                expiryDate={generatedLabel?.expiry_date || manExpiry}
              />
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2 border-t border-teal-900/10 pt-3 text-xs dark:border-slate-800">
              <span className="text-slate-500 dark:text-slate-400">
                {generatedLabel
                  ? `تم تسجيل ${generatedLabel.quantity} عبوة (${generatedLabel.decision})`
                  : "معاينة حية لملصق الصيدلية"}
              </span>
              <button
                type="button"
                onClick={() => window.print()}
                className="inline-flex items-center gap-1.5 rounded-xl border border-teal-600/35 bg-teal-500/12 px-3.5 py-2 font-bold text-teal-800 hover:bg-teal-500/20 dark:text-teal-200"
              >
                <Printer className="h-4 w-4" />
                طباعة الملصق
              </button>
            </div>
          </div>
        </div>
      ) : subTab === "suppliers" ? (
        <div className="grid gap-5 lg:grid-cols-12">
          <section className="panel-surface rounded-3xl p-5 lg:col-span-5">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900 dark:text-white">
                <Building2 className="h-4 w-4 text-teal-600" />
                تقييم جودة المخازن والموردين
              </h2>
              <button
                type="button"
                onClick={() => downloadReport("/api/v1/pharmacy/return-note.pdf", "pharmasort_return_note.pdf")}
                className="inline-flex items-center gap-1 rounded-lg border border-rose-500/40 bg-rose-500/10 px-2.5 py-1 text-[11px] font-bold text-rose-700 hover:bg-rose-500/20 dark:text-rose-300"
              >
                <FileDown className="h-3.5 w-3.5" />
                إذن مرتجع PDF
              </button>
            </div>
            <div className="space-y-3 text-xs">
              {data.supplier_stats.map((sp) => {
                const rate = sp.total_boxes ? ((sp.valid_boxes / sp.total_boxes) * 100).toFixed(1) : "0.0";
                return (
                  <div key={sp.supplier_name} className="panel-subtle rounded-xl p-3.5">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-slate-900 dark:text-white">{sp.supplier_name}</span>
                      <span className="num-tabular font-bold text-emerald-700 dark:text-emerald-400">
                        {rate}% سليم
                      </span>
                    </div>
                    <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
                      <div className="h-full rounded-full bg-emerald-500" style={{ width: `${rate}%` }} />
                    </div>
                    <div className="mt-2 flex items-center justify-between text-[11px] text-slate-500 dark:text-slate-400">
                      <span>
                        إجمالي: <span className="num-tabular">{sp.total_boxes}</span> • منتهي:{" "}
                        <span className="num-tabular text-rose-500">{sp.expired_boxes}</span>
                      </span>
                      <button
                        type="button"
                        onClick={() =>
                          downloadReport(
                            `/api/v1/pharmacy/return-note.pdf?supplier=${encodeURIComponent(sp.supplier_name)}`,
                            `return_${sp.supplier_name}.pdf`,
                          )
                        }
                        className="font-semibold text-teal-700 hover:underline dark:text-teal-400"
                      >
                        طباعة المرتجع
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          </section>

          <section className="panel-surface overflow-hidden rounded-3xl lg:col-span-7">
            <div className="border-b border-teal-900/10 px-5 py-3.5 dark:border-slate-800">
              <h2 className="text-sm font-bold text-slate-900 dark:text-white">
                كشف المرتجعات والحجر حسب التشغيلة والمورد
              </h2>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-right text-xs">
                <thead className="border-b border-teal-900/10 bg-teal-500/[0.04] text-slate-500 dark:border-slate-800 dark:bg-slate-950/60 dark:text-slate-400">
                  <tr>
                    <th className="px-4 py-3">الدواء والمادة الفعالة</th>
                    <th className="px-4 py-3">التشغيلة والانتهاء</th>
                    <th className="px-4 py-3">المورد</th>
                    <th className="px-4 py-3">الحالة</th>
                    <th className="px-4 py-3">العدد</th>
                    <th className="px-4 py-3">حذف</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-teal-900/10 dark:divide-slate-800/70">
                  {data.quarantined_returns.map((q, i) => (
                    <tr key={`${q.batch_code}-${i}`}>
                      <td className="px-4 py-3">
                        <p className="font-bold text-slate-900 dark:text-white">{q.medicine_name}</p>
                        <p className="text-[11px] font-semibold text-rose-700 dark:text-rose-300">
                          {q.generic_name || "—"} {q.dosage_form ? `• ${q.dosage_form}` : ""}
                        </p>
                        <p className="text-[10px] text-slate-500">{q.manufacturer || "—"}</p>
                      </td>
                      <td className="px-4 py-3">
                        <p className="code-id text-slate-700 dark:text-slate-200">{q.batch_code || "—"}</p>
                        <p className="num-tabular text-[11px] font-bold text-rose-600 dark:text-rose-400">
                          {q.parsed_expiry_date || "غير مقروء"}
                        </p>
                      </td>
                      <td className="px-4 py-3 text-slate-600 dark:text-slate-300">{q.supplier_name}</td>
                      <td className="px-4 py-3"><DecisionBadge decision={q.decision} /></td>
                      <td className="num-tabular px-4 py-3 font-bold text-rose-600 dark:text-rose-400">{q.box_count}</td>
                      <td className="px-4 py-3">
                        <button
                          type="button"
                          title="حذف من المرتجع"
                          onClick={() => handleDeleteStock(q.medicine_name, "returns", q.batch_code)}
                          className="rounded-lg border border-rose-500/35 p-1.5 text-rose-600 hover:bg-rose-500/15 dark:text-rose-400"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      ) : (
        <section className="panel-surface space-y-4 rounded-3xl p-5">
          <div>
            <h2 className="text-sm font-bold text-slate-900 dark:text-white">
              منشورات السحب الدوائي (تُوقف وتُعزل تلقائياً عند الفرز)
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              أي علبة تحمل رقم تشغيلة مسجل هنا يتم توجيهها فوراً لمسار اليمين بتحذير أحمر حتى لو تاريخ صلاحيتها سليم.
            </p>
          </div>

          <form onSubmit={addRecall} className="panel-subtle grid gap-2.5 rounded-xl p-3.5 text-xs sm:grid-cols-5">
            <input
              type="text"
              placeholder="رقم التشغيلة (EG-2025-RECALL1)"
              value={batchCode}
              onChange={(e) => setBatchCode(e.target.value)}
              className="code-id rounded-xl border border-teal-900/15 bg-white px-3 py-2 text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
              required
            />
            <input
              type="text"
              placeholder="اسم الدواء"
              value={medName}
              onChange={(e) => setMedName(e.target.value)}
              className="rounded-xl border border-teal-900/15 bg-white px-3 py-2 text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
              required
            />
            <input
              type="text"
              placeholder="سبب السحب"
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              className="rounded-xl border border-teal-900/15 bg-white px-3 py-2 text-slate-900 sm:col-span-2 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
              required
            />
            <button
              type="submit"
              className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-rose-600 px-3 py-2 font-bold text-white hover:bg-rose-500"
            >
              <Plus className="h-4 w-4" />
              إدراج منشور سحب
            </button>
          </form>

          <div className="grid gap-3 sm:grid-cols-2">
            {data.recalls.map((rc) => (
              <div
                key={rc.id}
                className="flex items-start justify-between gap-3 rounded-xl border border-rose-500/35 bg-rose-500/10 p-3.5 text-xs"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="code-id rounded bg-rose-600 px-2 py-0.5 font-bold text-white">
                      {rc.batch_code}
                    </span>
                    <strong className="text-slate-900 dark:text-white">{rc.medicine_name}</strong>
                  </div>
                  <p className="mt-1.5 text-rose-800 dark:text-rose-200">{rc.reason}</p>
                  <p className="mt-1 text-[11px] text-slate-500 dark:text-slate-400">الجهة: {rc.issued_by}</p>
                </div>
                <button
                  type="button"
                  onClick={() => removeRecall(rc.id)}
                  aria-label="حذف منشور السحب"
                  className="rounded-lg p-1.5 text-rose-500 hover:bg-rose-500/20"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Edit Medicine / Stock Item Modal */}
      {editingItem && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-md"
          role="dialog"
          aria-modal="true"
          aria-label="تعديل بيانات المنتج"
          onClick={() => setEditingItem(null)}
        >
          <form
            onSubmit={handleEditStockSubmit}
            onClick={(e) => e.stopPropagation()}
            className="panel-surface animate-card-pop w-full max-w-lg space-y-4 rounded-3xl p-6 text-xs"
          >
            <div className="flex items-center justify-between border-b border-slate-200/80 pb-3 dark:border-slate-800">
              <div>
                <h3 className="text-base font-extrabold text-slate-900 dark:text-white">
                  تعديل بيانات الصنف: {editingItem.currentName}
                </h3>
                <p className="text-[11px] text-slate-500 dark:text-slate-400">
                  تحديث الاسم، المادة الفعالة، الشركة، الصلاحية، التشغيلة، أو تعديل الكمية
                </p>
              </div>
              <button
                type="button"
                onClick={() => setEditingItem(null)}
                aria-label="إغلاق"
                className="rounded-xl p-1.5 text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label className="mb-1 block font-semibold text-slate-600 dark:text-slate-300">الاسم التجاري</label>
                <input
                  type="text"
                  value={editingItem.medicineName}
                  onChange={(e) => setEditingItem({ ...editingItem, medicineName: e.target.value })}
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900 outline-none focus:border-blue-500 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                  required
                />
              </div>
              <div>
                <label className="mb-1 block font-semibold text-slate-600 dark:text-slate-300">المادة الفعالة</label>
                <input
                  type="text"
                  value={editingItem.genericName}
                  onChange={(e) => setEditingItem({ ...editingItem, genericName: e.target.value })}
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900 outline-none focus:border-blue-500 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                />
              </div>
              <div>
                <label className="mb-1 block font-semibold text-slate-600 dark:text-slate-300">الشركة المصنعة</label>
                <input
                  type="text"
                  value={editingItem.manufacturer}
                  onChange={(e) => setEditingItem({ ...editingItem, manufacturer: e.target.value })}
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900 outline-none focus:border-blue-500 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                />
              </div>
              <div>
                <label className="mb-1 block font-semibold text-slate-600 dark:text-slate-300">الشكل الصيدلي (النوع)</label>
                <input
                  type="text"
                  value={editingItem.dosageForm}
                  onChange={(e) => setEditingItem({ ...editingItem, dosageForm: e.target.value })}
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900 outline-none focus:border-blue-500 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                />
              </div>
              <div>
                <label className="mb-1 block font-semibold text-slate-600 dark:text-slate-300">رقم التشغيلة (Batch)</label>
                <input
                  type="text"
                  value={editingItem.batchCode}
                  onChange={(e) => setEditingItem({ ...editingItem, batchCode: e.target.value })}
                  className="code-id w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900 outline-none focus:border-blue-500 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                />
              </div>
              <div>
                <label className="mb-1 block font-semibold text-slate-600 dark:text-slate-300">تاريخ الانتهاء</label>
                <input
                  type="date"
                  value={editingItem.expiryDate}
                  onChange={(e) => setEditingItem({ ...editingItem, expiryDate: e.target.value })}
                  className="num-tabular w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900 outline-none focus:border-blue-500 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                />
              </div>
              <div>
                <label className="mb-1 block font-semibold text-slate-600 dark:text-slate-300">المخزن / المورد</label>
                <input
                  type="text"
                  value={editingItem.supplierName}
                  onChange={(e) => setEditingItem({ ...editingItem, supplierName: e.target.value })}
                  className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900 outline-none focus:border-blue-500 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                />
              </div>
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="mb-1 block font-semibold text-slate-600 dark:text-slate-300">الكمية (1-500)</label>
                  <input
                    type="number"
                    min={1}
                    max={500}
                    value={editingItem.quantity}
                    onChange={(e) =>
                      setEditingItem({ ...editingItem, quantity: Math.max(1, Number(e.target.value) || 1) })
                    }
                    className="num-tabular w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900 outline-none focus:border-blue-500 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                    required
                  />
                </div>
                <div>
                  <label className="mb-1 block font-semibold text-slate-600 dark:text-slate-300">الحفظ</label>
                  <input
                    type="text"
                    value={editingItem.storageTemp}
                    onChange={(e) => setEditingItem({ ...editingItem, storageTemp: e.target.value })}
                    className="code-id w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-slate-900 outline-none focus:border-blue-500 dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                  />
                </div>
              </div>
            </div>

            <div className="flex items-center justify-end gap-2 border-t border-slate-200/80 pt-3 dark:border-slate-800">
              <button
                type="button"
                onClick={() => setEditingItem(null)}
                className="rounded-xl border border-slate-300 px-4 py-2 font-bold text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300"
              >
                إلغاء
              </button>
              <button
                type="submit"
                disabled={editBusy}
                className="rounded-xl bg-gradient-to-l from-blue-700 via-blue-600 to-sky-600 px-5 py-2 font-bold text-white shadow-md shadow-blue-600/20 hover:opacity-95 disabled:opacity-50"
              >
                {editBusy ? "جاري الحفظ..." : "حفظ التعديلات"}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
