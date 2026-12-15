"""Motore di partita doppia.

Invariante fondamentale: la somma degli importi dei Posting di ogni
Transaction deve essere esattamente 0 (in Decimal esatto).
Tutti gli importi sono gestiti con ``decimal.Decimal`` per evitare
errori di arrotondamento in virgola mobile.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Iterable

from sqlalchemy.orm import Session

from app.db.models import Account, Posting, Transaction


class LedgerError(ValueError):
    """Errore di integrita' contabile."""


def quantize(amount: Decimal) -> Decimal:
    """Arrotonda a 4 cifre decimali (precisione contabile di base)."""
    return amount.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def validate_transaction_postings(postings: Iterable[Posting]) -> None:
    """Verifica che la somma degli importi di una transazione sia esattamente 0."""
    total = sum((p.amount for p in postings), Decimal("0"))
    if quantize(total) != Decimal("0"):
        raise LedgerError(
            f"Transazione non bilanciata: somma dei posting = {total} (deve essere 0)"
        )


def create_transaction(
    db: Session,
    *,
    date: datetime,
    description: str,
    reference: str | None = None,
    postings: list[dict],
) -> Transaction:
    """Crea una transazione bilanciata e i relativi posting in un unico blocco ACID.

    ``postings`` e' una lista di dizionari con chiavi:
    ``account_id`` (int) e ``amount`` (Decimal, positivo = dare, negativo = avere).
    """
    posting_objs = [
        Posting(account_id=p["account_id"], amount=quantize(Decimal(str(p["amount"]))))
        for p in postings
    ]

    validate_transaction_postings(posting_objs)

    transaction = Transaction(date=date, description=description, reference=reference)
    db.add(transaction)
    db.flush()  # assegna l'id senza commit definitivo

    for po in posting_objs:
        po.transaction_id = transaction.id
        db.add(po)

    db.commit()
    db.refresh(transaction)
    return transaction


def account_balance(db: Session, account_id: int) -> Decimal:
    """Restituisce il saldo puntuale di un conto (apertura + movimenti).

    ``opening_balance`` e' espresso in segno naturale (positivo = attivita'
    posseduta o passivita' dovuta). Per i conti di natura "dare" (asset,
    expense) i movimenti si sommano; per quelli di natura "avere" (liability,
    equity, income) si sottraggono.
    """
    from sqlalchemy import func as _func

    account = db.query(Account).filter(Account.id == account_id).first()
    if account is None:
        raise LedgerError(f"Conto {account_id} non trovato")

    total = db.query(_func.coalesce(_func.sum(Posting.amount), Decimal("0"))).filter(
        Posting.account_id == account_id
    ).scalar() or Decimal("0")
    total = Decimal(str(total))

    opening = Decimal(str(account.opening_balance or 0))
    movement = total if account.is_debit_nature else -total
    return opening + movement


def net_worth(db: Session) -> Decimal:
    """Patrimonio netto = attivita' - passivita' (escludendo entrate/uscite di esercizio)."""
    total = Decimal("0")
    accounts = db.query(Account).filter(Account.type.in_(["asset", "liability"])).all()
    for acc in accounts:
        bal = account_balance(db, acc.id)
        total += bal if acc.type == "asset" else -bal
    return total


def category_balance(db: Session, account_id: int, start_date: datetime | None = None, end_date: datetime | None = None) -> Decimal:
    """Saldo di un conto in un intervallo di date (utile per categorie entrate/uscite)."""
    from sqlalchemy import func as _func

    query = db.query(_func.coalesce(_func.sum(Posting.amount), Decimal("0"))).filter(
        Posting.account_id == account_id
    )
    if start_date is not None:
        query = query.filter(Posting.transaction.has(date >= start_date))
    if end_date is not None:
        query = query.filter(Posting.transaction.has(date <= end_date))

    total = query.scalar() or Decimal("0")
    account = db.query(Account).filter(Account.id == account_id).first()
    if account is None:
        raise LedgerError(f"Conto {account_id} non trovato")
    total = Decimal(str(total))
    return total if account.is_debit_nature else -total
