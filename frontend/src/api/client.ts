/** Client HTTP tipizzato verso il backend FastAPI. */

const API_BASE = import.meta.env.VITE_API_BASE || "/api"

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
    ...options,
  })
  if (!res.ok) {
    let detail = ""
    try {
      const body = await res.json()
      detail = body.detail || JSON.stringify(body)
    } catch {
      detail = res.statusText
    }
    throw new Error(`API error ${res.status}: ${detail}`)
  }
  if (res.status === 204) return undefined as T
  return res.json()
}

export const api = {
  // Health
  health: () => request<{ status: string }>("/health"),

  // Accounts
  listAccounts: () => request<Account[]>("/accounts/"),
  createAccount: (payload: AccountCreate) =>
    request<Account>("/accounts/", { method: "POST", body: JSON.stringify(payload) }),
  getAccount: (id: number) => request<Account>(`/accounts/${id}`),

  // Transactions
  listTransactions: (params?: TransactionListParams) => {
    const qs = new URLSearchParams()
    Object.entries(params || {}).forEach(([k, v]) => {
      if (v !== undefined && v !== null) qs.append(k, String(v))
    })
    return request<Transaction[]>(`/transactions/?${qs.toString()}`)
  },
  createTransaction: (payload: TransactionCreate) =>
    request<Transaction>("/transactions/", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  // Planning
  createRecurringRule: (payload: RecurringRuleCreate) =>
    request<RecurringRule>("/planning/recurring", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  listRecurringRules: () => request<RecurringRule[]>("/planning/recurring"),
  amortization: (payload: AmortizationRequest) =>
    request<AmortizationResponse>("/planning/amortization", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  // Simulations
  runSimulation: (payload: SimulationRequest) =>
    request<SimulationResult>("/simulations/run", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  defaultParams: () => request<SimulationParams>("/simulations/default-params"),
}

// -------------------- Tipi condivisi --------------------

export interface Account {
  id: number
  name: string
  type: "asset" | "liability" | "equity" | "income" | "expense"
  currency: string
  opening_balance: number
  balance: number
  is_active: boolean
  created_at: string
}

export interface AccountCreate {
  name: string
  type: Account["type"]
  currency?: string
  opening_balance?: number
  is_active?: boolean
}

export interface Posting {
  id: number
  transaction_id: number
  account_id: number
  amount: number
}

export interface Transaction {
  id: number
  date: string
  description: string
  reference: string | null
  postings: Posting[]
  created_at: string
}

export interface TransactionCreate {
  date: string
  description: string
  reference?: string | null
  postings: { account_id: number; amount: number }[]
}

export interface TransactionListParams {
  account_id?: number
  start_date?: string
  end_date?: string
  search?: string
  limit?: number
  offset?: number
}

export interface RecurringRule {
  id: number
  account_id: number
  description: string
  amount: number
  frequency: "monthly" | "weekly" | "quarterly" | "yearly"
  day_of_month: number | null
  start_date: string
  end_date: string | null
  next_run_date: string | null
  is_active: boolean
  created_at: string
}

export interface RecurringRuleCreate {
  account_id: number
  description: string
  amount: number
  frequency: RecurringRule["frequency"]
  day_of_month?: number | null
  start_date: string
  end_date?: string | null
  is_active?: boolean
}

export interface AmortizationRequest {
  principal: number
  annual_rate: number
  months: number
  start_date: string
  method: "french" | "german"
  extra_payments?: Record<number, number>
  recalc_on_extra: "none" | "reduce_term" | "reduce_payment"
}

export interface AmortizationEntry {
  payment_number: number
  payment_date: string
  payment: number
  principal: number
  interest: number
  extra_payment: number
  remaining_balance: number
}

export interface AmortizationResponse {
  entries: AmortizationEntry[]
  total_paid: number
  total_interest: number
  total_principal: number
  months: number
}

export interface SimulationRequest {
  initial_capital: number
  monthly_contribution: number
  years: number
  seed: number
  n_paths: number
  equity_pct: number
  bond_pct: number
  cash_pct: number
  equity_return: number
  equity_vol: number
  bond_return: number
  bond_vol: number
  cash_return: number
  cash_vol: number
  inflazione: number
  tax_on_gains: number
  rebalance: "none" | "annual" | "semiannual" | "quarterly"
  prelievo_mensile: number
  target?: number
}

export interface SimulationResult {
  months: number
  years: number
  p10: number[]
  p25: number[]
  p50: number[]
  p75: number[]
  p90: number[]
  mean: number[]
  p50_real: number[]
  mean_real: number[]
  sample_paths: number[][]
  success_probability: number | null
  target: number | null
}

export interface SimulationParams {
  initial_capital: number
  monthly_contribution: number
  years: number
  seed: number
  n_paths: number
  equity_pct: number
  bond_pct: number
  cash_pct: number
  equity_return: number
  equity_vol: number
  bond_return: number
  bond_vol: number
  cash_return: number
  cash_vol: number
  inflazione: number
  tax_on_gains: number
  rebalance: string
  prelievo_mensile: number
}
