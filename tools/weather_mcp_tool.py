"""
CrewAI tool wrapper for Weather MCP Server.
"""
import json
from typing import Optional
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from mcp_servers.weather_mcp_server import call_tool as weather_call_tool
from tools.async_helper import run_coro_sync


class WeatherForecastInput(BaseModel):
    lat: float = Field(..., description="Latitude of farm location (e.g. 28.9845)")
    lon: float = Field(..., description="Longitude of farm location (e.g. 77.7064)")
    location_name: Optional[str] = Field("Farm Location", description="Village or District name")
    days: Optional[int] = Field(7, description="Number of forecast days (1-14)")


class WeatherForecastTool(BaseTool):
    name: str = "weather_forecast_lookup"
    description: str = "Retrieves 7-day agro-meteorological forecast (temperature extremes, rainfall, drought/flood risk) for Indian farm coordinates."
    args_schema: type[BaseModel] = WeatherForecastInput

    def _run(self, lat: float, lon: float, location_name: str = "Farm Location", days: int = 7) -> str:
        try:
            res = run_coro_sync(weather_call_tool("get_weather_forecast", {
                "lat": lat,
                "lon": lon,
                "location_name": location_name,
                "days": days
            }))
            return res[0].text if res else json.dumps({"error": "No output from Weather MCP tool"})
        except Exception as e:
            return json.dumps({"error": f"Weather tool failed: {str(e)}"})
