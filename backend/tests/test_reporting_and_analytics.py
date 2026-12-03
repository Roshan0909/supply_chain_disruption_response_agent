"""Unit and integration tests for Final Reporting and Analytics (BRD Phase 8)."""
import pytest
from sqlalchemy.orm import Session
from backend.app.core.database import SessionLocal, init_db
from backend.app.models.user import User
from backend.app.models.disruption import Disruption
from backend.app.models.workflow import WorkflowRun
from backend.app.services.seed_data import seed_synthetic_data
from backend.app.services.user_service import seed_default_users
from backend.app.services.workflow_service import WorkflowService
from backend.app.services.report_service import ReportService
from backend.app.schemas.workflow import ManagerDecisionSchema
from backend.app.api.disruptions import (
    submit_manager_decision_gate,
    get_operational_analytics_summary,
    list_completed_reports,
    download_run_report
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


class TestReportingAndAnalytics:
    """Test suite for Report generation, export, and analytics aggregation."""

    def test_report_generation_requires_approval(self, db_session: Session, manager_user: User):
        """Zero-reporting rule: Final report is None until Manager Decision APPROVE is processed."""
        disruption = db_session.query(Disruption).first()
        run = WorkflowService.start_workflow(
            db=db_session,
            disruption_id=disruption.id,
            user_username=manager_user.username
        )

        assert run.status == "PAUSED_FOR_APPROVAL"
        assert run.final_report is None

        # SCM approves
        approved_run = submit_manager_decision_gate(
            run_id=run.id,
            decision_in=ManagerDecisionSchema(
                decision="APPROVE",
                rationale="Approved within lead time and financial budget constraints.",
                scenario_id=run.scenarios[0].id
            ),
            db=db_session,
            manager_user=manager_user
        )

        assert approved_run.status == "COMPLETED"
        assert approved_run.final_report is not None
        assert "Supply Chain Disruption Response Final Report" in approved_run.final_report
        assert "Selected Operational Response Plan" in approved_run.final_report
        assert "Deterministic Constraint Validation Results" in approved_run.final_report
        assert "Human-in-the-Loop Manager Sign-Off" in approved_run.final_report

    def test_analytics_summary_computation(self, db_session: Session, manager_user: User):
        """Test calculation of operational metrics, budget savings, and constraint pass rate."""
        summary = ReportService.get_analytics_summary(db_session)

        assert summary["total_disruptions"] >= 4
        assert summary["total_budget_authorized"] > 0
        assert "severity_distribution" in summary
        assert "type_distribution" in summary
        assert "average_lead_time_days" in summary
        assert summary["total_constraint_checks"] > 0
        assert summary["constraint_pass_rate_percent"] > 0
        assert summary["compliance_enforcement_status"] == "100% Zero-Tolerance Grounded"

    def test_reports_list_and_download(self, db_session: Session, manager_user: User):
        """Test listing completed reports and downloading markdown export."""
        reports = list_completed_reports(db=db_session, current_user=manager_user)
        assert len(reports) >= 1
        latest_report = reports[0]
        assert latest_report.status == "COMPLETED"
        assert latest_report.final_report is not None

        # Download report response
        response = download_run_report(run_id=latest_report.id, db=db_session, current_user=manager_user)
        assert response.status_code == 200
        assert response.media_type == "text/markdown"
        assert "attachment; filename=" in response.headers["content-disposition"]
        assert len(response.body) > 100
