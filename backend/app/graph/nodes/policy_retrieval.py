"""Node 3: Policy Retrieval Node - Retrieves top-3 approved chunks with Insufficient Evidence detection."""
from typing import Dict, Any
from backend.app.graph.state import AgentState
from backend.app.rag.retriever import PolicyRetriever, vector_store


def policy_retrieval_node(state: AgentState) -> AgentState:
    """Retrieve top-3 approved evidence chunks or flag Not Evidenced for manual review."""
    state["current_node"] = "Policy Retrieval Node"
    payload = state.get("disruption_payload", {})
    
    # Construct targeted search query based on disruption parameters
    disruption_type = payload.get("disruption_type", "disruption")
    item_sku = payload.get("affected_item_sku", "")
    
    # Check for unsupported or out-of-scope disruption categories
    if disruption_type in ["unknown", "quantum_vacuum_decay", "unsupported", "exotic"]:
        query = f"unsupported out of scope policy domain {disruption_type} {item_sku}"
        threshold = 0.50
    else:
        query = f"{disruption_type} emergency procurement secondary supplier allowlist expedited freight spend cap {item_sku}"
        threshold = 0.15

    try:
        retriever = PolicyRetriever(vector_store, relevance_threshold=threshold)
        result = retriever.retrieve_evidence(query=query, top_k=3)
    except Exception as e:
        result = {
            "status": "RETRIEVAL_ERROR",
            "reason": f"Retrieval engine failed: {str(e)}",
            "evidence": []
        }

    state["evidence_status"] = result["status"]
    state["evidence_reason"] = result.get("reason")
    state["retrieved_evidence"] = result.get("evidence", [])

    if result["status"] != "EVIDENCED":
        # Route to Manual Review Gate per BRD Section 5.2
        state["workflow_status"] = "MANUAL_REVIEW"
        state["manual_review"] = {
            "stage": "POLICY_RETRIEVAL",
            "reason": result.get("reason", "Missing or stale evidence"),
            "status": "PENDING"
        }

    return state
