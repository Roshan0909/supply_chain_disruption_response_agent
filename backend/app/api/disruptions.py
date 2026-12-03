"""REST API router for Disruption Cases, Suppliers, Inventory, Logistics, and Policy Sources."""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.models.disruption import Disruption
from backend.app.models.supplier import Supplier
from backend.app.models.inventory import InventoryItem
from backend.app.models.logistics import LogisticsOption
from backend.app.models.policy import PolicySource
from backend.app.schemas.disruption import DisruptionCreate, DisruptionResponse
from backend.app.schemas.supplier import SupplierCreate, SupplierResponse
from backend.app.schemas.inventory import InventoryItemCreate, InventoryItemResponse
from backend.app.schemas.logistics import LogisticsOptionCreate, LogisticsOptionResponse
from backend.app.schemas.policy import PolicySourceCreate, PolicySourceResponse
from backend.app.schemas.user import UserRole
from backend.app.models.user import User
from backend.app.schemas.workflow import (
    WorkflowRunResponse, ManagerDecisionSchema, ManualReviewActionRequest
)
from backend.app.models.workflow import WorkflowRun, ManagerDecision
from backend.app.services.workflow_service import WorkflowService
from backend.app.api.deps import (
    get_current_user, require_roles, require_domain_expert, require_scm, require_compliance
)

router = APIRouter(prefix="/api/v1", tags=["Supply Chain Entities & Workflow"])


# ===================== DISRUPTIONS =====================
@router.get("/disruptions", response_model=List[DisruptionResponse])
def list_disruptions(
    skip: int = 0, 
    limit: int = 50, 
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.BUSINESS_USER, UserRole.SUPPLY_CHAIN_MANAGER]))
):
    """List all supply-chain disruption signals (Business User & SCM authorized)."""
    return db.query(Disruption).order_by(Disruption.id.desc()).offset(skip).limit(limit).all()


@router.post("/disruptions", response_model=DisruptionResponse, status_code=status.HTTP_201_CREATED)
def create_disruption_signal(
    disruption_in: DisruptionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.BUSINESS_USER, UserRole.SUPPLY_CHAIN_MANAGER]))
):
    """Submit a new disruption signal (Business User / SCM authorized)."""
    disruption = Disruption(
        **disruption_in.model_dump(),
        status="RECEIVED",
        reported_by=current_user.username
    )
    db.add(disruption)
    db.commit()
    db.refresh(disruption)
    return disruption


@router.post("/disruptions/upload", response_model=List[DisruptionResponse], status_code=status.HTTP_201_CREATED)
async def upload_disruption_signal_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.BUSINESS_USER, UserRole.SUPPLY_CHAIN_MANAGER]))
):
    """Submit structured CSV or JSON disruption signal(s) parsed with pandas (validates file type, size, and schema)."""
    import io
    import json
    import pandas as pd

    filename = (file.filename or "").lower()
    if not (filename.endswith(".csv") or filename.endswith(".json")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Only structured .csv and .json disruption signal files are accepted."
        )

    raw_bytes = await file.read()
    max_bytes = 2 * 1024 * 1024  # 2 MB limit
    if not raw_bytes or len(raw_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Signal file must be non-empty and under 2 MB."
        )

    try:
        if filename.endswith(".csv"):
            df = pd.read_csv(io.BytesIO(raw_bytes))
            records = df.to_dict(orient="records")
        else:
            parsed_json = json.loads(raw_bytes.decode("utf-8"))
            if isinstance(parsed_json, dict):
                df = pd.DataFrame([parsed_json])
            elif isinstance(parsed_json, list):
                df = pd.DataFrame(parsed_json)
            else:
                raise ValueError("JSON root must be an object or array of disruption signal objects.")
            records = df.to_dict(orient="records")
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to parse structured disruption file via pandas: {str(e)}"
        )

    if not records:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file contains zero disruption signal rows."
        )

    created_disruptions = []
    for idx, row in enumerate(records, start=1):
        # Convert pandas NaN to None for clean Pydantic validation
        cleaned = {k: (None if pd.isna(v) else v) for k, v in row.items()}
        try:
            validated = DisruptionCreate(**cleaned)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Row {idx} schema validation failed: {str(e)}"
            )
        d = Disruption(
            **validated.model_dump(),
            status="RECEIVED",
            reported_by=current_user.username
        )
        db.add(d)
        created_disruptions.append(d)

    db.commit()
    for d in created_disruptions:
        db.refresh(d)
    return created_disruptions


@router.get("/disruptions/{disruption_id}", response_model=DisruptionResponse)
def get_disruption_details(
    disruption_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.BUSINESS_USER, UserRole.SUPPLY_CHAIN_MANAGER]))
):
    """Retrieve detailed metadata for a specific disruption event."""
    disruption = db.query(Disruption).filter(Disruption.id == disruption_id).first()
    if not disruption:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Disruption case with ID {disruption_id} was not found."
        )
    return disruption


@router.get("/disruptions/{disruption_id}/runs", response_model=List[WorkflowRunResponse])
def list_disruption_workflow_runs(
    disruption_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.BUSINESS_USER, UserRole.SUPPLY_CHAIN_MANAGER, UserRole.COMPLIANCE_REVIEWER]))
):
    """List workflow runs for a specific disruption case so authorized reviewers can track status and evidence."""
    return db.query(WorkflowRun).filter(WorkflowRun.disruption_id == disruption_id).order_by(WorkflowRun.id.desc()).all()


# ===================== SUPPLIERS =====================
@router.get("/suppliers", response_model=List[SupplierResponse])
def list_suppliers(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.SUPPLY_CHAIN_MANAGER, UserRole.DOMAIN_EXPERT]))
):
    """List all registered suppliers and their allowlist status."""
    return db.query(Supplier).all()


# ===================== INVENTORY =====================
@router.get("/inventory", response_model=List[InventoryItemResponse])
def list_inventory_items(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.SUPPLY_CHAIN_MANAGER]))
):
    """List current stock levels, safety thresholds, and daily demand rates (SCM only)."""
    return db.query(InventoryItem).all()


# ===================== LOGISTICS =====================
@router.get("/logistics", response_model=List[LogisticsOptionResponse])
def list_logistics_options(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.SUPPLY_CHAIN_MANAGER, UserRole.DOMAIN_EXPERT]))
):
    """List alternative logistics transit modes, costs, and lead times."""
    return db.query(LogisticsOption).all()


# ===================== POLICIES & RAG =====================
@router.get("/policies", response_model=List[PolicySourceResponse])
def list_policy_sources(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.BUSINESS_USER, UserRole.SUPPLY_CHAIN_MANAGER, UserRole.DOMAIN_EXPERT, UserRole.COMPLIANCE_REVIEWER]))
):
    """List all approved contracts, SOPs, and policies governing disruption response."""
    return db.query(PolicySource).filter(PolicySource.approval_status == "APPROVED").all()


@router.post("/policies", response_model=PolicySourceResponse, status_code=status.HTTP_201_CREATED)
def create_policy_source(
    policy_in: PolicySourceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_domain_expert)
):
    """Domain Expert only: Register an approved enterprise policy, SOP, or contract."""
    policy = PolicySource(**policy_in.model_dump())
    db.add(policy)
    db.commit()
    db.refresh(policy)

    # Index into RAG vector store
    from backend.app.rag.retriever import PolicyRetriever, vector_store
    retriever = PolicyRetriever(vector_store)
    retriever.index_policy_document(
        title=policy.title,
        content=policy.content_text,
        version=policy.version,
        doc_type=policy.document_type
    )

    return policy


@router.post("/policies/upload", response_model=PolicySourceResponse, status_code=status.HTTP_201_CREATED)
async def upload_policy_document(
    file: UploadFile = File(...),
    title: str = Form(...),
    document_type: str = Form("POLICY"),
    version: str = Form("1.0"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_domain_expert)
):
    """Domain Expert only: Upload an approved PDF or TXT policy document, extract text via PyMuPDF, and index into vector DB."""
    import os
    import tempfile
    from backend.app.rag.document_loader import DocumentLoader
    from backend.app.rag.retriever import PolicyRetriever, vector_store

    filename = (file.filename or "").lower()
    if not (filename.endswith(".pdf") or filename.endswith(".txt")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Only .pdf and .txt policy documents are allowed."
        )

    raw_bytes = await file.read()
    max_bytes = 5 * 1024 * 1024  # 5 MB limit
    if not raw_bytes or len(raw_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be non-empty and under 5 MB."
        )

    if filename.endswith(".pdf"):
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                tmp.write(raw_bytes)
                tmp_path = tmp.name
            parsed = DocumentLoader.load_pdf(tmp_path)
            content_text = parsed["content"]
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to parse PDF via PyMuPDF: {str(e)}"
            )
        finally:
            if tmp_path and os.path.exists(tmp_path):
                os.remove(tmp_path)
    else:
        try:
            content_text = DocumentLoader.sanitize_text(raw_bytes.decode("utf-8", errors="replace"))
        except Exception as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid text encoding: {str(e)}")

    if not content_text.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded document contains no extractable text.")

    safe_name = os.path.basename(file.filename)
    policy = PolicySource(
        title=title.strip(),
        document_type=document_type.upper(),
        file_path=f"backend/app/data/policies/{safe_name}",
        version=version.strip(),
        approval_status="APPROVED",
        approved_by=current_user.full_name or current_user.username,
        content_text=content_text,
    )
    db.add(policy)
    db.commit()
    db.refresh(policy)

    retriever = PolicyRetriever(vector_store)
    retriever.index_policy_document(
        title=policy.title,
        content=policy.content_text,
        version=policy.version,
        doc_type=policy.document_type,
    )
    return policy


@router.get("/rag/retrieve")
def search_rag_evidence(
    query: str,
    top_k: int = 3,
    current_user: User = Depends(require_roles([UserRole.BUSINESS_USER, UserRole.SUPPLY_CHAIN_MANAGER, UserRole.DOMAIN_EXPERT, UserRole.COMPLIANCE_REVIEWER]))
):
    """Retrieve top-K approved evidence chunks with similarity score and citation metadata."""
    from backend.app.rag.retriever import PolicyRetriever, vector_store
    retriever = PolicyRetriever(vector_store)
    result = retriever.retrieve_evidence(query=query, top_k=top_k)
    return result


# ===================== LANGGRAPH WORKFLOW EXECUTION =====================
@router.post("/disruptions/{disruption_id}/run", response_model=WorkflowRunResponse)
def trigger_disruption_workflow(
    disruption_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.BUSINESS_USER, UserRole.SUPPLY_CHAIN_MANAGER]))
):
    """Execute the 8-node LangGraph agentic workflow up to the manager approval gate."""
    try:
        run = WorkflowService.start_workflow(
            db=db,
            disruption_id=disruption_id,
            user_username=current_user.username
        )
        return run
    except ValueError as e:
        msg = str(e)
        code = status.HTTP_400_BAD_REQUEST if ("infeasible" in msg.lower() or "feasible" in msg.lower()) else status.HTTP_404_NOT_FOUND
        raise HTTPException(status_code=code, detail=msg)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Workflow execution failed: {str(e)}")


@router.get("/workflow-runs/{run_id}", response_model=WorkflowRunResponse)
def get_workflow_run_details(
    run_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.BUSINESS_USER, UserRole.SUPPLY_CHAIN_MANAGER, UserRole.DOMAIN_EXPERT, UserRole.COMPLIANCE_REVIEWER]))
):
    """Retrieve full audit record of a workflow run, node status, scenarios, and evidence."""
    run = db.query(WorkflowRun).filter(WorkflowRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"WorkflowRun {run_id} not found.")
    return run


@router.post("/workflow-runs/{run_id}/decide", response_model=WorkflowRunResponse)
def submit_manager_decision_gate(
    run_id: int,
    decision_in: ManagerDecisionSchema,
    db: Session = Depends(get_db),
    manager_user: User = Depends(require_scm)
):
    """Supply-Chain Manager only: Submit human approval decision (APPROVE, REJECT, REQUEST_CHANGES)."""
    try:
        run = WorkflowService.resume_with_decision(
            db=db,
            workflow_run_id=run_id,
            decision=decision_in.decision,
            rationale=decision_in.rationale,
            approver_username=manager_user.username,
            approver_role=manager_user.role.value,
            scenario_id=decision_in.scenario_id
        )
        return run
    except ValueError as e:
        msg = str(e)
        code = status.HTTP_400_BAD_REQUEST if ("infeasible" in msg.lower() or "feasible" in msg.lower()) else status.HTTP_404_NOT_FOUND
        raise HTTPException(status_code=code, detail=msg)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Decision processing failed: {str(e)}")


@router.get("/manager-approval/pending", response_model=List[WorkflowRunResponse])
def list_pending_manager_approvals(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_scm)
):
    """Supply-Chain Manager only: List all workflow runs currently paused at the Manager Approval Gate."""
    return db.query(WorkflowRun).filter(WorkflowRun.status == "PAUSED_FOR_APPROVAL").order_by(WorkflowRun.id.desc()).all()


@router.get("/manual-review/cases", response_model=List[WorkflowRunResponse])
def list_manual_review_cases(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.SUPPLY_CHAIN_MANAGER, UserRole.DOMAIN_EXPERT]))
):
    """SCM & Domain Expert: List all workflow runs routed to Manual Review."""
    return db.query(WorkflowRun).filter(WorkflowRun.status == "MANUAL_REVIEW").order_by(WorkflowRun.id.desc()).all()


@router.post("/workflow-runs/{run_id}/manual-review", response_model=WorkflowRunResponse)
def handle_manual_review_action(
    run_id: int,
    action_in: ManualReviewActionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.SUPPLY_CHAIN_MANAGER, UserRole.DOMAIN_EXPERT]))
):
    """SCM or Domain Expert: Triage a manual review case by retrying workflow or closing incident."""
    run = db.query(WorkflowRun).filter(WorkflowRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"WorkflowRun {run_id} not found.")

    action = action_in.action.upper()
    if action == "RETRY":
        # Re-trigger workflow execution
        new_run = WorkflowService.start_workflow(
            db=db,
            disruption_id=run.disruption_id,
            user_username=f"{current_user.username} (manual-retry)"
        )
        return new_run
    elif action == "CLOSE":
        from datetime import datetime, timezone
        run.status = "CLOSED"
        run.completed_at = datetime.now(timezone.utc)
        run.disruption.status = "CLOSED_UNRESOLVED"
        
        # Record triage resolution decision
        decision_record = ManagerDecision(
            workflow_run_id=run.id,
            decision="CLOSE_MANUAL_REVIEW",
            rationale=action_in.notes,
            approver_username=current_user.username,
            approver_role=current_user.role.value
        )
        db.add(decision_record)
        db.commit()
        db.refresh(run)
        return run
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported manual review action '{action}'. Must be RETRY or CLOSE."
        )


@router.get("/audit/runs", response_model=List[WorkflowRunResponse])
def list_all_workflow_audit_runs(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_compliance)
):
    """Compliance Reviewer only: List all workflow runs and audit trails across the system."""
    return db.query(WorkflowRun).order_by(WorkflowRun.id.desc()).limit(100).all()


# ===================== REPORTS & ANALYTICS (BRD Phase 8) =====================
@router.get("/analytics/summary")
def get_operational_analytics_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.SUPPLY_CHAIN_MANAGER, UserRole.COMPLIANCE_REVIEWER]))
):
    """Get aggregate supply chain disruption response metrics and constraint pass rates."""
    from backend.app.services.report_service import ReportService
    return ReportService.get_analytics_summary(db)


@router.get("/reports", response_model=List[WorkflowRunResponse])
def list_completed_reports(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.SUPPLY_CHAIN_MANAGER, UserRole.COMPLIANCE_REVIEWER]))
):
    """List all workflow runs that have completed and generated approved final reports."""
    return db.query(WorkflowRun).filter(WorkflowRun.status == "COMPLETED").order_by(WorkflowRun.id.desc()).all()


@router.get("/reports/{run_id}/download")
def download_run_report(
    run_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.SUPPLY_CHAIN_MANAGER, UserRole.COMPLIANCE_REVIEWER]))
):
    """Download Markdown formatted final report for an approved disruption plan."""
    from backend.app.services.report_service import ReportService
    try:
        export_data = ReportService.get_run_report_export(db, run_id)
        from fastapi.responses import Response
        return Response(
            content=export_data["content"],
            media_type="text/markdown",
            headers={"Content-Disposition": f"attachment; filename={export_data['filename']}"}
        )
    except ValueError as e:
        msg = str(e)
        code = status.HTTP_400_BAD_REQUEST if ("infeasible" in msg.lower() or "feasible" in msg.lower()) else status.HTTP_404_NOT_FOUND
        raise HTTPException(status_code=code, detail=msg)
