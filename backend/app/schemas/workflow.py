"""Pydantic schemas for Workflow, Scenarios, Evidence, Constraints, and Decisions (BRD Entities #7-11)."""
import json
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict, field_validator


class RetrievedEvidenceSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = None
    query_text: str
    chunk_id: str
    content: str
    similarity_score: float
    document_name: str
    document_version: str
    section_reference: str
    retrieved_at: Optional[datetime] = None


class ConstraintResultSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = None
    constraint_type: str
    input_value: str
    observed_value: str
    threshold_value: str
    is_passed: bool
    violation_details: Optional[str] = None


class ResponseScenarioSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = None
    scenario_name: str
    proposed_supplier_name: str
    proposed_carrier_name: str
    quantity: int
    estimated_cost: float
    lead_time_days: int
    risk_score: float
    actions: List[str] = []
    assumptions: List[str] = []
    trade_offs: List[str] = []
    citations: List[str] = []
    is_feasible: bool = True
    rank: Optional[int] = None
    constraint_results: List[ConstraintResultSchema] = []

    @field_validator("actions", "assumptions", "trade_offs", "citations", mode="before")
    @classmethod
    def parse_json_lists(cls, v):
        if isinstance(v, str):
            try:
                parsed = json.loads(v)
                if isinstance(parsed, list):
                    return [str(item) for item in parsed]
                return [str(parsed)]
            except Exception:
                return [v] if v.strip() else []
        elif v is None:
            return []
        return v


class ManagerDecisionSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = None
    decision: str  # APPROVE, REJECT, REQUEST_CHANGES, RETRY, CLOSE
    rationale: str
    approver_username: Optional[str] = None
    approver_role: Optional[str] = None
    decided_at: Optional[datetime] = None
    scenario_id: Optional[int] = None


class ManualReviewActionRequest(BaseModel):
    action: str = Field(..., description="RETRY or CLOSE")
    notes: str = Field(..., min_length=3, description="Triage notes or operational rationale")


class WorkflowRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    run_uuid: str
    disruption_id: int
    current_node: str
    status: str
    model_name: str
    embedding_model: str
    initiated_by: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    final_report: Optional[str] = None
    scenarios: List[ResponseScenarioSchema] = []
    evidence_chunks: List[RetrievedEvidenceSchema] = []
    decisions: List[ManagerDecisionSchema] = []
