# Double-Entry Personal Accounting & Monte Carlo Simulator

A local full-stack web platform for personal double-entry accounting, financial planning and stochastic simulation of long-term economic scenarios.

## What it does

- **Double-entry accounting**: track checking accounts, credit cards, deposits, investment portfolios and debts/mortgages using balanced debits and credits.
- **Recurrences and rules**: schedule recurring income/expenses (salary, rent, bills, recurring investment plans) and auto-categorize CSV bank statements with regex/keyword rules.
- **Amortization schedules**: simulate mortgage/loan payoff (fixed, variable or mixed rate) including partial early repayments.
- **Monte Carlo**: project net worth over 5–30 year horizons with thousands of trajectories (returns, volatility, inflation, capital-gains tax, portfolio rebalancing).
- **What-If scenarios**: compare different financial strategies side by side.
- **Synthetic data**: built-in generator for 3+ years of realistic fake history (zero real banking data).

## Tech stack

| Layer | Technology |
|-------|------------|
| Backend | Python 3.12+, FastAPI, SQLAlchemy, psycopg3, NumPy |
| Database | PostgreSQL (SQLite fallback for quick tests) |
| Frontend | React + TypeScript + Vite, Recharts, lucide-react |
| Backend tests | pytest |
| E2E tests | Playwright (Chromium) |
| Migrations | Alembic |

## Prerequisites

- Python 3.9+ (target 3.12) with `pip` and `venv`
- Node 20+ (tested with Node 24) and npm
- Local PostgreSQL (optional; SQLite is used automatically when unavailable)

## Quick start (two commands)

### 1. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install fastapi "uvicorn[standard]" sqlalchemy "psycopg[binary,pool]" alembic numpy python-dotenv pydantic python-multipart pytest httpx
uvicorn app.main:app --reload --port 8000
```

On startup the backend checks the database connection, applies migrations and, if the database is empty, seeds synthetic data through `synthetic_data.py`.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

The app is available at `http://localhost:5173` and calls the backend at `http://localhost:8000`.

Alternatively, run `./start.sh` from the repository root to start both sides.

## Project structure

```
./
├── LICENSE
├── README.md
├── .gitignore
├── start.sh
├── backend/
│   ├── pyproject.toml
│   ├── alembic/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── db/{session.py, models.py}
│   │   ├── schemas/
│   │   ├── core/{ledger.py, amortization.py, recurrence.py, csv_importer.py, monte_carlo.py, synthetic_data.py}
│   │   └── api/{accounts.py, transactions.py, planning.py, simulations.py}
│   └── tests/{test_ledger.py, test_amortization.py, test_monte_carlo.py, test_api.py}
├── frontend/
│   ├── package.json
│   ├── index.html
│   └── src/{main.tsx, App.tsx, api/client.ts, components/, pages/}
└── e2e/
    └── tests/full_workflow.spec.ts
```

## Critical conditions handled

- **Rounding**: accounting amounts are handled exclusively with `decimal.Decimal` (`NUMERIC` columns on PostgreSQL); `float64` (NumPy) is used only for statistical Monte Carlo simulations.
- **End of month**: recurrences set on day 31 are clamped to the last valid day of the month (e.g. 28/29 February), while keeping the original day for subsequent months.
- **CSV deduplication**: SHA-256 fingerprint of `account_id + date + amount + normalized description + daily occurrence index` as a unique key.
- **Monte Carlo payload**: backend-side aggregation (percentiles P10/P25/P50/P75/P90, mean, a few sample trajectories) instead of sending millions of raw data points to the browser.
- **Nominal vs Real**: both nominal values and real values discounted to today's purchasing power are returned.

## Testing

```bash
# Backend unit/integration tests
cd backend && source .venv/bin/activate && pytest

# End-to-end tests (with backend + frontend running)
cd e2e && npm install && npx playwright install chromium && npx playwright test
```

## License

MIT — see `LICENSE`.

---

# Contability

A domain-specific **financial plan compiler** and **path-dependent Monte Carlo simulation kernel** with exact `Decimal` double-entry ledger auditing, built to run 100% locally and offline.

## Architecture & Core Subsystems

1. **Life-Cycle Plan DSL & Compiler (`backend/app/dsl/`):**
   - Lexer, recursive-descent parser, and static type/invariant checker for typed financial life-cycle plans (asset allocations, threshold rebalancing rules, inflation-indexed withdrawals, FIFO/LIFO/HIFO tax-lot selection, and French/German loan amortization schedules).
   - Lowers validated ASTs into deterministic, vectorized NumPy execution schedules and event hooks.

2. **Path-Dependent Vectorized Simulation Kernel (`backend/app/kernel/`):**
   - Simulates **10,000 to 50,000 Monte Carlo paths** across **4 to 8 correlated asset classes** (Cholesky-correlated returns, Student-t fat-tail shocks, and volatility regime switching) over **30 to 40 years** of monthly steps.
   - Maintains **per-path tax-lot cost-basis state** (tracking tranche basis, holding periods, and realized short-term vs. long-term capital gains dynamically on every path, with long-term tranche consolidation to keep 10k-path runs within a ~250 ms CPU budget).

3. **Deterministic Path-to-Ledger Materializer (`backend/app/ledger/`):**
   - Reconstructs any selected simulation trajectory (e.g., `P10`, `P50`, or a specific seed/path ID) into exact `decimal.Decimal` zero-sum double-entry postings (`sum(postings) == 0`) so every tax event, rebalancing trade, and amortization payment can be audited line by line.

4. **Interactive Analytics UI & E2E Verification (`frontend/` & `e2e/`):**
   - React + TypeScript + Vite dashboard featuring a DSL plan editor, P10–P90 confidence fan charts, nominal vs. inflation-adjusted real purchasing power toggles, and path-level double-entry ledger inspection.

## Verification & Reference Benchmarks

- **Bit-identical reproducibility:** Identical RNG seeds produce bit-for-bit identical simulation outputs.
- **Closed-form & log-normal convergence:** Zero-volatility runs match closed-form annuities and French/German amortization schedules (`numpy-financial`) within $10^{-6}$ relative error; pure GBM runs converge to analytical log-normal moments ($\mu - \frac{1}{2}\sigma^2$).
- **Tax-lot conservation invariants:** Property-based tests verify `initial_basis + contributions - basis_sold == ending_basis` and `gross_proceeds - basis_sold == realized_gain` across every path and monthly step.
- **Performance targets:** Benchmarked at ~250 ms for 10,000 paths and ~1.2 s for 50,000 paths on a 4-core CPU.

## Tech Stack

- **Core & Backend:** Python 3.12, NumPy, FastAPI, SQLAlchemy, SQLite, Pydantic v2, `pytest`
- **Frontend & E2E:** TypeScript, React 18, Vite 5, Recharts, Tailwind CSS, Playwright (Chromium)

## License

Released under the [MIT License](LICENSE).
