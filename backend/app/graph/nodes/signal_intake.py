"""Node 1: Signal Intake Node - Validates disruption signal schema, size, and type."""
from typing import Dict, Any
from backend.app.graph.state import AgentState


def signal_intake_node(state: AgentState) -> AgentState:
    """Validate disruption signal schema and payload integrity."""
    payload = state.get("disruption_payload", {})
    state["current_node"] = "Signal Intake Node"

    # Schema validation
    required_fields = ["affected_item_sku", "disruption_type", "required_units", "target_delivery_days", "max_approved_budget"]
    missing_fields = [f for f in required_fields if f not in payload or payload[f] is None]

    if missing_fields:
        state["is_input_valid"] = False
        state["error_message"] = f"Invalid disruption signal schema. Missing mandatory fields: {missing_fields}"
        state["workflow_status"] = "FAILED"
        return state

    # Type & threshold bounds validation
    if payload.get("required_units", 0) <= 0:
        state["is_input_valid"] = False
        state["error_message"] = "required_units must be greater than zero."
        state["workflow_status"] = "FAILED"
        return state

    if payload.get("target_delivery_days", 0) <= 0:
        state["is_input_valid"] = False
        state["error_message"] = "target_delivery_days must be greater than zero."
        state["workflow_status"] = "FAILED"
        return state

    if payload.get("max_approved_budget", 0) <= 0:
        state["is_input_valid"] = False
        state["error_message"] = "max_approved_budget must be greater than zero."
        state["workflow_status"] = "FAILED"
        return state

    state["is_input_valid"] = True
    state["error_message"] = None
    state["workflow_status"] = "IN_PROGRESS"
    return state
