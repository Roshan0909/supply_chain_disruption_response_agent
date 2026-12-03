# Supply Chain Disruption Response Agent - Demonstration Runbook
**BRD Version 1.3 Compliant Demonstration Guide**

---

## 1. System Architecture & Demo Setup

### Launching the Servers
1. **Backend Server (FastAPI + LangGraph + SQLite):**
   ```bash
   .\venv\Scripts\Activate.ps1
   uvicorn backend.app.main:app --reload --port 8000
   ```
   Interactive API Docs: `http://localhost:8000/docs`

2. **Frontend UI (Vite + React 18):**
   ```bash
   cd frontend
   npm run dev
   ```
   Web Application UI: `http://localhost:5173`

---

## 2. Default Operational Role Accounts

The application includes 5 pre-configured demo user accounts enforcing strict RBAC per BRD Section 3:

| Operational Role | Username | Password | Key Permissions & Responsibilities |
| :--- | :--- | :--- | :--- |
| **Supply-Chain Manager (SCM)** | `manager` | `Password123!` | Review evidence, inspect constraint gates, approve/reject plans, record rationale. |
| **Business User / Analyst** | `business_user` | `Password123!` | Submit disruption signals, track case status, view generated scenarios. |
| **Domain Expert** | `expert` | `Password123!` | Manage contracts & SOPs, review stale evidence, triage manual review cases. |
| **Compliance / Safety Reviewer** | `compliance` | `Password123!` | Audit logs, trace evidence citations, verify zero-reporting enforcement. |
| **Administrator** | `admin` | `Password123!` | User management, model configuration, full system override. |

*Quick-switch buttons are available on the Login page for one-click testing.*

---

## 3. Demonstration Scenarios

### Scenario 1: Critical Supplier Outage (Happy Path & SCM Approval)
- **Incident:** Taiwan Semiconductor Fab Fire - MCU-9901 Outage (Case #1)
- **Deficit:** 1,000 units needed within 6 days (Budget: $45,000 USD)
- **Workflow Walkthrough:**
  1. Log in as `manager` or `business_user`.
  2. Navigate to **Disruption Management**, select Case #1, and click **View Workflow**.
  3. Click **Trigger LangGraph Workflow**.
  4. Observe live 8-node stepper progression:
     - **Node 1 (Signal Intake):** Validates input payload schema.
     - **Node 2 (Supplier Context):** Identifies defaulting vendor `ChipCore` and secondary vendors (`EuroLogix`, `Pacific Horizon`).
     - **Node 3 (Policy Retrieval):** Retrieves top-3 approved chunks from MSA-2026 and Freight Policy POL-102.
     - **Node 4 (Scenario Gen):** Generates Scenario A (Air Transit, $33,950, 5 days) and Scenario B (Ground Transit, $29,550, 6 days).
     - **Node 5 (Constraint Val):** Deterministic engine runs 4 checks (Stock: PASS, Lead Time: PASS, Budget: PASS, Allowlist: PASS).
     - **Node 6 (Risk Comparison):** Ranks Scenario A as Rank #1 based on lowest risk (2.8).
     - **Node 7 (Manager Approval):** **LangGraph halts execution at the HITL Interrupt Gate.**
  5. As `manager`, select Scenario A, enter rationale *"Approved expedited air freight to prevent plant stoppage"*, and click **APPROVE Selected Plan**.
  6. The workflow resumes, triggers **Node 8 (Reporting)**, and generates the final cryptographic evidence-linked report.

### Scenario 2: Stoppage with Strict Deadline (Zero-Tolerance Constraint Failure)
- **Incident:** Extreme Budget & Lead Time Stress Test (Case #4)
- **Requirement:** 5,000 units within 24 hours with budget of only $3,000 USD.
- **Workflow Walkthrough:**
  1. Trigger Case #4 in **Workflow Runner**.
  2. **Node 5 (Constraint Validation):**
     - Stock Gate: Pass / Fail
     - Lead Time Gate: **FAIL** (observed 4 days > 1 day threshold)
     - Spend Limit Gate: **FAIL** (observed $135,000 > $3,000 budget ceiling)
  3. Zero-Tolerance Rule triggers: Scenario marked **INFEASIBLE**.
  4. Because fewer than 2 feasible scenarios exist, LangGraph routes the case to **MANUAL REVIEW**.
  5. Zero-reporting rule: **No final report can be generated.**

### Scenario 3: Manual Review Escalation Queue
1. Navigate to the **Manual Review Queue** tab.
2. View cases routed due to constraint deficit or missing evidence.
3. Log in as `expert` or `manager`.
4. Click **Triage Case**, record investigation notes, and choose to **Retry LangGraph Run** or **Close Incident**.

### Scenario 4: Policy Knowledge Base Inspection
1. Navigate to **Approved Knowledge Base**.
2. View the 3 seeded master policies (Supplier MSA, Disruption SOP, Emergency Freight Policy).
3. Type a query in the **Interactive Policy Search Bar** (e.g., *"emergency freight cost sharing"*).
4. Inspect the top-3 retrieved chunks with exact cosine similarity scores, version numbers, and section references.

### Scenario 5: Compliance Audit & Reports
1. Log in as `compliance`.
2. Navigate to **Audit & Compliance** to inspect immutable execution logs, node transitions, and manager signatures.
3. Navigate to **Reports & Analytics** to download the Markdown final report or inspect executive KPIs.
