"""
Integration tests for Google ADK Insurance Agent and A2A Protocol Communication.
Tests Agent Card discovery and JSON-RPC 2.0 message exchange.
"""
import json
import pytest
from starlette.testclient import TestClient
from adk_agents.insurance_a2a_server import app as a2a_app
from adk_agents.insurance_agent import process_insurance_request
from tools.insurance_a2a_tool import InsuranceA2ATool


@pytest.fixture
def a2a_client():
    return TestClient(a2a_app)


def test_a2a_agent_card_discovery(a2a_client):
    """Test standard A2A Agent Card endpoint at /.well-known/agent.json."""
    resp = a2a_client.get("/.well-known/agent.json")
    assert resp.status_code == 200
    card = resp.json()
    assert card["name"] == "KisanInsuranceSpecialist"
    assert len(card["skills"]) >= 1
    assert card["skills"][0]["id"] == "pmfby_lookup"
    assert "insurance" in card["skills"][0]["tags"]


def test_a2a_json_rpc_pmfby_eligible(a2a_client):
    """Test A2A JSON-RPC 2.0 call for an eligible crop (Wheat in UP)."""
    payload = {
        "jsonrpc": "2.0",
        "method": "message/send",
        "id": "req-101",
        "params": {
            "crop": "Wheat",
            "state": "Uttar Pradesh",
            "season": "Rabi",
            "land_area_ha": 1.5,
        },
    }
    resp = a2a_client.post("/", json=payload)
    assert resp.status_code == 200
    res_body = resp.json()
    assert res_body["jsonrpc"] == "2.0"
    assert res_body["id"] == "req-101"
    assert "result" in res_body

    result = res_body["result"]
    assert result["pmfby_eligible"] is True
    assert result["premium_pct"] == 1.5
    assert result["sum_insured_per_ha"] == 55000.0
    assert result["enrollment_status"] == "NOT_CONFIRMED"
    assert "estimated_premium_for_farm" in result
    # 55000 * 1.5 * 0.015 = 1237.5
    assert result["estimated_premium_for_farm"] == 1237.5


def test_a2a_json_rpc_invalid_crop_guardrail(a2a_client):
    """Test A2A rejection for a crop outside vetted catalog."""
    payload = {
        "jsonrpc": "2.0",
        "method": "message/send",
        "id": "req-102",
        "params": {"crop": "Avocado", "state": "Uttar Pradesh"},
    }
    resp = a2a_client.post("/", json=payload)
    assert resp.status_code == 200
    res_body = resp.json()
    assert res_body["result"]["pmfby_eligible"] is False
    assert "not permitted" in res_body["result"]["error"]


def test_insurance_tool_execution():
    """Test InsuranceA2ATool wrapper execution."""
    tool = InsuranceA2ATool()
    raw = tool._run(crop="Cotton", state="Maharashtra", season="Kharif", land_area_ha=1.8)
    data = json.loads(raw)
    assert data["pmfby_eligible"] is True
    assert data["premium_pct"] == 5.0
    assert data["sum_insured_per_ha"] == 48000.0
