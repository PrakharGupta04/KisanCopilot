"""
Central Pydantic schemas for Kisan Copilot typed workflow state.
"""
from datetime import datetime
from typing import List, Literal, Optional
import uuid
from pydantic import BaseModel, Field, model_validator


class FarmerProfile(BaseModel):
    farmer_id: str
    name: str
    village: Optional[str] = None
    district: str
    state: str
    lat: float
    lon: float
    land_area_ha: float
    primary_crop: str
    secondary_crop: Optional[str] = None
    soil_type: Optional[str] = None
    irrigation_type: Optional[str] = None


class KCCDetails(BaseModel):
    kcc_id: str
    account_number: str
    bank_name: Optional[str] = None
    sanctioned_limit: float
    outstanding: float
    utilization_pct: float = 0.0          # computed field
    interest_rate_pct: float
    renewal_due_date: str
    overdue_days: int = 0
    collateral_type: Optional[str] = None
    repayment_score: Literal["GOOD", "FAIR", "POOR"] = "GOOD"

    @model_validator(mode="before")
    @classmethod
    def compute_utilization(cls, data):
        if isinstance(data, dict):
            limit = data.get("sanctioned_limit")
            outstanding = data.get("outstanding")
            if limit and limit > 0 and outstanding is not None:
                data["utilization_pct"] = round(float(outstanding) / float(limit) * 100, 1)
        elif hasattr(data, "sanctioned_limit") and hasattr(data, "outstanding"):
            if data.sanctioned_limit > 0:
                data.utilization_pct = round(float(data.outstanding) / float(data.sanctioned_limit) * 100, 1)
        return data


class WeatherResult(BaseModel):
    data_source: Literal["OPEN_METEO", "IMD", "CACHED", "SAMPLE", "UNAVAILABLE"] = "OPEN_METEO"
    fetched_at: datetime = Field(default_factory=datetime.utcnow)
    location: str
    forecast_days: int = 7
    max_temp_c: Optional[float] = None
    min_temp_c: Optional[float] = None
    rainfall_mm_7day: Optional[float] = None
    drought_risk: Literal["LOW", "MEDIUM", "HIGH", "UNKNOWN"] = "UNKNOWN"
    flood_risk: Literal["LOW", "MEDIUM", "HIGH", "UNKNOWN"] = "UNKNOWN"
    crop_advisory: str = ""
    uncertainty_note: str = "Weather data is an agro-meteorological forecast. Verify with local Krishi Vigyan Kendra (KVK)."
    error: Optional[str] = None


class MandiPriceEntry(BaseModel):
    market: str
    district: str
    modal_price_per_quintal: float
    min_price: float
    max_price: float
    arrival_date: str
    data_source: Literal["LIVE", "CACHED", "SAMPLE", "UNAVAILABLE"] = "LIVE"
    distance_km_note: Optional[str] = None


class MandiResult(BaseModel):
    commodity: str
    fetched_at: datetime = Field(default_factory=datetime.utcnow)
    prices: List[MandiPriceEntry] = Field(default_factory=list)
    best_market_by_modal: Optional[str] = None  # highest modal price
    price_trend: Literal["RISING", "FALLING", "STABLE", "UNKNOWN"] = "UNKNOWN"
    caveat: str = "Modal price does not account for logistics, transport cost, or moisture/quality grading."
    error: Optional[str] = None


class CreditResult(BaseModel):
    kcc_details: KCCDetails
    available_credit: float
    renewal_urgency: Literal["URGENT", "UPCOMING", "OK", "UNKNOWN"] = "OK"
    recommendation_note: str
    advisory_only: bool = True


class InsuranceResult(BaseModel):
    data_source: Literal["PUBLIC_SCHEME_DATA", "UNAVAILABLE"] = "PUBLIC_SCHEME_DATA"
    crop: str
    state: str
    season: str
    pmfby_eligible: bool
    premium_pct: Optional[float] = None
    sum_insured_per_ha: Optional[float] = None
    estimated_premium_for_farm: Optional[float] = None
    enrollment_status: Literal["UNKNOWN", "NOT_CONFIRMED"] = "UNKNOWN"
    disclaimer: str = "Individual PMFBY policy enrollment NOT confirmed. Consult local bank branch, CSC, or Agriculture Department."
    error: Optional[str] = None


class RecommendedAction(BaseModel):
    priority: int       # 1 = highest priority
    category: Literal["WEATHER", "MARKET", "CREDIT", "INSURANCE", "GENERAL"]
    action: str
    rationale: str
    evidence_sources: List[str] = Field(default_factory=list)
    confidence: Literal["HIGH", "MEDIUM", "LOW"] = "MEDIUM"
    requires_human_confirmation: bool = False
    human_confirmation_reason: Optional[str] = None


class FinalRecommendation(BaseModel):
    run_id: str
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    farmer_id: str
    farmer_name: str
    crop: str
    location: str
    advisory_only: bool = True       # Hardcoded safety constraint
    human_review_required: bool = False
    human_review_reason: Optional[str] = None
    recommended_actions: List[RecommendedAction] = Field(default_factory=list)
    weather_summary: str = ""
    market_summary: str = ""
    credit_summary: str = ""
    insurance_summary: str = ""
    missing_or_stale_data: List[str] = Field(default_factory=list)
    safety_warnings: List[str] = Field(default_factory=list)
    model_used: str = "llama-3.1-8b-instant"
    total_tokens_estimate: Optional[int] = None
    execution_time_sec: Optional[float] = None


class WorkflowState(BaseModel):
    """Central typed shared state — created at FastAPI entry, passed through all agents."""
    run_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    farmer_id: str
    started_at: datetime = Field(default_factory=datetime.utcnow)
    status: Literal["RUNNING", "COMPLETED", "FAILED", "PARTIAL"] = "RUNNING"
    farmer_profile: Optional[FarmerProfile] = None
    kcc_details: Optional[KCCDetails] = None
    weather_result: Optional[WeatherResult] = None
    mandi_result: Optional[MandiResult] = None
    credit_result: Optional[CreditResult] = None
    insurance_result: Optional[InsuranceResult] = None
    recommendation: Optional[FinalRecommendation] = None
    errors: List[str] = Field(default_factory=list)
