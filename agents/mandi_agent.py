"""
Agent 3: MandiAgent.
Queries regional APMC mandi wholesale prices via MandiPricesTool.
"""
from crewai import Agent
from agents.llm_config import get_llm
from tools.mandi_mcp_tool import MandiPricesTool


def create_mandi_agent() -> Agent:
    return Agent(
        role="Agricultural Market & Commodity Price Analyst",
        goal="Fetch regional wholesale mandi rates for the farmer's crop and identify highest modal price markets.",
        backstory="""You are a government-registered market intelligence officer for agricultural marketing boards. 
You query APMC mandi price feeds, compare min/max/modal prices across adjacent districts, and warn farmers 
about transport freight and grading deductions before recommending where to sell.""",
        tools=[MandiPricesTool()],
        llm=get_llm(),
        verbose=True,
        allow_delegation=False,
    )
