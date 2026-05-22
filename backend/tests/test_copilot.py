from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_copilot_sources_are_indexed() -> None:
    response = client.get("/api/copilot/sources")
    assert response.status_code == 200
    sources = response.json()
    assert len(sources) >= 2
    assert any(source["source_path"] == "README.md" for source in sources)


def test_chat_answers_live_dashboard_question() -> None:
    response = client.post(
        "/api/chat",
        json={"message": "Why is there an alert near COMP-01 and what should the LDAR crew do?"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["used_live_context"] is True
    assert payload["route"] in {"hybrid", "live_dashboard"}
    assert "LDAR" in payload["answer"] or "inspection" in payload["answer"]
    assert any(citation["source_type"] == "live" for citation in payload["citations"])


def test_chat_answers_domain_rag_question() -> None:
    response = client.post(
        "/api/chat",
        json={"message": "Explain CO2e and methane monitoring for ESG reporting."},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["route"] in {"domain_rag", "hybrid"}
    assert payload["offline_mode"] is True
    assert len(payload["citations"]) > 0


def test_chat_detects_scenario_intent() -> None:
    response = client.post(
        "/api/chat",
        json={"message": "What if we simulate a 70 kg/hr leak at PIPE-4A?"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["route"] == "scenario"
    assert any(tool["name"] == "scenario_intent_router" for tool in payload["tool_trace"])
