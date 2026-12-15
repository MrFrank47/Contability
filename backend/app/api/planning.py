"""Endpoint ricorrenze, budget mensile e piani mutuo."""

from __future__ import annotations

from datetime import datetime, date
from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.db.models import RecurringRule, Account
from app.schemas import RecurringRuleCreate, RecurringRuleOut
from app.core.recurrence import expand_recurring_rule
from app.core.ledger import create_transaction
from app.core.amortization import build_schedule
from app.schemas import AmortizationRequest

router = APIRouter()


# ---------------------------------------------------------------------------
# Ricorrenze
# ---------------------------------------------------------------------------
@router.post("/recurring", response_model=RecurringRuleOut, status_code=201, tags=["planning"])
def create_recurring_rule(payload: RecurringRuleCreate, db: Session = Depends(get_db)):
    account = db.query(Account).filter(Account.id == payload.account_id).first()
    if not account:
        raise HTTPException(status_code=404, detail="Conto non trovato")

    rule = RecurringRule(
        account_id=payload.account_id,
        description=payload.description,
        amount=payload.amount,
        frequency=payload.frequency,
        day_of_month=payload.day_of_month,
        start_date=payload.start_date,
        end_date=payload.end_date,
        is_active=payload.is_active,
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


@router.get("/recurring", response_model=List[RecurringRuleOut], tags=["planning"])
def list_recurring_rules(db: Session = Depends(get_db)):
    return db.query(RecurringRule).order_by(RecurringRule.description).all()


@router.post("/recurring/{rule_id}/expand", tags=["planning"])
def expand_rule(rule_id: int, end_date: Optional[date] = None, db: Session = Depends(get_db)):
    rule = db.query(RecurringRule).filter(RecurringRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Regola non trovata")

    occurrences = expand_recurring_rule(
        amount=float(rule.amount),
        description=rule.description,
        frequency=rule.frequency,
        start_date=rule.start_date.date(),
        end_date=end_date,
        day_of_month=rule.day_of_month,
    )
    return {"rule_id": rule_id, "occurrences": occurrences}


# ---------------------------------------------------------------------------
# Piani di ammortamento
# ---------------------------------------------------------------------------
@router.post("/amortization", response_model=dict, tags=["planning"])
def calculate_amortization(payload: AmortizationRequest):
    try:
        result = build_schedule(
            principal=payload.principal,
            annual_rate=payload.annual_rate,
            months=payload.months,
            start_date=payload.start_date.date(),
            method=payload.method,  # type: ignore[arg-type]
            extra_payments=payload.extra_payments,
            recalc_on_extra=payload.recalc_on_extra,  # type: ignore[arg-type]
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return {
        "entries": [
            {
                "payment_number": e.payment_number,
                "payment_date": e.payment_date.isoformat(),
                "payment": float(e.payment),
                "principal": float(e.principal),
                "interest": float(e.interest),
                "extra_payment": float(e.extra_payment),
                "remaining_balance": float(e.remaining_balance),
            }
            for e in result.entries
        ],
        "total_paid": float(result.total_paid),
        "total_interest": float(result.total_interest),
        "total_principal": float(result.total_principal),
        "months": result.months,
    }
