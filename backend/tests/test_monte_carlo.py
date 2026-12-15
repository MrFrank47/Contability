"""Test riproducibilita' (seed), percentili e ribilanciamento Monte Carlo."""

from __future__ import annotations

from app.core.monte_carlo import run_simulation, MonteCarloParams, default_params


def test_seed_reproducibility():
    p = MonteCarloParams(initial_capital=10000, monthly_contribution=500, years=10, seed=7, n_paths=1000)
    r1 = run_simulation(p)
    r2 = run_simulation(p)
    assert r1.p50 == r2.p50
    assert r1.mean == r2.mean


def test_different_seed_different_result():
    p1 = MonteCarloParams(initial_capital=10000, monthly_contribution=500, years=10, seed=1, n_paths=1000)
    p2 = MonteCarloParams(initial_capital=10000, monthly_contribution=500, years=10, seed=2, n_paths=1000)
    r1 = run_simulation(p1)
    r2 = run_simulation(p2)
    # Con seed diversi le traiettorie differiscono (probabilmente)
    assert r1.p50 != r2.p50 or r1.sample_paths != r2.sample_paths


def test_percentile_ordering():
    p = MonteCarloParams(initial_capital=20000, monthly_contribution=300, years=15, seed=42, n_paths=2000)
    r = run_simulation(p)
    for p10, p25, p50, p75, p90 in zip(r.p10, r.p25, r.p50, r.p75, r.p90):
        assert p10 <= p25 <= p50 <= p75 <= p90


def test_growth_positive_contributions():
    p = MonteCarloParams(initial_capital=10000, monthly_contribution=500, years=20, seed=42, n_paths=2000)
    r = run_simulation(p)
    # Il patrimonio mediano finale dovrebbe essere superiore al versato netto
    versato = p.initial_capital + p.monthly_contribution * p.years * 12
    assert r.p50[-1] > versato * 0.8  # margine di tolleranza stocastica


def test_rebalance_runs_without_error():
    for rebalance in ("none", "annual", "semiannual", "quarterly"):
        p = MonteCarloParams(initial_capital=5000, monthly_contribution=200, years=5, seed=3, n_paths=500, rebalance=rebalance)
        r = run_simulation(p)
        assert len(r.p50) == p.years * 12 + 1


def test_target_success_probability():
    p = MonteCarloParams(initial_capital=100000, monthly_contribution=0, years=1, seed=42, n_paths=2000, target=50000)
    r = run_simulation(p)
    assert r.success_probability is not None
    assert 0.0 <= r.success_probability <= 1.0


def test_default_params_sane():
    p = default_params()
    assert p.years > 0
    assert abs(p.equity_pct + p.bond_pct + p.cash_pct - 100.0) < 0.01
