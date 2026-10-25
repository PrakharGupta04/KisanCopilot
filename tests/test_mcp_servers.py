"""
Tests for the 3 standalone MCP servers:
1. farmer_mcp_server
2. weather_mcp_server
3. mandi_mcp_server
"""
import json
import pytest
from mcp_servers.farmer_mcp_server import call_tool as farmer_call_tool
from mcp_servers.weather_mcp_server import call_tool as weather_call_tool
from mcp_servers.mandi_mcp_server import call_tool as mandi_call_tool
from schemas.workflow_state import FarmerProfile, KCCDetails, WeatherResult, MandiResult


@pytest.mark.asyncio
async def test_farmer_mcp_profile_lookup():
    """Test retrieving synthetic farmer #1 (Ramesh Kumar)."""
    res = await farmer_call_tool("get_farmer_profile", {"farmer_id": "11111111-1111-1111-1111-111111111111"})
    assert len(res) == 1
    data = json.loads(res[0].text)
    assert data["name"] == "Ramesh Kumar (Synthetic)"
    assert data["district"] == "Meerut"
    assert data["state"] == "Uttar Pradesh"
    assert data["primary_crop"] == "Wheat"

    # Schema validation
    profile = FarmerProfile(**data)
    assert profile.land_area_ha == 1.5


@pytest.mark.asyncio
async def test_farmer_mcp_kcc_lookup():
    """Test retrieving synthetic KCC details for farmer #1."""
    res = await farmer_call_tool("get_kcc_details", {"farmer_id": "11111111-1111-1111-1111-111111111111"})
    assert len(res) == 1
    data = json.loads(res[0].text)
    assert data["account_number"] == "KCC-SYN-UP-001"
    assert data["sanctioned_limit"] == 150000.0
    assert data["outstanding"] == 30000.0
    assert data["repayment_score"] == "GOOD"

    # Schema validation with computed utilization
    kcc = KCCDetails(**data)
    assert kcc.utilization_pct == 20.0


@pytest.mark.asyncio
async def test_farmer_mcp_invalid_uuid_guardrail():
    """Test that non-UUID farmer_id is rejected by guardrail."""
    res = await farmer_call_tool("get_farmer_profile", {"farmer_id": "1'; DROP TABLE farmers;--"})
    data = json.loads(res[0].text)
    assert "error" in data
    assert "Invalid farmer_id UUID format" in data["error"]


@pytest.mark.asyncio
async def test_weather_mcp_forecast():
    """Test weather forecast tool for Meerut coordinates."""
    res = await weather_call_tool("get_weather_forecast", {
        "lat": 28.9845,
        "lon": 77.7064,
        "location_name": "Daurala, Meerut",
        "days": 7
    })
    assert len(res) == 1
    data = json.loads(res[0].text)
    assert "data_source" in data
    assert data["location"] == "Daurala, Meerut"
    assert data["max_temp_c"] is not None

    # Validate against WeatherResult schema
    weather = WeatherResult(**data)
    assert weather.forecast_days == 7


@pytest.mark.asyncio
async def test_weather_mcp_boundary_guardrail():
    """Test coordinates outside India are rejected."""
    res = await weather_call_tool("get_weather_forecast", {"lat": 51.5074, "lon": -0.1278}) # London
    data = json.loads(res[0].text)
    assert "error" in data
    assert data["data_source"] == "UNAVAILABLE"


@pytest.mark.asyncio
async def test_mandi_mcp_cached_lookup():
    """Test querying cached Mandi prices for Wheat in UP."""
    res = await mandi_call_tool("get_mandi_prices", {
        "commodity": "Wheat",
        "state": "Uttar Pradesh",
        "district": "Meerut"
    })
    assert len(res) == 1
    data = json.loads(res[0].text)
    assert data["commodity"] == "Wheat"
    assert len(data["prices"]) > 0
    assert any(p["market"] == "Meerut" for p in data["prices"])

    # Validate against MandiResult schema
    mandi = MandiResult(**data)
    assert mandi.best_market_by_modal is not None
