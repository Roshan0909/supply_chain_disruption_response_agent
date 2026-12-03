"""SQLAlchemy models for Workflow Execution, Scenarios, Evidence, Constraints, and Decisions (BRD Entities #7, 8, 9, 10, 11)."""
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, Boolean, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from backend.app.core.database import Base


class WorkflowRun(Base):
    """Audit record of one LangGraph execution run (Core Entity #11)."""
    __tablename__ = "workflow_runs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    run_uuid = Column(String(100), unique=True, index=True, nullable=False)
    disruption_id = Column(Integer, ForeignKey("disruptions.id"), nullable=False)
    current_node = Column(String(100), nullable=False, default="Signal Intake Node")
    status = Column(String(50), nullable=False, default="IN_PROGRESS")  # IN_PROGRESS, PAUSED_FOR_APPROVAL, COMPLETED, FAILED, MANUAL_REVIEW
    model_name = Column(String(100), nullable=False, default="gemini-1.5-pro")
    embedding_model = Column(String(100), nullable=False, default="all-MiniLM-L6-v2")
    initiated_by = Column(String(50), nullable=False, default="system")
    started_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    completed_at = Column(DateTime, nullable=True)
    final_report = Column(Text, nullable=True)

    # Relationships
    disruption = relationship("Disruption", back_populates="workflow_runs")
    evidence_chunks = relationship("RetrievedEvidence", back_populates="workflow_run", cascade="all, delete-orphan")
    scenarios = relationship("ResponseScenario", back_populates="workflow_run", cascade="all, delete-orphan")
    decisions = relationship("ManagerDecision", back_populates="workflow_run", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<WorkflowRun uuid='{self.run_uuid}' status='{self.status}' node='{self.current_node}'>"


class RetrievedEvidence(Base):
    """Retrieved top-3 evidence chunks with similarity score and citations (Core Entity #7)."""
    __tablename__ = "retrieved_evidence"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    workflow_run_id = Column(Integer, ForeignKey("workflow_runs.id"), nullable=False)
    query_text = Column(Text, nullable=False)
    chunk_id = Column(String(100), nullable=False)
    content = Column(Text, nullable=False)
    similarity_score = Column(Float, nullable=False)
    document_name = Column(String(200), nullable=False)
    document_version = Column(String(20), nullable=False, default="1.0")
    section_reference = Column(String(100), nullable=False)
    retrieved_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    workflow_run = relationship("WorkflowRun", back_populates="evidence_chunks")

    def __repr__(self):
        return f"<RetrievedEvidence chunk='{self.chunk_id}' doc='{self.document_name}' score={self.similarity_score}>"


class ResponseScenario(Base):
    """Candidate response plan containing actions, cost, lead time, and risk (Core Entity #8)."""
    __tablename__ = "response_scenarios"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    workflow_run_id = Column(Integer, ForeignKey("workflow_runs.id"), nullable=False)
    scenario_name = Column(String(100), nullable=False)  # e.g., "Option A: Expedited Air Freight"
    proposed_supplier_name = Column(String(150), nullable=False)
    proposed_carrier_name = Column(String(100), nullable=False)
    quantity = Column(Integer, nullable=False)
    estimated_cost = Column(Float, nullable=False)
    lead_time_days = Column(Integer, nullable=False)
    risk_score = Column(Float, nullable=False)  # 0.0 to 10.0
    actions = Column(Text, nullable=False)  # JSON serialized list of discrete operational steps
    assumptions = Column(Text, nullable=False)  # JSON serialized list of assumptions
    trade_offs = Column(Text, nullable=False)  # JSON serialized list of trade-offs
    citations = Column(Text, nullable=False)  # JSON serialized list of citation references
    is_feasible = Column(Boolean, default=True, nullable=False)
    rank = Column(Integer, nullable=True)

    workflow_run = relationship("WorkflowRun", back_populates="scenarios")
    constraint_results = relationship("ConstraintResult", back_populates="scenario", cascade="all, delete-orphan")
    decision = relationship("ManagerDecision", back_populates="selected_scenario", uselist=False)

    def __repr__(self):
        return f"<ResponseScenario id={self.id} name='{self.scenario_name}' feasible={self.is_feasible}>"


class ConstraintResult(Base):
    """Outcome of deterministic check per scenario (Core Entity #9)."""
    __tablename__ = "constraint_results"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    scenario_id = Column(Integer, ForeignKey("response_scenarios.id"), nullable=False)
    constraint_type = Column(String(50), nullable=False)  # STOCK, LEAD_TIME, SPEND_LIMIT, SUPPLIER_ALLOWLIST
    input_value = Column(String(100), nullable=False)
    observed_value = Column(String(100), nullable=False)
    threshold_value = Column(String(100), nullable=False)
    is_passed = Column(Boolean, nullable=False)
    violation_details = Column(Text, nullable=True)

    scenario = relationship("ResponseScenario", back_populates="constraint_results")

    def __repr__(self):
        return f"<ConstraintResult type='{self.constraint_type}' passed={self.is_passed}>"


class ManagerDecision(Base):
    """Manager approval record with rationale and human signature (Core Entity #10)."""
    __tablename__ = "manager_decisions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    workflow_run_id = Column(Integer, ForeignKey("workflow_runs.id"), nullable=False)
    scenario_id = Column(Integer, ForeignKey("response_scenarios.id"), nullable=True)
    decision = Column(String(50), nullable=False)  # APPROVE, REJECT, REQUEST_CHANGES, RETRY, CLOSE
    rationale = Column(Text, nullable=False)
    approver_username = Column(String(50), nullable=False)
    approver_role = Column(String(50), nullable=False)
    decided_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    workflow_run = relationship("WorkflowRun", back_populates="decisions")
    selected_scenario = relationship("ResponseScenario", back_populates="decision")

    def __repr__(self):
        return f"<ManagerDecision decision='{self.decision}' approver='{self.approver_username}'>"
