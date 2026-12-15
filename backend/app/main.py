"""Entry-point FastAPI: gestione CORS, lifecycle del database e inclusione router."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import accounts, transactions, planning, simulations
from app.db.session import engine, init_db
from app.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Avvio: inizializza lo schema e semina dati sintetici se il DB e' vuoto
    init_db(auto_seed=settings.auto_seed)
    yield
    # Chiusura: smaltisce il connection pool
    engine.dispose()


app = FastAPI(
    title="Contabilità a Partita Doppia",
    description="Backend FastAPI per contabilità personale, pianificazione finanziaria e simulazione Monte Carlo.",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS locale (per sviluppo con frontend su Vite)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Router
app.include_router(accounts.router, prefix="/api/accounts", tags=["accounts"])
app.include_router(transactions.router, prefix="/api/transactions", tags=["transactions"])
app.include_router(planning.router, prefix="/api/planning", tags=["planning"])
app.include_router(simulations.router, prefix="/api/simulations", tags=["simulations"])


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok"}
