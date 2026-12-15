"""Configurazione locale dell'applicazione.

Legge le variabili d'ambiente con fallback su valori sensati per l'avvio
in locale. Supporta PostgreSQL (target) con fallback automatico su SQLite
per i test rapidi o ambienti senza Postgres.
"""

from __future__ import annotations

import os
from functools import lru_cache
from urllib.parse import urlparse


class Settings:
    def __init__(self) -> None:
        # Stringa di connessione database. Precedenza: variabile d'ambiente,
        # altrimenti PostgreSQL locale, fallback SQLite.
        self.database_url: str = os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg://postgres:postgres@localhost:5432/contabilita",
        )
        # Se Postgres non e' disponibile, il backend usa SQLite in automatico
        # (vedi app/db/session.py).
        self.use_sqlite_fallback: bool = os.getenv("USE_SQLITE_FALLBACK", "true").lower() == "true"

        # Valuta base di riferimento per tutti gli importi contabili.
        self.base_currency: str = os.getenv("BASE_CURRENCY", "EUR")

        # CORS: in locale accetta tutto; in produzione restringere.
        self.cors_origins: list[str] = os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")

        # Semina dati sintetici se il DB e' vuoto all'avvio.
        self.auto_seed: bool = os.getenv("AUTO_SEED", "true").lower() == "true"

        # Seed di default per simulazioni Monte Carlo riproducibili.
        self.default_monte_carlo_seed: int = int(os.getenv("MONTE_CARLO_SEED", "42"))

        # Numero di traiettorie Monte Carlo predefinito.
        self.default_monte_carlo_paths: int = int(os.getenv("MONTE_CARLO_PATHS", "5000"))


@lru_cache
def get_settings() -> Settings:
    return Settings()


# Istanza comoda per import diretto.
settings = get_settings()


def normalize_database_url(url: str) -> str:
    """Rende l'URL compatibile con SQLAlchemy (postgresql -> postgresql+psycopg)."""
    parsed = urlparse(url)
    if parsed.scheme == "postgres":
        return url.replace("postgres://", "postgresql+psycopg://", 1)
    if parsed.scheme == "postgresql" and "+psycopg" not in parsed.scheme:
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url
