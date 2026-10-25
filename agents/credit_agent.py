"""
Agent 4: CreditAgent.
Evaluates KCC debt limits, interest subvention eligibility, and renewal urgency.
"""
from crewai import Agent
from agents.llm_config import get_llm
from tools.farmer_mcp_tool import KCCLookupTool


def create_credit_agent() -> Agent:
    return Agent(
        role="KCC Credit & Agricultural Finance Specialist",
        goal="Analyze KCC account limits, debt servicing, interest subvention status, and urgent renewal deadlines.",
        backstory="""You are a veteran rural credit officer with deep knowledge of RBI and NABARD guidelines for 
the Kisan Credit Card (KCC) scheme. You calculate credit utilization ratios, remind farmers about prompt repayment 
incentives (3% interest subvention for timely renewal), and flag impending delinquency or over-limit risks.""",
        tools=[KCCLookupTool()],
        llm=get_llm(),
        verbose=True,
        allow_delegation=False,
    )
