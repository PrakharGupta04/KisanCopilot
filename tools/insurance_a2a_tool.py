"""
CrewAI tool wrapper for Cross-Framework A2A Insurance Agent communication.
Sends JSON-RPC 2.0 message over HTTP to the Google ADK Insurance service.
"""
import json
import os
from typing import Optional
import httpx
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from adk_agents.insurance_agent import process_insurance_request
from security.guardrails import ALLOWED_CROPS, ALLOWED_STATES


class InsuranceA2AInput(BaseModel):
    crop: str = Field(..., description="Crop name (e.g. Wheat, Paddy, Cotton, Maize)")
    state: str = Field(..., description="State name (e.g. Uttar Pradesh, Punjab, Maharashtra)")
    season: Optional[str] = Field("Rabi", description="Agricultural cropping season (Kharif or Rabi)")
    land_area_ha: Optional[float] = Field(None, description="Cultivated land area in hectares")


class InsuranceA2ATool(BaseTool):
    name: str = "insurance_a2a_lookup"
    description: str = "Cross-framework A2A tool: Communicates with Google ADK Insurance Agent via JSON-RPC 2.0 to verify PMFBY scheme eligibility and premium rates."
    args_schema: type[BaseModel] = InsuranceA2AInput

    def _run(self, crop: str, state: str, season: Optional[str] = "Rabi", land_area_ha: Optional[float] = None) -> str:
        # Guardrail checks
        if crop.lower() not in ALLOWED_CROPS:
            return json.dumps({
                "error": f"Crop '{crop}' not permitted in agricultural catalog",
                "pmfby_eligible": False,
                "data_source": "PUBLIC_SCHEME_DATA"
            })

        a2a_url = os.getenv("ADK_INSURANCE_AGENT_URL", "http://localhost:8001")
        payload = {
            "jsonrpc": "2.0",
            "method": "message/send",
            "id": "1",
            "params": {
                "crop": crop,
                "state": state,
                "season": season or "Rabi",
                "land_area_ha": land_area_ha,
                "message": {
                    "role": "user",
                    "parts": [{"kind": "text", "text": f"crop={crop} state={state} season={season or 'Rabi'}"}]
                }
            }
        }

        # Attempt A2A HTTP JSON-RPC 2.0 call
        try:
            with httpx.Client(timeout=4.0) as client:
                resp = client.post(f"{a2a_url}/", json=payload)
                if resp.status_code == 200:
                    data = resp.json()
                    if "result" in data:
                        return json.dumps(data["result"])
        except Exception:
            pass  # Fall back to in-process execution

        # Fallback to direct ADK module if A2A daemon is not currently running locally
        try:
            res = process_insurance_request(crop, state, season, land_area_ha)
            return json.dumps(res.model_dump())
        except Exception as e:
            return json.dumps({
                "error": f"A2A insurance lookup failed: {str(e)}",
                "pmfby_eligible": False,
                "data_source": "UNAVAILABLE"
            })
