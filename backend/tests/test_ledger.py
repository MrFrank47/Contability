"""Test integrita' partita doppia e valute (motore ledger)."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

import pytest

from app.core.ledger import (
    create_transaction,
    validate_transaction_postings,
    LedgerError,
    account_balance,
    net_worth,
)
from app.db.models import Account, Posting, Transaction


def _make_account(db, name, type_, opening="0"):
    a = Account(name=name, type=type_, currency="EUR", opening_balance=Decimal(opening))
    db.add(a)
    db.flush()
    return a


def test_double_entry_balanced(db):
    cc = _make_account(db, "Conto Corrente", "asset", "1000")
    stip = _make_account(db, "Stipendio", "income")

    tx = create_transaction(
        db,
        date=datetime(2024, 1, 15),
        description="Stipendio gennaio",
        postings=[
            {"account_id": cc.id, "amount": Decimal("2500.00")},
            {"account_id": stip.id, "amount": Decimal("-2500.00")},
        ],
    )
    assert tx.id is not None
    assert len(tx.postings) == 2

    # Saldo del conto corrente aggiornato
    bal = account_balance(db, cc.id)
    assert bal == Decimal("3500.00")  # 1000 apertura + 2500 accredito


def test_double_entry_unbalanced_raises(db):
    cc = _make_account(db, "Conto Corrente", "asset")
    stip = _make_account(db, "Stipendio", "income")

    posting_objs = [
        Posting(account_id=cc.id, amount=Decimal("100.00")),
        Posting(account_id=stip.id, amount=Decimal("-50.00")),  # non bilanciato
    ]
    with pytest.raises(LedgerError):
        validate_transaction_postings(posting_objs)


def test_net_worth(db):
    cc = _make_account(db, "Conto Corrente", "asset", "5000")
    mutuo = _make_account(db, "Mutuo", "liability", "100000")

    # Rimborso di 3000 di mutuo: il conto corrente scende, la passivita' scende
    create_transaction(
        db,
        date=datetime(2024, 2, 1),
        description="Rimborso quota mutuo",
        postings=[
            {"account_id": cc.id, "amount": Decimal("-3000.00")},
            {"account_id": mutuo.id, "amount": Decimal("3000.00")},
        ],
    )

    # asset: 5000 - 3000 = 2000 ; liability: 100000 - 3000 = 97000
    assert account_balance(db, cc.id) == Decimal("2000")
    assert account_balance(db, mutuo.id) == Decimal("97000")
    assert net_worth(db) == Decimal("-95000")
