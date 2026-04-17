const BASE = "/api";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail ?? "Request failed");
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export const api = {
  health: () => request<{ status: string; ollama: string }>("/health"),

  // Transactions
  listTransactions: (params?: { limit?: number; category?: string; type?: string }) => {
    const q = new URLSearchParams();
    if (params?.limit)    q.set("limit",    String(params.limit));
    if (params?.category) q.set("category", params.category);
    if (params?.type)     q.set("type",     params.type);
    return request<import("@/types").Transaction[]>(`/transactions/?${q}`);
  },
  parseTransaction: (text: string) =>
    request<import("@/types").Transaction>("/transactions/parse", {
      method: "POST",
      body: JSON.stringify({ text }),
    }),
  createTransaction: (data: object) =>
    request<import("@/types").Transaction>("/transactions/", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  deleteTransaction: (id: number) =>
    request<void>(`/transactions/${id}`, { method: "DELETE" }),

  // Reports
  monthlySummary: (month: number, year: number) =>
    request<import("@/types").MonthlySummary>(
      `/reports/monthly-summary?month=${month}&year=${year}`
    ),
  categoryBreakdown: (month: number, year: number) =>
    request<import("@/types").CategoryBreakdown[]>(
      `/reports/category-breakdown?month=${month}&year=${year}`
    ),

  // Budgets
  listBudgets: (month: number, year: number) =>
    request<import("@/types").Budget[]>(`/budgets/?month=${month}&year=${year}`),
  createBudget: (data: object) =>
    request<import("@/types").Budget>("/budgets/", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  checkBudgets: (month: number, year: number) =>
    request<import("@/types").BudgetStatus[]>(
      `/budgets/check?month=${month}&year=${year}`
    ),

  // Anomalies
  runAnomalies: () => request<import("@/types").AnomalyResult[]>("/anomalies/run"),

  // Forecast
  forecast: () => request<import("@/types").ForecastResult[]>("/forecast/monthly"),

  // Documents
  uploadDocument: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return fetch(`${BASE}/documents/upload`, { method: "POST", body: form }).then(
      (r) => r.json()
    );
  },
  queryDocuments: (question: string) =>
    request<import("@/types").RAGAnswer>("/documents/query", {
      method: "POST",
      body: JSON.stringify({ question }),
    }),
};
