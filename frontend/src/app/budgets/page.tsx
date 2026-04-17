"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { BudgetStatus, Budget } from "@/types";
import LoadingSpinner from "@/components/LoadingSpinner";
import clsx from "clsx";

function fmt(n: number) {
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" }).format(n);
}

const STATUS_CONFIG = {
  ok:       { label: "On Track",  color: "text-brand-500", bg: "bg-brand-500", badge: "badge-ok" },
  warning:  { label: "Warning",   color: "text-amber-500", bg: "bg-amber-500", badge: "badge-warning" },
  exceeded: { label: "Exceeded",  color: "text-red-500",   bg: "bg-red-500",   badge: "badge-exceeded" },
};

const MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];

export default function BudgetsPage() {
  const today = new Date();
  const [month, setMonth] = useState(today.getMonth() + 1);
  const [year,  setYear]  = useState(today.getFullYear());
  const [statuses,  setStatuses]  = useState<BudgetStatus[]>([]);
  const [budgets,   setBudgets]   = useState<Budget[]>([]);
  const [loading,   setLoading]   = useState(true);
  const [showForm,  setShowForm]  = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [form, setForm] = useState({
    category: "", monthly_limit: "", month: String(today.getMonth() + 1), year: String(today.getFullYear()),
  });

  const load = () => {
    setLoading(true);
    Promise.all([
      api.checkBudgets(month, year),
      api.listBudgets(month, year),
    ])
      .then(([s, b]) => { setStatuses(s); setBudgets(b); })
      .catch(console.error)
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); }, [month, year]);

  const handleCreate = async () => {
    if (!form.category || !form.monthly_limit) return;
    setSubmitting(true);
    try {
      await api.createBudget({
        category: form.category,
        monthly_limit: parseFloat(form.monthly_limit),
        month: parseInt(form.month),
        year: parseInt(form.year),
      });
      setShowForm(false);
      setForm({ category:"", monthly_limit:"", month:String(month), year:String(year) });
      load();
    } catch (e: any) { alert(e.message); }
    finally { setSubmitting(false); }
  };

  const totalBudget  = statuses.reduce((s, b) => s + b.monthly_limit, 0);
  const totalSpent   = statuses.reduce((s, b) => s + b.spent, 0);
  const overallPct   = totalBudget > 0 ? (totalSpent / totalBudget) * 100 : 0;

  return (
    <div className="max-w-4xl mx-auto px-4 py-8 space-y-6">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold">Budgets</h1>
          <p className="text-[var(--muted)] text-sm mt-0.5">Track spending against your limits</p>
        </div>
        <button className="btn-primary" onClick={() => setShowForm(!showForm)}>
          {showForm ? "Cancel" : "+ New Budget"}
        </button>
      </div>

      {/* Month selector */}
      <div className="flex items-center gap-3">
        <select className="input w-auto" value={month} onChange={(e) => setMonth(Number(e.target.value))}>
          {MONTHS.map((m, i) => <option key={m} value={i+1}>{m}</option>)}
        </select>
        <select className="input w-auto" value={year} onChange={(e) => setYear(Number(e.target.value))}>
          {[2024,2025,2026].map((y) => <option key={y} value={y}>{y}</option>)}
        </select>
        {loading && <LoadingSpinner size={16}/>}
      </div>

      {/* Overall summary bar */}
      {statuses.length > 0 && (
        <div className="card">
          <div className="flex justify-between items-baseline mb-3">
            <h2 className="font-semibold">Overall Budget</h2>
            <span className="text-sm text-[var(--muted)]">{fmt(totalSpent)} of {fmt(totalBudget)}</span>
          </div>
          <div className="h-3 bg-[var(--bg)] rounded-full overflow-hidden">
            <div
              className={clsx("h-full rounded-full transition-all duration-700",
                overallPct >= 100 ? "bg-red-500" : overallPct >= 80 ? "bg-amber-500" : "bg-brand-500"
              )}
              style={{ width: `${Math.min(overallPct, 100)}%` }}
            />
          </div>
          <p className="text-xs text-[var(--muted)] mt-2">{overallPct.toFixed(1)}% of total budget used</p>
        </div>
      )}

      {/* New budget form */}
      {showForm && (
        <div className="card animate-slide-in-up space-y-4">
          <h2 className="font-semibold">Create Budget</h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <div className="col-span-2">
              <label className="text-xs text-[var(--muted)] mb-1 block">Category *</label>
              <input className="input" placeholder="Food & Dining" value={form.category}
                onChange={(e) => setForm({...form,category:e.target.value})}/>
            </div>
            <div>
              <label className="text-xs text-[var(--muted)] mb-1 block">Monthly Limit *</label>
              <input className="input" type="number" placeholder="500" value={form.monthly_limit}
                onChange={(e) => setForm({...form,monthly_limit:e.target.value})}/>
            </div>
            <div>
              <label className="text-xs text-[var(--muted)] mb-1 block">Month</label>
              <select className="input" value={form.month} onChange={(e) => setForm({...form,month:e.target.value})}>
                {MONTHS.map((m,i) => <option key={m} value={i+1}>{m}</option>)}
              </select>
            </div>
          </div>
          <button className="btn-primary" onClick={handleCreate} disabled={submitting || !form.category || !form.monthly_limit}>
            {submitting ? <LoadingSpinner size={16}/> : "Save Budget"}
          </button>
        </div>
      )}

      {/* Budget cards */}
      {loading ? (
        <div className="flex items-center justify-center py-16 gap-3 text-[var(--muted)]">
          <LoadingSpinner/> Loading budgets...
        </div>
      ) : statuses.length === 0 ? (
        <div className="card text-center py-16 text-[var(--muted)]">
          <p className="text-4xl mb-2">📋</p>
          <p className="font-medium">No budgets for {MONTHS[month-1]} {year}</p>
          <p className="text-sm mt-1">Create a budget above or run the seed script.</p>
        </div>
      ) : (
        <div className="grid md:grid-cols-2 gap-4">
          {statuses.map((b) => {
            const cfg = STATUS_CONFIG[b.status];
            const pct = Math.min(b.percent_used, 100);
            return (
              <div key={b.category} className="card card-hover">
                <div className="flex items-start justify-between mb-4">
                  <div>
                    <h3 className="font-semibold">{b.category}</h3>
                    <p className="text-xs text-[var(--muted)] mt-0.5">Limit: {fmt(b.monthly_limit)}</p>
                  </div>
                  <span className={clsx("text-xs font-semibold px-2.5 py-1 rounded-full", cfg.badge)}>
                    {cfg.label}
                  </span>
                </div>

                {/* Progress bar */}
                <div className="h-2.5 bg-[var(--bg)] rounded-full overflow-hidden mb-3">
                  <div
                    className={clsx("h-full rounded-full transition-all duration-700", cfg.bg)}
                    style={{ width: `${pct}%` }}
                  />
                </div>

                <div className="flex justify-between text-sm">
                  <span className="text-[var(--muted)]">Spent: <span className={clsx("font-bold", cfg.color)}>{fmt(b.spent)}</span></span>
                  <span className="text-[var(--muted)]">Left: <span className="font-bold text-[var(--text)]">{fmt(Math.max(b.remaining, 0))}</span></span>
                </div>
                <p className="text-xs text-[var(--muted)] mt-1 text-right">{b.percent_used.toFixed(1)}% used</p>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
