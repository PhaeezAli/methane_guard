from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_dashboard_contains_alert_and_kpis() -> None:
    response = client.get("/api/dashboard")
    assert response.status_code == 200
    payload = response.json()
    assert payload["kpis"]["active_sensors"] >= 8
    assert payload["kpis"]["highest_methane_ppm"] > 2.5
    assert len(payload["alerts"]) >= 1
    assert payload["alerts"][0]["confidence"] >= 0.35


def test_clean_scenario_does_not_raise_false_alerts() -> None:
    response = client.post(
        "/api/scenarios",
        json={"source_asset_id": "COMP-01", "emission_rate_kg_hr": 0, "duration_hours": 4},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["alerts"] == []
    assert payload["kpis"]["open_alerts"] == 0


def test_injected_leak_is_detected() -> None:
    response = client.post(
        "/api/scenarios",
        json={"source_asset_id": "PIPE-4A", "emission_rate_kg_hr": 55, "duration_hours": 6},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["leak_event"]["source_asset_id"] == "PIPE-4A"
    assert len(payload["alerts"]) == 1
    assert payload["alerts"][0]["emission_rate_kg_hr"] > 20


def test_report_csv_exports_metrics() -> None:
    response = client.get("/api/reports/emissions.csv?window=daily")
    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]
    assert "methane_kg_estimated" in response.text
