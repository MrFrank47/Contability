"""Modelli Pydantic per validazione input/output delle API REST."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------------------
# Account
# ---------------------------------------------------------------------------
class AccountBase(BaseModel):
    name: str = Field(..., max_length=100)
    type: str = Field(..., pattern="^(asset|liability|equity|income|expense)$")
    currency: str = Field(default="EUR", max_length=3)
    opening_balance: Decimal = Field(default=Decimal("0"))
    is_active: bool = True


class AccountCreate(AccountBase):
    pass


class AccountOut(AccountBase):
    id: int
    balance: Decimal
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Transaction / Posting
# ---------------------------------------------------------------------------
class PostingBase(BaseModel):
    account_id: int
    amount: Decimal


class TransactionBase(BaseModel):
    date: datetime
    description: str = Field(..., max_length=255)
    reference: Optional[str] = Field(default=None, max_length=100)
    postings: list[PostingBase]


class TransactionCreate(TransactionBase):
    pass


class PostingOut(PostingBase):
    id: int
    transaction_id: int
    account_id: int

    model_config = ConfigDict(from_attributes=True)


class TransactionOut(TransactionBase):
    id: int
    created_at: datetime
    postings: list[PostingOut]

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Recurring rule
# ---------------------------------------------------------------------------
class RecurringRuleBase(BaseModel):
    account_id: int
    description: str
    amount: Decimal
    frequency: str = Field(..., pattern="^(monthly|weekly|quarterly|yearly)$")
    day_of_month: Optional[int] = Field(default=None, ge=1, le=31)
    start_date: datetime
    end_date: Optional[datetime] = None
    is_active: bool = True


class RecurringRuleCreate(RecurringRuleBase):
    pass


class RecurringRuleOut(RecurringRuleBase):
    id: int
    next_run_date: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Amortization
# ---------------------------------------------------------------------------
class AmortizationRequest(BaseModel):
    principal: Decimal = Field(..., gt=0)
    annual_rate: Decimal = Field(..., ge=0)
    months: int = Field(..., gt=0)
    start_date: datetime
    method: str = Field(default="french", pattern="^(french|german)$")
    extra_payments: Optional[dict[int, Decimal]] = None
    recalc_on_extra: str = Field(default="none", pattern="^(none|reduce_term|reduce_payment)$")


class AmortizationEntryOut(BaseModel):
    payment_number: int
    payment_date: str
    payment: float
    principal: float
    interest: float
    extra_payment: float
    remaining_balance: float


class AmortizationResponse(BaseModel):
    entries: list[AmortizationEntryOut]
    total_paid: float
    total_interest: float
    total_principal: float
    months: int


# ---------------------------------------------------------------------------
# Monte Carlo / Simulation
# ---------------------------------------------------------------------------
class SimulationRequest(BaseModel):
    initial_capital: float = Field(default=10000.0, ge=0)
    monthly_contribution: float = Field(default=500.0)
    years: int = Field(default=20, ge=1, le=50)
    seed: int = Field(default=42)
    n_paths: int = Field(default=5000, ge=100, le=50000)

    equity_pct: float = Field(default=60.0, ge=0, le=100)
    bond_pct: float = Field(default=30.0, ge=0, le=100)
    cash_pct: float = Field(default=10.0, ge=0, le=100)

    equity_return: float = Field(default=7.0)
    equity_vol: float = Field(default=18.0, ge=0)
    bond_return: float = Field(default=2.5)
    bond_vol: float = Field(default=5.0, ge=0)
    cash_return: float = Field(default=1.0)
    cash_vol: float = Field(default=0.5, ge=0)

    inflazione: float = Field(default=2.0)
    tax_on_gains: float = Field(default=26.0, ge=0, le=100)
    rebalance: str = Field(default="annual", pattern="^(none|annual|semiannual|quarterly)$")
    prelievo_mensile: float = Field(default=0.0)

    target: Optional[float] = Field(default=None, description="Obiettivo patrimonio finale per probabilita' di successo")


class SimulationResultOut(BaseModel):
    months: int
    years: int
    p10: list[float]
    p25: list[float]
    p50: list[float]
    p75: list[float]
    p90: list[float]
    mean: list[float]
    p50_real: list[float]
    mean_real: list[float]
    sample_paths: list[list[float]]
    success_probability: Optional[float] = None
    target: Optional[float] = None
