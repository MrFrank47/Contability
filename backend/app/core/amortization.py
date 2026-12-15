"""Piani di ammortamento per mutui e prestiti.

Implementa l'ammortamento alla francese (rata costante), alla tedesca /
italiana (quota capitale costante), gestione del tasso variabile, ricalcolo
della rata o della durata in caso di versamenti aggiuntivi e separazione
quota capitale / quota interessi.

Tutti gli importi usano ``decimal.Decimal``.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Literal


def quantize(amount: Decimal) -> Decimal:
    return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


@dataclass
class AmortizationScheduleEntry:
    payment_number: int
    payment_date: date
    payment: Decimal          # rata totale
    principal: Decimal        # quota capitale
    interest: Decimal         # quota interessi
    extra_payment: Decimal    # estinzione parziale anticipata
    remaining_balance: Decimal


@dataclass
class AmortizationResult:
    entries: list[AmortizationScheduleEntry]
    total_paid: Decimal
    total_interest: Decimal
    total_principal: Decimal
    months: int


def _add_months(d: date, months: int) -> date:
    """Aggiunge un numero di mesi gestendo il fine mese (clamp all'ultimo giorno valido)."""
    year = d.year + (d.month - 1 + months) // 12
    month = (d.month - 1 + months) % 12 + 1
    day = min(d.day, _last_day_of_month(year, month))
    return date(year, month, day)


def _last_day_of_month(year: int, month: int) -> int:
    if month == 12:
        next_month = date(year + 1, 1, 1)
    else:
        next_month = date(year, month + 1, 1)
    return (next_month - timedelta(days=1)).day


def french_rate(
    principal: Decimal,
    annual_rate: Decimal,
    months: int,
) -> Decimal:
    """Rata costante (ammortamento alla francese).

    Rata = P * r / (1 - (1 + r) ^ -n), con r = tasso mensile.
    """
    if months <= 0:
        raise ValueError("Il numero di rate deve essere positivo")
    r = annual_rate / Decimal(12) / Decimal(100)
    if r == 0:
        return principal / months
    one_plus_r = Decimal(1) + r
    factor = one_plus_r ** (-months)
    payment = principal * r / (Decimal(1) - factor)
    return quantize(payment)


def german_rate(
    principal: Decimal,
    annual_rate: Decimal,
    months: int,
) -> Decimal:
    """Prima rata di un ammortamento alla tedesca (quota capitale costante).

    La prima rata include la quota capitale fissa (P/n) piu' gli interessi
    sull'intero capitale iniziale. Le rate successive decrescono.
    """
    if months <= 0:
        raise ValueError("Il numero di rate deve essere positivo")
    principal_portion = principal / months
    r = annual_rate / Decimal(12) / Decimal(100)
    first_interest = principal * r
    return quantize(principal_portion + first_interest)


def build_schedule(
    *,
    principal: Decimal,
    annual_rate: Decimal,
    months: int,
    start_date: date,
    method: Literal["french", "german"] = "french",
    extra_payments: dict[int, Decimal] | None = None,
    recalc_on_extra: Literal["none", "reduce_term", "reduce_payment"] = "none",
) -> AmortizationResult:
    """Costruisce il piano di ammortamento mese per mese.

    Parametri:
    - principal: capitale iniziale
    - annual_rate: tasso annuo percentuale (es. 3.5 per il 3.5%)
    - months: durata in mesi
    - start_data: data della prima rata
    - method: "french" (rata costante) o "german" (quota capitale costante)
    - extra_payments: mappa {numero_rata: importo_estinzione_anticipata}
    - recalc_on_extra: come ricalcolare dopo un'estinzione anticipata
    """
    if months <= 0:
        raise ValueError("Durata non valida")
    if principal <= 0:
        raise ValueError("Capitale non valido")

    extra_payments = extra_payments or {}
    entries: list[AmortizationScheduleEntry] = []
    balance = principal
    payment_number = 0
    current_date = start_date

    # Rata iniziale di riferimento
    if method == "french":
        base_payment = french_rate(principal, annual_rate, months)
    else:
        base_payment = german_rate(principal, annual_rate, months)

    while balance > Decimal("0.005") and payment_number < months * 2:  # sicurezza contro loop infiniti
        payment_number += 1
        if payment_number > months * 2:
            break

        r = annual_rate / Decimal(12) / Decimal(100)
        interest = quantize(balance * r)

        if method == "french":
            payment = base_payment
            principal_portion = quantize(payment - interest)
        else:  # german
            principal_portion = quantize(principal / months)
            payment = quantize(principal_portion + interest)

        # Ultima rata (o residuo minimo): chiudi esattamente il capitale residuo
        # evitando rate fantasma da pochi centesimi per arrotondamento.
        if payment_number >= months or principal_portion >= balance:
            principal_portion = balance
            payment = quantize(principal_portion + interest)

        extra = quantize(extra_payments.get(payment_number, Decimal("0")))
        total_principal_reduction = principal_portion + extra
        if total_principal_reduction > balance:
            total_principal_reduction = balance
            extra = total_principal_reduction - principal_portion

        new_balance = quantize(balance - total_principal_reduction)

        entries.append(
            AmortizationScheduleEntry(
                payment_number=payment_number,
                payment_date=current_date,
                payment=quantize(payment),
                principal=principal_portion,
                interest=interest,
                extra_payment=extra,
                remaining_balance=new_balance,
            )
        )

        balance = new_balance
        current_date = _add_months(current_date, 1)

        # Ricalcolo opzionale dopo estinzione anticipata
        if extra > 0 and recalc_on_extra != "none" and balance > Decimal("0.005"):
            remaining_months = months - payment_number
            if recalc_on_extra == "reduce_term":
                # stessa rata, durata ridotta: non cambiamo base_payment, il loop continua con saldo ridotto
                pass
            elif recalc_on_extra == "reduce_payment":
                # riduci la rata mantenendo la durata residua
                if method == "french":
                    base_payment = french_rate(balance, annual_rate, remaining_months)
                else:
                    base_payment = german_rate(balance, annual_rate, remaining_months)

    total_paid = sum((e.payment for e in entries), Decimal("0"))
    total_interest = sum((e.interest for e in entries), Decimal("0"))
    total_principal = sum((e.principal for e in entries), Decimal("0"))

    return AmortizationResult(
        entries=entries,
        total_paid=quantize(total_paid),
        total_interest=quantize(total_interest),
        total_principal=quantize(total_principal),
        months=len(entries),
    )
