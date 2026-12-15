"""Espansione temporale delle transazioni ricorrenti.

Dato un intervallo di date e una regola (mensile, settimanale, trimestrale,
annuale) genera le istanze future o consolidate di entrate/uscite ricorrenti.

Gestisce esplicitamente il fine mese: una ricorrenza fissata al giorno 31
viene clampata all'ultimo giorno valido del mese (es. 28/29 febbraio),
mantenendo il giorno originale per i mesi successivi.
"""

from __future__ import annotations

from calendar import monthrange
from datetime import date, datetime, timedelta
from typing import Iterator


def last_day_of_month(year: int, month: int) -> int:
    return monthrange(year, month)[1]


def clamp_day(year: int, month: int, day: int) -> int:
    """Restituisce il giorno valido massimo per il mese (clamp del giorno 31)."""
    return min(day, last_day_of_month(year, month))


def add_months(d: date, months: int) -> date:
    year = d.year + (d.month - 1 + months) // 12
    month = (d.month - 1 + months) % 12 + 1
    day = clamp_day(year, month, d.day)
    return date(year, month, day)


def next_occurrence(
    start_date: date,
    frequency: str,
    day_of_month: int | None = None,
    current: date | None = None,
) -> date:
    """Calcola la prossima occorrenza dopo ``current`` (o ``start_date``)."""
    base = current or start_date

    if frequency == "weekly":
        return base + timedelta(weeks=1)

    if frequency == "monthly":
        target_day = day_of_month if day_of_month is not None else base.day
        candidate = add_months(base, 1)
        # Se la data originale era l'ultimo giorno del mese, mantieni l'ultimo giorno
        if day_of_month is None and base.day == last_day_of_month(base.year, base.month):
            candidate = date(candidate.year, candidate.month, last_day_of_month(candidate.year, candidate.month))
        else:
            candidate = date(candidate.year, candidate.month, clamp_day(candidate.year, candidate.month, target_day))
        return candidate

    if frequency == "quarterly":
        target_day = day_of_month if day_of_month is not None else base.day
        candidate = add_months(base, 3)
        if day_of_month is None and base.day == last_day_of_month(base.year, base.month):
            candidate = date(candidate.year, candidate.month, last_day_of_month(candidate.year, candidate.month))
        else:
            candidate = date(candidate.year, candidate.month, clamp_day(candidate.year, candidate.month, target_day))
        return candidate

    if frequency == "yearly":
        target_day = day_of_month if day_of_month is not None else base.day
        try:
            candidate = date(base.year + 1, base.month, clamp_day(base.year + 1, base.month, target_day))
        except ValueError:
            candidate = date(base.year + 1, base.month, last_day_of_month(base.year + 1, base.month))
        return candidate

    raise ValueError(f"Frequenza non supportata: {frequency}")


def generate_occurrences(
    start_date: date,
    end_date: date,
    frequency: str,
    day_of_month: int | None = None,
    max_iterations: int = 1000,
) -> Iterator[date]:
    """Genera tutte le occorrenze da start_date a end_date incluse."""
    current = start_date
    count = 0
    while current <= end_date and count < max_iterations:
        yield current
        current = next_occurrence(start_date, frequency, day_of_month, current)
        count += 1


def expand_recurring_rule(
    *,
    amount: float,
    description: str,
    frequency: str,
    start_date: date,
    end_date: date | None = None,
    day_of_month: int | None = None,
) -> list[dict]:
    """Espande una regola di ricorrenza in una lista di transazioni da registrare.

    Restituisce una lista di dizionari con chiavi: date, description, amount.
    """
    if end_date is None:
        end_date = date.today() + timedelta(days=365)

    occurrences = []
    for occ in generate_occurrences(start_date, end_date, frequency, day_of_month):
        occurrences.append(
            {
                "date": occ,
                "description": description,
                "amount": amount,
            }
        )
    return occurrences
