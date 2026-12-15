"""Endpoint esecuzione e confronto scenari Monte Carlo."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.db.models import Scenario, SimulationResult
from app.schemas import SimulationRequest, SimulationResultOut
from app.core.monte_carlo import run_simulation, default_params, MonteCarloParams

router = APIRouter()


@router.post("/run", response_model=SimulationResultOut, tags=["simulations"])
def run_simulation_endpoint(payload: SimulationRequest, db: Session = Depends(get_db)):
    # Validazione che le percentuali di allocazione sommino a 100
    alloc_sum = payload.equity_pct + payload.bond_pct + payload.cash_pct
    if abs(alloc_sum - 100.0) > 0.5:
        raise HTTPException(
            status_code=400,
            detail=f"L'asset allocation deve sommare a 100 (attuale: {alloc_sum})",
        )

    params = MonteCarloParams(
        initial_capital=payload.initial_capital,
        monthly_contribution=payload.monthly_contribution,
        years=payload.years,
        seed=payload.seed,
        n_paths=payload.n_paths,
        equity_pct=payload.equity_pct,
        bond_pct=payload.bond_pct,
        cash_pct=payload.cash_pct,
        equity_return=payload.equity_return,
        equity_vol=payload.equity_vol,
        bond_return=payload.bond_return,
        bond_vol=payload.bond_vol,
        cash_return=payload.cash_return,
        cash_vol=payload.cash_vol,
        inflazione=payload.inflazione,
        tax_on_gains=payload.tax_on_gains,
        rebalance=payload.rebalance,  # type: ignore[arg-type]
        prelievo_mensile=payload.prelievo_mensile,
    )
    if payload.target is not None:
        params.target = payload.target

    result = run_simulation(params)

    # Salva lo scenario e il risultato (opzionale, per storico)
    try:
        scenario = Scenario(
            name=f"Simulazione {payload.years} anni",
            parameters=payload.model_dump_json(),
        )
        db.add(scenario)
        db.flush()
        sim_result = SimulationResult(
            scenario_id=scenario.id,
            result_json=result.model_dump_json(),
        )
        db.add(sim_result)
        db.commit()
    except Exception:
        # Non bloccare la risposta se il salvataggio storico fallisce
        db.rollback()

    return SimulationResultOut(
        months=result.months,
        years=result.years,
        p10=result.p10,
        p25=result.p25,
        p50=result.p50,
        p75=result.p75,
        p90=result.p90,
        mean=result.mean,
        p50_real=result.p50_real,
        mean_real=result.mean_real,
        sample_paths=result.sample_paths,
        success_probability=result.success_probability,
        target=result.target,
    )


@router.get("/default-params", tags=["simulations"])
def get_default_params():
    p = default_params()
    return {
        "initial_capital": p.initial_capital,
        "monthly_contribution": p.monthly_contribution,
        "years": p.years,
        "seed": p.seed,
        "n_paths": p.n_paths,
        "equity_pct": p.equity_pct,
        "bond_pct": p.bond_pct,
        "cash_pct": p.cash_pct,
        "equity_return": p.equity_return,
        "equity_vol": p.equity_vol,
        "bond_return": p.bond_return,
        "bond_vol": p.bond_vol,
        "cash_return": p.cash_return,
        "cash_vol": p.cash_vol,
        "inflazione": p.inflazione,
        "tax_on_gains": p.tax_on_gains,
        "rebalance": p.rebalance,
        "prelievo_mensile": p.prelievo_mensile,
    }
