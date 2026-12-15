"""Test formule finanziarie e piani di rimborso (ammortamento)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from app.core.amortization import (
    french_rate,
    german_rate,
    build_schedule,
)


def test_french_rate_positive():
    rata = french_rate(Decimal("100000"), Decimal("3.0"), 120)
    assert rata > Decimal("0")
    # Rata per 100k al 3% su 10 anni e' circa 965.62
    assert Decimal("900") < rata < Decimal("1100")


def test_french_schedule_balances_to_zero():
    res = build_schedule(
        principal=Decimal("10000"),
        annual_rate=Decimal("0.0"),
        months=12,
        start_date=date(2024, 1, 1),
        method="french",
    )
    # A tasso zero il capitale residuo finale deve essere 0
    assert res.entries[-1].remaining_balance == Decimal("0.00")
    assert res.months == 12


def test_german_schedule_constant_principal():
    res = build_schedule(
        principal=Decimal("12000"),
        annual_rate=Decimal("0.0"),
        months=12,
        start_date=date(2024, 1, 1),
        method="german",
    )
    # Quota capitale costante = 1000 al mese
    for e in res.entries:
        assert e.principal == Decimal("1000.00")


def test_extra_payment_reduces_balance():
    res = build_schedule(
        principal=Decimal("10000"),
        annual_rate=Decimal("0.0"),
        months=12,
        start_date=date(2024, 1, 1),
        method="french",
        extra_payments={1: Decimal("5000")},
    )
    # Dopo la prima rata con estinzione di 5000, saldo fortemente ridotto
    assert res.entries[0].remaining_balance < Decimal("5000")


def test_month_end_clamp():
    # 31 gennaio + 1 mese -> 28/29 febbraio (non 31 febbraio)
    from app.core.amortization import _add_months
    d = _add_months(date(2024, 1, 31), 1)
    assert d == date(2024, 2, 29)  # 2024 e' bisestile
    d2 = _add_months(date(2023, 1, 31), 1)
    assert d2 == date(2023, 2, 28)
