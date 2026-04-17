export interface Transaction {
  id: number;
  type: "expense" | "income" | "transfer";
  amount: number;
  currency: string;
  merchant: string | null;
  category: string | null;
  subcategory: string | null;
  transaction_date: string;
  payment_method: string | null;
  notes: string | null;
  source: "chat" | "manual" | "ocr" | "import";
  needs_clarification: boolean;
  confidence: number;
  created_at: string;
}

export interface MonthlySummary {
  month: number;
  year: number;
  total_income: number;
  total_expenses: number;
  net: number;
  transaction_count: number;
  top_categories: CategoryBreakdown[];
}

export interface CategoryBreakdown {
  category: string;
  total: number;
  count: number;
  percent_of_spend: number;
}

export interface Budget {
  id: number;
  category: string;
  monthly_limit: number;
  month: number;
  year: number;
}

export interface BudgetStatus {
  category: string;
  monthly_limit: number;
  spent: number;
  remaining: number;
  percent_used: number;
  status: "ok" | "warning" | "exceeded";
}

export interface AnomalyResult {
  transaction_id: number;
  amount: number;
  merchant: string | null;
  category: string | null;
  anomaly_score: number;
  is_anomaly: boolean;
  reason: string;
}

export interface ForecastResult {
  month: number;
  year: number;
  predicted_spend: number;
  confidence_note: string;
  method: string;
}

export interface RAGAnswer {
  question: string;
  answer: string;
  sources: string[];
  grounded: boolean;
}

export interface HealthStatus {
  status: string;
  ollama: string;
}
