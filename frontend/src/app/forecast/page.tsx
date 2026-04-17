"use client";
import { useState } from "react";
import { api } from "@/lib/api";
import type { ForecastResult } from "@/types";
import LoadingSpinner from "@/components/LoadingSpinner";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  ReferenceLine, CartesianGrid, Cell,
} from "recharts";

const MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];

function fmt(n: number) {
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 }).format(n);
}

export default function ForecastPage() {
  const [results, setResults] = useState<ForecastResult[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error,   setError]   = useState<string | null>(null);

  const run = async () => {
    setLoading(true);
    setError(null);
    try {
      setResults(await api.forecast());
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const chartData = results?.map((r) => ({
    name: `${MONTHS[r.month - 1]} ${r.year}`,
    predicted: r.predicted_spend,
  })) ?? [];

  const method = results?.[0]?.method ?? "none";
  const methodLabel = {
    weighted_moving_average: "Weighted Moving Average",
    xgboost_lag3: "XGBoost (lag-3 features)",
    none: "No data",
  }[method] ?? method;

  return (
    <div className="max-w-4xl mx-auto px-4 py-8 space-y-6">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold">Spending Forecast</h1>
          <p className="text-[var(--muted)] text-sm mt-0.5">Predict future monthly expenses from historical data</p>
        </div>
        <button className="btn-primary" onClick={run} disabled={loading}>
          {loading ? <span className="flex items-center gap-2"><LoadingSpinner size={16}/>Running...</span> : "Generate Forecast"}
        </button>
      </div>

      {/* Method info */}
      <div className="card bg-blue-50/50 dark:bg-blue-900/10 border-blue-200 dark:border-blue-900/30">
        <div className="flex gap-3">
          <span className="text-2xl">📈</span>
          <div className="text-sm">
            <p className="font-semibold text-blue-700 dark:text-blue-300 mb-1">Forecast Strategy</p>
            <p className="text-[var(--muted)]">
              Uses <strong>XGBoost with lag-3 features</strong> when ≥ 4 months of data exist.
              Falls back to <strong>Weighted Moving Average</strong> for sparse data.
              Method used is always returned in the response — no hidden magic.
            </p>
          </div>
        </div>
      </div>

      {error && (
        <div className="card border-red-300 bg-red-50/50 dark:bg-red-900/10 text-red-600 text-sm">{error}</div>
      )}

      {results !== null && (
        <div className="space-y-6">
          {/* Method badge */}
          <div className="flex items-center gap-3">
            <span className="text-sm text-[var(--muted)]">Model used:</span>
            <span className="bg-brand-100 dark:bg-brand-900/30 text-brand-700 dark:text-brand-300 text-xs font-semibold px-3 py-1 rounded-full">
              {methodLabel}
            </span>
          </div>

          {/* Chart */}
          {chartData.length > 0 && (
            <div className="card">
              <h2 className="font-semibold mb-6">Predicted Monthly Spend</h2>
              <ResponsiveContainer width="100%" height={260}>
                <BarChart data={chartData} barSize={40}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false}/>
                  <XAxis dataKey="name" tick={{ fontSize: 12, fill: "var(--muted)" }} tickLine={false} axisLine={false}/>
                  <YAxis tick={{ fontSize: 12, fill: "var(--muted)" }} tickLine={false} axisLine={false} tickFormatter={(v) => `$${v}`}/>
                  <Tooltip
                    formatter={(v: number) => [fmt(v), "Predicted"]}
                    contentStyle={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "12px", fontSize: "13px" }}
                  />
                  <Bar dataKey="predicted" radius={[8,8,0,0]}>
                    {chartData.map((_, i) => (
                      <Cell key={i} fill="#22c55e" fillOpacity={0.7 + i * 0.1}/>
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}

          {/* Forecast cards */}
          <div className="grid md:grid-cols-3 gap-4">
            {results.map((r) => (
              <div key={`${r.year}-${r.month}`} className="card card-hover animate-slide-in-up">
                <p className="text-sm text-[var(--muted)] font-medium mb-1">
                  {MONTHS[r.month - 1]} {r.year}
                </p>
                <p className="text-3xl font-bold text-brand-500 tabular-nums mb-3">{fmt(r.predicted_spend)}</p>
                <p className="text-xs text-[var(--muted)] leading-relaxed">{r.confidence_note}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {results === null && !loading && (
        <div className="card text-center py-20 text-[var(--muted)]">
          <div className="text-5xl mb-4">🔮</div>
          <p className="font-medium text-lg">Click "Generate Forecast" to predict future spending</p>
          <p className="text-sm mt-1">Requires at least 2 months of expense data in the database.</p>
        </div>
      )}
    </div>
  );
}
