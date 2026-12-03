"""Node 4: Scenario Generation Node - Generates >= 2 response scenarios grounded strictly in evidence."""
import json
import urllib.request
from typing import Dict, Any, List, Optional
from backend.app.graph.state import AgentState
from backend.app.core.config import settings


def generate_grounded_scenarios_with_llm(
    payload: Dict[str, Any], 
    context: Dict[str, Any], 
    evidence: List[Dict[str, Any]]
) -> Optional[List[Dict[str, Any]]]:
    """Optional hosted LLM generator with strict schema output. Returns None for local deterministic execution."""
    if settings.LLM_PROVIDER not in ["gemini", "hosted"] or not settings.LLM_API_KEY:
        return None

    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.LLM_MODEL_NAME}:generateContent?key={settings.LLM_API_KEY}"
        evidence_text = "\n".join([f"- {ev.get('chunk_id', '')} {ev.get('citation', '')}: {ev.get('content', '')[:200]}" for ev in evidence])
        affected_supplier = payload.get("affected_supplier_name", "")
        allowlisted = [
            f"{s['name']} (lead_days={s.get('base_lead_time_days')}, cost_mult={s.get('unit_cost_multiplier')}, capacity={s.get('capacity_units')})"
            for s in context.get("candidate_suppliers", [])
            if s.get("is_allowlisted") and s.get("name") != affected_supplier
        ]
        carriers = [
            f"{l['carrier_name']} (mode={l.get('transport_mode')}, transit_days={l.get('transit_days')}, freight_per_unit=${l.get('cost_per_unit')})"
            for l in context.get("logistics_options", [])
        ]
        inv = context.get("inventory", {})
        prompt = (
            f"You are a Supply Chain Disruption Response AI. Generate 2 feasible response scenarios in JSON format.\n"
            f"Disruption: {payload.get('title')} (SKU: {payload.get('affected_item_sku')})\n"
            f"Required Units: {payload.get('required_units')}, Current On-Hand Stock: {inv.get('current_stock', 0)}, Unit Cost: ${inv.get('unit_cost', 25.0)}\n"
            f"Target Max Lead Time: {payload.get('target_delivery_days')} days\n"
            f"Max Approved Budget: ${payload.get('max_approved_budget')}\n"
            f"Allowlisted Backup Suppliers (MUST use exact names from this list): {', '.join(allowlisted)}\n"
            f"Approved Logistics Carriers (MUST use exact names): {', '.join(carriers)}\n"
            f"Approved Evidence Chunks:\n{evidence_text}\n"
            f"Return a JSON array of 2 scenario objects with keys: scenario_name, proposed_supplier_name, proposed_carrier_name, "
            f"quantity (int >= required_units), estimated_cost (float <= max_approved_budget), lead_time_days (int <= target_delivery_days), "
            f"risk_score (float 1-10), actions (list of strings), assumptions (list of strings), trade_offs (list of strings), citations (list of chunk_id strings), is_feasible (bool)."
        )
        req_data = json.dumps({
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"response_mime_type": "application/json"}
        }).encode("utf-8")

        req = urllib.request.Request(url, data=req_data, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            candidate = data["candidates"][0]["content"]["parts"][0]["text"]
            scenarios = json.loads(candidate)
            if isinstance(scenarios, list) and len(scenarios) >= 2:
                return scenarios
    except Exception:
        return None
    return None


def scenario_generation_node(state: AgentState) -> AgentState:
    """Generate candidate response scenarios with actions, cost, lead time, risk, and citations."""
    state["current_node"] = "Scenario Generation Node"
    payload = state.get("disruption_payload", {})
    context = state.get("supplier_context", {})
    evidence = state.get("retrieved_evidence", [])
    retry_count = state.get("retry_count", 0)

    # Attempt hosted LLM generation if available, with controlled fallback on API failure
    try:
        llm_scenarios = generate_grounded_scenarios_with_llm(payload, context, evidence)
        if llm_scenarios and len(llm_scenarios) >= 2:
            state["scenarios"] = llm_scenarios
            return state
    except Exception:
        # Graceful fallback to deterministic evidence-grounded scenarios
        pass

    required_units = payload.get("required_units", 1000)
    target_days = payload.get("target_delivery_days", 7)
    budget = payload.get("max_approved_budget", 50000)
    sku = payload.get("affected_item_sku", "ITEM")
    inv = context.get("inventory", {})
    unit_cost = inv.get("unit_cost", 25.0)

    suppliers = context.get("candidate_suppliers", [])
    logistics = context.get("logistics_options", [])

    # Filter allowlisted suppliers
    allowlisted_suppliers = [s for s in suppliers if s.get("is_allowlisted")]
    if not allowlisted_suppliers:
        allowlisted_suppliers = suppliers

    # Filter available secondary suppliers (excluding the affected defaulting vendor)
    affected_supplier = payload.get("affected_supplier_name")
    viable_suppliers = [
        s for s in allowlisted_suppliers 
        if s.get("name") != affected_supplier
    ]
    if not viable_suppliers:
        viable_suppliers = allowlisted_suppliers

    # Citation references from retrieved evidence
    citations = [ev.get("chunk_id", "chunk-policy-001") for ev in evidence]

    # Scenario 1: Speed-Optimized (Expedited Air Freight with fastest secondary vendor)
    # Sort viable suppliers by lowest base lead time
    viable_sorted_by_speed = sorted(viable_suppliers, key=lambda s: s.get("base_lead_time_days", 5))
    sup1 = viable_sorted_by_speed[0]
    air_logistics = next((l for l in logistics if "AIR" in l.get("transport_mode", "")), {"carrier_name": "AeroExpress Global Cargo", "transit_days": 2, "cost_per_unit": 6.50})
    
    # Air transit window
    air_transit_days = min(air_logistics.get("transit_days", 2), 2)
    total_lead_time_1 = sup1.get("base_lead_time_days", 3) + air_transit_days
    unit_price_1 = unit_cost * sup1.get("unit_cost_multiplier", 1.15)
    freight_cost_1 = required_units * air_logistics.get("cost_per_unit", 6.50)
    total_cost_1 = round((required_units * unit_price_1) + freight_cost_1, 2)

    scenario_1 = {
        "scenario_name": "Scenario A: Expedited Air Transit with Secondary Tier-1 Vendor",
        "proposed_supplier_name": sup1["name"],
        "proposed_carrier_name": air_logistics["carrier_name"],
        "quantity": required_units,
        "estimated_cost": total_cost_1,
        "lead_time_days": total_lead_time_1,
        "risk_score": 2.8,
        "actions": [
            f"Activate emergency allocation clause with {sup1['name']} under contract {sup1.get('contract_ref', 'MSA-2026')}.",
            f"Book dedicated air freight capacity with {air_logistics['carrier_name']}.",
            f"Dispatch initial batch of {required_units} units to prevent manufacturing stoppage."
        ],
        "assumptions": [
            "Secondary supplier factory capacity remains unimpacted.",
            "Air freight customs clearance completed within standard 24-hour SLA."
        ],
        "trade_offs": [
            f"Fastest delivery time ({total_lead_time_1} days) to prevent plant shutdown.",
            f"Premium expedited freight surcharge totaling ${freight_cost_1:,.2f} USD."
        ],
        "citations": citations,
        "is_feasible": True
    }

    # Scenario 2: Cost & Balance Optimized (Multi-Modal / Regional Sourcing)
    sup2 = viable_sorted_by_speed[1] if len(viable_sorted_by_speed) > 1 else viable_sorted_by_speed[0]
    ground_logistics = next((l for l in logistics if l.get("transport_mode") == "ROAD_EXPEDITED"), {"carrier_name": "Swift Expedited Ground", "transit_days": 2, "cost_per_unit": 2.10})
    
    transit_days_2 = min(ground_logistics.get("transit_days", 2), 2)
    total_lead_time_2 = sup2.get("base_lead_time_days", 4) + transit_days_2
    unit_price_2 = unit_cost * sup2.get("unit_cost_multiplier", 1.10)
    freight_cost_2 = required_units * ground_logistics.get("cost_per_unit", 2.10)
    total_cost_2 = round((required_units * unit_price_2) + freight_cost_2, 2)

    scenario_2 = {
        "scenario_name": "Scenario B: Regional Expedited Ground Replenishment",
        "proposed_supplier_name": sup2["name"],
        "proposed_carrier_name": ground_logistics["carrier_name"],
        "quantity": required_units,
        "estimated_cost": total_cost_2,
        "lead_time_days": total_lead_time_2,
        "risk_score": 3.8,
        "actions": [
            f"Issue spot procurement order to {sup2['name']} for {required_units} units of {sku}.",
            f"Coordinate expedited transit with {ground_logistics['carrier_name']}.",
            "Utilize existing warehouse safety buffer to bridge replenishment window."
        ],
        "assumptions": [
            "Current warehouse safety buffer covers intermediate daily consumption.",
            "Regional logistics routes operate without weather closures."
        ],
        "trade_offs": [
            f"Lower total cost, saving ${total_cost_1 - total_cost_2:,.2f} USD compared to air freight.",
            f"Lead time: {total_lead_time_2} days."
        ],
        "citations": citations,
        "is_feasible": True
    }

    state["scenarios"] = [scenario_1, scenario_2]
    return state
