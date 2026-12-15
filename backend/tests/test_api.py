"""Test integrazione endpoint REST (FastAPI TestClient su SQLite)."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_create_and_list_accounts():
    # Crea conto
    resp = client.post(
        "/api/accounts/",
        json={"name": "Conto Prova", "type": "asset", "currency": "EUR", "opening_balance": "1000.00"},
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["name"] == "Conto Prova"
    assert float(data["balance"]) == 1000.0

    # Lista conti
    resp = client.get("/api/accounts/")
    assert resp.status_code == 200
    accounts = resp.json()
    assert any(a["name"] == "Conto Prova" for a in accounts)


def test_register_transaction_balanced():
    # Crea due conti
    c1 = client.post("/api/accounts/", json={"name": "C1", "type": "asset", "opening_balance": "0"}).json()
    c2 = client.post("/api/accounts/", json={"name": "C2", "type": "income", "opening_balance": "0"}).json()

    resp = client.post(
        "/api/transactions/",
        json={
            "date": "2024-03-01T10:00:00",
            "description": "Movimento prova",
            "postings": [
                {"account_id": c1["id"], "amount": "500.00"},
                {"account_id": c2["id"], "amount": "-500.00"},
            ],
        },
    )
    assert resp.status_code == 201, resp.text
    tx = resp.json()
    assert len(tx["postings"]) == 2


def test_register_transaction_unbalanced_rejected():
    c1 = client.post("/api/accounts/", json={"name": "C3", "type": "asset", "opening_balance": "0"}).json()
    c2 = client.post("/api/accounts/", json={"name": "C4", "type": "income", "opening_balance": "0"}).json()

    resp = client.post(
        "/api/transactions/",
        json={
            "date": "2024-03-01T10:00:00",
            "description": "Non bilanciato",
            "postings": [
                {"account_id": c1["id"], "amount": "500.00"},
                {"account_id": c2["id"], "amount": "-100.00"},
            ],
        },
    )
    assert resp.status_code == 400, resp.text


def test_amortization_endpoint():
    resp = client.post(
        "/api/planning/amortization",
        json={
            "principal": "100000",
            "annual_rate": "3.0",
            "months": 120,
            "start_date": "2024-01-01T00:00:00",
            "method": "french",
        },
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["months"] == 120
    assert data["entries"][-1]["remaining_balance"] == 0.0


def test_simulation_endpoint():
    resp = client.post(
        "/api/simulations/run",
        json={
            "initial_capital": 10000,
            "monthly_contribution": 500,
            "years": 10,
            "seed": 42,
            "n_paths": 1000,
        },
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert len(data["p50"]) == 10 * 12 + 1
    assert data["p10"][0] <= data["p50"][0] <= data["p90"][0]


def test_default_params():
    resp = client.get("/api/simulations/default-params")
    assert resp.status_code == 200
    data = resp.json()
    assert abs(data["equity_pct"] + data["bond_pct"] + data["cash_pct"] - 100.0) < 0.01
