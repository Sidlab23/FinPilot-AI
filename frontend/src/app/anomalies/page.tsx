"use client";
import { useState } from "react";
import { api } from "@/lib/api";
import type { AnomalyResult } from "@/types";
import LoadingSpinner from "@/components/LoadingSpinner";
import clsx from "clsx";

function fmt(n: number) {
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" }).format(n);
}

function ScoreBar({ score }: { score: number }) {
  // score is negative (Isolation Forest) — more negative = more anomalous
  // normalize to 0–100 display where 100 = most anomalous
  const normalized = Math.min(Math.max((-score) * 80, 0), 100);
  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 h-2 bg-[var(--bg)] rounded-full overflow-hidden">
        <div
          className="h-full rounded-full bg-red-500 transition-all duration-700"
          style={{ width: `${normalized}%` }}
        />
      </div>
      <span className="text-xs font-mono text-[var(--muted)] w-14 text-right">
        {score.toFixed(3)}
      </span>
    </div>
  );
}

export default function AnomaliesPage() {
  const [results, setResults] = useState<AnomalyResult[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error,   setError]   = useState<string | null>(null);

  const run = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.runAnomalies();
      setResults(data);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 py-8 space-y-6">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold">Anomaly Detection</h1>
          <p className="text-[var(--muted)] text-sm mt-0.5">
            Isolation Forest scan across all expense transactions
          </p>
        </div>
        <button className="btn-primary" onClick={run} disabled={loading}>
          {loading ? (
            <span className="flex items-center gap-2"><LoadingSpinner size={16}/> Running...</span>
          ) : "Run Detection"}
        </button>
      </div>

      {/* Info card */}
      <div className="card bg-amber-50/50 dark:bg-amber-900/10 border-amber-200 dark:border-amber-900/30">
        <div className="flex gap-3">
          <span className="text-2xl">⚡</span>
          <div className="text-sm">
            <p className="font-semibold text-amber-700 dark:text-amber-300 mb-1">How it works</p>
            <p className="text-[var(--muted)]">
              Uses scikit-learn <strong>Isolation Forest</strong> on your expense history.
              Features: amount, day-of-week, category. Anomaly score closer to
              <code className="mx-1 text-xs bg-[var(--bg)] px-1 rounded">−1.0</code>
              = more unusual. No LLM involved — fully deterministic.
            </p>
          </div>
        </div>
      </div>

      {error && (
        <div className="card border-red-300 dark:border-red-900/50 bg-red-50/50 dark:bg-red-900/10 text-red-600 dark:text-red-400 text-sm">
          {error}
        </div>
      )}

      {/* Results */}
      {results !== null && (
        results.length === 0 ? (
          <div className="card text-center py-16 text-[var(--muted)]">
            <p className="text-4xl mb-2">✅</p>
            <p className="font-medium">No anomalies detected</p>
            <p className="text-sm mt-1">All transactions look normal, or there is insufficient data (need ≥ 5 expenses).</p>
          </div>
        ) : (
          <div className="space-y-4">
            <p className="text-sm text-[var(--muted)] font-medium">
              {results.length} anomal{results.length === 1 ? "y" : "ies"} flagged
            </p>
            {results.map((r) => (
              <div key={r.transaction_id} className="card card-hover border-red-200 dark:border-red-900/40 animate-slide-in-up">
                <div className="flex items-start justify-between mb-3">
                  <div>
                    <div className="flex items-center gap-2 mb-1">
                      <span className="text-lg font-bold text-red-500">{fmt(r.amount)}</span>
                      <span className="text-xs bg-red-100 dark:bg-red-900/30 text-red-600 dark:text-red-400 px-2 py-0.5 rounded-full font-semibold">
                        ANOMALY
                      </span>
                    </div>
                    <p className="text-sm text-[var(--muted)]">
                      {r.merchant || "Unknown merchant"} · {r.category || "Uncategorized"}
                    </p>
                  </div>
                  <span className="text-xs text-[var(--muted)] bg-[var(--bg)] px-2 py-1 rounded-lg border font-mono">
                    ID #{r.transaction_id}
                  </span>
                </div>

                <div className="mb-3">
                  <p className="text-xs text-[var(--muted)] mb-1 font-medium">Anomaly Score</p>
                  <ScoreBar score={r.anomaly_score}/>
                </div>

                <div className="bg-[var(--bg)] rounded-xl px-4 py-3 text-sm text-[var(--muted)] border">
                  <span className="font-semibold text-[var(--text)]">Reason: </span>{r.reason}
                </div>
              </div>
            ))}
          </div>
        )
      )}

      {results === null && !loading && (
        <div className="card text-center py-20 text-[var(--muted)]">
          <div className="text-5xl mb-4">🔍</div>
          <p className="font-medium text-lg">Click "Run Detection" to scan your transactions</p>
          <p className="text-sm mt-1">Make sure you have seed data loaded first.</p>
        </div>
      )}
    </div>
  );
}
