"""Node 7: Manager Approval Node - Human-in-the-Loop Interrupt Gate (APPROVE / REJECT / REQUEST_CHANGES)."""
from datetime import datetime, timezone
from typing import Dict, Any
from backend.app.graph.state import AgentState


def manager_approval_node(state: AgentState) -> AgentState:
    """Enforce mandatory human manager review gate before any execution or reporting."""
    state["current_node"] = "Manager Approval Node"
    decision_data = state.get("manager_decision")

    # If no decision has been submitted, workflow pauses here (HITL interrupt)
    if not decision_data:
        state["workflow_status"] = "PAUSED_FOR_APPROVAL"
        return state

    # A human manager decision is present
    decision = decision_data.get("decision", "").upper()  # APPROVE, REJECT, REQUEST_CHANGES
    rationale = decision_data.get("rationale", "")
    approver = decision_data.get("approver_username", "manager")
    role = decision_data.get("approver_role", "supply_chain_manager")
    timestamp = decision_data.get("decided_at", datetime.now(timezone.utc).isoformat())

    # Ensure metadata is fully recorded
    state["manager_decision"] = {
        "decision": decision,
        "rationale": rationale,
        "approver_username": approver,
        "approver_role": role,
        "decided_at": timestamp,
        "scenario_id": decision_data.get("scenario_id")
    }

    if decision == "APPROVE":
        state["workflow_status"] = "APPROVED"
    elif decision in ["REJECT", "REQUEST_CHANGES"]:
        # Route back to scenario generation or manual review
        retry_count = state.get("retry_count", 0)
        if retry_count < 1:
            state["retry_count"] = retry_count + 1
            state["workflow_status"] = "REGENERATING"
        else:
            state["workflow_status"] = "MANUAL_REVIEW"
            state["manual_review"] = {
                "stage": "MANAGER_APPROVAL",
                "reason": f"Manager {decision}: {rationale}",
                "status": "PENDING"
            }
    elif decision == "RETRY":
        state["workflow_status"] = "REGENERATING"
    elif decision == "CLOSE":
        state["workflow_status"] = "COMPLETED"

    return state
