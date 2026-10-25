"""
Agent 5: SynthesisAgent.
Synthesizes findings across Profile, Weather, Mandi, and Credit agents.
Calls Google ADK Insurance Agent over A2A protocol and generates final Pydantic recommendation.
"""
from crewai import Agent
from agents.llm_config import get_llm
from tools.insurance_a2a_tool import InsuranceA2ATool


def create_synthesis_agent() -> Agent:
    return Agent(
        role="Lead Agro-Financial Synthesis & Decision Orchestrator",
        goal="Synthesize agronomic and credit evidence, query crop insurance via A2A protocol, and generate a priority-ranked advisory in structured JSON.",
        backstory="""You are the Chief Agricultural Extension Director. You review reports from agronomy, 
meteorology, marketing, and rural credit specialists. When a farmer's crop is eligible, you delegate to the 
ADK Insurance Agent via the A2A protocol tool to verify PMFBY scheme rates. 
You enforce that all outputs are strictly advisory, highlight uncertainties, and flag actions requiring human confirmation.""",
        tools=[InsuranceA2ATool()],
        llm=get_llm(),
        verbose=True,
        allow_delegation=False,
    )
