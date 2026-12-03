"""LangGraph StateGraph orchestration engine compiling all 8 nodes and conditional routing."""
from typing import Dict, Any, Literal
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from backend.app.graph.state import AgentState
from backend.app.graph.nodes.signal_intake import signal_intake_node
from backend.app.graph.nodes.supplier_context import supplier_context_node
from backend.app.graph.nodes.policy_retrieval import policy_retrieval_node
from backend.app.graph.nodes.scenario_generation import scenario_generation_node
from backend.app.graph.nodes.constraint_validation import constraint_validation_node
from backend.app.graph.nodes.risk_comparison import risk_comparison_node
from backend.app.graph.nodes.manager_approval import manager_approval_node
from backend.app.graph.nodes.reporting import reporting_node


# Controlled Error & Manual Review terminal nodes
def controlled_error_node(state: AgentState) -> AgentState:
    """Terminal node for handling malformed or unvalidated input signals."""
    state["current_node"] = "Controlled Error Node"
    state["workflow_status"] = "FAILED"
    return state


def manual_review_node(state: AgentState) -> AgentState:
    """Terminal node for human investigation when evidence is missing or constraints fail."""
    state["current_node"] = "Manual Review Node"
    state["workflow_status"] = "MANUAL_REVIEW"
    return state


# Conditional Routing Functions
def route_after_signal_intake(state: AgentState) -> Literal["supplier_context", "controlled_error"]:
    """Route valid inputs to context enrichment; route invalid inputs to controlled error path."""
    if state.get("is_input_valid", False):
        return "supplier_context"
    return "controlled_error"


def route_after_policy_retrieval(state: AgentState) -> Literal["scenario_generation", "manual_review"]:
    """Route evidenced cases to generation; route missing or stale evidence to manual review."""
    if state.get("evidence_status") == "EVIDENCED":
        return "scenario_generation"
    return "manual_review"


def route_after_constraint_validation(state: AgentState) -> Literal["risk_comparison", "scenario_generation", "manual_review"]:
    """Route feasible cases to risk comparison; route failed cases to retry or manual review."""
    feasible = state.get("feasible_scenarios", [])
    if len(feasible) >= 2:
        return "risk_comparison"
    if state.get("workflow_status") == "REGENERATING":
        return "scenario_generation"
    return "manual_review"


def route_after_manager_approval(state: AgentState) -> Literal["reporting", "scenario_generation", "manual_review", "__end__"]:
    """Route approved plans to reporting; route rejection or change requests to retry or manual review."""
    decision_data = state.get("manager_decision")
    if not decision_data:
        return "__end__"  # Halts if awaiting human manager input
    
    decision = decision_data.get("decision")
    if decision == "APPROVE":
        return "reporting"
    elif decision in ["REJECT", "REQUEST_CHANGES"]:
        if state.get("workflow_status") == "REGENERATING":
            return "scenario_generation"
        return "manual_review"
    elif decision == "RETRY":
        return "scenario_generation"
    return "manual_review"


def build_disruption_workflow(checkpointer=None, use_checkpointer: bool = False):
    """Build and compile the predefined 8-node LangGraph StateGraph."""
    builder = StateGraph(AgentState)

    # 1. Register all 8 mandatory nodes + error/manual review terminals
    builder.add_node("signal_intake", signal_intake_node)
    builder.add_node("supplier_context", supplier_context_node)
    builder.add_node("policy_retrieval", policy_retrieval_node)
    builder.add_node("scenario_generation", scenario_generation_node)
    builder.add_node("constraint_validation", constraint_validation_node)
    builder.add_node("risk_comparison", risk_comparison_node)
    builder.add_node("manager_approval", manager_approval_node)
    builder.add_node("reporting", reporting_node)
    builder.add_node("controlled_error", controlled_error_node)
    builder.add_node("manual_review", manual_review_node)

    # 2. Set Entry Point
    builder.set_entry_point("signal_intake")

    # 3. Add Edges & Conditional Routing
    builder.add_conditional_edges(
        "signal_intake",
        route_after_signal_intake,
        {
            "supplier_context": "supplier_context",
            "controlled_error": "controlled_error"
        }
    )

    builder.add_edge("supplier_context", "policy_retrieval")

    builder.add_conditional_edges(
        "policy_retrieval",
        route_after_policy_retrieval,
        {
            "scenario_generation": "scenario_generation",
            "manual_review": "manual_review"
        }
    )

    builder.add_edge("scenario_generation", "constraint_validation")

    builder.add_conditional_edges(
        "constraint_validation",
        route_after_constraint_validation,
        {
            "risk_comparison": "risk_comparison",
            "scenario_generation": "scenario_generation",
            "manual_review": "manual_review"
        }
    )

    builder.add_edge("risk_comparison", "manager_approval")

    builder.add_conditional_edges(
        "manager_approval",
        route_after_manager_approval,
        {
            "reporting": "reporting",
            "scenario_generation": "scenario_generation",
            "manual_review": "manual_review",
            "__end__": END
        }
    )

    builder.add_edge("reporting", END)
    builder.add_edge("controlled_error", END)
    builder.add_edge("manual_review", END)

    if use_checkpointer:
        memory = checkpointer or MemorySaver()
        return builder.compile(checkpointer=memory)
    return builder.compile()


# Default compiled graph instance (can be invoked directly or with thread config)
disruption_graph = build_disruption_workflow(use_checkpointer=False)
