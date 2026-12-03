"""Typed shared state definition for LangGraph Agentic AI workflow (BRD Section 5 & 6)."""
from typing import TypedDict, List, Dict, Any, Optional


class AgentState(TypedDict, total=False):
    """The shared state passed across all 8 mandatory LangGraph workflow nodes."""
    # Identification
    workflow_run_id: Optional[int]
    run_uuid: Optional[str]
    disruption_id: Optional[int]
    
    # Node 1: Signal Intake
    disruption_payload: Dict[str, Any]
    is_input_valid: bool
    error_message: Optional[str]
    
    # Node 2: Supplier Context
    supplier_context: Dict[str, Any]
    
    # Node 3: Policy Retrieval (RAG)
    retrieved_evidence: List[Dict[str, Any]]
    evidence_status: str  # "EVIDENCED", "NOT_EVIDENCED", "STALE"
    evidence_reason: Optional[str]
    
    # Node 4: Scenario Generation
    scenarios: List[Dict[str, Any]]
    
    # Node 5: Constraint Validation
    validation_results: Dict[str, List[Dict[str, Any]]]
    feasible_scenarios: List[Dict[str, Any]]
    
    # Node 6: Risk Comparison
    ranked_scenarios: List[Dict[str, Any]]
    comparison_summary: Optional[str]
    
    # Node 7: Manager Approval (Human-in-the-Loop)
    manager_decision: Optional[Dict[str, Any]]
    
    # Node 8: Final Reporting
    final_report: Optional[str]
    
    # Workflow Execution Control
    current_node: str
    workflow_status: str  # "IN_PROGRESS", "PAUSED_FOR_APPROVAL", "COMPLETED", "FAILED", "MANUAL_REVIEW"
    retry_count: int
    manual_review: Optional[Dict[str, Any]]
