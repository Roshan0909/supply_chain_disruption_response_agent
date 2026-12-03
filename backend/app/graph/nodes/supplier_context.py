"""Node 2: Supplier Context Node - Loads inventory on hand, candidate suppliers, and logistics routes."""
from typing import Dict, Any
from backend.app.graph.state import AgentState
from backend.app.core.database import SessionLocal, init_db
from backend.app.models.inventory import InventoryItem
from backend.app.models.supplier import Supplier
from backend.app.models.logistics import LogisticsOption
from backend.app.services.seed_data import SYNTHETIC_SUPPLIERS, SYNTHETIC_INVENTORY, SYNTHETIC_LOGISTICS


def supplier_context_node(state: AgentState) -> AgentState:
    """Enrich state with inventory levels, supplier capacities, and transit alternatives."""
    state["current_node"] = "Supplier Context Node"
    payload = state.get("disruption_payload", {})
    sku = payload.get("affected_item_sku")

    try:
        init_db()
        db = SessionLocal()
        try:
            # Load inventory item
            inventory = db.query(InventoryItem).filter(InventoryItem.sku == sku).first()
            if inventory:
                inv_data = {
                    "sku": sku,
                    "current_stock": inventory.current_stock,
                    "safety_stock": inventory.safety_stock,
                    "reorder_level": inventory.reorder_level,
                    "unit_cost": inventory.unit_cost,
                    "warehouse_location": inventory.warehouse_location
                }
            else:
                fallback_inv = next((i for i in SYNTHETIC_INVENTORY if i["sku"] == sku), SYNTHETIC_INVENTORY[0])
                inv_data = fallback_inv.copy()

            # Load candidate suppliers
            suppliers = db.query(Supplier).all()
            if suppliers:
                supp_data = [
                    {
                        "id": s.id,
                        "name": s.name,
                        "code": s.code,
                        "is_allowlisted": s.is_allowlisted,
                        "rating": s.rating,
                        "base_lead_time_days": s.base_lead_time_days,
                        "capacity_units": s.capacity_units,
                        "unit_cost_multiplier": s.unit_cost_multiplier,
                        "contract_ref": s.contract_ref,
                        "location_country": s.location_country
                    }
                    for s in suppliers
                ]
            else:
                supp_data = SYNTHETIC_SUPPLIERS

            # Load logistics options
            logistics = db.query(LogisticsOption).all()
            if logistics:
                log_data = [
                    {
                        "id": l.id,
                        "route_code": l.route_code,
                        "carrier_name": l.carrier_name,
                        "transport_mode": l.transport_mode,
                        "transit_days": l.transit_days,
                        "cost_per_unit": l.cost_per_unit,
                        "max_capacity_units": l.max_capacity_units
                    }
                    for l in logistics
                ]
            else:
                log_data = SYNTHETIC_LOGISTICS

        finally:
            db.close()
    except Exception:
        # Graceful fallback to synthetic data pack
        fallback_inv = next((i for i in SYNTHETIC_INVENTORY if i["sku"] == sku), SYNTHETIC_INVENTORY[0])
        inv_data = fallback_inv.copy()
        supp_data = SYNTHETIC_SUPPLIERS
        log_data = SYNTHETIC_LOGISTICS

    state["supplier_context"] = {
        "inventory": inv_data,
        "candidate_suppliers": supp_data,
        "logistics_options": log_data,
        "affected_supplier_name": payload.get("affected_supplier_name")
    }

    return state
