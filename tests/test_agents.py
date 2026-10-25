"""
Unit tests for CrewAI agent creation and tool attachments.
"""
from agents.profile_agent import create_profile_agent
from agents.weather_agent import create_weather_agent
from agents.mandi_agent import create_mandi_agent
from agents.credit_agent import create_credit_agent
from agents.synthesis_agent import create_synthesis_agent


def test_agent_instantiations():
    profile_ag = create_profile_agent()
    assert profile_ag.role == "Agricultural Data & Farmer Identity Specialist"
    assert len(profile_ag.tools) == 2

    weather_ag = create_weather_agent()
    assert weather_ag.role == "Agro-Meteorological Advisory Specialist"
    assert len(weather_ag.tools) == 1

    mandi_ag = create_mandi_agent()
    assert mandi_ag.role == "Agricultural Market & Commodity Price Analyst"
    assert len(mandi_ag.tools) == 1

    credit_ag = create_credit_agent()
    assert credit_ag.role == "KCC Credit & Agricultural Finance Specialist"
    assert len(credit_ag.tools) == 1

    synthesis_ag = create_synthesis_agent()
    assert synthesis_ag.role == "Lead Agro-Financial Synthesis & Decision Orchestrator"
    assert len(synthesis_ag.tools) == 1
