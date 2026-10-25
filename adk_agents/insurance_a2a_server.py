"""
A2A (Agent-to-Agent) Standard Server for Google ADK Insurance Agent.
Runs on port 8001.
Exposes /.well-known/agent.json (Agent Card) and JSON-RPC 2.0 endpoint.
"""
import json
import os
import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from adk_agents.insurance_agent import process_insurance_request
from security.guardrails import ALLOWED_CROPS, ALLOWED_STATES

app = FastAPI(
    title="Kisan ADK Insurance A2A Service",
    description="Cross-framework Agent-to-Agent server for agricultural crop insurance advisory",
    version="1.0.0"
)

AGENT_CARD = {
    "name": "KisanInsuranceSpecialist",
    "description": "Autonomous ADK agent specializing in PMFBY agricultural insurance verification and premium estimation",
    "version": "1.0.0",
    "url": os.getenv("ADK_INSURANCE_AGENT_URL", "http://localhost:8001"),
    "capabilities": {
        "streaming": False,
        "pushNotifications": False
    },
    "skills": [
        {
            "id": "pmfby_lookup",
            "name": "PMFBY Scheme Benchmark Lookup",
            "description": "Calculates crop insurance eligibility, government premium rates, and sum insured under PMFBY guidelines.",
            "tags": ["insurance", "pmfby", "agriculture", "financial_aid"]
        }
    ]
}


@app.get("/.well-known/agent.json")
async def get_agent_card():
    """A2A protocol discovery endpoint."""
    return JSONResponse(content=AGENT_CARD)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "kisan-adk-insurance-a2a"}


@app.post("/")
async def handle_json_rpc(request: Request):
    """
    Standard JSON-RPC 2.0 endpoint for A2A communication.
    Method supported: 'message/send'
    """
    try:
        body = await request.json()
    except Exception:
        return JSONResponse(
            status_code=400,
            content={"jsonrpc": "2.0", "error": {"code": -32700, "message": "Parse error"}, "id": None}
        )

    req_id = body.get("id", "1")
    method = body.get("method")

    if method != "message/send":
        return JSONResponse(
            content={"jsonrpc": "2.0", "error": {"code": -32601, "message": f"Method '{method}' not found"}, "id": req_id}
        )

    params = body.get("params", {})
    # Extract query parameters from params or message text
    crop = params.get("crop", "")
    state = params.get("state", "")
    season = params.get("season", "Rabi")
    land_area_ha = params.get("land_area_ha")

    # If parameters passed as message text (e.g. 'crop=Wheat state=Uttar Pradesh')
    message_obj = params.get("message", {})
    parts = message_obj.get("parts", [])
    if parts and not (crop and state):
        for part in parts:
            text = part.get("text", "")
            for token in text.split():
                if "=" in token:
                    k, v = token.split("=", 1)
                    if k.lower() == "crop":
                        crop = v
                    elif k.lower() == "state":
                        state = v.replace("_", " ")
                    elif k.lower() == "season":
                        season = v
                    elif k.lower() == "land_area_ha":
                        try:
                            land_area_ha = float(v)
                        except ValueError:
                            pass

    # Guardrail check
    if crop and crop.lower() not in ALLOWED_CROPS:
        return JSONResponse(content={
            "jsonrpc": "2.0",
            "result": {
                "error": f"Crop '{crop}' not permitted in agricultural catalog",
                "pmfby_eligible": False,
                "data_source": "PUBLIC_SCHEME_DATA"
            },
            "id": req_id
        })

    # Execute ADK Insurance Agent processing
    insurance_result = process_insurance_request(
        crop=crop,
        state=state,
        season=season,
        land_area_ha=land_area_ha
    )

    return JSONResponse(content={
        "jsonrpc": "2.0",
        "result": insurance_result.model_dump(),
        "id": req_id
    })


if __name__ == "__main__":
    port = int(os.getenv("ADK_PORT", "8001"))
    uvicorn.run(app, host="0.0.0.0", port=port)
