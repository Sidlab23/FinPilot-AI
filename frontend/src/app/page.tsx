"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { MonthlySummary, CategoryBreakdown } from "@/types";
import MoneyAnimation from "@/components/MoneyAnimation";
import StatCard from "@/components/StatCard";
import LoadingSpinner from "@/components/LoadingSpinner";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell,
} from "recharts";

const MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
const COLORS = ["#22c55e","#16a34a","#4ade80","#86efac","#f59e0b","#3b82f6","#8b5cf6","#ec4899"];

function fmt(n: number) {
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 }).format(n);
}

export default function DashboardPage() {
  const today = new Date();
  const [month, setMonth] = useState(today.getMonth() + 1);
  const [year,  setYear]  = useState(today.getFullYear());
  const [summary,   setSummary]   = useState<MonthlySummary | null>(null);
  const [breakdown, setBreakdown] = useState<CategoryBreakdown[]>([]);
  const [ollamaOk,  setOllamaOk]  = useState<boolean | null>(null);
  const [loading,   setLoading]   = useState(true);

  useEffect(() => {
    api.health().then((h) => setOllamaOk(h.ollama === "reachable")).catch(() => setOllamaOk(false));
  }, []);

  useEffect(() => {
    setLoading(true);
    Promise.all([
      api.monthlySummary(month, year),
      api.categoryBreakdown(month, year),
    ])
      .then(([s, b]) => { setSummary(s); setBreakdown(b); })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [month, year]);

  return (
    <div className="max-w-6xl mx-auto px-4 py-8 space-y-10">
      {/* Hero */}
      <section className="relative rounded-3xl overflow-hidden bg-gradient-to-br from-brand-900 via-brand-800 to-slate-900 dark:from-brand-950 dark:via-slate-900 dark:to-black p-8">
        <MoneyAnimation />
        <div className="relative z-10 mt-2">
          <div className="flex items-center gap-2 mb-2">
            {ollamaOk === null ? null : (
              <span className={`w-2 h-2 rounded-full ${ollamaOk ? "bg-brand-400 animate-pulse" : "bg-red-400"}`}/>
            )}
            <span className="text-brand-300 text-sm font-medium">
              {ollamaOk === null ? "Checking Ollama..." : ollamaOk ? "Ollama connected" : "Ollama offline"}
            </span>
          </div>
          <h1 className="text-4xl md:text-5xl font-black text-white leading-tight">
            Your <span className="gradient-text">Financial</span> Copilot
          </h1>
          <p className="text-brand-200 mt-2 text-lg max-w-xl">
            Local-first AI finance tracking — powered by Ollama. No data leaves your machine.
          </p>
        </div>
      </section>

      {/* Month selector */}
      <div className="flex items-center gap-3">
        <label className="text-sm text-[var(--muted)] font-medium">Viewing:</label>
        <select
          value={month}
          onChange={(e) => setMonth(Number(e.target.value))}
          className="input w-auto"
        >
          {MONTHS.map((m, i) => <option key={m} value={i+1}>{m}</option>)}
        </select>
        <select
          value={year}
          onChange={(e) => setYear(Number(e.target.value))}
          className="input w-auto"
        >
          {[2024, 2025, 2026].map((y) => <option key={y} value={y}>{y}</option>)}
        </select>
        {loading && <LoadingSpinner size={16}/>}
      </div>

      {/* Stat cards */}
      {summary && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <StatCard label="Total Income"    value={fmt(summary.total_income)}    color="green" icon={<IncomeIcon/>}/>
          <StatCard label="Total Expenses"  value={fmt(summary.total_expenses)}  color="red"   icon={<ExpenseIcon/>}/>
          <StatCard
            label="Net Savings"
            value={fmt(summary.net)}
            color={summary.net >= 0 ? "green" : "red"}
            sub={summary.net >= 0 ? "You saved money this month" : "Spent more than earned"}
            icon={<NetIcon/>}
          />
          <StatCard label="Transactions"    value={String(summary.transaction_count)} color="blue" icon={<CountIcon/>}/>
        </div>
      )}

      {/* Category chart */}
      {breakdown.length > 0 && (
        <div className="card">
          <h2 className="text-lg font-bold mb-6">Spending by Category</h2>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={breakdown} barSize={32} margin={{ top: 4, right: 8, left: 8, bottom: 4 }}>
              <XAxis
                dataKey="category"
                tick={{ fontSize: 11, fill: "var(--muted)" }}
                tickLine={false}
                axisLine={false}
                interval={0}
                angle={-30}
                textAnchor="end"
                height={60}
              />
              <YAxis
                tick={{ fontSize: 11, fill: "var(--muted)" }}
                tickLine={false}
                axisLine={false}
                tickFormatter={(v) => `$${v}`}
              />
              <Tooltip
                formatter={(v: number) => [fmt(v), "Spent"]}
                contentStyle={{
                  background: "var(--surface)",
                  border: "1px solid var(--border)",
                  borderRadius: "12px",
                  fontSize: "13px",
                }}
              />
              <Bar dataKey="total" radius={[6, 6, 0, 0]}>
                {breakdown.map((_, i) => (
                  <Cell key={i} fill={COLORS[i % COLORS.length]} fillOpacity={0.85}/>
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Top categories list */}
      {breakdown.length > 0 && (
        <div className="card">
          <h2 className="text-lg font-bold mb-4">Category Breakdown</h2>
          <div className="space-y-3">
            {breakdown.map((cat, i) => (
              <div key={cat.category}>
                <div className="flex justify-between text-sm mb-1">
                  <span className="font-medium">{cat.category}</span>
                  <span className="text-[var(--muted)]">{fmt(cat.total)} · {cat.percent_of_spend}%</span>
                </div>
                <div className="h-2 bg-[var(--bg)] rounded-full overflow-hidden">
                  <div
                    className="h-full rounded-full transition-all duration-700"
                    style={{ width: `${cat.percent_of_spend}%`, background: COLORS[i % COLORS.length] }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {!loading && !summary && (
        <div className="card text-center py-16 text-[var(--muted)]">
          <p className="text-4xl mb-3">📊</p>
          <p className="font-medium">No data for {MONTHS[month-1]} {year}</p>
          <p className="text-sm mt-1">Run <code className="text-brand-500">python scripts/seed_data.py</code> to add sample data, or add transactions manually.</p>
        </div>
      )}
    </div>
  );
}

const IncomeIcon  = () => <svg width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24"><polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/></svg>;
const ExpenseIcon = () => <svg width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24"><polyline points="23 18 13.5 8.5 8.5 13.5 1 6"/><polyline points="17 18 23 18 23 12"/></svg>;
const NetIcon     = () => <svg width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="16"/><line x1="8" y1="12" x2="16" y2="12"/></svg>;
const CountIcon   = () => <svg width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24"><path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 01-2 2H5a2 2 0 01-2-2V5a2 2 0 012-2h11"/></svg>;
