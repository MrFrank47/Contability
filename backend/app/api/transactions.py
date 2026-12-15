"""Endpoint registrazione movimenti, filtri e importazione CSV."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.db.models import Transaction, Posting, Account
from app.schemas import TransactionCreate, TransactionOut
from app.core.ledger import create_transaction, validate_transaction_postings
from app.core.csv_importer import (
    parse_csv,
    CategorizationRule,
    categorize,
    transaction_fingerprint,
    normalize_description,
)

router = APIRouter()


@router.post("", response_model=TransactionOut, status_code=201, tags=["transactions"])
def register_transaction(payload: TransactionCreate, db: Session = Depends(get_db)):
    # Converti i posting in oggetti Posting per la validazione
    posting_objs = [
        Posting(account_id=p.account_id, amount=Decimal(str(p.amount))) for p in payload.postings
    ]
    try:
        validate_transaction_postings(posting_objs)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    try:
        transaction = create_transaction(
            db,
            date=payload.date,
            description=payload.description,
            reference=payload.reference,
            postings=[p.model_dump() for p in payload.postings],
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return transaction


@router.get("", response_model=List[TransactionOut], tags=["transactions"])
def list_transactions(
    db: Session = Depends(get_db),
    account_id: Optional[int] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    search: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
):
    query = db.query(Transaction)
    if account_id is not None:
        query = query.join(Posting).filter(Posting.account_id == account_id).distinct()
    if start_date is not None:
        query = query.filter(Transaction.date >= start_date)
    if end_date is not None:
        query = query.filter(Transaction.date <= end_date)
    if search is not None:
        like = f"%{search}%"
        query = query.filter(Transaction.description.ilike(like))

    transactions = (
        query.order_by(Transaction.date.desc(), Transaction.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return transactions


@router.get("/{transaction_id}", response_model=TransactionOut, tags=["transactions"])
def get_transaction(transaction_id: int, db: Session = Depends(get_db)):
    transaction = db.query(Transaction).filter(Transaction.id == transaction_id).first()
    if not transaction:
        raise HTTPException(status_code=404, detail="Transazione non trovata")
    return transaction


@router.post("/import/csv", tags=["transactions"])
async def import_csv(
    file: UploadFile = File(...),
    account_id: int = 0,
    db: Session = Depends(get_db),
):
    """Importa un CSV di estratto conto con deduplicazione e auto-categorizzazione.

    Per semplicita' demo: se ``account_id`` e' 0 viene usato il primo conto
    attivo trovato. Le regole di categorizzazione sono definite qui (da
    estendere con tabella dedicata in produzione).
    """
    content = (await file.read()).decode("utf-8")
    transactions = parse_csv(content)

    if not transactions:
        return {"imported": 0, "duplicates": 0, "detail": "Nessuna transazione valida trovata"}

    # Conto di destinazione di default
    if account_id == 0:
        default_account = db.query(Account).filter(Account.is_active == True).first()  # noqa: E712
        if not default_account:
            raise HTTPException(status_code=400, detail="Nessun conto attivo configurato")
        account_id = default_account.id

    # Impronte gia' presenti: salvate nel campo reference come "csv:<sha256>"
    existing_rows = (
        db.query(Transaction.reference)
        .filter(Transaction.reference.like("csv:%"))
        .all()
    )
    existing_fingerprints: set[str] = {r[0][4:] for r in existing_rows if r[0]}

    # Regole di auto-categorizzazione (esempio)
    rules = [
        CategorizationRule(name="Stipendio", pattern="stipendio", is_regex=False, category="entrate"),
        CategorizationRule(name="Affitto", pattern="affitto", is_regex=False, category="casa"),
        CategorizationRule(name="Utenze", pattern="utenze|enel|acqua|gas", is_regex=True, category="bollette"),
        CategorizationRule(name="Spesa", pattern="spesa|supermercato|conad|esselunga", is_regex=True, category="alimentari"),
        CategorizationRule(name="Mutuo", pattern="mutuo", is_regex=False, category="debito"),
        CategorizationRule(name="Svago", pattern="ristorante|pub|cinema", is_regex=True, category="svago"),
    ]

    # Contatore progressivo giornaliero per occorrenze identiche nello stesso giorno
    daily_counters: dict[str, int] = {}
    new_items = []
    duplicates_count = 0

    for tx in transactions:
        base_key = (
            f"{account_id}|{tx.date.strftime('%Y-%m-%d')}|{tx.amount}|"
            f"{normalize_description(tx.description)}"
        )
        idx = daily_counters.get(base_key, 0)
        daily_counters[base_key] = idx + 1
        fingerprint = transaction_fingerprint(
            account_id, tx.date, tx.amount, tx.description, occurrence_index_in_day=idx
        )
        if fingerprint in existing_fingerprints:
            duplicates_count += 1
        else:
            existing_fingerprints.add(fingerprint)
            new_items.append((tx, fingerprint))

    imported = 0
    for tx, fingerprint in new_items:
        rule = categorize(tx.description, rules)
        category = rule.category if rule and rule.category else ("entrate" if tx.amount > 0 else "altre spese")
        category_type = "income" if tx.amount > 0 else "expense"
        category_name = f"Categoria: {category}"

        category_account = db.query(Account).filter(Account.name == category_name).first()
        if category_account is None:
            category_account = Account(
                name=category_name,
                type=category_type,
                currency="EUR",
                opening_balance=Decimal("0"),
            )
            db.add(category_account)
            db.flush()

        # Partita doppia: conto di destinazione + contropartita di categoria
        create_transaction(
            db,
            date=tx.date,
            description=tx.description,
            reference=f"csv:{fingerprint}",
            postings=[
                {"account_id": account_id, "amount": tx.amount},
                {"account_id": category_account.id, "amount": -tx.amount},
            ],
        )
        imported += 1

    return {
        "imported": imported,
        "duplicates": duplicates_count,
        "total_parsed": len(transactions),
    }
