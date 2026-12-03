"""Comprehensive verification tests for Phase 3: Database Design (11 Entities) and Synthetic Data."""
import pytest
from datetime import datetime, timezone
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.app.core.database import Base
from backend.app.models.user import User
from backend.app.models.disruption import Disruption
from backend.app.models.supplier import Supplier
from backend.app.models.inventory import InventoryItem
from backend.app.models.logistics import LogisticsOption
from backend.app.models.policy import PolicySource
from backend.app.models.workflow import (
    WorkflowRun, RetrievedEvidence, ResponseScenario, ConstraintResult, ManagerDecision
)
from backend.app.services.user_service import seed_default_users, get_user_by_username
from backend.app.services.seed_data import seed_synthetic_data
from backend.app.api.disruptions import (
    list_disruptions, get_disruption_details, create_disruption_signal,
    list_suppliers, list_inventory_items, list_logistics_options, list_policy_sources, create_policy_source
)
from backend.app.schemas.disruption import DisruptionCreate
from backend.app.schemas.policy import PolicySourceCreate
from backend.app.schemas.user import UserRole
from fastapi import HTTPException

# Test in-memory database
TEST_DB_URL = "sqlite:///:memory:"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="module")
def db_session():
    """Create all 11 entity tables and seed default users and synthetic datasets."""
    Base.metadata.create_all(bind=engine)
    session = TestingSession()
    seed_default_users(session)
    seed_synthetic_data(session)
    yield session
    session.close()
    Base.metadata.drop_all(bind=engine)


def test_eleven_core_entities_exist_in_metadata():
    """Verify that all 11 core BRD entities are present in SQLAlchemy metadata."""
    table_names = set(Base.metadata.tables.keys())
    required_tables = {
        "users",
        "disruptions",
        "suppliers",
        "inventory_items",
        "logistics_options",
        "policy_sources",
        "workflow_runs",
        "retrieved_evidence",
        "response_scenarios",
        "constraint_results",
        "manager_decisions",
    }
    assert required_tables.issubset(table_names), f"Missing tables: {required_tables - table_names}"


def test_synthetic_suppliers_seeded(db_session):
    """Verify suppliers are seeded with allowlist status and lead times."""
    suppliers = db_session.query(Supplier).all()
    assert len(suppliers) >= 5
    allowlisted = [s for s in suppliers if s.is_allowlisted]
    non_allowlisted = [s for s in suppliers if not s.is_allowlisted]
    assert len(allowlisted) == 4
    assert len(non_allowlisted) == 1
    assert non_allowlisted[0].code == "SUP-999"


def test_synthetic_inventory_seeded(db_session):
    """Verify inventory items are seeded with stock on hand and reorder levels."""
    items = db_session.query(InventoryItem).all()
    assert len(items) >= 5
    mcu = db_session.query(InventoryItem).filter(InventoryItem.sku == "MCU-9901").first()
    assert mcu is not None
    assert mcu.current_stock == 350
    assert mcu.safety_stock == 500


def test_synthetic_logistics_seeded(db_session):
    """Verify logistics options cover air, ocean, rail, and road."""
    options = db_session.query(LogisticsOption).all()
    assert len(options) >= 5
    modes = {opt.transport_mode for opt in options}
    assert "AIR_EXPRESS" in modes
    assert "SEA_FREIGHT" in modes
    assert "ROAD_EXPEDITED" in modes


def test_synthetic_policies_seeded(db_session):
    """Verify 3 approved policy documents are registered with approved content."""
    policies = db_session.query(PolicySource).filter(PolicySource.approval_status == "APPROVED").all()
    assert len(policies) >= 3
    doc_types = {p.document_type for p in policies}
    assert "CONTRACT" in doc_types
    assert "SOP" in doc_types
    assert "POLICY" in doc_types
    for p in policies:
        assert len(p.content_text) > 200


def test_synthetic_disruptions_seeded(db_session):
    """Verify 4 synthetic disruption cases covering supplier outage, stockout, and logistics delay."""
    disruptions = db_session.query(Disruption).all()
    assert len(disruptions) >= 4
    types = {d.disruption_type for d in disruptions}
    assert "supplier_outage" in types
    assert "inventory_shortage" in types
    assert "logistics_delay" in types


def test_workflow_relational_hierarchy(db_session):
    """Verify full relational tree across WorkflowRun -> Scenario -> Constraint -> ManagerDecision."""
    disruption = db_session.query(Disruption).first()
    
    # Create WorkflowRun
    run = WorkflowRun(
        run_uuid="test-run-uuid-001",
        disruption_id=disruption.id,
        current_node="Risk Comparison Node",
        status="PAUSED_FOR_APPROVAL",
        model_name="gemini-1.5-pro",
        embedding_model="all-MiniLM-L6-v2",
        initiated_by="test_user"
    )
    db_session.add(run)
    db_session.commit()
    db_session.refresh(run)

    # Create RetrievedEvidence
    evidence = RetrievedEvidence(
        workflow_run_id=run.id,
        query_text="emergency air freight spend limits",
        chunk_id="chunk-msa-001",
        content="Expedited freight surcharges up to $50,000 USD are authorized.",
        similarity_score=0.91,
        document_name="Enterprise Master Supply Agreement",
        document_version="1.2",
        section_reference="Section 9.4"
    )
    db_session.add(evidence)

    # Create ResponseScenario
    scenario = ResponseScenario(
        workflow_run_id=run.id,
        scenario_name="Scenario A: Pacific Horizon Air Express",
        proposed_supplier_name="Pacific Horizon Components",
        proposed_carrier_name="AeroExpress Global Cargo",
        quantity=1000,
        estimated_cost=32500.0,
        lead_time_days=4,
        risk_score=2.5,
        actions='["Issue emergency purchase order", "Reserve air cargo slots"]',
        assumptions='["Air corridor remains open"]',
        trade_offs='["Higher unit cost for 4-day delivery"]',
        citations='["chunk-msa-001"]',
        is_feasible=True,
        rank=1
    )
    db_session.add(scenario)
    db_session.commit()
    db_session.refresh(scenario)

    # Create ConstraintResult
    constraint = ConstraintResult(
        scenario_id=scenario.id,
        constraint_type="SPEND_LIMIT",
        input_value="32500.0",
        observed_value="32500.0",
        threshold_value="50000.0",
        is_passed=True,
        violation_details=None
    )
    db_session.add(constraint)

    # Create ManagerDecision
    decision = ManagerDecision(
        workflow_run_id=run.id,
        scenario_id=scenario.id,
        decision="APPROVE",
        rationale="Approved Scenario A due to critical production deadline.",
        approver_username="manager",
        approver_role="supply_chain_manager"
    )
    db_session.add(decision)
    db_session.commit()

    # Verify relationships
    assert len(run.evidence_chunks) == 1
    assert len(run.scenarios) == 1
    assert len(run.scenarios[0].constraint_results) == 1
    assert run.scenarios[0].constraint_results[0].is_passed is True
    assert len(run.decisions) == 1
    assert run.decisions[0].decision == "APPROVE"


def test_disruption_api_endpoints(db_session):
    """Verify REST endpoints for listing and creating disruptions."""
    analyst = get_user_by_username(db_session, "business_user")
    
    # List disruptions
    disruptions = list_disruptions(skip=0, limit=10, db=db_session, current_user=analyst)
    assert len(disruptions) >= 4

    # Create disruption
    new_signal = DisruptionCreate(
        title="Custom Test Disruption - Port Slowdown",
        disruption_type="logistics_delay",
        affected_item_sku="MCU-9901",
        affected_supplier_name="ChipCore Microelectronics",
        severity="MEDIUM",
        impact_description="Port labor negotiation causing 5-day clearance delay.",
        required_units=500,
        target_delivery_days=10,
        max_approved_budget=35000
    )
    created = create_disruption_signal(disruption_in=new_signal, db=db_session, current_user=analyst)
    assert created.id is not None
    assert created.status == "RECEIVED"
    assert created.reported_by == "business_user"

    # Fetch by ID
    fetched = get_disruption_details(disruption_id=created.id, db=db_session, current_user=analyst)
    assert fetched.title == "Custom Test Disruption - Port Slowdown"


def test_policy_creation_rbac(db_session):
    """Verify Domain Expert can register policies, but non-expert is blocked."""
    expert = get_user_by_username(db_session, "expert")
    analyst = get_user_by_username(db_session, "business_user")

    policy_payload = PolicySourceCreate(
        title="Supplier Code of Conduct 2026",
        document_type="POLICY",
        file_path="/app/data/policies/code_of_conduct.txt",
        version="1.0",
        approval_status="APPROVED",
        approved_by="Dr. David Miller",
        content_text="Suppliers must adhere to strict environmental and labor standards."
    )

    created_policy = create_policy_source(policy_in=policy_payload, db=db_session, current_user=expert)
    assert created_policy.id is not None
    assert created_policy.title == "Supplier Code of Conduct 2026"

    # Non-expert blocked by dependency check
    from backend.app.api.deps import require_domain_expert
    with pytest.raises(HTTPException) as exc_info:
        require_domain_expert(current_user=analyst)
    assert exc_info.value.status_code == 403
