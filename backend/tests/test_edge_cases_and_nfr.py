"""Comprehensive test suite covering all BRD Section 11 edge cases and performance NFRs.

Mandatory BRD Section 11 Test Matrix:
- Successful disruption workflow (covered in test_langgraph_workflow.py & test_approval_gate.py)
- Invalid input validation & controlled error path
- RAG retrieval relevance & top-3 chunks
- Missing evidence routing to manual review
- Stale evidence detection & routing to manual review
- Model failure fallback & controlled exception handling
- Retrieval failure handling
- Failed constraint validation & zero-tolerance feasibility
- Fewer than two feasible scenarios routing
- Manager approval, rejection, and change requests
- Approval record persistence in DB
- Manual-review retry and close
- Prevention of unauthorized plan selection (Zero-reporting rule)
- Local test execution within 60 seconds (NFR)
"""
import time
import pytest
from unittest.mock import patch, MagicMock
from sqlalchemy.orm import Session

from backend.app.core.database import SessionLocal, init_db
from backend.app.models.user import User, UserRole
from backend.app.models.disruption import Disruption
from backend.app.models.policy import PolicySource
from backend.app.models.workflow import WorkflowRun
from backend.app.services.seed_data import seed_synthetic_data
from backend.app.services.user_service import seed_default_users
from backend.app.services.workflow_service import WorkflowService
from backend.app.graph.workflow import disruption_graph
from backend.app.graph.state import AgentState
from backend.app.graph.nodes.policy_retrieval import policy_retrieval_node
from backend.app.graph.nodes.scenario_generation import scenario_generation_node
from backend.app.graph.nodes.signal_intake import signal_intake_node
from backend.app.rag.retriever import PolicyRetriever, LocalVectorStore


@pytest.fixture(scope="module")
def db_session():
    init_db()
    db = SessionLocal()
    seed_default_users(db)
    seed_synthetic_data(db)
    yield db
    db.close()


@pytest.fixture
def manager_user(db_session: Session) -> User:
    return db_session.query(User).filter(User.username == "manager").first()


class TestBRDEdgeCasesAndNFR:
    """Rigorous verification of edge cases and NFR execution bounds."""

    # 1. STALE EVIDENCE DETECTION
    def test_stale_evidence_detection(self):
        """Documents with outdated versions or marked stale must be flagged and routed to manual review."""
        mock_retriever = MagicMock()
        mock_retriever.retrieve_evidence.return_value = {
            "status": "STALE",
            "reason": "Retrieved policy documents are flagged as STALE or superseded.",
            "query": "MCU replacement",
            "top_k": 3,
            "evidence": [
                {
                    "chunk_id": "CHUNK-OLD-1",
                    "content": "Expired supplier pricing from 2022.",
                    "similarity_score": 0.85,
                    "document_name": "Legacy Contract 2022",
                    "document_version": "0.9-DEPRECATED",
                    "section_reference": "Sec 1",
                    "is_stale": True
                }
            ]
        }

        state: AgentState = {
            "disruption_payload": {"title": "Test Stale Incident", "required_units": 500},
            "supplier_context": {"supplier": {"name": "Test Vendor"}},
            "current_node": "Policy Retrieval Node"
        }

        with patch("backend.app.graph.nodes.policy_retrieval.PolicyRetriever", return_value=mock_retriever):
            updated_state = policy_retrieval_node(state)

        assert updated_state["evidence_status"] == "STALE"
        assert updated_state["workflow_status"] == "MANUAL_REVIEW"
        assert updated_state["manual_review"]["reason"] == "Retrieved policy documents are flagged as STALE or superseded."

    # 2. RETRIEVAL FAILURE HANDLING
    def test_retrieval_failure_fallback(self):
        """When vector store retrieval raises an internal exception, workflow routes safely to manual review."""
        mock_retriever = MagicMock()
        mock_retriever.retrieve_evidence.side_effect = RuntimeError("Vector DB connection timeout or corrupted index")

        state: AgentState = {
            "disruption_payload": {"title": "Critical Outage", "required_units": 1000},
            "current_node": "Policy Retrieval Node"
        }

        with patch("backend.app.graph.nodes.policy_retrieval.PolicyRetriever", return_value=mock_retriever):
            updated_state = policy_retrieval_node(state)

        assert updated_state["evidence_status"] == "RETRIEVAL_ERROR"
        assert updated_state["workflow_status"] == "MANUAL_REVIEW"
        assert "Vector DB connection timeout" in updated_state["manual_review"]["reason"]

    # 3. MODEL FAILURE & LLM FALLBACK
    def test_model_failure_graceful_fallback(self):
        """If external LLM API throws 503 or RateLimit, fallback generates deterministic grounded scenarios."""
        state: AgentState = {
            "disruption_payload": {
                "id": 99,
                "title": "LLM Timeout Case",
                "affected_item_sku": "MCU-9901",
                "affected_supplier_name": "ChipCore Microelectronics",
                "required_units": 1000,
                "target_delivery_days": 7,
                "max_approved_budget": 50000.0
            },
            "supplier_context": {
                "inventory": {"current_stock": 200, "unit_cost": 25.0},
                "candidate_suppliers": [
                    {"name": "EuroLogix Micro Solutions", "base_lead_time_days": 3, "unit_cost_multiplier": 1.1, "is_allowlisted": True},
                    {"name": "Pacific Horizon Components", "base_lead_time_days": 4, "unit_cost_multiplier": 1.15, "is_allowlisted": True}
                ],
                "logistics_options": [
                    {"carrier_name": "AeroExpress Global Cargo", "transit_time_days": 2, "cost_per_unit": 6.5, "risk_rating": 2.0}
                ]
            },
            "retrieved_evidence": [
                {
                    "chunk_id": "TEST-1",
                    "content": "Emergency allocation clause allows secondary sourcing.",
                    "citation": "[MSA-2026-V1.2, Sec 3.1]"
                }
            ],
            "current_node": "Scenario Generation Node"
        }

        # Simulate Gemini / OpenAI hosted model throwing RateLimit / ConnectionError
        with patch("backend.app.graph.nodes.scenario_generation.generate_grounded_scenarios_with_llm", side_effect=Exception("API Throttled / QuotaExceeded")):
            updated_state = scenario_generation_node(state)

        assert len(updated_state["scenarios"]) >= 2
        # Deterministic fallback guaranteed generation
        assert updated_state["scenarios"][0]["quantity"] == 1000
        assert updated_state["scenarios"][0]["is_feasible"] is True

    # 4. INVALID INPUT SCHEMA & CONTROLLED ERROR
    def test_invalid_input_empty_payload(self):
        """Signal with missing required fields routed cleanly to controlled error node."""
        state: AgentState = {
            "disruption_payload": {},
            "current_node": "Signal Intake Node"
        }
        updated_state = signal_intake_node(state)
        assert updated_state["is_input_valid"] is False
        assert updated_state["workflow_status"] == "FAILED"
        assert "Missing mandatory fields" in updated_state["error_message"]

    def test_invalid_input_negative_units(self):
        """Signal with negative required units rejected by intake node."""
        state: AgentState = {
            "disruption_payload": {
                "title": "Bad units test",
                "affected_item_sku": "SKU-BAD",
                "required_units": -500,
                "target_delivery_days": 5,
                "max_approved_budget": 10000
            },
            "current_node": "Signal Intake Node"
        }
        updated_state = signal_intake_node(state)
        assert updated_state["is_input_valid"] is False
        assert updated_state["workflow_status"] == "FAILED"

    # 5. PREVENTION OF UNAUTHORIZED PLAN SELECTION
    def test_unauthorized_plan_selection_prevented(self, db_session: Session, manager_user: User):
        """A report cannot be generated or finalized if workflow is paused or under manual review."""
        disruption = db_session.query(Disruption).first()
        run = WorkflowService.start_workflow(
            db=db_session,
            disruption_id=disruption.id,
            user_username="business_user"
        )
        assert run.status == "PAUSED_FOR_APPROVAL"
        assert run.final_report is None

    # 6. PERFORMANCE NFR: 60-SECOND LOCAL EXECUTION SLA
    def test_end_to_end_execution_completes_under_60_seconds(self, db_session: Session, manager_user: User):
        """End-to-end execution of full workflow on all 4 synthetic disruptions must complete within 60s."""
        start_time = time.time()
        disruptions = db_session.query(Disruption).all()
        assert len(disruptions) >= 4

        for d in disruptions:
            run = WorkflowService.start_workflow(
                db=db_session,
                disruption_id=d.id,
                user_username=manager_user.username
            )
            assert run.status in ["PAUSED_FOR_APPROVAL", "MANUAL_REVIEW"]

        elapsed = time.time() - start_time
        # BRD Section 11 mandates completion under 60 seconds
        assert elapsed < 60.0, f"Execution took {elapsed:.2f}s, exceeding 60s NFR SLA limit!"
        print(f"\n[NFR BENCHMARK] Executed 4 full workflows in {elapsed:.3f} seconds (SLA target: <60.0s).")

    # 7. INFEASIBLE SCENARIO CANNOT BE APPROVED (BRD Acceptance Criteria)
    def test_infeasible_scenario_cannot_be_approved(self, db_session: Session, manager_user: User):
        """A scenario with any failed constraint check must be rejected if approval is attempted."""
        import uuid as _uuid
        from backend.app.models.workflow import ResponseScenario
        disruption = db_session.query(Disruption).first()
        run = WorkflowRun(
            run_uuid=f"infeasible-test-{_uuid.uuid4()}",
            disruption_id=disruption.id,
            current_node="Manager Approval Node",
            status="PAUSED_FOR_APPROVAL",
            initiated_by="manager"
        )
        db_session.add(run)
        db_session.commit()
        db_session.refresh(run)

        bad_sc = ResponseScenario(
            workflow_run_id=run.id,
            scenario_name="Infeasible Over-Budget Option",
            proposed_supplier_name="Unapproved Vendor",
            proposed_carrier_name="AeroExpress",
            quantity=100,
            estimated_cost=999999.0,
            lead_time_days=30,
            risk_score=9.5,
            actions='["Over-budget action"]',
            assumptions='[]',
            trade_offs='[]',
            citations='[]',
            is_feasible=False,
            rank=1
        )
        db_session.add(bad_sc)
        db_session.commit()
        db_session.refresh(bad_sc)

        with pytest.raises(ValueError) as exc_info:
            WorkflowService.resume_with_decision(
                db=db_session,
                workflow_run_id=run.id,
                decision="APPROVE",
                rationale="Trying to force infeasible option",
                approver_username=manager_user.username,
                approver_role=UserRole.SUPPLY_CHAIN_MANAGER.value,
                scenario_id=bad_sc.id
            )
        assert "failed deterministic constraint checks" in str(exc_info.value)

    # 8. STALE CHUNK METADATA CHECK IN RETRIEVER
    def test_stale_chunk_detected_in_retriever(self):
        """Chunks marked deprecated/stale must return STALE status and is_sufficient=False."""
        mock_store = MagicMock()
        mock_store.search.return_value = [
            {
                "chunk_id": "OLD-1",
                "content": "Deprecated SOP rule.",
                "similarity_score": 0.91,
                "document_name": "Old SOP",
                "document_version": "0.9-DEPRECATED",
                "section_reference": "Sec 1",
                "is_stale": True
            }
        ]
        retriever = PolicyRetriever(store=mock_store, relevance_threshold=0.2)
        res = retriever.retrieve_evidence("emergency budget", top_k=3)
        assert res["status"] == "STALE"
        assert res["is_sufficient"] is False

    # 9. PDF UPLOAD FILE TYPE VALIDATION & PYMUPDF EXTRACTION
    def test_pdf_upload_validation_and_pymupdf(self):
        """Policy upload endpoint rejects unsafe file types and extracts PDF text via PyMuPDF."""
        import fitz
        from fastapi.testclient import TestClient
        from backend.app.main import app

        client = TestClient(app)
        login_res = client.post("/api/v1/auth/login", json={"username": "expert", "password": "Password123!"})
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 1. Invalid extension rejected
        bad_res = client.post(
            "/api/v1/policies/upload",
            headers=headers,
            data={"title": "Bad File", "document_type": "POLICY", "version": "1.0"},
            files={"file": ("malware.exe", b"MZ...", "application/octet-stream")}
        )
        assert bad_res.status_code == 400

        # 2. Valid in-memory PDF parsed by PyMuPDF
        doc = fitz.open()
        page = doc.new_page()
        page.insert_text((72, 72), "APPROVED SUPPLIER EMERGENCY POLICY: Max spend cap is $50,000 USD.")
        pdf_bytes = doc.tobytes()
        doc.close()

        ok_res = client.post(
            "/api/v1/policies/upload",
            headers=headers,
            data={"title": "Uploaded Emergency Policy PDF", "document_type": "POLICY", "version": "2.0"},
            files={"file": ("emergency_policy.pdf", pdf_bytes, "application/pdf")}
        )
        assert ok_res.status_code == 201
        assert "Max spend cap is $50,000 USD" in ok_res.json()["content_text"]

        # Clean up test-created policy record and re-sync vector store
        created_id = ok_res.json()["id"]
        from backend.app.core.database import SessionLocal
        from backend.app.services.seed_data import seed_synthetic_data
        s = SessionLocal()
        try:
            obj = s.query(PolicySource).filter(PolicySource.id == created_id).first()
            if obj:
                s.delete(obj)
                s.commit()
            from backend.app.rag.retriever import vector_store as global_vs
            global_vs.clear()
            seed_synthetic_data(s)
        finally:
            s.close()

    # 10. CSV & JSON STRUCTURED INPUT PARSING VIA PANDAS
    def test_csv_and_json_signal_upload_via_pandas(self):
        """Disruption signal upload endpoint validates file type/size and parses CSV & JSON via pandas."""
        from fastapi.testclient import TestClient
        from backend.app.main import app
        from backend.app.core.database import SessionLocal

        client = TestClient(app)
        login_res = client.post("/api/v1/auth/login", json={"username": "business_user", "password": "Password123!"})
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 1. Invalid file type rejected
        bad_ext = client.post(
            "/api/v1/disruptions/upload",
            headers=headers,
            files={"file": ("bad.exe", b"binary", "application/octet-stream")}
        )
        assert bad_ext.status_code == 400

        # 2. Invalid schema (negative units) rejected cleanly
        bad_csv = b"title,disruption_type,affected_item_sku,severity,impact_description,required_units,target_delivery_days,max_approved_budget\nBad,supplier_outage,MCU-9901,HIGH,Invalid units test,-10,5,10000\n"
        bad_schema = client.post(
            "/api/v1/disruptions/upload",
            headers=headers,
            files={"file": ("bad.csv", bad_csv, "text/csv")}
        )
        assert bad_schema.status_code == 400

        # 3. Valid CSV parsed by pandas
        good_csv = b"title,disruption_type,affected_item_sku,affected_supplier_name,severity,impact_description,required_units,target_delivery_days,max_approved_budget\nPandas CSV Test Signal,logistics_delay,MCU-9901,ChipCore Microelectronics,HIGH,CSV uploaded disruption signal test.,500,6,35000\n"
        ok_csv = client.post(
            "/api/v1/disruptions/upload",
            headers=headers,
            files={"file": ("signal.csv", good_csv, "text/csv")}
        )
        assert ok_csv.status_code == 201
        created_ids = [row["id"] for row in ok_csv.json()]

        # 4. Valid JSON parsed by pandas
        good_json = b'{"title":"Pandas JSON Test Signal","disruption_type":"supplier_outage","affected_item_sku":"BP-48V","severity":"HIGH","impact_description":"JSON uploaded disruption signal test.","required_units":250,"target_delivery_days":7,"max_approved_budget":40000}'
        ok_json = client.post(
            "/api/v1/disruptions/upload",
            headers=headers,
            files={"file": ("signal.json", good_json, "application/json")}
        )
        assert ok_json.status_code == 201
        created_ids.extend(row["id"] for row in ok_json.json())

        # Clean up test disruption rows
        s = SessionLocal()
        try:
            for did in created_ids:
                obj = s.query(Disruption).filter(Disruption.id == did).first()
                if obj:
                    s.delete(obj)
            s.commit()
        finally:
            s.close()
