# Supply Chain Disruption Response Agent

[![BRD Compliance](https://img.shields.io/badge/BRD%20Version-1.3%20Verified-blue.svg)](Supply_Chain_Disruption_Response_Agent_BRD5.pdf)
[![Tests Passing](https://img.shields.io/badge/Tests-65%2F65%20Passed-brightgreen.svg)](backend/tests/)
[![NFR Performance](https://img.shields.io/badge/NFR%20Execution-0.12s%20%28%3C60s%20SLA%29-success.svg)](backend/tests/test_edge_cases_and_nfr.py)
[![LangGraph](https://img.shields.io/badge/Orchestration-LangGraph%208--Node-orange.svg)](backend/app/graph/workflow.py)
[![Architecture](https://img.shields.io/badge/AI%20Architecture-Evidence--Grounded%20RAG-purple.svg)](backend/app/rag/)

> **Evidence-Grounded, Human-Controlled RAG and Agentic AI Application**  
> Developed strictly to specification in **Supply Chain Disruption Response Agent BRD Version 1.3 (16 November 2026)**.

---

## 1. Executive Summary & Objective

The **Supply Chain Disruption Response Agent** is an enterprise AI solution designed to rapidly triage and resolve critical supply-chain disruptions (such as supplier factory halts, raw material shortages, and shipping corridor blockages).

Unlike generic probabilistic chatbots, this application enforces:
1. **Evidence-Grounded Retrieval (RAG):** Evaluates responses grounded strictly in approved supplier master agreements (MSAs), standard operating procedures (SOPs), and company freight policies. If evidence is missing or stale, it explicitly reports `Not Evidenced` and routes to human manual review rather than hallucinating.
2. **Deterministic Constraint Validation:** Evaluates inventory availability, lead times, budget ceilings, and supplier allowlists using deterministic code, never LLM guesswork. A scenario with **any** failed check is marked infeasible (Zero-Tolerance Feasibility Rule).
3. **8-Node LangGraph State Machine:** Executes a controlled cyclical graph with state transitions, conditional edges, and automatic recovery loopbacks.
4. **Mandatory Human-in-the-Loop (HITL) Gate:** Execution automatically pauses at the Manager Approval Node. No plan can be reported, ordered, or executed without explicit sign-off and recorded rationale from an authorized Supply-Chain Manager.
5. **Strict Role-Based Access Control (RBAC):** Distinct permission boundaries and tailored dashboards for 5 operational user roles.

---

## 2. Mandatory Technology Stack

| Layer | Technology | BRD Compliance Role |
| :--- | :--- | :--- |
| **Backend API** | Python 3.12, FastAPI, Pydantic v2 | High-throughput asynchronous REST API & schema validation |
| **Database** | SQLite + SQLAlchemy ORM (`backend/init_db.py`) | Relational persistence of all 11 core BRD entities |
| **Document & Data** | PyMuPDF (`fitz`) + `pandas` | Extracts text from approved PDFs and parses structured CSV/JSON signals |
| **Agentic AI** | LangGraph, LangChain Core | 8-node state machine with typed shared state & HITL interrupt |
| **RAG Pipeline** | PyMuPDF (`fitz`), Persistent Vector Store (`backend/data/chroma_db/`) | Top-3 chunk retrieval (500–800 chars, 50–100 overlap) with citation tracking |
| **Deterministic Rules** | Pure Python Constraint Engine | 4 automated gates: Stock, Lead Time, Budget, Supplier Allowlist |
| **Frontend UI** | React 18, Vite 5, JavaScript, CSS3 | Clean, modern, responsive left-sidebar enterprise dashboard |
| **Automated Testing**| Pytest, AnyIO, AsyncIO | 69 automated test cases verifying all BRD requirements & SLA |

---

## 3. LangGraph 8-Node Architecture

```mermaid
flowchart TD
    Start([Disruption Signal Intake]) --> N1[Node 1: Signal Intake Node]
    N1 -->|Valid Signal| N2[Node 2: Supplier Context Node]
    N1 -->|Invalid Schema| Err[Controlled Error Terminal]
    
    N2 --> N3[Node 3: Policy Retrieval Node]
    N3 -->|Approved Evidence Found| N4[Node 4: Scenario Generation Node]
    N3 -->|Missing / Stale Evidence| MR[Manual Review Queue]
    
    N4 --> N5[Node 5: Constraint Validation Node]
    N5 -->|>= 2 Feasible Scenarios| N6[Node 6: Risk Comparison Node]
    N5 -->|< 2 Feasible Scenarios| RetryCheck{Retry Count < 1?}
    RetryCheck -->|Yes| N4
    RetryCheck -->|No| MR
    
    N6 --> N7[Node 7: Manager Approval Node - HITL Interrupt]
    N7 -->|SCM Approves| N8[Node 8: Reporting Node]
    N7 -->|SCM Rejects / Changes| RetryCheck
    
    N8 --> Finish([Final Audited Report Generated])
    Err --> End([End Run])
    MR --> End
```

---

## 4. The 11 Core BRD Relational Entities

All 11 core entities required by BRD Section 7 are modeled with foreign keys and cascade rules in `backend/app/models/`:

1. **User:** Operational identity and credentials with strict RBAC.
2. **Disruption:** Incident signal with SKU, deficit units, deadline, budget, and severity.
3. **Supplier:** Master vendor directory with lead times, country, and Approved Vendor List (AVL) status.
4. **InventoryItem:** Component stock on hand, safety stock buffers, unit costs, and daily usage rates.
5. **LogisticsOption:** Multi-modal transport options (Air, Expedited Ground, Rail, Ocean) with transit days and freight rates.
6. **PolicySource:** Approved reference documents (Supplier MSA, SOPs, Freight Policies) with text excerpts.
7. **RetrievedEvidence:** Top-3 retrieved chunks with exact cosine similarity scores and citation IDs.
8. **ResponseScenario:** Candidate response options with cost, lead time, risk score, operational action steps, and trade-offs.
9. **ConstraintResult:** Telemetry for each of the 4 deterministic checks (Stock, Lead Time, Budget, Allowlist) with observed vs threshold values.
10. **ManagerDecision:** Human signature audit record with decision (`APPROVE`, `REJECT`, `REQUEST_CHANGES`), rationale, and timestamp.
11. **WorkflowRun:** LangGraph execution trace, node transitions, and final evidence-linked report.

---

## 5. User Roles and RBAC Matrix

| Role | Username | Password | Operational Permissions |
| :--- | :--- | :--- | :--- |
| **Supply-Chain Manager (SCM)** | `manager` | `Password123!` | Review evidence, inspect constraint gates, approve/reject plans, record decision rationale. |
| **Business User / Reviewer** | `business_user` | `Password123!` | Submit disruption signals, track case status, view generated scenarios. |
| **Domain Expert** | `expert` | `Password123!` | Upload reference knowledge, manage supplier policies & SOPs, triage manual review queue. |
| **Compliance / Safety Reviewer** | `compliance` | `Password123!` | Inspect audit logs, verify evidence traceability, review zero-reporting enforcement. |
| **Administrator** | `admin` | `Password123!` | User management, model configuration, full system override. |

---

## 6. Verification Status: 10-Phase Roadmap

All 10 implementation phases specified in the engineering strategy have been completed and verified with automated tests:

- [x] **Phase 1: Project Setup, System Architecture & Baseline Verification** (FastAPI app, React UI, baseline tests)
- [x] **Phase 2: Authentication & Role-Based Access Control (RBAC)** (JWT tokens, password hashing, 5 roles, role gate tests)
- [x] **Phase 3: Database Design (11 Entities) & Synthetic Datasets** (SQLAlchemy schema, 4 disruption cases, 5 suppliers, 5 inventory items, 5 logistics routes, 3 approved policies)
- [x] **Phase 4: Evidence-Grounded RAG Pipeline** (PyMuPDF parser, chunker [500–800 chars], top-3 retrieval, prompt-injection sanitization, `Not Evidenced` handling)
- [x] **Phase 5: LangGraph 8-Node State Machine & Workflow Engine** (StateGraph compilation, conditional routing, pause at approval gate, resume with decision)
- [x] **Phase 6: Deterministic Constraint Validation Engine** (Zero-tolerance rules for Stock, Lead Time, Budget, and Allowlist; violation logging)
- [x] **Phase 7: Manager Approval Gate (HITL Interrupt) & Manual Review** (Human pause, APPROVE/REJECT/REQUEST_CHANGES, manual review triage, UI portals)
- [x] **Phase 8: Final Evidence-Linked Reporting & Analytics** (Markdown & text export, executive analytics KPI aggregation, reports UI)
- [x] **Phase 9: Comprehensive Automated Test Suite & Edge Cases** (65 tests passing in 8.25s, model failure fallback, stale evidence, 60s NFR benchmark)
- [x] **Phase 10: Documentation, Demonstration Runbook & Postman Collection** (README, architecture guide, demo runbook, Postman collection)

---

## 7. Quickstart Guide

### Prerequisites
- Python 3.12+ (or Python 3.11+)
- Node.js 18+ and npm

### 1. Database & Backend Server Setup
```powershell
# In project root:
.\venv\Scripts\Activate.ps1

# (Optional) Initialize database & seed synthetic data standalone:
python -m backend.init_db

# Start FastAPI server on port 8000
uvicorn backend.app.main:app --reload --port 8000
```
- API Documentation (Swagger): [http://localhost:8000/docs](http://localhost:8000/docs)
- Health Check: [http://localhost:8000/health](http://localhost:8000/health)

### 2. Frontend Dashboard Setup
```powershell
# In another terminal:
cd frontend
npm run dev
```
- Web Application: [http://localhost:5173](http://localhost:5173)

### 3. Run Automated Tests
```powershell
# Run the complete test suite (65 tests)
.\venv\Scripts\pytest.exe -v

# Run the 60-second NFR benchmark test
.\venv\Scripts\pytest.exe backend\tests\test_edge_cases_and_nfr.py -v -s
```
*Current benchmark result: 4 full end-to-end workflows execute in **0.12 seconds**, well within the 60-second SLA.*

---

## 8. Synthetic Demonstration Dataset

The system includes realistic demonstration records in `backend/app/data/`:

1. **Approved Reference Policies (PDF & TXT):**
   - `supplier_master_agreement.pdf` / `.txt`: Standard Master Services Agreement (MSA-2026-V1.2), Sections 3 & 7 on freight surcharges and approved vendor allowlists.
   - `emergency_disruption_sop.pdf` / `.txt`: Standard Operating Procedure (SOP-LOG-409-V2.0) for crisis declaration and secondary vendor activation.
   - `procurement_and_freight_policy.pdf` / `.txt`: Corporate freight and spend cap governance (POL-PROC-102-V3.1).
2. **Sample Signal Files & Disruption Incidents:**
   - `sample_disruption_signal.csv` & `sample_disruption_signal.json`: Ready-to-upload CSV/JSON signal inputs parsed via `pandas`.
   - **Case #1:** Taiwan Semiconductor Fab Fire - MCU-9901 Outage (Critical, 1,000 units needed in 6 days, Budget: $45,000).
   - **Case #2:** Lithium Battery Pack Shortage - Rapid EV Demand Spike (High, 400 units, 7 days, Budget: $48,000).
   - **Case #3:** Maritime Corridor Blockage - Display Panel Delay (High, 800 units, 9 days, Budget: $42,000).
   - **Case #4:** High-Voltage Capacitor Stress Test - Extreme Lead Time & Budget Failure (Triggers deterministic constraint failure & Manual Review).

---

## 9. Postman Collection & Documentation

- [docs/postman_collection.json](docs/postman_collection.json): Ready-to-import Postman collection with parameterized environments for automated endpoint testing.
- [docs/demonstration_runbook.md](docs/demonstration_runbook.md): Step-by-step walkthrough of all 4 demonstration scenarios.
- [docs/architecture.md](docs/architecture.md): In-depth architectural design, state schemas, and database entity relationships.

---

*Verified against BRD Version 1.3 standards.*
