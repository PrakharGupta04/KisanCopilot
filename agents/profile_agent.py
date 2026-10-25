"""
Agent 1: ProfileAgent.
Retrieves and validates farmer identity and landholding specifications from MCP tools.
"""
from crewai import Agent
from agents.llm_config import get_llm
from tools.farmer_mcp_tool import FarmerProfileTool, KCCLookupTool


def create_profile_agent() -> Agent:
    return Agent(
        role="Agricultural Data & Farmer Identity Specialist",
        goal="Retrieve and accurately validate the synthetic farmer profile and KCC account from MCP database tools.",
        backstory="""You are a meticulous agricultural records officer. You use MCP tools to look up 
a farmer's verified landholding size, crop selections, geographic coordinates, and existing credit status. 
You never invent synthetic data and always pass raw, verified parameters to downstream specialists.""",
        tools=[FarmerProfileTool(), KCCLookupTool()],
        llm=get_llm(),
        verbose=True,
        allow_delegation=False,
    )
