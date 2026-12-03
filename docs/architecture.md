# System Architecture & Technical Specifications

**Project:** Supply Chain Disruption Response Agent  
**BRD Version:** 1.3 - RAG and Agentic AI Edition (16 November 2026)  
**Architectural Style:** Modular Monolith with Decoupled Frontend (React) and Backend (FastAPI + LangGraph)

---

## 1. High-Level Architectural Diagram

```
+-----------------------------------------------------------------------------------+
|                                 REACT FRONTEND                                    |
|   - Authentication & Role-Based Views (5 Roles)                                   |
|   - Disruption Management & Signal Submission                                     |
|   - Evidence Viewer & Citation Inspector                                          |
|   - Scenario Comparison Matrix & Constraint Result Visualizer                     |
|   - Manager Approval Gate Portal (Approve / Reject / Changes)                     |
|   - Manual Review Console & Comprehensive Audit Logs                              |
+------------------------------------------+----------------------------------------+
                                           | HTTP / REST API (JSON)
                                           v
+-----------------------------------------------------------------------------------+
|                                FASTAPI BACKEND                                    |
|  +----------------------+  +---------------------+  +--------------------------+  |
|  |  Auth & RBAC (JWT)   |  | Case & Disruption   |  | Knowledge & Documents    |  |
|  +----------------------+  +---------------------+  +--------------------------+  |
|  +----------------------+  +---------------------+  +--------------------------+  |
|  | Deterministic Rules  |  | LangGraph Runtime   |  | Final Reporting Engine   |  |
|  +----------------------+  +---------------------+  +--------------------------+  |
+------------------------------------------+----------------------------------------+
              |                            |                            |
              v                            v                            v
    +--------------------+       +--------------------+       +--------------------+
    |   SQL Database     |       | Vector DB (Chroma) |       |  Knowledge Storage |
    |  - SQLite / PG     |       | - All-MiniLM-L6-v2 |       |  - 3 Approved PDFs |
    |  - 11 Core Models  |       | - Top-3 Retrieval  |       |  - Synthetic CSVs  |
    +--------------------+       +--------------------+       +--------------------+
```

---

## 2. Mandatory LangGraph State Machine Workflow

The execution flow strictly adheres to Section 5.2 and Section 6 of the BRD:

```
[Signal Intake] 
       │
       ▼
[Supplier Context] 
       │
       ▼
[Policy Retrieval] ────(Missing / Stale Evidence)────► [Manual Review Gate]
       │                                                         ▲
       ▼                                                         │
[Scenario Generation] ◄──────────────────────────────────────────┤
       │                                                         │
       ▼                                                         │
[Constraint Validation] ──(< 2 Feasible Scenarios)───────────────┤
       │                                                         │
       ▼                                                         │
[Risk Comparison]                                                │
       │                                                         │
       ▼                                                         │
[Manager Approval] ────(Reject / Request Changes)────────────────┤
       │
 (Manager Approved)
       │
       ▼
[Reporting Node] ──► [Final Grounded Report]
```

### Detailed Node Specifications

1. **Signal Intake Node**: Validates schema (`disruption_type`, `affected_item`, `severity`, `date`), payload size, and file type. Routes corrupted inputs to Controlled Error Path.
2. **Supplier Context Node**: Joins disruption with inventory levels, supplier SLAs, and logistics transit alternatives. Flags missing or inconsistent parameters.
3. **Policy Retrieval Node**: Executes semantic query on ChromaDB for top-3 relevant chunks with document name, section, and version metadata. If evidence is missing or stale, flags `Not Evidenced` and routes to Manual Review.
4. **Scenario Generation Node**: Constructs at least 2 distinct candidate response plans strictly referencing retrieved evidence and case parameters.
5. **Constraint Validation Node**: Runs 4 deterministic Python checks:
   - Stock: `available_quantity >= required_demand`
   - Lead Time: `delivery_date <= required_date`
   - Spend Limit: `total_cost <= approved_limit`
   - Supplier Allowlist: `supplier in approved_registry`
   If < 2 scenarios pass, cycles back or routes to Manual Review.
6. **Risk Comparison Node**: Generates multi-criteria trade-off matrix (cost vs. speed vs. risk). Does NOT select a plan autonomously.
7. **Manager Approval Node**: Uses LangGraph `interrupt()` to pause execution until human Supply-Chain Manager records `APPROVE`, `REJECT`, or `REQUEST_CHANGES` with mandatory rationale.
8. **Reporting Node**: Compiles evidence-linked final report containing chosen scenario, constraint audit log, citations, and manager sign-off.

---

## 3. Evidence-Grounded RAG Flow

1. **Document Ingestion & Validation:** Domain Experts upload approved `.pdf` or `.txt` policy/SOP/contract files (`<= 5 MB`) via `POST /api/v1/policies/upload`.
2. **PyMuPDF Extraction & Sanitization:** `DocumentLoader.load_pdf` extracts page text via PyMuPDF (`fitz`) and strips untrusted prompt-injection signatures (`ignore previous instructions`, `system:`, `human:`).
3. **Bounded Chunking:** `TextChunker` divides text into **500–800 character** chunks (default `700`) with **50–100 character** overlap (default `80`) while tagging `document_name`, `version`, `document_type`, and `section_reference`.
4. **Embeddings & Persistent Vector Index:** Chunks are embedded into normalized vectors (via Gemini Embeddings or local deterministic projection) and persisted in `backend/data/chroma_db/vector_index.json`.
5. **Top-3 Retrieval & Insufficient/Stale Evidence Gate:** `PolicyRetriever.retrieve_evidence(top_k=3)` returns the top-3 matching chunks. If similarity is below threshold, the index is empty, or any chunk is marked stale/deprecated/unapproved, it explicitly flags `NOT_EVIDENCED` / `STALE` and routes execution to **Manual Review** without fabricating claims.

---

## 4. Database Schema: 11 Core Entities

1. **User**: `id, username, email, hashed_password, role, is_active, created_at`
2. **Disruption**: `id, title, disruption_type, affected_item_sku, affected_supplier_name, severity, impact_description, required_units, target_delivery_days, max_approved_budget, status, reported_by, created_at`
3. **Supplier**: `id, name, code, is_allowlisted, rating, base_lead_time_days, capacity_units, unit_cost_multiplier, contract_ref, contact_email, location_country, created_at`
4. **InventoryItem**: `id, sku, name, category, current_stock, safety_stock, reorder_level, unit_cost, warehouse_location, daily_demand_rate, created_at`
5. **LogisticsOption**: `id, route_code, carrier_name, transport_mode, origin, destination, transit_days, cost_per_unit, max_capacity_units, created_at`
6. **PolicySource**: `id, title, document_type, file_path, version, approval_status, approved_by, approved_at, content_text`
7. **RetrievedEvidence**: `id, workflow_run_id, query_text, chunk_id, content, similarity_score, document_name, document_version, section_reference, retrieved_at`
8. **ResponseScenario**: `id, workflow_run_id, scenario_name, proposed_supplier_name, proposed_carrier_name, quantity, estimated_cost, lead_time_days, risk_score, actions, assumptions, trade_offs, citations, is_feasible, rank`
9. **ConstraintResult**: `id, scenario_id, constraint_type, input_value, observed_value, threshold_value, is_passed, violation_details`
10. **ManagerDecision**: `id, workflow_run_id, scenario_id, decision, rationale, approver_username, approver_role, decided_at`
11. **WorkflowRun**: `id, run_uuid, disruption_id, current_node, status, model_name, embedding_model, initiated_by, started_at, completed_at, final_report`

---

## 5. Role-Based Access Control (RBAC) Matrix

| Feature / Action | Business User | Supply-Chain Manager | Domain Expert | Administrator | Compliance Reviewer |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Submit Disruption Signal (Form / CSV / JSON) | **Yes** | **Yes** | No | No | No |
| Trigger Workflow & View Case Scenarios | **Yes** | **Yes** | No | No | Read-Only Trace |
| Approve / Reject / Request Changes | No | **Yes** | No | No | No |
| Manual Review Case Resolution | No | **Yes** (lead) | **Yes** (consult) | No | No |
| Upload & Approve Policy Docs (PDF / Text) | No | No | **Yes** | No | No |
| User, Role & Model Configuration | No | No | No | **Yes** | No |
| Audit Logs & Report Verification | No | Reports Only | No | No | **Yes** |

---

## 6. Setup & Execution

1. Copy `.env.example` to `.env` and set `JWT_SECRET_KEY` and `LLM_API_KEY`.
2. Initialize database & seed synthetic datasets: `python -m backend.init_db`.
3. Start backend: `uvicorn backend.app.main:app --reload --port 8000`.
4. Start frontend: `cd frontend && npm install && npm run dev`.
5. Run automated tests: `pytest -v`.

---

## 7. Security & Privacy Guardrails

- **Zero API Keys in Client**: All keys and credentials reside in backend `.env`.
- **Password Security**: Strong hashing via bcrypt.
- **Stateless Authentication**: JWT bearer tokens with expiration.
- **File Upload Validation**: Strict extension (`.pdf`/`.txt` for policies `<= 5 MB`; `.csv`/`.json` for signals `<= 2 MB`) and Pydantic schema checks.
- **Prompt Injection Defense**: Policy chunks are sanitized via `DocumentLoader.sanitize_text` and schema-validated before storage/display.
- **Traceability**: All transitions, decisions, and chunk retrievals are logged with timestamps.

---

## 8. Assumptions & Limitations

### Assumptions
- Local MVP runs with synthetic supplier, inventory, logistics, and disruption datasets (`backend/app/data/`) alongside the 3 pre-approved enterprise policy documents.
- Single-instance SQLite (`backend/data/app.db`) and local persistent vector index (`backend/data/chroma_db/vector_index.json`) are sufficient for prototype throughput (`< 60s` SLA).
- Hosted Gemini API calls (`gemini-2.5-flash` / `gemini-embedding-001`) assume outbound HTTPS access when `LLM_API_KEY` is provided; otherwise controlled deterministic local fallbacks maintain reliability.

### Limitations
- **MVP Scope Boundaries:** No live ERP/WMS/TMS webhooks, Apache Kafka streaming, OR-Tools mathematical solver, or ML demand forecasting (listed as optional stretch features in BRD Section 14).
- **Document Limit:** Designed for text-based PDFs and structured CSV/JSON inputs; scanned image-only PDFs without embedded text require OCR (optional extension).
- **Concurrency:** SQLite file locking targets local demonstration and unit/API verification rather than multi-node cloud horizontal scaling.
