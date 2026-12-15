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
