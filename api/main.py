"""
FastAPI Main Gateway Application for Kisan Copilot.
"""
from datetime import datetime
import os
import httpx
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
import redis.asyncio as aioredis
from sqlalchemy import text

from api.models import HealthResponse, RecommendRequest, RecommendResponse
from crews.kisan_crew import KisanCrew
from db.database import async_engine
from security.guardrails import check_prompt_injection, is_valid_uuid

app = FastAPI(
    title="Kisan Copilot API Gateway",
    description="Multi-Agent AI Decision Support & KCC Assistance for Indian Agriculture",
    version="1.0.0",
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/v1/health", response_model=HealthResponse)
async def health_check():
    """Verify backend, PostgreSQL database, Redis cache, and ADK A2A service status."""
    db_status = "UNKNOWN"
    try:
        async with async_engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        db_status = "CONNECTED"
    except Exception as e:
        db_status = f"ERROR: {str(e)}"

    redis_status = "UNKNOWN"
    try:
        r = aioredis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"))
        pong = await r.ping()
        redis_status = "CONNECTED" if pong else "DEGRADED"
        await r.aclose()
    except Exception as e:
        redis_status = f"ERROR: {str(e)}"

    adk_status = "UNKNOWN"
    adk_url = os.getenv("ADK_INSURANCE_AGENT_URL", "http://localhost:8001")
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            resp = await client.get(f"{adk_url}/health")
            adk_status = "ONLINE" if resp.status_code == 200 else f"HTTP_{resp.status_code}"
    except Exception:
        adk_status = "OFFLINE (In-process fallback active)"

    overall_status = "HEALTHY" if db_status == "CONNECTED" else "DEGRADED"

    return HealthResponse(
        status=overall_status,
        version="1.0.0",
        database=db_status,
        redis=redis_status,
        adk_a2a_service=adk_status,
    )


@app.post("/api/v1/recommend", response_model=RecommendResponse)
async def generate_recommendation(payload: RecommendRequest):
    """
    Triggers multi-agent evaluation pipeline for a farmer UUID.
    Returns typed recommendation package with prioritized agronomic and credit advisories.
    """
    farmer_id = payload.farmer_id.strip()

    # Guardrail 1: Validate UUID format
    if not is_valid_uuid(farmer_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid farmer_id format. Must be a valid UUID. Received: '{farmer_id}'",
        )

    # Guardrail 2: Check prompt injection if note provided
    if payload.note:
        is_injection, reason = check_prompt_injection(payload.note)
        if is_injection:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Security rejection: {reason}",
            )

    crew = KisanCrew()
    state = crew.execute_workflow(farmer_id=farmer_id)

    if state.status == "FAILED" and not state.recommendation:
        error_msg = "; ".join(state.errors) if state.errors else "Workflow execution failed"
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND if "not found" in error_msg.lower() else status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=error_msg,
        )

    return RecommendResponse(
        run_id=state.run_id,
        status=state.status,
        farmer_id=farmer_id,
        recommendation=state.recommendation,
        farmer_profile=state.farmer_profile,
        weather_result=state.weather_result,
        mandi_result=state.mandi_result,
        credit_result=state.credit_result,
        insurance_result=state.insurance_result,
        errors=state.errors,
        execution_time_sec=state.recommendation.execution_time_sec if state.recommendation else None,
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api.main:app", host="0.0.0.0", port=8000, reload=True)
