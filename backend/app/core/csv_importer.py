"""Parser di estratti conto CSV + motore di auto-categorizzazione.

Funzionalita':
- Normalizzazione di formati data/valuta diversi
- Rilevazione duplicati tramite impronta SHA-256 deterministica di
  (account_id, data, importo, descrizione normalizzata, indice giornaliero)
- Assegnazione automatica della contropartita tramite regole regex/keyword

Zero dati bancari reali: i file CSV di esempio sono sintetici.
"""

from __future__ import annotations

import csv
import hashlib
import io
import re
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Iterable


@dataclass
class CsvTransaction:
    date: datetime
    amount: Decimal          # positivo = entrata, negativo = uscita (segno del file)
    description: str
    raw_row: dict


def normalize_description(text: str) -> str:
    """Normalizza una descrizione per il confronto e l'hashing."""
    text = text.strip().lower()
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"[^\w\sàèéìòù]", "", text)
    return text


def parse_date(value: str) -> datetime:
    """Prova vari formati di data comuni (ISO, DD/MM/YYYY, MM/DD/YYYY, DD-MM-YYYY)."""
    value = value.strip()
    formats = (
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%m/%d/%Y",
        "%d-%m-%Y",
        "%Y/%m/%d",
        "%d.%m.%Y",
    )
    for fmt in formats:
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    raise ValueError(f"Formato data non riconosciuto: {value!r}")


def parse_amount(value: str) -> Decimal:
    """Parsa un importo gestendo separatori migliaia e decimali europei/USA."""
    value = value.strip()
    # Rimuovi simboli valuta e spazi
    value = re.sub(r"[€$£¥]\s*", "", value)
    # Rileva formato europeo: "1.234,56" oppure "1.234.567,89"
    if "," in value and "." in value:
        if value.rfind(",") > value.rfind("."):
            # Europeo: punto migliaia, virgola decimale
            value = value.replace(".", "").replace(",", ".")
        else:
            # USA: virgola migliaia, punto decimale
            value = value.replace(",", "")
    elif "," in value:
        # Potrebbe essere solo decimale europeo "1234,56"
        parts = value.split(",")
        if len(parts[-1]) <= 2:
            value = value.replace(",", ".")
        else:
            value = value.replace(",", "")
    try:
        return Decimal(value)
    except InvalidOperation as exc:
        raise ValueError(f"Importo non valido: {value!r}") from exc


def detect_header(reader: csv.reader) -> list[str]:
    """Restituisce l'intestazione normalizzata (lowercase, spazi rimossi)."""
    header = next(reader)
    return [re.sub(r"\s+", " ", h.strip().lower()) for h in header]


def parse_csv(
    content: str,
    *,
    date_column: str | None = None,
    amount_column: str | None = None,
    description_column: str | None = None,
    delimiter: str | None = None,
) -> list[CsvTransaction]:
    """Parsa il contenuto CSV e restituisce una lista di transazioni normalizzate.

    Se ``delimiter`` non e' specificato, viene rilevato automaticamente tra
    virgola, punto e virgola e tabulazione (utile per CSV bancari europei).
    """
    if delimiter is None:
        first_line = content.splitlines()[0] if content.strip() else ","
        candidates = [",", ";", "\t"]
        delimiter = max(candidates, key=lambda d: first_line.count(d))
        if first_line.count(delimiter) == 0:
            delimiter = ","

    reader = csv.reader(io.StringIO(content), delimiter=delimiter)
    header = detect_header(reader)

    # Mappatura colonne: cerca per nome se non specificato
    def find_column(preferred: str | None, candidates: Iterable[str]) -> int:
        if preferred and preferred in header:
            return header.index(preferred)
        for cand in candidates:
            if cand in header:
                return header.index(cand)
        raise ValueError(f"Colonna non trovata tra {list(candidates)}")

    date_idx = find_column(date_column, ("data", "date", "data contabile", "data operazione"))
    amount_idx = find_column(amount_column, ("importo", "amount", "valore", "somma"))
    desc_idx = find_column(description_column, ("descrizione", "description", "causale", "narrazione", "memo"))

    transactions: list[CsvTransaction] = []
    for row in reader:
        if not row or all(not cell.strip() for cell in row):
            continue
        try:
            dt = parse_date(row[date_idx])
            amount = parse_amount(row[amount_idx])
            description = row[desc_idx].strip()
        except (ValueError, IndexError):
            continue
        transactions.append(
            CsvTransaction(
                date=dt,
                amount=amount,
                description=description,
                raw_row={header[i]: row[i] if i < len(row) else "" for i in range(len(header))},
            )
        )
    return transactions


def transaction_fingerprint(
    account_id: int,
    date: datetime,
    amount: Decimal,
    description: str,
    occurrence_index_in_day: int = 0,
) -> str:
    """Impronta SHA-256 deterministica per la deduplicazione.

    Include un indice progressivo giornaliero per consentire acquisti
    legittimi identici nello stesso giorno (es. due caffe da 1.20 euro).
    """
    normalized = normalize_description(description)
    amount_str = str(amount)
    date_str = date.strftime("%Y-%m-%d")
    payload = f"{account_id}|{date_str}|{amount_str}|{normalized}|{occurrence_index_in_day}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@dataclass
class CategorizationRule:
    name: str
    pattern: str          # regex o keyword
    is_regex: bool = False
    target_account_id: int | None = None  # contropartita suggerita
    category: str | None = None

    def matches(self, description: str) -> bool:
        text = normalize_description(description)
        if self.is_regex:
            return re.search(self.pattern, text, re.IGNORECASE) is not None
        return self.pattern.lower() in text


def categorize(description: str, rules: list[CategorizationRule]) -> CategorizationRule | None:
    """Restituisce la prima regola che matcha la descrizione, altrimenti None."""
    for rule in rules:
        if rule.matches(description):
            return rule
    return None


def deduplicate(
    transactions: list[CsvTransaction],
    existing_fingerprints: set[str],
    account_id: int,
) -> tuple[list[CsvTransaction], list[CsvTransaction]]:
    """Separa le transazioni in nuove e duplicati in base all'impronta.

    Gestisce acquisti identici nello stesso giorno tramite un contatore
    progressivo giornaliero.
    """
    new: list[CsvTransaction] = []
    duplicates: list[CsvTransaction] = []
    daily_counters: dict[str, int] = {}

    for tx in transactions:
        base_key = f"{account_id}|{tx.date.strftime('%Y-%m-%d')}|{tx.amount}|{normalize_description(tx.description)}"
        idx = daily_counters.get(base_key, 0)
        fingerprint = transaction_fingerprint(
            account_id, tx.date, tx.amount, tx.description, occurrence_index_in_day=idx
        )
        daily_counters[base_key] = idx + 1

        if fingerprint in existing_fingerprints:
            duplicates.append(tx)
        else:
            existing_fingerprints.add(fingerprint)
            new.append(tx)

    return new, duplicates
