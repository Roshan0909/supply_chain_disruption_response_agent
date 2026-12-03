"""Comprehensive verification tests for Phase 5: LangGraph 8-Node State Machine and Workflow Engine."""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.app.core.database import Base
from backend.app.models.user import User
from backend.app.models.disruption import Disruption
from backend.app.models.workflow import WorkflowRun
from backend.app.services.user_service import seed_default_users, get_user_by_username
from backend.app.services.seed_data import seed_synthetic_data
from backend.app.graph.workflow import build_disruption_workflow, disruption_graph
from backend.app.graph.state import AgentState
from backend.app.services.workflow_service import WorkflowService


TEST_DB_URL = "sqlite:///:memory:"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="module")
def db_session():
    """Create tables and seed data for workflow tests."""
    Base.metadata.create_all(bind=engine)
    session = TestingSession()
    seed_default_users(session)
    seed_synthetic_data(session)
    yield session
    session.close()
    Base.metadata.drop_all(bind=engine)


def test_langgraph_happy_path_pause_at_approval_gate(db_session):
    """Verify workflow executes nodes 1 to 6 and pauses at Node 7 (Manager Approval Gate)."""
    disruption = db_session.query(Disruption).filter(Disruption.affected_item_sku == "MCU-9901").first()
    assert disruption is not None

    initial_state: AgentState = {
        "disruption_payload": {
            "id": disruption.id,
            "title": disruption.title,
            "disruption_type": disruption.disruption_type,
            "affected_item_sku": disruption.affected_item_sku,
            "affected_supplier_name": disruption.affected_supplier_name,
            "severity": disruption.severity,
            "required_units": disruption.required_units,
            "target_delivery_days": disruption.target_delivery_days,
            "max_approved_budget": disruption.max_approved_budget
        },
        "retry_count": 0,
        "current_node": "Signal Intake Node",
        "workflow_status": "IN_PROGRESS"
    }

    graph = build_disruption_workflow()
    res = graph.invoke(initial_state)

    # Must halt at Manager Approval Gate
    assert res["current_node"] == "Manager Approval Node"
    assert res["workflow_status"] == "PAUSED_FOR_APPROVAL"
    assert len(res["retrieved_evidence"]) == 3
    assert len(res["scenarios"]) >= 2
    assert len(res["feasible_scenarios"]) >= 2
    assert len(res["ranked_scenarios"]) >= 2
    # No final report yet
    assert res.get("final_report") is None


def test_langgraph_resume_with_approval_generates_final_report(db_session):
    """Verify resuming with manager APPROVAL runs Node 8 (Reporting) and finalizes workflow."""
    disruption = db_session.query(Disruption).filter(Disruption.affected_item_sku == "MCU-9901").first()

    # Phase 1 run up to approval pause
    run = WorkflowService.start_workflow(
        db=db_session,
        disruption_id=disruption.id,
        user_username="business_user"
    )
    assert run.status == "PAUSED_FOR_APPROVAL"
    assert len(run.scenarios) >= 2
    assert len(run.evidence_chunks) == 3
    assert run.final_report is None

    # Resume with Manager Approval
    resumed_run = WorkflowService.resume_with_decision(
        db=db_session,
        workflow_run_id=run.id,
        decision="APPROVE",
        rationale="Approved Scenario A to meet plant restart deadline.",
        approver_username="manager",
        approver_role="supply_chain_manager",
        scenario_id=run.scenarios[0].id
    )

    assert resumed_run.status == "COMPLETED"
    assert resumed_run.current_node == "Reporting Node"
    assert resumed_run.final_report is not None
    assert "Supply Chain Disruption Response Final Report" in resumed_run.final_report
    assert "Deterministic Constraint Validation Results" in resumed_run.final_report
    assert "Human-in-the-Loop Manager Sign-Off" in resumed_run.final_report
    assert "Approved Scenario A" in resumed_run.final_report


def test_langgraph_invalid_input_controlled_error():
    """Verify malformed disruption signal is routed to controlled error path."""
    invalid_state: AgentState = {
        "disruption_payload": {
            "title": "Broken Signal",
            "required_units": -100,  # Negative units violate schema
            "max_approved_budget": 0
        },
        "retry_count": 0,
        "workflow_status": "IN_PROGRESS"
    }

    graph = build_disruption_workflow()
    res = graph.invoke(invalid_state)

    assert res["is_input_valid"] is False
    assert res["current_node"] == "Controlled Error Node"
    assert res["workflow_status"] == "FAILED"
    assert "Missing mandatory fields" in res["error_message"] or "greater than zero" in res["error_message"]


def test_langgraph_missing_evidence_routes_to_manual_review():
    """Verify missing/irrelevant evidence routes to Manual Review Gate (BRD Section 5.2)."""
    unrelated_state: AgentState = {
        "disruption_payload": {
            "title": "Exotic Superconducting Cryogenic Coolant Anomaly",
            "disruption_type": "quantum_vacuum_decay",
            "affected_item_sku": "NON_EXISTENT_SKU_999",
            "required_units": 100,
            "target_delivery_days": 5,
            "max_approved_budget": 10000
        },
        "retry_count": 0,
        "workflow_status": "IN_PROGRESS"
    }

    graph = build_disruption_workflow()
    res = graph.invoke(unrelated_state)

    assert res["current_node"] == "Manual Review Node"
    assert res["workflow_status"] == "MANUAL_REVIEW"
    assert res["evidence_status"] == "NOT_EVIDENCED"
    assert res.get("manual_review", {}).get("stage") == "POLICY_RETRIEVAL"


def test_langgraph_constraint_failure_routes_to_manual_review(db_session):
    """Verify case failing constraints (<2 feasible) routes to Manual Review."""
    # Case 4: 5000 units, 1 day lead time, $3000 budget (fails constraints)
    disruption = db_session.query(Disruption).filter(Disruption.title.contains("Extreme Budget")).first()
    assert disruption is not None

    initial_state: AgentState = {
        "disruption_payload": {
            "id": disruption.id,
            "title": disruption.title,
            "disruption_type": disruption.disruption_type,
            "affected_item_sku": disruption.affected_item_sku,
            "affected_supplier_name": disruption.affected_supplier_name,
            "severity": disruption.severity,
            "required_units": disruption.required_units,
            "target_delivery_days": disruption.target_delivery_days,
            "max_approved_budget": disruption.max_approved_budget
        },
        "retry_count": 1,  # Force beyond retry limit to test terminal manual review
        "current_node": "Signal Intake Node",
        "workflow_status": "IN_PROGRESS"
    }

    graph = build_disruption_workflow()
    res = graph.invoke(initial_state)

    assert res["current_node"] == "Manual Review Node"
    assert res["workflow_status"] == "MANUAL_REVIEW"
    assert len(res["feasible_scenarios"]) < 2
    assert res.get("manual_review", {}).get("stage") == "CONSTRAINT_VALIDATION"
