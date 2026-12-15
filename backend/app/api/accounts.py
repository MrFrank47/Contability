"""Endpoint CRUD conti e saldi storici."""

from __future__ import annotations

from decimal import Decimal
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.db.models import Account, Posting
from app.schemas import AccountCreate, AccountOut
from app.core.ledger import account_balance

router = APIRouter()


@router.get("", response_model=List[AccountOut], tags=["accounts"])
def list_accounts(db: Session = Depends(get_db)):
    accounts = db.query(Account).order_by(Account.name).all()
    # Arricchisci con il saldo puntuale
    result = []
    for a in accounts:
        bal = account_balance(db, a.id)
        result.append(
            AccountOut(
                id=a.id,
                name=a.name,
                type=a.type,
                currency=a.currency,
                opening_balance=a.opening_balance,
                is_active=a.is_active,
                created_at=a.created_at,
                balance=bal,
            )
        )
    return result


@router.post("", response_model=AccountOut, status_code=201, tags=["accounts"])
def create_account(payload: AccountCreate, db: Session = Depends(get_db)):
    account = Account(
        name=payload.name,
        type=payload.type,
        currency=payload.currency,
        opening_balance=payload.opening_balance,
        is_active=payload.is_active,
    )
    db.add(account)
    db.commit()
    db.refresh(account)
    return AccountOut(
        id=account.id,
        name=account.name,
        type=account.type,
        currency=account.currency,
        opening_balance=account.opening_balance,
        is_active=account.is_active,
        created_at=account.created_at,
        balance=account.opening_balance,
    )


@router.get("/{account_id}", response_model=AccountOut, tags=["accounts"])
def get_account(account_id: int, db: Session = Depends(get_db)):
    account = db.query(Account).filter(Account.id == account_id).first()
    if not account:
        raise HTTPException(status_code=404, detail="Conto non trovato")
    bal = account_balance(db, account.id)
    return AccountOut(
        id=account.id,
        name=account.name,
        type=account.type,
        currency=account.currency,
        opening_balance=account.opening_balance,
        is_active=account.is_active,
        created_at=account.created_at,
        balance=bal,
    )
