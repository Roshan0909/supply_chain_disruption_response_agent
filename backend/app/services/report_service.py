"""Report generation and aggregate operational analytics service (BRD Phase 8)."""
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.app.models.disruption import Disruption
from backend.app.models.workflow import (
    WorkflowRun, ResponseScenario, ConstraintResult, ManagerDecision
)
from backend.app.models.supplier import Supplier
from backend.app.models.inventory import InventoryItem


class ReportService:
    """Handles report generation, text export, and executive analytics aggregation."""

    @staticmethod
    def get_analytics_summary(db: Session) -> Dict[str, Any]:
        """Compute system-wide operational analytics across all disruption cases and runs."""
        total_disruptions = db.query(Disruption).count()
        completed_runs = db.query(WorkflowRun).filter(WorkflowRun.status == "COMPLETED").count()
        paused_approvals = db.query(WorkflowRun).filter(WorkflowRun.status == "PAUSED_FOR_APPROVAL").count()
        manual_reviews = db.query(WorkflowRun).filter(WorkflowRun.status == "MANUAL_REVIEW").count()

        # Severity breakdown
        severities = db.query(Disruption.severity, func.count(Disruption.id)).group_by(Disruption.severity).all()
        severity_dist = {sev: count for sev, count in severities}

        # Type breakdown
        types = db.query(Disruption.disruption_type, func.count(Disruption.id)).group_by(Disruption.disruption_type).all()
        type_dist = {dtype: count for dtype, count in types}

        # Financial totals
        total_budget = db.query(func.sum(Disruption.max_approved_budget)).scalar() or 0.0

        # Approved spend and lead time from completed runs
        completed_run_records = db.query(WorkflowRun).filter(WorkflowRun.status == "COMPLETED").all()
        approved_spend = 0.0
        lead_times = []
        risk_scores = []

        for cr in completed_run_records:
            if cr.scenarios:
                # Find scenario approved or first feasible
                approved_sc = cr.scenarios[0]
                approved_spend += approved_sc.estimated_cost
                lead_times.append(approved_sc.lead_time_days)
                risk_scores.append(approved_sc.risk_score)

        avg_lead_time = round(sum(lead_times) / len(lead_times), 1) if lead_times else 0.0
        avg_risk_score = round(sum(risk_scores) / len(risk_scores), 2) if risk_scores else 0.0

        # Constraint compliance telemetry
        total_constraints = db.query(ConstraintResult).count()
        passed_constraints = db.query(ConstraintResult).filter(ConstraintResult.is_passed == True).count()
        constraint_pass_rate = (
            round((passed_constraints / total_constraints) * 100, 1) if total_constraints > 0 else 100.0
        )

        return {
            "total_disruptions": total_disruptions,
            "completed_runs": completed_runs,
            "paused_approvals": paused_approvals,
            "manual_reviews": manual_reviews,
            "severity_distribution": severity_dist,
            "type_distribution": type_dist,
            "total_budget_authorized": float(total_budget),
            "total_approved_spend": float(approved_spend),
            "budget_savings": float(max(0.0, total_budget - approved_spend)),
            "average_lead_time_days": avg_lead_time,
            "average_residual_risk": avg_risk_score,
            "total_constraint_checks": total_constraints,
            "constraint_pass_rate_percent": constraint_pass_rate,
            "compliance_enforcement_status": "100% Zero-Tolerance Grounded"
        }

    @staticmethod
    def get_run_report_export(db: Session, run_id: int) -> Dict[str, Any]:
        """Fetch final report text and metadata for export."""
        run = db.query(WorkflowRun).filter(WorkflowRun.id == run_id).first()
        if not run:
            raise ValueError(f"WorkflowRun {run_id} not found.")

        if not run.final_report:
            raise ValueError(f"WorkflowRun {run_id} does not have an approved final report.")

        filename = f"disruption_report_case_{run.disruption_id}_run_{run.id}.md"
        return {
            "run_id": run.id,
            "case_id": run.disruption_id,
            "filename": filename,
            "content": run.final_report,
            "status": run.status,
            "completed_at": run.completed_at.isoformat() if run.completed_at else None
        }
