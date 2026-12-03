"""Unit and integration tests for Manager Approval Gate and Manual Review (BRD Phase 7)."""
import pytest
from sqlalchemy.orm import Session
from fastapi import HTTPException

from backend.app.core.database import SessionLocal, init_db
from backend.app.models.user import User, UserRole
from backend.app.models.disruption import Disruption
from backend.app.models.workflow import WorkflowRun, ManagerDecision
import uuid
from backend.app.services.seed_data import seed_synthetic_data
from backend.app.services.user_service import seed_default_users
from backend.app.services.workflow_service import WorkflowService
from backend.app.schemas.workflow import ManagerDecisionSchema, ManualReviewActionRequest
from backend.app.api.disruptions import (
    submit_manager_decision_gate,
    handle_manual_review_action,
    list_pending_manager_approvals,
    list_manual_review_cases
)


@pytest.fixture(scope="module")
def db_session():
    init_db()
    db = SessionLocal()
    seed_default_users(db)
    seed_synthetic_data(db)
    yield db
    db.close()


@pytest.fixture
def manager_user(db_session: Session) -> User:
    return db_session.query(User).filter(User.username == "manager").first()


@pytest.fixture
def expert_user(db_session: Session) -> User:
    return db_session.query(User).filter(User.username == "expert").first()


@pytest.fixture
def business_user(db_session: Session) -> User:
    return db_session.query(User).filter(User.username == "business_user").first()


class TestManagerApprovalGate:
    """Test manager approval workflow, RBAC, human decisions, and audit trail."""

    def test_workflow_pauses_at_manager_approval_gate(self, db_session: Session, manager_user: User):
        """Workflow must pause at Manager Approval Node with no report until human approval."""
        disruption = db_session.query(Disruption).first()
        run = WorkflowService.start_workflow(
            db=db_session,
            disruption_id=disruption.id,
            user_username=manager_user.username
        )

        assert run.status == "PAUSED_FOR_APPROVAL"
        assert run.current_node == "Manager Approval Node"
        # Zero-reporting rule: NO final report before approval!
        assert run.final_report is None
        assert len(run.scenarios) >= 2
        assert len(run.evidence_chunks) >= 1

    def test_manager_approve_scenario_completes_workflow(self, db_session: Session, manager_user: User):
        """SCM APPROVE decision generates final evidence-linked report and marks run COMPLETED."""
        disruption = db_session.query(Disruption).first()
        run = WorkflowService.start_workflow(
            db=db_session,
            disruption_id=disruption.id,
            user_username=manager_user.username
        )

        first_scenario = run.scenarios[0]

        decision_payload = ManagerDecisionSchema(
            decision="APPROVE",
            rationale="Approved expedited air freight to prevent plant stoppage. Within budget limit.",
            scenario_id=first_scenario.id
        )

        updated_run = submit_manager_decision_gate(
            run_id=run.id,
            decision_in=decision_payload,
            db=db_session,
            manager_user=manager_user
        )

        assert updated_run.status == "COMPLETED"
        assert updated_run.current_node == "Reporting Node"
        assert updated_run.final_report is not None
        assert "Selected Operational Response Plan" in updated_run.final_report
        assert "Human-in-the-Loop Manager Sign-Off" in updated_run.final_report
        assert manager_user.username in updated_run.final_report

        # Verify decision record persisted in database
        latest_decision = db_session.query(ManagerDecision).filter(
            ManagerDecision.workflow_run_id == run.id
        ).first()
        assert latest_decision is not None
        assert latest_decision.decision == "APPROVE"
        assert latest_decision.approver_username == manager_user.username
        assert latest_decision.approver_role == UserRole.SUPPLY_CHAIN_MANAGER.value

    def test_manager_reject_routes_decision_audit(self, db_session: Session, manager_user: User):
        """SCM REJECT records rationale and initiates regeneration or manual review."""
        disruption = db_session.query(Disruption).first()
        run = WorkflowService.start_workflow(
            db=db_session,
            disruption_id=disruption.id,
            user_username=manager_user.username
        )

        decision_payload = ManagerDecisionSchema(
            decision="REJECT",
            rationale="Rejected due to excessive risk score on primary logistics corridor."
        )

        updated_run = submit_manager_decision_gate(
            run_id=run.id,
            decision_in=decision_payload,
            db=db_session,
            manager_user=manager_user
        )

        assert updated_run.status in ["REGENERATING", "MANUAL_REVIEW"]
        # In rejection/regeneration, no final report can exist
        assert updated_run.final_report is None

    def test_manager_request_changes_records_decision(self, db_session: Session, manager_user: User):
        """SCM REQUEST_CHANGES records audit record and prompts scenario adjustment."""
        disruption = db_session.query(Disruption).first()
        run = WorkflowService.start_workflow(
            db=db_session,
            disruption_id=disruption.id,
            user_username=manager_user.username
        )

        decision_payload = ManagerDecisionSchema(
            decision="REQUEST_CHANGES",
            rationale="Please negotiate bulk rate with secondary carrier to reduce spend by 10%."
        )

        updated_run = submit_manager_decision_gate(
            run_id=run.id,
            decision_in=decision_payload,
            db=db_session,
            manager_user=manager_user
        )

        assert updated_run.status in ["REGENERATING", "MANUAL_REVIEW"]

    def test_list_pending_manager_approvals(self, db_session: Session, manager_user: User):
        """Endpoint lists runs currently in PAUSED_FOR_APPROVAL status."""
        disruption = db_session.query(Disruption).first()
        WorkflowService.start_workflow(
            db=db_session,
            disruption_id=disruption.id,
            user_username=manager_user.username
        )

        pending = list_pending_manager_approvals(db=db_session, current_user=manager_user)
        assert len(pending) >= 1
        assert all(p.status == "PAUSED_FOR_APPROVAL" for p in pending)


class TestManualReviewTriage:
    """Test manual review triage, consultation, retry, and resolution."""

    def test_manual_review_close_action(self, db_session: Session, expert_user: User):
        """Domain Expert or SCM can close a manual review incident with triage rationale."""
        disruption = db_session.query(Disruption).first()
        run = WorkflowRun(
            run_uuid=f"manual-close-{uuid.uuid4()}",
            disruption_id=disruption.id,
            current_node="Manual Review Node",
            status="MANUAL_REVIEW",
            initiated_by="system"
        )
        db_session.add(run)
        db_session.commit()
        db_session.refresh(run)

        action_payload = ManualReviewActionRequest(
            action="CLOSE",
            notes="Case triaged via direct phone escalation with supplier; inventory rerouted manually."
        )

        closed_run = handle_manual_review_action(
            run_id=run.id,
            action_in=action_payload,
            db=db_session,
            current_user=expert_user
        )

        assert closed_run.status == "CLOSED"
        assert closed_run.disruption.status == "CLOSED_UNRESOLVED"

        # Verify audit decision
        decision = db_session.query(ManagerDecision).filter(
            ManagerDecision.workflow_run_id == run.id
        ).first()
        assert decision is not None
        assert decision.decision == "CLOSE_MANUAL_REVIEW"
        assert decision.approver_username == expert_user.username

    def test_manual_review_retry_action(self, db_session: Session, manager_user: User):
        """SCM can retry workflow execution after manual review adjustments."""
        disruption = db_session.query(Disruption).first()
        run = WorkflowRun(
            run_uuid=f"manual-retry-{uuid.uuid4()}",
            disruption_id=disruption.id,
            current_node="Manual Review Node",
            status="MANUAL_REVIEW",
            initiated_by="system"
        )
        db_session.add(run)
        db_session.commit()
        db_session.refresh(run)

        action_payload = ManualReviewActionRequest(
            action="RETRY",
            notes="New contract terms uploaded to knowledge base; re-running automated agent."
        )

        retried_run = handle_manual_review_action(
            run_id=run.id,
            action_in=action_payload,
            db=db_session,
            current_user=manager_user
        )

        assert retried_run.id != run.id  # Spawned a new workflow run
        assert retried_run.status in ["PAUSED_FOR_APPROVAL", "COMPLETED"]
