"""
Tests for KisanCrew multi-agent orchestration pipeline, state propagation, and synthesis.
"""
import pytest
from crews.kisan_crew import KisanCrew
from observability.callbacks import WorkflowTelemetry


def test_orchestration_farmer_1_ramesh_kumar():
    """Test full pipeline for synthetic farmer 1 (Wheat in UP, 20% KCC)."""
    crew = KisanCrew()
    state = crew.execute_workflow(farmer_id="11111111-1111-1111-1111-111111111111")

    assert state.status == "COMPLETED"
    assert state.farmer_profile is not None
    assert state.farmer_profile.name == "Ramesh Kumar (Synthetic)"
    assert state.weather_result is not None
    assert state.mandi_result is not None
    assert state.credit_result is not None
    assert state.credit_result.renewal_urgency == "OK"
    assert state.insurance_result is not None
    assert state.insurance_result.pmfby_eligible is True

    # Validate FinalRecommendation structure
    rec = state.recommendation
    assert rec is not None
    assert rec.advisory_only is True
    assert len(rec.recommended_actions) >= 3
    # Check priority ordering
    priorities = [a.priority for a in rec.recommended_actions]
    assert priorities == sorted(priorities)


def test_orchestration_farmer_3_urgent_kcc_renewal():
    """Test farmer 3 (Santosh Patil, Cotton, 95% KCC) triggers URGENT flag and human confirmation."""
    crew = KisanCrew()
    state = crew.execute_workflow(farmer_id="33333333-3333-3333-3333-333333333333")

    assert state.status == "COMPLETED"
    assert state.credit_result.renewal_urgency == "URGENT"
    rec = state.recommendation
    assert rec.human_review_required is True
    assert "Urgent KCC renewal due" in rec.human_review_reason

    # Find credit action
    credit_action = next(a for a in rec.recommended_actions if a.category == "CREDIT")
    assert credit_action.priority == 1
    assert credit_action.requires_human_confirmation is True


def test_orchestration_invalid_farmer_id_fallback():
    """Test workflow gracefully fails with typed error when farmer UUID does not exist."""
    crew = KisanCrew()
    state = crew.execute_workflow(farmer_id="00000000-0000-0000-0000-000000000000")

    assert state.status == "FAILED"
    assert len(state.errors) > 0
    assert "not found" in state.errors[0].lower()


def test_telemetry_span_recording():
    """Verify telemetry tracks spans and duration."""
    telemetry = WorkflowTelemetry(run_id="test-run-123", farmer_id="11111111-1111-1111-1111-111111111111")
    crew = KisanCrew(telemetry=telemetry)
    state = crew.execute_workflow(farmer_id="11111111-1111-1111-1111-111111111111")

    assert len(telemetry.spans) >= 5
    span_names = [s["name"] for s in telemetry.spans]
    assert "ProfileAgent_MCP_Lookup" in span_names
    assert "WeatherAgent_MCP_Lookup" in span_names
    assert "SynthesisAgent_FinalCompilation" in span_names
    assert all(s["status"] == "SUCCESS" for s in telemetry.spans)
