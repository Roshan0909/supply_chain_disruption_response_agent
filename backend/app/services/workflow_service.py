"""Workflow execution service integrating LangGraph state machine with persistent DB audit logs."""
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session

from backend.app.graph.workflow import build_disruption_workflow, disruption_graph
from backend.app.graph.state import AgentState
from backend.app.models.disruption import Disruption
from backend.app.models.workflow import (
    WorkflowRun, RetrievedEvidence, ResponseScenario, ConstraintResult, ManagerDecision
)
import json


class WorkflowService:
    """Manages LangGraph execution runs, persistence, human approval pauses, and report recording."""

    @staticmethod
    def start_workflow(db: Session, disruption_id: int, user_username: str) -> WorkflowRun:
        """Initiate and run the LangGraph workflow up to the manager approval gate."""
        disruption = db.query(Disruption).filter(Disruption.id == disruption_id).first()
        if not disruption:
            raise ValueError(f"Disruption {disruption_id} not found.")

        run_uuid = str(uuid.uuid4())
        workflow_run = WorkflowRun(
            run_uuid=run_uuid,
            disruption_id=disruption.id,
            current_node="Signal Intake Node",
            status="IN_PROGRESS",
            initiated_by=user_username
        )
        db.add(workflow_run)
        db.commit()
        db.refresh(workflow_run)

        # Prepare initial shared state
        initial_state: AgentState = {
            "workflow_run_id": workflow_run.id,
            "run_uuid": run_uuid,
            "disruption_id": disruption.id,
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

        # Run graph up to Manager Approval Node (paused because no manager decision is set)
        config = {"configurable": {"thread_id": run_uuid}}
        result_state = disruption_graph.invoke(initial_state, config=config)

        # Synchronize DB records from resulting state
        WorkflowService._sync_state_to_db(db, workflow_run, result_state)
        return workflow_run

    @staticmethod
    def resume_with_decision(
        db: Session,
        workflow_run_id: int,
        decision: str,
        rationale: str,
        approver_username: str,
        approver_role: str,
        scenario_id: Optional[int] = None
    ) -> WorkflowRun:
        """Resume a paused LangGraph workflow with human manager approval or rejection."""
        run = db.query(WorkflowRun).filter(WorkflowRun.id == workflow_run_id).first()
        if not run:
            raise ValueError(f"WorkflowRun {workflow_run_id} not found.")

        # BRD Acceptance Criteria: A scenario with any failed check cannot be approved or selected
        if decision.upper() == "APPROVE":
            if not run.scenarios:
                raise ValueError("No candidate scenarios exist to approve.")
            if scenario_id is not None:
                chosen = next((sc for sc in run.scenarios if sc.id == scenario_id), None)
                if not chosen:
                    raise ValueError(f"Scenario {scenario_id} does not belong to WorkflowRun {workflow_run_id}.")
                if not chosen.is_feasible:
                    raise ValueError(
                        f"Scenario '{chosen.scenario_name}' failed deterministic constraint checks and cannot be approved."
                    )
            else:
                feasible = next((sc for sc in run.scenarios if sc.is_feasible), None)
                if not feasible:
                    raise ValueError("No feasible scenario exists to approve; route to Manual Review.")
                scenario_id = feasible.id

        # Reconstruct state from DB to resume
        resumed_state: AgentState = {
            "workflow_run_id": run.id,
            "run_uuid": run.run_uuid,
            "disruption_id": run.disruption_id,
            "disruption_payload": {
                "id": run.disruption.id,
                "title": run.disruption.title,
                "disruption_type": run.disruption.disruption_type,
                "affected_item_sku": run.disruption.affected_item_sku,
                "affected_supplier_name": run.disruption.affected_supplier_name,
                "severity": run.disruption.severity,
                "required_units": run.disruption.required_units,
                "target_delivery_days": run.disruption.target_delivery_days,
                "max_approved_budget": run.disruption.max_approved_budget
            },
            "retrieved_evidence": [
                {
                    "chunk_id": ev.chunk_id,
                    "content": ev.content,
                    "similarity_score": ev.similarity_score,
                    "document_name": ev.document_name,
                    "document_version": ev.document_version,
                    "section_reference": ev.section_reference,
                    "citation": f"[{ev.document_name} v{ev.document_version}, {ev.section_reference}]"
                }
                for ev in run.evidence_chunks
            ],
            "ranked_scenarios": [
                {
                    "id": sc.id,
                    "scenario_name": sc.scenario_name,
                    "proposed_supplier_name": sc.proposed_supplier_name,
                    "proposed_carrier_name": sc.proposed_carrier_name,
                    "quantity": sc.quantity,
                    "estimated_cost": sc.estimated_cost,
                    "lead_time_days": sc.lead_time_days,
                    "risk_score": sc.risk_score,
                    "actions": json.loads(sc.actions),
                    "assumptions": json.loads(sc.assumptions),
                    "trade_offs": json.loads(sc.trade_offs),
                    "citations": json.loads(sc.citations),
                    "is_feasible": sc.is_feasible,
                    "rank": sc.rank
                }
                for sc in run.scenarios
            ],
            "validation_results": {
                sc.scenario_name: [
                    {
                        "constraint_type": c.constraint_type,
                        "input_value": c.input_value,
                        "observed_value": c.observed_value,
                        "threshold_value": c.threshold_value,
                        "is_passed": c.is_passed,
                        "violation_details": c.violation_details
                    }
                    for c in sc.constraint_results
                ]
                for sc in run.scenarios
            },
            "manager_decision": {
                "decision": decision,
                "rationale": rationale,
                "approver_username": approver_username,
                "approver_role": approver_role,
                "scenario_id": scenario_id,
                "decided_at": datetime.now(timezone.utc).isoformat()
            },
            "current_node": "Manager Approval Node",
            "workflow_status": "IN_PROGRESS"
        }

        # Resume execution
        config = {"configurable": {"thread_id": run.run_uuid}}
        result_state = disruption_graph.invoke(resumed_state, config=config)

        # Synchronize DB records from resulting state
        WorkflowService._sync_state_to_db(db, run, result_state)
        return run

    @staticmethod
    def _sync_state_to_db(db: Session, run: WorkflowRun, state: AgentState):
        """Update DB models with the state output from LangGraph."""
        run.current_node = state.get("current_node", run.current_node)
        run.status = state.get("workflow_status", run.status)
        if state.get("final_report"):
            run.final_report = state["final_report"]
            run.completed_at = datetime.now(timezone.utc)
            run.disruption.status = "APPROVED" if run.status == "COMPLETED" else "RESOLVED"
            # Mark any earlier pending runs for this same disruption as SUPERSEDED
            older_pending = db.query(WorkflowRun).filter(
                WorkflowRun.disruption_id == run.disruption_id,
                WorkflowRun.id != run.id,
                WorkflowRun.status == "PAUSED_FOR_APPROVAL"
            ).all()
            for old_r in older_pending:
                old_r.status = "SUPERSEDED"
        elif run.status == "PAUSED_FOR_APPROVAL":
            run.disruption.status = "PENDING_APPROVAL"
        elif run.status == "MANUAL_REVIEW":
            run.disruption.status = "MANUAL_REVIEW"

        # Sync RetrievedEvidence
        if state.get("retrieved_evidence") and not run.evidence_chunks:
            for ev in state["retrieved_evidence"]:
                chunk = RetrievedEvidence(
                    workflow_run_id=run.id,
                    query_text=state.get("disruption_payload", {}).get("title", ""),
                    chunk_id=ev.get("chunk_id", ""),
                    content=ev.get("content", ""),
                    similarity_score=ev.get("similarity_score", 0.0),
                    document_name=ev.get("document_name", ""),
                    document_version=ev.get("document_version", "1.0"),
                    section_reference=ev.get("section_reference", "")
                )
                db.add(chunk)

        # Sync Scenarios & Constraints
        scenarios = state.get("ranked_scenarios") or state.get("scenarios") or []
        if scenarios and not run.scenarios:
            val_results = state.get("validation_results", {})
            for sc in scenarios:
                scenario_record = ResponseScenario(
                    workflow_run_id=run.id,
                    scenario_name=sc["scenario_name"],
                    proposed_supplier_name=sc["proposed_supplier_name"],
                    proposed_carrier_name=sc["proposed_carrier_name"],
                    quantity=sc["quantity"],
                    estimated_cost=sc["estimated_cost"],
                    lead_time_days=sc["lead_time_days"],
                    risk_score=sc["risk_score"],
                    actions=json.dumps(sc["actions"]),
                    assumptions=json.dumps(sc["assumptions"]),
                    trade_offs=json.dumps(sc["trade_offs"]),
                    citations=json.dumps(sc["citations"]),
                    is_feasible=sc.get("is_feasible", True),
                    rank=sc.get("rank")
                )
                db.add(scenario_record)
                db.flush()

                # Add constraints for this scenario
                for c in val_results.get(sc["scenario_name"], []):
                    c_record = ConstraintResult(
                        scenario_id=scenario_record.id,
                        constraint_type=c["constraint_type"],
                        input_value=c["input_value"],
                        observed_value=c["observed_value"],
                        threshold_value=c["threshold_value"],
                        is_passed=c["is_passed"],
                        violation_details=c.get("violation_details")
                    )
                    db.add(c_record)

        # Sync ManagerDecision if submitted
        if state.get("manager_decision"):
            dec = state["manager_decision"]
            already_recorded = any(
                d.decision == dec["decision"] and d.rationale == dec["rationale"] and d.approver_username == dec["approver_username"]
                for d in run.decisions
            )
            if not already_recorded:
                decision_record = ManagerDecision(
                    workflow_run_id=run.id,
                    scenario_id=dec.get("scenario_id"),
                    decision=dec["decision"],
                    rationale=dec["rationale"],
                    approver_username=dec["approver_username"],
                    approver_role=dec["approver_role"],
                )
                db.add(decision_record)

        db.commit()
        db.refresh(run)
