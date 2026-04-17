"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { Transaction } from "@/types";
import LoadingSpinner from "@/components/LoadingSpinner";
import clsx from "clsx";

function fmt(n: number) {
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" }).format(n);
}

function Badge({ type }: { type: string }) {
  const cls = type === "expense" ? "badge-expense" : type === "income" ? "badge-income" : "badge-transfer";
  return <span className={clsx("text-xs font-semibold px-2 py-0.5 rounded-full", cls)}>{type}</span>;
}

export default function TransactionsPage() {
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [loading, setLoading]   = useState(true);
  const [nlText,  setNlText]    = useState("");
  const [parsing, setParsing]   = useState(false);
  const [parseMsg, setParseMsg] = useState<string | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({
    type: "expense", amount: "", merchant: "", category: "",
    transaction_date: new Date().toISOString().split("T")[0],
    payment_method: "", notes: "",
  });
  const [submitting, setSubmitting] = useState(false);

  const load = () => {
    setLoading(true);
    api.listTransactions({ limit: 200 })
      .then(setTransactions)
      .catch(console.error)
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); }, []);

  const handleParse = async () => {
    if (!nlText.trim()) return;
    setParsing(true);
    setParseMsg(null);
    try {
      const tx = await api.parseTransaction(nlText);
      setParseMsg(`✓ Added: ${fmt(tx.amount)} at ${tx.merchant || "Unknown"} (${tx.category || "Uncategorized"})`);
      setNlText("");
      load();
    } catch (e: any) {
      setParseMsg(`✗ ${e.message}`);
    } finally {
      setParsing(false);
    }
  };

  const handleManualCreate = async () => {
    if (!form.amount || !form.transaction_date) return;
    setSubmitting(true);
    try {
      await api.createTransaction({
        ...form,
        amount: parseFloat(form.amount),
        currency: "USD",
        source: "manual",
      });
      setShowForm(false);
      setForm({ type:"expense",amount:"",merchant:"",category:"",transaction_date:new Date().toISOString().split("T")[0],payment_method:"",notes:"" });
      load();
    } catch (e: any) {
      alert(e.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (id: number) => {
    if (!confirm("Delete this transaction?")) return;
    await api.deleteTransaction(id).catch(console.error);
    load();
  };

  return (
    <div className="max-w-5xl mx-auto px-4 py-8 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Transactions</h1>
          <p className="text-[var(--muted)] text-sm mt-0.5">{transactions.length} total records</p>
        </div>
        <button className="btn-primary" onClick={() => setShowForm(!showForm)}>
          {showForm ? "Cancel" : "+ Add Manual"}
        </button>
      </div>

      {/* NL Parser */}
      <div className="card border-brand-500/30 bg-gradient-to-r from-brand-50/50 to-transparent dark:from-brand-900/10">
        <h2 className="font-semibold mb-3 flex items-center gap-2">
          <span className="text-xl">🤖</span> Parse Natural Language
        </h2>
        <div className="flex gap-2">
          <input
            className="input flex-1"
            placeholder='e.g. "spent $45 at Starbucks yesterday on credit card"'
            value={nlText}
            onChange={(e) => setNlText(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleParse()}
          />
          <button className="btn-primary shrink-0" onClick={handleParse} disabled={parsing || !nlText.trim()}>
            {parsing ? <LoadingSpinner size={16}/> : "Parse"}
          </button>
        </div>
        {parseMsg && (
          <p className={clsx("text-sm mt-2 font-medium", parseMsg.startsWith("✓") ? "text-brand-500" : "text-red-500")}>
            {parseMsg}
          </p>
        )}
        <p className="text-xs text-[var(--muted)] mt-2">Requires Ollama running with llama3.2:latest</p>
      </div>

      {/* Manual form */}
      {showForm && (
        <div className="card animate-slide-in-up space-y-4">
          <h2 className="font-semibold">New Transaction</h2>
          <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
            <div>
              <label className="text-xs text-[var(--muted)] mb-1 block">Type</label>
              <select className="input" value={form.type} onChange={(e) => setForm({...form,type:e.target.value})}>
                <option value="expense">Expense</option>
                <option value="income">Income</option>
                <option value="transfer">Transfer</option>
              </select>
            </div>
            <div>
              <label className="text-xs text-[var(--muted)] mb-1 block">Amount *</label>
              <input className="input" type="number" placeholder="0.00" value={form.amount}
                onChange={(e) => setForm({...form,amount:e.target.value})}/>
            </div>
            <div>
              <label className="text-xs text-[var(--muted)] mb-1 block">Date *</label>
              <input className="input" type="date" value={form.transaction_date}
                onChange={(e) => setForm({...form,transaction_date:e.target.value})}/>
            </div>
            <div>
              <label className="text-xs text-[var(--muted)] mb-1 block">Merchant</label>
              <input className="input" placeholder="Starbucks" value={form.merchant}
                onChange={(e) => setForm({...form,merchant:e.target.value})}/>
            </div>
            <div>
              <label className="text-xs text-[var(--muted)] mb-1 block">Category</label>
              <input className="input" placeholder="Food & Dining" value={form.category}
                onChange={(e) => setForm({...form,category:e.target.value})}/>
            </div>
            <div>
              <label className="text-xs text-[var(--muted)] mb-1 block">Payment Method</label>
              <input className="input" placeholder="Credit Card" value={form.payment_method}
                onChange={(e) => setForm({...form,payment_method:e.target.value})}/>
            </div>
          </div>
          <div>
            <label className="text-xs text-[var(--muted)] mb-1 block">Notes</label>
            <input className="input" placeholder="Optional notes" value={form.notes}
              onChange={(e) => setForm({...form,notes:e.target.value})}/>
          </div>
          <button className="btn-primary" onClick={handleManualCreate} disabled={submitting || !form.amount}>
            {submitting ? <LoadingSpinner size={16}/> : "Save Transaction"}
          </button>
        </div>
      )}

      {/* Table */}
      <div className="card p-0 overflow-hidden">
        {loading ? (
          <div className="flex items-center justify-center py-16 gap-3 text-[var(--muted)]">
            <LoadingSpinner/> Loading...
          </div>
        ) : transactions.length === 0 ? (
          <div className="text-center py-16 text-[var(--muted)]">
            <p className="text-3xl mb-2">💸</p>
            <p>No transactions yet. Add one above or run the seed script.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b bg-[var(--bg)]">
                  {["Date","Type","Merchant","Category","Amount","Source",""].map((h) => (
                    <th key={h} className="text-left px-4 py-3 text-xs font-semibold text-[var(--muted)] uppercase tracking-wide">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {transactions.map((tx, i) => (
                  <tr key={tx.id} className={clsx(
                    "border-b last:border-0 hover:bg-[var(--bg)] transition-colors",
                    i % 2 === 0 ? "" : "bg-[var(--bg)]/30"
                  )}>
                    <td className="px-4 py-3 text-[var(--muted)]">{tx.transaction_date}</td>
                    <td className="px-4 py-3"><Badge type={tx.type}/></td>
                    <td className="px-4 py-3 font-medium">{tx.merchant || "—"}</td>
                    <td className="px-4 py-3 text-[var(--muted)]">{tx.category || "—"}</td>
                    <td className={clsx("px-4 py-3 font-bold tabular-nums",
                      tx.type === "expense" ? "text-red-500" : "text-brand-500")}>
                      {tx.type === "expense" ? "−" : "+"}{fmt(tx.amount)}
                    </td>
                    <td className="px-4 py-3">
                      <span className="text-xs text-[var(--muted)] bg-[var(--bg)] px-2 py-0.5 rounded-full border">
                        {tx.source}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <button
                        onClick={() => handleDelete(tx.id)}
                        className="text-[var(--muted)] hover:text-red-500 transition-colors"
                        title="Delete"
                      >
                        <svg width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
                          <polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14H6L5 6"/><path d="M10 11v6M14 11v6"/><path d="M9 6V4h6v2"/>
                        </svg>
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
