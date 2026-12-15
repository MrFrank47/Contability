# Contabilità a Partita Doppia

Piattaforma web full-stack locale per la contabilità personale a partita doppia, la pianificazione finanziaria e la simulazione stocastica di scenari economici a lungo termine.

## Cosa fa

- **Partita doppia**: registra conti correnti, carte, depositi, portafogli d'investimento e debiti/mutui con il principio contabile del dare/avere bilanciato.
- **Ricorrenze e regole**: pianifica entrate/uscite ricorrenti (stipendi, affitti, bollette, PAC) e auto-categorizza gli estratti conto CSV tramite regole regex/keyword.
- **Piani di ammortamento**: simula l'estinzione di mutui/prestiti (tasso fisso, variabile, misto) con estinzioni parziali anticipate.
- **Monte Carlo**: proietta l'evoluzione del patrimonio netto su 5–30 anni con migliaia di traiettorie (rendimenti, volatilità, inflazione, tassazione sulle plusvalenze, ribilanciamento).
- **What-If**: confronta side-by-side diverse strategie finanziarie.
- **Dati sintetici**: generatore integrato di 3+ anni di storico fittizio (zero dati bancari reali).

## Stack tecnologico

| Livello | Tecnologia |
|---------|------------|
| Backend | Python 3.12+, FastAPI, SQLAlchemy, psycopg3, NumPy |
| Database | PostgreSQL (fallback SQLite per test rapidi) |
| Frontend | React + TypeScript + Vite, Recharts, lucide-react |
| Test backend | pytest |
| Test E2E | Playwright (Chromium) |
| Migrazioni | Alembic |

## Prerequisiti

- Python 3.9+ (target 3.12) con `pip` e `venv`
- Node 20+ (testato con Node 24) e npm
- PostgreSQL locale (opzionale; se assente si usa SQLite automaticamente)

## Avvio rapido (due comandi)

### 1. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r pyproject.toml   # oppure: pip install fastapi uvicorn sqlalchemy psycopg numpy pytest alembic
uvicorn app.main:app --reload --port 8000
```

Il backend, all'avvio, verifica la connessione al database, applica le migrazioni e, se il database è vuoto, popola i dati sintetici tramite `synthetic_data.py`.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

L'app è disponibile su `http://localhost:5173` e chiama il backend su `http://localhost:8000`.

## Struttura del progetto

```
./
├── LICENSE
├── README.md
├── .gitignore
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

## Condizioni critiche gestite

- **Arrotondamenti**: importi contabili gestiti esclusivamente con `decimal.Decimal` (colonne `NUMERIC` su PostgreSQL); `float64` (NumPy) solo nelle simulazioni statistiche Monte Carlo.
- **Fine mese**: le ricorrenze al giorno 31 vengono clampate all'ultimo giorno valido del mese (es. 28/29 febbraio) mantenendo il giorno originale per i mesi successivi.
- **Deduplicazione CSV**: impronta SHA-256 di `account_id + date + amount + descrizione normalizzata + indice giornaliero` come chiave univoca.
- **Payload Monte Carlo**: aggregazione lato backend (percentili P10/P25/P50/P75/P90, media, poche traiettorie campione) invece di inviare milioni di punti grezzi.
- **Nominale vs Reale**: restituzione sia dei valori nominali che dei valori reali attualizzati al potere d'acquisto odierno.

## Licenza

MIT — vedi `LICENSE`.
