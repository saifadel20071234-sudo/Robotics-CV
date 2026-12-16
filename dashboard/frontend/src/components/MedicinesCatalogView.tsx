import React, { useEffect, useState } from "react";
import { Pill, Plus } from "lucide-react";
import { apiRequest } from "../lib/api";
import type { Medicine } from "../types";

export function MedicinesCatalogView() {
  const [medicines, setMedicines] = useState<Medicine[]>([]);
  const [newTrade, setNewTrade] = useState("");
  const [newGeneric, setNewGeneric] = useState("");
  const [newAliases, setNewAliases] = useState("");
  const [newPrint, setNewPrint] = useState<"inkjet" | "debossed" | "laser">("inkjet");
  const [editingId, setEditingId] = useState<number | null>(null);
  const [aliasesDraft, setAliasesDraft] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  const loadMedicines = async () => {
    try {
      const list = await apiRequest<Medicine[]>("/api/v1/medicines");
      setMedicines(list);
    } catch (error) {
      setErr(error instanceof Error ? error.message : "تعذر تحميل كتالوج الأدوية");
    }
  };

  useEffect(() => {
    loadMedicines();
  }, []);

  const addMedicine = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr(null);
    setMsg(null);
    if (!newTrade.trim() || !newGeneric.trim()) return;
    try {
      await apiRequest("/api/v1/medicines", {
        method: "POST",
        body: JSON.stringify({
          trade_name: newTrade.trim(),
          generic_name: newGeneric.trim(),
          aliases: newAliases.split(",").map((s) => s.trim()).filter(Boolean),
          manufacturer: "Pharma Egypt",
          dosage_form: "Tablets",
          print_type: newPrint,
        }),
      });
      setMsg(`تمت إضافة ${newTrade.trim()} إلى كتالوج الأدوية.`);
      setNewTrade("");
      setNewGeneric("");
      setNewAliases("");
      await loadMedicines();
    } catch (error) {
      setErr(error instanceof Error ? error.message : "تعذر إضافة الدواء");
    }
  };

  const saveAliases = async (medId: number) => {
    setErr(null);
    setMsg(null);
    try {
      await apiRequest(`/api/v1/medicines/${medId}/aliases`, {
        method: "PATCH",
        body: JSON.stringify({
          aliases: aliasesDraft.split(",").map((s) => s.trim()).filter(Boolean),
        }),
      });
      setEditingId(null);
      setMsg("تم تحديث الأسماء البديلة بنجاح.");
      await loadMedicines();
    } catch (error) {
      setErr(error instanceof Error ? error.message : "تعذر تحديث الأسماء البديلة");
    }
  };

  return (
    <div className="animate-fade-up space-y-5">
      <div className="panel-surface rounded-3xl p-4 sm:p-5">
        <div className="flex items-center gap-2.5">
          <Pill className="h-5 w-5 text-teal-600 dark:text-teal-400" />
          <div>
            <h1 className="text-lg font-bold text-slate-900 dark:text-white">
              كتالوج الأدوية والأسماء البديلة للمطابقة
            </h1>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              إدارة أسماء الأدوية التجارية والبدائل العربية والإنجليزية التي يطابقها النظام تلقائياً
            </p>
          </div>
        </div>
      </div>

      {msg && (
        <div className="rounded-2xl border border-emerald-500/40 bg-emerald-500/12 px-4 py-2.5 text-xs text-emerald-800 dark:text-emerald-200">
          {msg}
        </div>
      )}
      {err && (
        <div className="rounded-2xl border border-rose-500/40 bg-rose-500/12 px-4 py-2.5 text-xs text-rose-700 dark:text-rose-200">
          {err}
        </div>
      )}

      <section className="panel-surface rounded-3xl p-5">
        <form
          onSubmit={addMedicine}
          className="panel-subtle mb-5 grid gap-2.5 rounded-2xl p-3.5 text-xs sm:grid-cols-6"
        >
          <input
            type="text"
            placeholder="الاسم التجاري (مثل Panadol)"
            value={newTrade}
            onChange={(e) => setNewTrade(e.target.value)}
            className="rounded-xl border border-teal-900/15 bg-white px-3 py-2 text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
            required
          />
          <input
            type="text"
            placeholder="المادة الفعالة"
            value={newGeneric}
            onChange={(e) => setNewGeneric(e.target.value)}
            className="rounded-xl border border-teal-900/15 bg-white px-3 py-2 text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
            required
          />
          <input
            type="text"
            placeholder="الأسماء البديلة (افصل بفاصلة)"
            value={newAliases}
            onChange={(e) => setNewAliases(e.target.value)}
            className="rounded-xl border border-teal-900/15 bg-white px-3 py-2 text-slate-900 sm:col-span-2 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
          />
          <select
            value={newPrint}
            onChange={(e) => setNewPrint(e.target.value as "inkjet" | "debossed" | "laser")}
            className="rounded-xl border border-teal-900/15 bg-white px-3 py-2 text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
          >
            <option value="inkjet">inkjet</option>
            <option value="debossed">debossed</option>
            <option value="laser">laser</option>
          </select>
          <button
            type="submit"
            className="inline-flex items-center justify-center gap-1 rounded-xl bg-teal-600 px-3 py-2 font-bold text-white hover:bg-teal-500"
          >
            <Plus className="h-4 w-4" />
            إضافة دواء
          </button>
        </form>

        <div className="overflow-x-auto">
          <table className="w-full text-right text-xs">
            <thead className="border-b border-teal-900/10 text-slate-500 dark:border-slate-800 dark:text-slate-400">
              <tr>
                <th className="py-2.5">الدواء</th>
                <th className="py-2.5">الطباعة</th>
                <th className="py-2.5">الأسماء البديلة</th>
                <th className="py-2.5">إجمالي الفحص</th>
                <th className="py-2.5">تعديل</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-teal-900/10 dark:divide-slate-800/70">
              {medicines.map((m) => (
                <tr key={m.id}>
                  <td className="py-3">
                    <p className="font-bold text-slate-900 dark:text-white">{m.trade_name}</p>
                    <p className="text-[11px] text-slate-500 dark:text-slate-400">{m.generic_name}</p>
                  </td>
                  <td className="py-3 font-semibold text-slate-700 dark:text-slate-300">{m.print_type}</td>
                  <td className="py-3">
                    {editingId === m.id ? (
                      <div className="flex gap-1.5">
                        <input
                          type="text"
                          value={aliasesDraft}
                          onChange={(e) => setAliasesDraft(e.target.value)}
                          className="w-full rounded-lg border border-teal-500 bg-white px-2.5 py-1 text-slate-900 dark:bg-slate-950 dark:text-white"
                        />
                        <button
                          type="button"
                          onClick={() => saveAliases(m.id)}
                          className="rounded-lg bg-teal-600 px-3 py-1 font-bold text-white"
                        >
                          حفظ
                        </button>
                      </div>
                    ) : (
                      <div className="flex flex-wrap gap-1.5">
                        {m.aliases.map((al) => (
                          <span
                            key={al}
                            className="rounded-lg border border-teal-900/15 bg-white/80 px-2 py-0.5 text-[11px] text-slate-700 dark:border-slate-700/80 dark:bg-slate-950 dark:text-slate-300"
                          >
                            {al}
                          </span>
                        ))}
                      </div>
                    )}
                  </td>
                  <td className="num-tabular py-3 text-slate-700 dark:text-slate-300">{m.total_scanned}</td>
                  <td className="py-3">
                    <button
                      type="button"
                      onClick={() => {
                        setEditingId(m.id);
                        setAliasesDraft(m.aliases.join(", "));
                      }}
                      className="font-semibold text-teal-700 hover:underline dark:text-teal-400"
                    >
                      تعديل البدائل
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
