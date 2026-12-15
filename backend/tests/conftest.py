"""Configurazione pytest: database di test SQLite pulito per ogni test."""

from __future__ import annotations

import os
import sys

# Forza SQLite per i test PRIMA di importare i moduli dell'app
os.environ["DATABASE_URL"] = "sqlite:///./test_contabilita.db"
os.environ["USE_SQLITE_FALLBACK"] = "true"
os.environ["AUTO_SEED"] = "false"

# Assicura che la root del progetto sia in sys.path
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import pytest  # noqa: E402

from app.db.session import engine, SessionLocal, Base  # noqa: E402
from app.db import models  # noqa: E402  (registra i modelli su Base)


@pytest.fixture(autouse=True)
def fresh_database():
    """Ricrea lo schema da zero prima di ogni test (isolamento totale)."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def db(fresh_database):
    """Sessione SQLAlchemy legata al DB di test."""
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
