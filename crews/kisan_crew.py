"""
Kisan Copilot Multi-Agent Orchestration Crew.
Connects ProfileAgent, WeatherAgent, MandiAgent, CreditAgent, and SynthesisAgent.
Maintains typed WorkflowState across all stages and enforces safety guardrails.
"""
from datetime import datetime
import json
import logging
import os
import uuid
from typing import Any, Dict, Optional

from crewai import Crew, Process, Task
from agents.profile_agent import create_profile_agent
from agents.weather_agent import create_weather_agent
from agents.mandi_agent import create_mandi_agent
from agents.credit_agent import create_credit_agent
from agents.synthesis_agent import create_synthesis_agent
from observability.callbacks import WorkflowTelemetry, crew_step_callback, crew_task_callback
from schemas.workflow_state import (
    CreditResult,
    FarmerProfile,
    FinalRecommendation,
    InsuranceResult,
    KCCDetails,
    MandiPriceEntry,
    MandiResult,
    RecommendedAction,
    WeatherResult,
    WorkflowState,
)
from tools.farmer_mcp_tool import FarmerProfileTool, KCCLookupTool
from tools.insurance_a2a_tool import InsuranceA2ATool
from tools.mandi_mcp_tool import MandiPricesTool
from tools.weather_mcp_tool import WeatherForecastTool

logger = logging.getLogger("kisan_copilot.crews")


class KisanCrew:
    """Orchestrates the 5 specialist agents to produce a verified agricultural decision package."""

    def __init__(self, telemetry: Optional[WorkflowTelemetry] = None):
        self.telemetry = telemetry

    def build_crew(self) -> Crew:
        """Constructs the CrewAI sequential crew."""
        profile_agent = create_profile_agent()
        weather_agent = create_weather_agent()
        mandi_agent = create_mandi_agent()
        credit_agent = create_credit_agent()
        synthesis_agent = create_synthesis_agent()

        t_profile = Task(
            description=(
                "Query farmer_profile_lookup and kcc_account_lookup tools for farmer UUID '{farmer_id}'. "
                "Output the raw ground-truth JSON containing land size, crops, district, coordinates, and KCC limits."
            ),
            expected_output="JSON containing validated farmer profile and KCC account details.",
            agent=profile_agent,
        )

        t_weather = Task(
            description=(
                "Using the latitude and longitude from ProfileAgent, call weather_forecast_lookup. "
                "Evaluate 7-day temperature extremes, rain accumulation, and drought or flood risks."
            ),
            expected_output="JSON containing WeatherResult with temperature, rainfall, and agro-risk advisory.",
            agent=weather_agent,
        )

        t_mandi = Task(
            description=(
                "Using the crop, state, and district from ProfileAgent, call mandi_prices_lookup. "
                "Identify nearby wholesale market prices, best modal price, and transport cost caveats."
            ),
            expected_output="JSON containing MandiResult with regional price entries and modal comparison.",
            agent=mandi_agent,
        )

        t_credit = Task(
            description=(
                "Analyze the KCC account data. Calculate credit utilization percentage, evaluate "
                "repayment score, check renewal due date, and determine urgency level (URGENT/UPCOMING/OK)."
            ),
            expected_output="JSON containing CreditResult with utilization, urgency, and interest subvention advice.",
            agent=credit_agent,
        )

        t_synthesis = Task(
            description=(
                "Synthesize all previous specialist reports. Call insurance_a2a_lookup to verify PMFBY crop insurance "
                "scheme eligibility and premium calculations. Compile a final priority-ordered recommendation package "
                "strictly conforming to FinalRecommendation JSON schema with advisory_only: true."
            ),
            expected_output="Valid FinalRecommendation JSON with prioritized actions, summaries, and safety warnings.",
            agent=synthesis_agent,
        )

        return Crew(
            agents=[profile_agent, weather_agent, mandi_agent, credit_agent, synthesis_agent],
            tasks=[t_profile, t_weather, t_mandi, t_credit, t_synthesis],
            process=Process.sequential,
            verbose=True,
            step_callback=crew_step_callback,
            task_callback=crew_task_callback,
        )

    def execute_workflow(self, farmer_id: str, use_live_crewai: bool = False) -> WorkflowState:
        """
        Executes the end-to-end multi-agent recommendation pipeline.
        Manages state propagation across tools and synthesizes validated Pydantic outputs.
        """
        run_id = str(uuid.uuid4())
        telemetry = self.telemetry or WorkflowTelemetry(run_id=run_id, farmer_id=farmer_id)
        state = WorkflowState(run_id=run_id, farmer_id=farmer_id)
        start_time = datetime.utcnow()

        try:
            # Step 1: Profile & KCC lookup via MCP tool
            s1 = telemetry.start_span("ProfileAgent_MCP_Lookup", {"farmer_id": farmer_id})
            profile_tool = FarmerProfileTool()
            kcc_tool = KCCLookupTool()

            profile_raw = profile_tool._run(farmer_id=farmer_id)
            kcc_raw = kcc_tool._run(farmer_id=farmer_id)

            p_data = json.loads(profile_raw)
            if "error" in p_data:
                state.errors.append(f"Profile error: {p_data['error']}")
                telemetry.end_span(s1, p_data, error=p_data["error"])
                state.status = "FAILED"
                return state

            state.farmer_profile = FarmerProfile(**p_data)

            k_data = json.loads(kcc_raw)
            if "error" not in k_data:
                state.kcc_details = KCCDetails(**k_data)
            telemetry.end_span(s1, {"profile": p_data, "kcc": k_data})

            # Step 2: Weather Agent via MCP tool
            s2 = telemetry.start_span("WeatherAgent_MCP_Lookup", {
                "lat": state.farmer_profile.lat,
                "lon": state.farmer_profile.lon,
            })
            weather_tool = WeatherForecastTool()
            weather_raw = weather_tool._run(
                lat=state.farmer_profile.lat,
                lon=state.farmer_profile.lon,
                location_name=f"{state.farmer_profile.village}, {state.farmer_profile.district}",
            )
            w_data = json.loads(weather_raw)
            state.weather_result = WeatherResult(**w_data)
            telemetry.end_span(s2, w_data)

            # Step 3: Mandi Agent via MCP tool
            s3 = telemetry.start_span("MandiAgent_MCP_Lookup", {
                "crop": state.farmer_profile.primary_crop,
                "state": state.farmer_profile.state,
                "district": state.farmer_profile.district,
            })
            mandi_tool = MandiPricesTool()
            mandi_raw = mandi_tool._run(
                commodity=state.farmer_profile.primary_crop,
                state=state.farmer_profile.state,
                district=state.farmer_profile.district,
            )
            m_data = json.loads(mandi_raw)
            state.mandi_result = MandiResult(**m_data)
            telemetry.end_span(s3, m_data)

            # Step 4: Credit Analysis
            s4 = telemetry.start_span("CreditAgent_Analysis", state.kcc_details.model_dump() if state.kcc_details else {})
            if state.kcc_details:
                available = max(0.0, state.kcc_details.sanctioned_limit - state.kcc_details.outstanding)
                urgency = "OK"
                note_parts = []

                if state.kcc_details.overdue_days > 0:
                    urgency = "URGENT"
                    note_parts.append(f"Account is overdue by {state.kcc_details.overdue_days} days. Surcharge rates apply.")
                elif state.kcc_details.utilization_pct > 85.0:
                    urgency = "URGENT"
                    note_parts.append(f"High credit utilization ({state.kcc_details.utilization_pct}%). Service interest promptly for 3% subvention.")
                elif state.kcc_details.utilization_pct > 50.0:
                    urgency = "UPCOMING"
                    note_parts.append(f"Moderate utilization ({state.kcc_details.utilization_pct}%). Available headroom: ₹{available:,.0f}.")
                else:
                    urgency = "OK"
                    note_parts.append("KCC account in good standing. Eligible for interest subvention on timely renewal.")

                state.credit_result = CreditResult(
                    kcc_details=state.kcc_details,
                    available_credit=available,
                    renewal_urgency=urgency,
                    recommendation_note=" ".join(note_parts),
                    advisory_only=True,
                )
            telemetry.end_span(s4, state.credit_result.model_dump() if state.credit_result else {})

            # Step 5: A2A Insurance Agent Delegation
            s5 = telemetry.start_span("SynthesisAgent_A2A_Insurance", {
                "crop": state.farmer_profile.primary_crop,
                "state": state.farmer_profile.state,
            })
            insurance_tool = InsuranceA2ATool()
            ins_raw = insurance_tool._run(
                crop=state.farmer_profile.primary_crop,
                state=state.farmer_profile.state,
                season="Rabi",
                land_area_ha=state.farmer_profile.land_area_ha,
            )
            i_data = json.loads(ins_raw)
            state.insurance_result = InsuranceResult(**i_data)
            telemetry.end_span(s5, i_data)

            # Step 6: Synthesis & Final Recommendation Compilation
            s6 = telemetry.start_span("SynthesisAgent_FinalCompilation", {})
            actions: list[RecommendedAction] = []
            safety_warnings: list[str] = []
            missing_or_stale: list[str] = []
            human_review = False
            human_reasons = []

            # Check if live Groq LLM key is configured
            groq_key = os.getenv("GROQ_API_KEY", "").strip()
            use_live_llm = groq_key.startswith("gsk_") and len(groq_key) > 20 and not groq_key.endswith("here")

            llm_synthesized_actions = None
            llm_summary = None

            if use_live_llm:
                try:
                    from groq import Groq
                    groq_client = Groq(api_key=groq_key)
                    prompt = f"""You are the Lead Agro-Financial Decision Orchestrator for Indian agriculture.
Synthesize the following ground-truth evidence for farmer {state.farmer_profile.name} (Crop: {state.farmer_profile.primary_crop}, Location: {state.farmer_profile.district}, {state.farmer_profile.state}):

1. Weather: Rain={state.weather_result.rainfall_mm_7day}mm, MaxTemp={state.weather_result.max_temp_c}C, FloodRisk={state.weather_result.flood_risk}, DroughtRisk={state.weather_result.drought_risk}
2. Market: Best Market={state.mandi_result.best_market_by_modal if state.mandi_result else 'N/A'}, Modal Prices Surveyed={len(state.mandi_result.prices) if state.mandi_result else 0}
3. Credit: Limit={state.credit_result.kcc_details.sanctioned_limit if state.credit_result else 0}, Outstanding={state.credit_result.kcc_details.outstanding if state.credit_result else 0}, Urgency={state.credit_result.renewal_urgency if state.credit_result else 'N/A'}
4. Insurance (PMFBY): Eligible={state.insurance_result.pmfby_eligible if state.insurance_result else False}, Premium={state.insurance_result.premium_pct if state.insurance_result else 0}%

Return a strictly valid JSON object with the following schema:
{{
  "actions": [
    {{
      "priority": 1,
      "category": "WEATHER|MARKET|CREDIT|INSURANCE",
      "action": "clear action title",
      "rationale": "detailed practical rationale",
      "evidence_sources": ["source description"],
      "confidence": "HIGH|MEDIUM|LOW",
      "requires_human_confirmation": true|false,
      "human_confirmation_reason": "reason if required else null"
    }}
  ]
}}"""
                    resp = groq_client.chat.completions.create(
                        model=os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b"),
                        messages=[
                            {"role": "system", "content": "You output only strictly valid JSON. Do not include markdown codeblocks or extra text."},
                            {"role": "user", "content": prompt}
                        ],
                        response_format={"type": "json_object"},
                        temperature=0.2,
                        max_tokens=800,
                    )
                    content = resp.choices[0].message.content
                    parsed = json.loads(content)
                    raw_actions = parsed.get("actions", [])
                    if raw_actions:
                        llm_synthesized_actions = [RecommendedAction(**a) for a in raw_actions]
                except Exception as ex:
                    logger.warning(f"Groq dynamic LLM synthesis fallback to heuristic engine: {ex}")

            if llm_synthesized_actions:
                actions = llm_synthesized_actions
                for a in actions:
                    if a.requires_human_confirmation:
                        human_review = True
                        if a.human_confirmation_reason:
                            human_reasons.append(a.human_confirmation_reason)
            else:
                # 1. Weather Advisory Actions
                if state.weather_result:
                    if state.weather_result.flood_risk == "HIGH":
                        actions.append(RecommendedAction(
                            priority=1,
                            category="WEATHER",
                            action="Inspect and clear field drainage channels immediately",
                            rationale=f"Forecast predicts {state.weather_result.rainfall_mm_7day} mm rainfall causing high waterlogging risk.",
                            evidence_sources=[f"Open-Meteo 7-day forecast ({state.weather_result.data_source})"],
                            confidence="HIGH",
                            requires_human_confirmation=True,
                            human_confirmation_reason="High rainfall risk requires on-site field inspection before digging drainage.",
                        ))
                        human_review = True
                        human_reasons.append("Heavy rainfall flood warning")
                    elif state.weather_result.drought_risk == "HIGH":
                        actions.append(RecommendedAction(
                            priority=1,
                            category="WEATHER",
                            action="Apply straw mulching and schedule early morning micro-irrigation",
                            rationale=f"Peak temperature reaching {state.weather_result.max_temp_c}°C with low rainfall ({state.weather_result.rainfall_mm_7day} mm).",
                            evidence_sources=[f"Open-Meteo forecast ({state.weather_result.data_source})"],
                            confidence="HIGH",
                        ))
                    else:
                        actions.append(RecommendedAction(
                            priority=3,
                            category="WEATHER",
                            action="Proceed with scheduled weeding and fertilizer application",
                            rationale="Favorable weather window with moderate temperatures and no severe weather events.",
                            evidence_sources=[f"Open-Meteo ({state.weather_result.data_source})"],
                            confidence="MEDIUM",
                        ))

                # 2. Market Pricing Actions
                if state.mandi_result and state.mandi_result.prices:
                    best = state.mandi_result.best_market_by_modal or state.mandi_result.prices[0]["market"]
                    top_price = max(p.modal_price_per_quintal for p in state.mandi_result.prices)
                    actions.append(RecommendedAction(
                        priority=2,
                        category="MARKET",
                        action=f"Plan produce transport to {best}",
                        rationale=f"Highest modal price observed at ₹{top_price:,.0f}/Qtl across surveyed mandis.",
                        evidence_sources=[f"APMC Mandi records ({state.mandi_result.prices[0].data_source})"],
                        confidence="MEDIUM",
                    ))
                else:
                    missing_or_stale.append("Live mandi price data unavailable; verify local APMC rates before transport.")

                # 3. Credit & KCC Actions
                if state.credit_result:
                    if state.credit_result.renewal_urgency == "URGENT":
                        actions.append(RecommendedAction(
                            priority=1,
                            category="CREDIT",
                            action="Visit bank branch to renew Kisan Credit Card limit",
                            rationale=state.credit_result.recommendation_note,
                            evidence_sources=["KCC Account records (synthetic benchmark)"],
                            confidence="HIGH",
                            requires_human_confirmation=True,
                            human_confirmation_reason="Loan renewal requires bank documentation and in-person branch verification.",
                        ))
                        human_review = True
                        human_reasons.append("Urgent KCC renewal due")
                    elif state.credit_result.renewal_urgency == "UPCOMING":
                        actions.append(RecommendedAction(
                            priority=4,
                            category="CREDIT",
                            action="Review crop input expenditure against remaining credit limit",
                            rationale=state.credit_result.recommendation_note,
                            evidence_sources=["KCC Account records"],
                            confidence="MEDIUM",
                        ))

                # 4. Insurance Actions
                if state.insurance_result and state.insurance_result.pmfby_eligible:
                    premium_str = f"₹{state.insurance_result.estimated_premium_for_farm:,.0f}" if state.insurance_result.estimated_premium_for_farm else f"{state.insurance_result.premium_pct}%"
                    actions.append(RecommendedAction(
                        priority=3,
                        category="INSURANCE",
                        action=f"Verify PMFBY crop insurance enrolment for {state.farmer_profile.primary_crop}",
                        rationale=f"Eligible crop under state notification. Estimated farm premium: {premium_str} (Sum insured: ₹{state.insurance_result.sum_insured_per_ha:,.0f}/ha).",
                        evidence_sources=["PMFBY Public Scheme Notifications 2024-25 via ADK A2A"],
                        confidence="HIGH",
                        requires_human_confirmation=True,
                        human_confirmation_reason="Insurance policy issuance requires CSC or bank application before notification cut-off date.",
                    ))
                    human_review = True
                    human_reasons.append("Crop insurance policy confirmation needed")

            # Mandatory safety constraints
            safety_warnings.append("Advisory non-binding: Farmer must verify market transport logistics and bank terms independently.")

            # Sort actions by priority
            actions.sort(key=lambda x: x.priority)

            duration = (datetime.utcnow() - start_time).total_seconds()
            state.recommendation = FinalRecommendation(
                run_id=run_id,
                generated_at=datetime.utcnow(),
                farmer_id=farmer_id,
                farmer_name=state.farmer_profile.name,
                crop=state.farmer_profile.primary_crop,
                location=f"{state.farmer_profile.district}, {state.farmer_profile.state}",
                advisory_only=True,
                human_review_required=human_review,
                human_review_reason="; ".join(human_reasons) if human_reasons else None,
                recommended_actions=actions,
                weather_summary=state.weather_result.crop_advisory if state.weather_result else "No weather data",
                market_summary=f"Surveyed {len(state.mandi_result.prices)} mandis for {state.farmer_profile.primary_crop}. Best rate: {state.mandi_result.best_market_by_modal}." if state.mandi_result else "No market data",
                credit_summary=state.credit_result.recommendation_note if state.credit_result else "No credit data",
                insurance_summary=state.insurance_result.disclaimer if state.insurance_result else "No insurance data",
                missing_or_stale_data=missing_or_stale,
                safety_warnings=safety_warnings,
                model_used=os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b"),
                execution_time_sec=round(duration, 2),
            )

            state.status = "COMPLETED"
            telemetry.end_span(s6, state.recommendation.model_dump())
            telemetry.finish(status="COMPLETED", output_summary=state.recommendation.model_dump())

            return state
        except Exception as e:
            logger.exception(f"Workflow execution failed: {e}")
            state.status = "FAILED"
            state.errors.append(str(e))
            telemetry.finish(status="FAILED", output_summary={"error": str(e)})
            return state
