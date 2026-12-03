"""Node 6: Risk Comparison Node - Evaluates cost, lead time, and risk trade-offs (does NOT select plan)."""
from typing import Dict, Any, List
from backend.app.graph.state import AgentState


def risk_comparison_node(state: AgentState) -> AgentState:
    """Compare feasible scenarios across cost, lead time, and risk, producing a ranked trade-off matrix."""
    state["current_node"] = "Risk Comparison Node"
    feasible = state.get("feasible_scenarios", [])

    if not feasible:
        state["ranked_scenarios"] = []
        state["comparison_summary"] = "No feasible scenarios available for comparison."
        return state

    # Multi-criteria scoring: Normalized Cost (40%), Lead Time (40%), Risk Score (20%)
    # Lower composite score is better
    ranked = []
    for sc in feasible:
        cost = sc["estimated_cost"]
        lead = sc["lead_time_days"]
        risk = sc["risk_score"]
        # Composite objective function
        composite_score = round((cost / 1000.0) * 0.4 + (lead * 1.5) + (risk * 2.0), 2)
        sc_copy = sc.copy()
        sc_copy["composite_score"] = composite_score
        ranked.append(sc_copy)

    # Sort ascending by composite score
    ranked.sort(key=lambda x: x["composite_score"])
    for i, sc in enumerate(ranked):
        sc["rank"] = i + 1

    summary = (
        f"Evaluated {len(ranked)} feasible scenario(s). "
        f"Rank 1: '{ranked[0]['scenario_name']}' delivers in {ranked[0]['lead_time_days']} days at ${ranked[0]['estimated_cost']:,.2f} USD. "
        "Awaiting Supply-Chain Manager review and approval. The AI agent does not autonomously select a plan."
    )

    state["ranked_scenarios"] = ranked
    state["comparison_summary"] = summary
    state["workflow_status"] = "PAUSED_FOR_APPROVAL"
    return state
