"""Node 5: Constraint Validation Node - Executes 4 deterministic checks (Stock, Lead Time, Budget, Allowlist)."""
from typing import Dict, Any, List
from backend.app.graph.state import AgentState
from backend.app.rules.constraint_engine import DeterministicConstraintEngine


def constraint_validation_node(state: AgentState) -> AgentState:
    """Apply zero-tolerance deterministic validation rules using the standalone ConstraintEngine."""
    state["current_node"] = "Constraint Validation Node"
    payload = state.get("disruption_payload", {})
    context = state.get("supplier_context", {})
    scenarios = state.get("scenarios", [])

    results = DeterministicConstraintEngine.validate_all(
        scenarios=scenarios,
        disruption_payload=payload,
        context=context
    )

    state["validation_results"] = results["validation_results"]
    state["feasible_scenarios"] = results["feasible_scenarios"]

    # BRD Section 5.2 & 6: If fewer than two scenarios pass, route to regeneration or manual review
    if len(results["feasible_scenarios"]) < 2:
        retry_count = state.get("retry_count", 0)
        if retry_count < 1:
            state["retry_count"] = retry_count + 1
            state["workflow_status"] = "REGENERATING"
        else:
            state["workflow_status"] = "MANUAL_REVIEW"
            state["manual_review"] = {
                "stage": "CONSTRAINT_VALIDATION",
                "reason": f"Only {len(results['feasible_scenarios'])} scenario(s) passed deterministic constraints (minimum 2 required).",
                "status": "PENDING"
            }

    return state
