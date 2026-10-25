"""
CrewAI tool wrapper for Mandi Price MCP Server.
"""
import json
from typing import Optional
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from mcp_servers.mandi_mcp_server import call_tool as mandi_call_tool
from tools.async_helper import run_coro_sync


class MandiPricesInput(BaseModel):
    commodity: str = Field(..., description="Crop name (e.g. Wheat, Paddy, Cotton, Maize)")
    state: str = Field(..., description="State name (e.g. Uttar Pradesh, Punjab, Maharashtra)")
    district: Optional[str] = Field(None, description="District name (e.g. Meerut, Ludhiana, Nagpur)")


class MandiPricesTool(BaseTool):
    name: str = "mandi_prices_lookup"
    description: str = "Fetches current wholesale market prices (modal, min, max per quintal) across regional APMC mandis for a given commodity and state."
    args_schema: type[BaseModel] = MandiPricesInput

    def _run(self, commodity: str, state: str, district: Optional[str] = None) -> str:
        try:
            res = run_coro_sync(mandi_call_tool("get_mandi_prices", {
                "commodity": commodity,
                "state": state,
                "district": district or ""
            }))
            return res[0].text if res else json.dumps({"error": "No output from Mandi MCP tool"})
        except Exception as e:
            return json.dumps({"error": f"Mandi tool failed: {str(e)}"})
