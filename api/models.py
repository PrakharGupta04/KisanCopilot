"""
API request and response models.
"""
from typing import List, Optional
from pydantic import BaseModel, Field
from schemas.workflow_state import (
    CreditResult,
    FarmerProfile,
    FinalRecommendation,
    InsuranceResult,
    MandiResult,
    WeatherResult,
)


class RecommendRequest(BaseModel):
    farmer_id: str = Field(..., description="UUID of the synthetic farmer profile")
    note: Optional[str] = Field(None, description="Optional inquiry note or crop constraint")


class RecommendResponse(BaseModel):
    run_id: str
    status: str
    farmer_id: str
    recommendation: Optional[FinalRecommendation] = None
    farmer_profile: Optional[FarmerProfile] = None
    weather_result: Optional[WeatherResult] = None
    mandi_result: Optional[MandiResult] = None
    credit_result: Optional[CreditResult] = None
    insurance_result: Optional[InsuranceResult] = None
    errors: List[str] = Field(default_factory=list)
    execution_time_sec: Optional[float] = None


class HealthResponse(BaseModel):
    status: str
    version: str = "1.0.0"
    database: str
    redis: str
    adk_a2a_service: str
