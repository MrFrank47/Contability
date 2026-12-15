"""Generatore di dataset sintetici realistici.

Popola il database con un profilo fittizio coerente (3+ anni di storico):
- stipendio mensile, affitto, utenze, spese variabili
- un mutuo in corso e un portafoglio ETF

Zero dati bancari reali: tutti i valori sono inventati a scopo di test e demo.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.recurrence import expand_recurring_rule
from app.db.models import Account, Posting, RecurringRule, Transaction
from app.core.ledger import create_transaction


def _money(value: float) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"))


def seed_synthetic_data(db: Session) -> None:
    """Crea conti, regole ricorrenti e lo storico sintetico degli ultimi 3 anni."""
    # ------------------------------------------------------------------
    # 1. Conti
    # ------------------------------------------------------------------
    conti_corrente = Account(name="Conto Corrente Principale", type="asset", currency="EUR", opening_balance=_money(4500.00))
    carta_credito = Account(name="Carta di Credito", type="liability", currency="EUR", opening_balance=_money(0.00))
    conto_deposito = Account(name="Conto Deposito", type="asset", currency="EUR", opening_balance=_money(12000.00))
    portafoglio_etf = Account(name="Portafoglio ETF", type="asset", currency="EUR", opening_balance=_money(25000.00))
    mutuo = Account(name="Mutuo Prima Casa", type="liability", currency="EUR", opening_balance=_money(140000.00))
    stipendio = Account(name="Stipendio", type="income", currency="EUR", opening_balance=_money(0.00))
    affitto = Account(name="Affitto", type="expense", currency="EUR", opening_balance=_money(0.00))
    utenze = Account(name="Utenze e Bollette", type="expense", currency="EUR", opening_balance=_money(0.00))
    spesa_alimentare = Account(name="Spesa Alimentare", type="expense", currency="EUR", opening_balance=_money(0.00))
    trasporti = Account(name="Trasporti", type="expense", currency="EUR", opening_balance=_money(0.00))
    svago = Account(name="Svago e Tempo Libero", type="expense", currency="EUR", opening_balance=_money(0.00))

    db.add_all([
        conti_corrente, carta_credito, conto_deposito, portafoglio_etf, mutuo,
        stipendio, affitto, utenze, spesa_alimentare, trasporti, svago,
    ])
    db.flush()

    CC = conti_corrente.id
    CARTA = carta_credito.id
    DEPOSITO = conto_deposito.id
    ETF = portafoglio_etf.id
    MUTUO = mutuo.id
    STIPENDIO = stipendio.id
    AFFITTO = affitto.id
    UTENZE = utenze.id
    SPESA = spesa_alimentare.id
    TRASPORTI = trasporti.id
    SVAGO = svago.id

    # ------------------------------------------------------------------
    # 2. Regole ricorrenti (deterministiche)
    # ------------------------------------------------------------------
    oggi = date.today()
    tre_anni_fa = date(oggi.year - 3, oggi.month, oggi.day)

    regole = [
        # (descrizione, importo, frequenza, giorno, conto, conto_contropartita)
        ("Stipendio mensile", _money(2800.00), "monthly", 25, CC, STIPENDIO),
        ("Affitto casa", _money(-900.00), "monthly", 1, CC, AFFITTO),
        ("Utenze e bollette", _money(-180.00), "monthly", 15, CC, UTENZE),
        ("Spesa alimentare", _money(-420.00), "monthly", 28, CC, SPESA),
        ("Trasporti e carburante", _money(-120.00), "monthly", 5, CC, TRASPORTI),
        ("Svago e ristoranti", _money(-160.00), "monthly", 20, CC, SVAGO),
        ("Rata mutuo prima casa", _money(-750.00), "monthly", 1, CC, MUTUO),
        ("Piano di accumulo ETF", _money(-300.00), "monthly", 27, CC, ETF),
        ("Interessi conto deposito", _money(15.00), "monthly", 30, DEPOSITO, CC),
    ]

    for descrizione, importo, freq, giorno, conto_id, contropartita_id in regole:
        # Registra la regola ricorrente
        regola = RecurringRule(
            account_id=conto_id,
            description=descrizione,
            amount=importo,
            frequency=freq,
            day_of_month=giorno,
            start_date=datetime.combine(tre_anni_fa, datetime.min.time()),
            end_date=None,
            next_run_date=None,
            is_active=True,
        )
        db.add(regola)

        # Crea anche le transazioni storiche per gli ultimi 3 anni (semplificato:
        # generiamo una media di 12 transazioni per anno per regola, per non
        # appesantire il DB demo)
        for anno_offset in range(3):
            anno = tre_anni_fa.year + anno_offset
            for mese in range(1, 13):
                try:
                    g = min(giorno, [31, 29 if (anno % 4 == 0 and anno % 100 != 0) or anno % 400 == 0 else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][mese - 1])
                except IndexError:
                    g = giorno
                data_occ = date(anno, mese, g)
                if data_occ > oggi:
                    continue
                create_transaction(
                    db,
                    date=datetime.combine(data_occ, datetime.min.time()),
                    description=descrizione,
                    reference="synthetic",
                    postings=[
                        {"account_id": conto_id, "amount": importo},
                        {"account_id": contropartita_id, "amount": -importo},
                    ],
                )

    db.commit()


def clear_all_data(db: Session) -> None:
    """Rimuove tutti i dati (uso solo per test/reset)."""
    db.query(Posting).delete()
    db.query(Transaction).delete()
    db.query(RecurringRule).delete()
    db.query(Account).delete()
    db.commit()
