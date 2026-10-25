"""
CrewAI tool wrappers for Farmer and KCC MCP Server.
"""
import json
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from mcp_servers.farmer_mcp_server import call_tool as farmer_call_tool
from tools.async_helper import run_coro_sync


class FarmerIdInput(BaseModel):
    farmer_id: str = Field(..., description="The unique UUID string of the farmer")


class FarmerProfileTool(BaseTool):
    name: str = "farmer_profile_lookup"
    description: str = "Retrieves the synthetic farmer profile (land area, crops, village, district, state, coordinates) given a farmer UUID."
    args_schema: type[BaseModel] = FarmerIdInput

    def _run(self, farmer_id: str) -> str:
        try:
            res = run_coro_sync(farmer_call_tool("get_farmer_profile", {"farmer_id": farmer_id}))
            return res[0].text if res else json.dumps({"error": "No output from MCP tool"})
        except Exception as e:
            return json.dumps({"error": f"Farmer profile tool failed: {str(e)}"})


class KCCLookupTool(BaseTool):
    name: str = "kcc_account_lookup"
    description: str = "Retrieves Kisan Credit Card (KCC) account details, credit limit, outstanding balance, and renewal status given a farmer UUID."
    args_schema: type[BaseModel] = FarmerIdInput

    def _run(self, farmer_id: str) -> str:
        try:
            res = run_coro_sync(farmer_call_tool("get_kcc_details", {"farmer_id": farmer_id}))
            return res[0].text if res else json.dumps({"error": "No output from MCP tool"})
        except Exception as e:
            return json.dumps({"error": f"KCC lookup tool failed: {str(e)}"})
