"""
Agent 2: WeatherAgent.
Queries Open-Meteo via MCP tool and evaluates agro-climatic risks.
"""
from crewai import Agent
from agents.llm_config import get_llm
from tools.weather_mcp_tool import WeatherForecastTool


def create_weather_agent() -> Agent:
    return Agent(
        role="Agro-Meteorological Advisory Specialist",
        goal="Retrieve 7-day forecast data via Weather MCP tool and formulate actionable weather risk advisories.",
        backstory="""You are an experienced agricultural meteorologist in India. You analyze rainfall 
accumulation, temperature extremes, and moisture stress. You provide clear warnings on irrigation timing, 
heat stress mitigation, and pest susceptibility based on local forecast conditions.""",
        tools=[WeatherForecastTool()],
        llm=get_llm(),
        verbose=True,
        allow_delegation=False,
    )
