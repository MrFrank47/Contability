"""Schema relazionale del libro mastro a partita doppia.

Tabelle:
- Account: conti (attivo, passivo, patrimonio, entrate, spese)
- Transaction: testata movimento (data, descrizione, riferimento)
- Posting: riga contabile dare/avere legata a una transazione
- RecurringRule: regola di ricorrenza temporale
- Scenario: scenario di simulazione "what-if"
- SimulationResult: risultato aggregato di una simulazione Monte Carlo

Tutti gli importi contabili sono memorizzati in colonne NUMERIC (Decimal)
per evitare errori di arrotondamento in virgola mobile.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

# Unica Base condivisa con session.py (evita metadata duplicate)
from app.db.session import Base


class AccountType(str):
    ASSET = "asset"
    LIABILITY = "liability"
    EQUITY = "equity"
    INCOME = "income"
    EXPENSE = "expense"


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    type: Mapped[str] = mapped_column(String(20), nullable=False)  # asset/liability/equity/income/expense
    currency: Mapped[str] = mapped_column(String(3), default="EUR", nullable=False)
    opening_balance: Mapped[Decimal] = mapped_column(Numeric(14, 4), default=Decimal("0"), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    postings: Mapped[list["Posting"]] = relationship("Posting", back_populates="account", cascade="all, delete-orphan")

    __table_args__ = (
        CheckConstraint("type IN ('asset','liability','equity','income','expense')", name="ck_account_type"),
    )

    @property
    def is_debit_nature(self) -> bool:
        """I conti di tipo asset ed expense aumentano con il dare (importo positivo)."""
        return self.type in (AccountType.ASSET, AccountType.EXPENSE)


class Transaction(Base):
    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    date: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    reference: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    postings: Mapped[list["Posting"]] = relationship("Posting", back_populates="transaction", cascade="all, delete-orphan")


class Posting(Base):
    __tablename__ = "postings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    transaction_id: Mapped[int] = mapped_column(ForeignKey("transactions.id", ondelete="CASCADE"), nullable=False, index=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False, index=True)
    # Importo in valuta base. Convenzione: positivo = dare, negativo = avere.
    # L'invariante di partita doppia e' sum(posting.amount) == 0 per transazione.
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)

    transaction: Mapped["Transaction"] = relationship("Transaction", back_populates="postings")
    account: Mapped["Account"] = relationship("Account", back_populates="postings")

    __table_args__ = (
        # Chiave univoca per prevenire doppi inserimenti accidentali dello stesso posting.
        UniqueConstraint("transaction_id", "account_id", name="uq_posting_transaction_account"),
    )


class RecurringRule(Base):
    __tablename__ = "recurring_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False, index=True)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)  # positivo = entrata, negativo = uscita
    frequency: Mapped[str] = mapped_column(String(20), nullable=False)  # monthly, weekly, quarterly, yearly
    day_of_month: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # 1..31 (clampato a fine mese)
    start_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    end_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    next_run_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    account: Mapped["Account"] = relationship("Account")

    __table_args__ = (
        CheckConstraint("frequency IN ('monthly','weekly','quarterly','yearly')", name="ck_recurring_frequency"),
    )


class Scenario(Base):
    __tablename__ = "scenarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # Parametri di simulazione serializzati come JSON
    parameters: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    results: Mapped[list["SimulationResult"]] = relationship("SimulationResult", back_populates="scenario", cascade="all, delete-orphan")


class SimulationResult(Base):
    __tablename__ = "simulation_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scenario_id: Mapped[int] = mapped_column(ForeignKey("scenarios.id", ondelete="CASCADE"), nullable=False, index=True)
    # Risultati aggregati serializzati come JSON (percentili, serie temporali, ecc.)
    result_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    scenario: Mapped["Scenario"] = relationship("Scenario", back_populates="results")
