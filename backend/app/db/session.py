"""Engine e sessioni transazionali del database.

Supporta PostgreSQL tramite psycopg3 (target) con fallback automatico su
SQLite per test rapidi o ambienti senza Postgres. Espone:
- ``engine``: motore SQLAlchemy
- ``SessionLocal``: fabbrica di sessioni
- ``get_db``: dependency FastAPI che apre/chiude una sessione per request
- ``init_db``: crea lo schema e semina dati sintetici se il DB e' vuoto
"""

from __future__ import annotations

from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from app.config import settings, normalize_database_url

# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------
database_url = normalize_database_url(settings.database_url)

# Se l'utente ha richiesto il fallback SQLite e l'URL punta a Postgres ma
# questo non e' raggiungibile, si passa a SQLite. Qui scegliamo in base allo
# schema: se inizia con postgresql e USE_SQLITE_FALLBACK=true proviamo
# Postgres; altrimenti SQLite locale.
if database_url.startswith("sqlite"):
    # URL SQLite esplicito (es. test): usalo cosi' com'e'
    engine = create_engine(database_url, connect_args={"check_same_thread": False})
elif database_url.startswith("postgresql") and not settings.use_sqlite_fallback:
    engine = create_engine(database_url, pool_pre_ping=True, pool_size=5, max_overflow=10)
else:
    # Fallback SQLite (file locale)
    engine = create_engine("sqlite:///./contabilita.db", connect_args={"check_same_thread": False})

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


# ---------------------------------------------------------------------------
# Dependency FastAPI
# ---------------------------------------------------------------------------
def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Inizializzazione schema e seeding
# ---------------------------------------------------------------------------
def init_db(auto_seed: bool = True) -> None:
    """Crea tutte le tabelle e, se vuoto e richiesto, semina dati sintetici."""
    from app.db import models  # noqa: F401  (registra i modelli su Base)
    from app.core.synthetic_data import seed_synthetic_data

    Base.metadata.create_all(bind=engine)

    if auto_seed:
        db = SessionLocal()
        try:
            # Se non esiste alcun account, il database e' considerato vuoto.
            if db.query(models.Account).first() is None:
                seed_synthetic_data(db)
        finally:
            db.close()
