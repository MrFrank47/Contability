"""Simulatore stocastico vettorizzato (Monte Carlo).

Esegue N simulazioni mese per mese su piu' classi di attivo (azionario,
obbligazionario, liquidita'), applicando shock di inflazione,
prelievi/versamenti periodici, imposta sul capital gain e ribilanciamento
periodico del portafoglio.

Restituisce solo i dati aggregati (percentili P10/P25/P50/P75/P90, media e
qualche traiettoria campione) per non inviare milioni di punti grezzi al
frontend.

Gli importi statistici usano float64 (NumPy); la contabilita' resta su Decimal.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np


@dataclass
class MonteCarloParams:
    initial_capital: float          # capitale iniziale (€)
    monthly_contribution: float     # contributo mensile (€), positivo = versamento
    years: int                      # orizzonte temporale
    seed: int = 42
    n_paths: int = 5000             # numero di traiettorie

    # Asset allocation (percentuali che sommano a 100)
    equity_pct: float = 60.0
    bond_pct: float = 30.0
    cash_pct: float = 10.0

    # Rendimenti attesi annui (%) e volatilita' annua (%)
    equity_return: float = 7.0
    equity_vol: float = 18.0
    bond_return: float = 2.5
    bond_vol: float = 5.0
    cash_return: float = 1.0
    cash_vol: float = 0.5

    inflazione: float = 2.0         # inflazione annua (%)
    tax_on_gains: float = 26.0      # tassazione sulle plusvalenze (%)

    # Ribilanciamento: "none", "annual", "semiannual", "quarterly"
    rebalance: Literal["none", "annual", "semiannual", "quarterly"] = "annual"
    prelievo_mensile: float = 0.0   # prelievo fisso mensile (€), positivo = uscita
    target: float | None = None     # obiettivo patrimonio finale (€) per probabilita' di successo


@dataclass
class MonteCarloResult:
    months: int
    years: int
    # Serie temporali aggregate (lunghezza = months + 1)
    p10: list[float]
    p25: list[float]
    p50: list[float]
    p75: list[float]
    p90: list[float]
    mean: list[float]
    # Valori reali attualizzati (potere d'acquisto odierno)
    p50_real: list[float]
    mean_real: list[float]
    # Traiettorie campione (prime k, per sovrapposizione UI)
    sample_paths: list[list[float]]
    # Probabilita' di successo obiettivo (patrimonio > target alla fine)
    success_probability: float | None = None
    target: float | None = None


def _monthly_from_annual_return(annual_return_pct: float) -> float:
    return annual_return_pct / 100.0 / 12.0


def _monthly_from_annual_vol(annual_vol_pct: float) -> float:
    return annual_vol_pct / 100.0 / np.sqrt(12.0)


def run_simulation(params: MonteCarloParams) -> MonteCarloResult:
    """Esegue la simulazione Monte Carlo vettorizzata."""
    rng = np.random.default_rng(params.seed)

    months = params.years * 12
    n = params.n_paths

    # Allocazione iniziale per classe di attivo
    alloc = np.array([
        params.equity_pct / 100.0,
        params.bond_pct / 100.0,
        params.cash_pct / 100.0,
    ])  # shape (3,)

    # Parametri mensili per classe
    monthly_returns = np.array([
        _monthly_from_annual_return(params.equity_return),
        _monthly_from_annual_return(params.bond_return),
        _monthly_from_annual_return(params.cash_return),
    ])
    monthly_vols = np.array([
        _monthly_from_annual_vol(params.equity_vol),
        _monthly_from_annual_vol(params.bond_vol),
        _monthly_from_annual_vol(params.cash_vol),
    ])

    # Shock inflazione mensile (costante)
    monthly_inflation = _monthly_from_annual_return(params.inflazione)

    # Valori per classe di attivo, shape (n_paths, 3)
    values = np.full((n, 3), params.initial_capital) * alloc

    # Contributi/prelievi mensili (applicati proporzionalmente all'allocazione target)
    monthly_net_flow = params.monthly_contribution - params.prelievo_mensile

    # Traiettorie storiche per percentile: shape (months + 1, n_paths)
    history = np.zeros((months + 1, n))
    history[0] = values.sum(axis=1)

    # Indici mesi per ribilanciamento
    rebalance_every = {"none": None, "annual": 12, "semiannual": 6, "quarterly": 3}[params.rebalance]

    for m in range(1, months + 1):
        # Rendimenti stocastici per classe (correlazione semplificata: indipendenti)
        shocks = rng.standard_normal((n, 3))
        monthly_r = monthly_returns + shocks * monthly_vols  # shape (n, 3)

        # Applica rendimenti ai valori per classe
        values = values * (1.0 + monthly_r)

        # Contributo/prelievo netto mensile distribuito sull'allocazione attuale
        if monthly_net_flow != 0:
            values = values + monthly_net_flow * alloc

        # Tassazione sulle plusvalenze: applicata sui guadagni realizzati del mese
        # (semplificazione: tassa sul incremento positivo per classe)
        gains = values - (values / (1.0 + monthly_r))  # approssimazione del guadagno del mese
        taxable = np.maximum(gains, 0.0)
        tax = taxable * (params.tax_on_gains / 100.0)
        values = values - tax * alloc  # tassa riproporzionata

        # Ribilanciamento periodico verso l'allocazione target
        if rebalance_every is not None and m % rebalance_every == 0:
            total = values.sum(axis=1, keepdims=True)
            total = np.where(total == 0, 1.0, total)
            values = total * alloc

        history[m] = values.sum(axis=1)

    # Percentili anno per mese
    p10 = np.percentile(history, 10, axis=1).tolist()
    p25 = np.percentile(history, 25, axis=1).tolist()
    p50 = np.percentile(history, 50, axis=1).tolist()
    p75 = np.percentile(history, 75, axis=1).tolist()
    p90 = np.percentile(history, 90, axis=1).tolist()
    mean = history.mean(axis=1).tolist()

    # Valori reali attualizzati (potere d'acquisto odierno)
    discount = (1.0 + monthly_inflation) ** np.arange(months + 1)
    p50_real = (np.array(p50) / discount).tolist()
    mean_real = (np.array(mean) / discount).tolist()

    # Traiettorie campione (prime 5)
    sample_paths = history[:, :5].T.tolist()

    result = MonteCarloResult(
        months=months,
        years=params.years,
        p10=[float(v) for v in p10],
        p25=[float(v) for v in p25],
        p50=[float(v) for v in p50],
        p75=[float(v) for v in p75],
        p90=[float(v) for v in p90],
        mean=[float(v) for v in mean],
        p50_real=[float(v) for v in p50_real],
        mean_real=[float(v) for v in mean_real],
        sample_paths=[[float(v) for v in row] for row in sample_paths],
    )

    # Probabilita' di successo obiettivo (se definita)
    if params.target is not None:
        final = history[-1]
        result.success_probability = float(np.mean(final > params.target))
        result.target = params.target

    return result


def default_params() -> MonteCarloParams:
    return MonteCarloParams(
        initial_capital=10000.0,
        monthly_contribution=500.0,
        years=20,
        seed=42,
        n_paths=5000,
    )
