"""
Google ADK Insurance Specialist Agent.
Provides tool for querying PMFBY (Pradhan Mantri Fasal Bima Yojana) scheme benchmarks.
"""
from typing import Dict, Any, Optional
from sqlalchemy import select
from db.database import SyncSessionLocal
from db.models import PMFBYScheme
from schemas.workflow_state import InsuranceResult


def get_pmfby_info(crop: str, state: str, season: Optional[str] = None) -> Dict[str, Any]:
    """
    Look up official PMFBY crop insurance scheme rules and premium rates.
    """
    cleaned_crop = str(crop or "").strip().title()
    cleaned_state = str(state or "").strip().title()

    session = SyncSessionLocal()
    try:
        stmt = select(PMFBYScheme).where(
            PMFBYScheme.crop.ilike(f"%{cleaned_crop}%"),
            PMFBYScheme.state.ilike(f"%{cleaned_state}%")
        )
        if season:
            stmt = stmt.where(PMFBYScheme.season.ilike(f"%{season.strip()}%"))

        scheme = session.scalars(stmt).first()

        if scheme:
            result = {
                "data_source": "PUBLIC_SCHEME_DATA",
                "crop": scheme.crop,
                "state": scheme.state,
                "season": scheme.season,
                "pmfby_eligible": True,
                "premium_pct": float(scheme.premium_pct),
                "sum_insured_per_ha": float(scheme.sum_insured_per_ha),
                "enrollment_status": "NOT_CONFIRMED",
                "disclaimer": "Individual PMFBY policy enrollment NOT confirmed. Consult local bank branch, CSC, or Agriculture Department.",
                "error": None
            }
        else:
            result = {
                "data_source": "PUBLIC_SCHEME_DATA",
                "crop": cleaned_crop,
                "state": cleaned_state,
                "season": season or "Unknown",
                "pmfby_eligible": False,
                "premium_pct": None,
                "sum_insured_per_ha": None,
                "enrollment_status": "UNKNOWN",
                "disclaimer": "No notified PMFBY scheme rate found for this crop/state combination.",
                "error": "Scheme not notified in official records"
            }
        return result
    finally:
        session.close()


def process_insurance_request(crop: str, state: str, season: Optional[str] = None, land_area_ha: Optional[float] = None) -> InsuranceResult:
    """
    Main processing entrypoint for insurance evaluation.
    Calculates estimated premium for the specific farm size if land_area_ha is available.
    """
    info = get_pmfby_info(crop, state, season)
    if info.get("pmfby_eligible") and info.get("premium_pct") and info.get("sum_insured_per_ha") and land_area_ha:
        total_sum = info["sum_insured_per_ha"] * float(land_area_ha)
        estimated_premium = total_sum * (info["premium_pct"] / 100.0)
        info["estimated_premium_for_farm"] = round(estimated_premium, 2)

    return InsuranceResult(**info)
