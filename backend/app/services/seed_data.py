"""Synthetic dataset generation and database seeder for BRD Section 9 demonstration data."""
import os
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from backend.app.models.supplier import Supplier
from backend.app.models.inventory import InventoryItem
from backend.app.models.logistics import LogisticsOption
from backend.app.models.policy import PolicySource
from backend.app.models.disruption import Disruption

# Synthetic Suppliers Registry (BRD Entity #3)
SYNTHETIC_SUPPLIERS = [
    {
        "name": "ChipCore Microelectronics",
        "code": "SUP-001",
        "is_allowlisted": True,
        "rating": 4.8,
        "base_lead_time_days": 5,
        "capacity_units": 5000,
        "unit_cost_multiplier": 1.0,
        "contract_ref": "MSA-2026-V1.2-SEC4",
        "contact_email": "orders@chipcore.com",
        "location_country": "Taiwan",
    },
    {
        "name": "Pacific Horizon Components",
        "code": "SUP-002",
        "is_allowlisted": True,
        "rating": 4.6,
        "base_lead_time_days": 4,
        "capacity_units": 4000,
        "unit_cost_multiplier": 1.15,
        "contract_ref": "MSA-2026-V1.2-SEC7",
        "contact_email": "sales@pacifichorizon.kr",
        "location_country": "South Korea",
    },
    {
        "name": "Apex Precision Power",
        "code": "SUP-003",
        "is_allowlisted": True,
        "rating": 4.7,
        "base_lead_time_days": 6,
        "capacity_units": 3000,
        "unit_cost_multiplier": 1.05,
        "contract_ref": "MSA-2026-V1.2-SEC4",
        "contact_email": "contracts@apexpower.jp",
        "location_country": "Japan",
    },
    {
        "name": "EuroLogix Micro Solutions",
        "code": "SUP-004",
        "is_allowlisted": True,
        "rating": 4.5,
        "base_lead_time_days": 3,
        "capacity_units": 2500,
        "unit_cost_multiplier": 1.22,
        "contract_ref": "MSA-2026-V1.2-SEC9",
        "contact_email": "emergency@eurologix.de",
        "location_country": "Germany",
    },
    {
        "name": "Global Spot Brokerage LLC",
        "code": "SUP-999",
        "is_allowlisted": False,  # Non-allowlisted / unapproved broker to test constraint failure
        "rating": 2.8,
        "base_lead_time_days": 2,
        "capacity_units": 10000,
        "unit_cost_multiplier": 2.50,
        "contract_ref": "UNAUTHORIZED_BROKER",
        "contact_email": "spot@globalbrokerage.com",
        "location_country": "Unverified",
    },
]

# Synthetic Inventory Registry (BRD Entity #4)
SYNTHETIC_INVENTORY = [
    {
        "sku": "MCU-9901",
        "name": "Automotive 32-bit Microcontroller",
        "category": "Semiconductors",
        "current_stock": 350,
        "safety_stock": 500,
        "reorder_level": 1000,
        "unit_cost": 22.50,
        "warehouse_location": "Warehouse North (Chicago)",
        "daily_demand_rate": 50,
    },
    {
        "sku": "BP-48V",
        "name": "Lithium-Ion Power Cell Module 48V",
        "category": "Batteries",
        "current_stock": 180,
        "safety_stock": 300,
        "reorder_level": 600,
        "unit_cost": 85.00,
        "warehouse_location": "Warehouse West (Reno)",
        "daily_demand_rate": 30,
    },
    {
        "sku": "OLED-15X",
        "name": "High-Definition Industrial Display 15.6-inch",
        "category": "Displays",
        "current_stock": 420,
        "safety_stock": 400,
        "reorder_level": 800,
        "unit_cost": 45.00,
        "warehouse_location": "Warehouse East (Newark)",
        "daily_demand_rate": 40,
    },
    {
        "sku": "CAP-HIGH-01",
        "name": "Ceramic High-Voltage Capacitor 100uF",
        "category": "Passives",
        "current_stock": 1200,
        "safety_stock": 1500,
        "reorder_level": 3000,
        "unit_cost": 1.80,
        "warehouse_location": "Warehouse Central (Dallas)",
        "daily_demand_rate": 150,
    },
    {
        "sku": "SENS-OPT-02",
        "name": "Precision LiDAR Distance Sensor",
        "category": "Sensors",
        "current_stock": 85,
        "safety_stock": 150,
        "reorder_level": 300,
        "unit_cost": 110.00,
        "warehouse_location": "Warehouse North (Chicago)",
        "daily_demand_rate": 15,
    },
]

# Synthetic Logistics Options (BRD Entity #5)
SYNTHETIC_LOGISTICS = [
    {
        "route_code": "LOG-AIR-01",
        "carrier_name": "AeroExpress Global Cargo",
        "transport_mode": "AIR_EXPRESS",
        "origin": "East Asia Hub (TPE/ICN)",
        "destination": "Chicago Assembly Plant (ORD)",
        "transit_days": 3,
        "cost_per_unit": 6.50,
        "max_capacity_units": 5000,
    },
    {
        "route_code": "LOG-AIR-02",
        "carrier_name": "Lufthansa Priority Freight",
        "transport_mode": "AIR_EXPRESS",
        "origin": "Frankfurt Logistics Hub (FRA)",
        "destination": "Chicago Assembly Plant (ORD)",
        "transit_days": 2,
        "cost_per_unit": 8.00,
        "max_capacity_units": 3500,
    },
    {
        "route_code": "LOG-ROAD-01",
        "carrier_name": "Swift Expedited Ground",
        "transport_mode": "ROAD_EXPEDITED",
        "origin": "Reno Logistics Center",
        "destination": "Chicago Assembly Plant",
        "transit_days": 3,
        "cost_per_unit": 2.10,
        "max_capacity_units": 8000,
    },
    {
        "route_code": "LOG-RAIL-01",
        "carrier_name": "BNSF Intermodal Rail",
        "transport_mode": "RAIL_INTERMODAL",
        "origin": "Long Beach Intermodal Ramp",
        "destination": "Chicago Corwith Yard",
        "transit_days": 5,
        "cost_per_unit": 1.65,
        "max_capacity_units": 15000,
    },
    {
        "route_code": "LOG-SEA-01",
        "carrier_name": "Maersk Ocean Line",
        "transport_mode": "SEA_FREIGHT",
        "origin": "Kaohsiung Harbor",
        "destination": "Long Beach Port",
        "transit_days": 18,
        "cost_per_unit": 1.20,
        "max_capacity_units": 50000,
    },
]

# Synthetic Disruption Cases (BRD Entity #2)
SYNTHETIC_DISRUPTIONS = [
    {
        "title": "Taiwan Semiconductor Fab Fire - MCU-9901 Outage",
        "disruption_type": "supplier_outage",
        "affected_item_sku": "MCU-9901",
        "affected_supplier_name": "ChipCore Microelectronics",
        "severity": "CRITICAL",
        "impact_description": "Cleanroom fire at Hsinchu Fab 3 has shut down all 32-bit MCU production lines for an estimated 4 weeks. Chicago line has only 7 days of stock remaining.",
        "required_units": 1000,
        "target_delivery_days": 6,
        "max_approved_budget": 45000,
        "status": "RECEIVED",
        "reported_by": "business_user",
    },
    {
        "title": "Lithium Battery Pack Shortage - Rapid EV Demand Spike",
        "disruption_type": "inventory_shortage",
        "affected_item_sku": "BP-48V",
        "affected_supplier_name": "Apex Precision Power",
        "severity": "HIGH",
        "impact_description": "Unexpected commercial fleet order caused sudden depletion of 48V power cell inventory below critical safety threshold of 300 units.",
        "required_units": 400,
        "target_delivery_days": 7,
        "max_approved_budget": 48000,
        "status": "RECEIVED",
        "reported_by": "business_user",
    },
    {
        "title": "Maritime Corridor Blockage - Display Panel Transit Delay",
        "disruption_type": "logistics_delay",
        "affected_item_sku": "OLED-15X",
        "affected_supplier_name": "ChipCore Microelectronics",
        "severity": "HIGH",
        "impact_description": "Severe maritime corridor congestion has delayed ocean vessels carrying industrial OLED display panels by 21 days.",
        "required_units": 800,
        "target_delivery_days": 9,
        "max_approved_budget": 42000,
        "status": "RECEIVED",
        "reported_by": "business_user",
    },
    {
        "title": "High-Voltage Capacitor Shortage - Extreme Budget & Lead Time Stress Test",
        "disruption_type": "supplier_outage",
        "affected_item_sku": "CAP-HIGH-01",
        "affected_supplier_name": "ChipCore Microelectronics",
        "severity": "CRITICAL",
        "impact_description": "Emergency component test case with 24-hour delivery requirement and very low budget to verify deterministic constraint failure routing.",
        "required_units": 5000,
        "target_delivery_days": 1,
        "max_approved_budget": 3000,
        "status": "RECEIVED",
        "reported_by": "business_user",
    },
]


def seed_synthetic_data(db: Session):
    """Seed synthetic suppliers, inventory items, logistics options, policies, and disruption signals."""
    # 1. Seed Suppliers
    for s_data in SYNTHETIC_SUPPLIERS:
        existing = db.query(Supplier).filter(Supplier.code == s_data["code"]).first()
        if not existing:
            supplier = Supplier(**s_data)
            db.add(supplier)
    db.commit()

    # 2. Seed Inventory Items
    for i_data in SYNTHETIC_INVENTORY:
        existing = db.query(InventoryItem).filter(InventoryItem.sku == i_data["sku"]).first()
        if not existing:
            item = InventoryItem(**i_data)
            db.add(item)
    db.commit()

    # 3. Seed Logistics Options
    for l_data in SYNTHETIC_LOGISTICS:
        existing = db.query(LogisticsOption).filter(LogisticsOption.route_code == l_data["route_code"]).first()
        if not existing:
            logistics = LogisticsOption(**l_data)
            db.add(logistics)
    db.commit()

    # 4. Seed Policy Documents
    policies_dir = os.path.join(os.path.dirname(__file__), "..", "data", "policies")
    policy_files = [
        {
            "filename": "supplier_master_agreement.txt",
            "title": "Enterprise Master Supply Agreement (MSA-2026-V1.2)",
            "document_type": "CONTRACT",
            "version": "1.2",
            "approved_by": "Global Supply Chain Council"
        },
        {
            "filename": "emergency_disruption_sop.txt",
            "title": "Standard Operating Procedure: Supply Chain Disruption Response (SOP-LOG-409-V2.0)",
            "document_type": "SOP",
            "version": "2.0",
            "approved_by": "Vice President of Global Logistics"
        },
        {
            "filename": "procurement_and_freight_policy.txt",
            "title": "Global Procurement & Emergency Freight Policy (POL-PROC-102-V3.1)",
            "document_type": "POLICY",
            "version": "3.1",
            "approved_by": "Head of Corporate Compliance & Risk"
        }
    ]

    for p_info in policy_files:
        txt_path = os.path.join(policies_dir, p_info["filename"])
        pdf_path = txt_path.replace(".txt", ".pdf")
        fpath = pdf_path if os.path.exists(pdf_path) else txt_path
        content = ""
        if os.path.exists(pdf_path):
            from backend.app.rag.document_loader import DocumentLoader
            content = DocumentLoader.load_pdf(pdf_path)["content"]
        elif os.path.exists(txt_path):
            with open(txt_path, "r", encoding="utf-8") as f:
                content = f.read()

        if content:
            existing = db.query(PolicySource).filter(PolicySource.title == p_info["title"]).first()
            if not existing:
                policy = PolicySource(
                    title=p_info["title"],
                    document_type=p_info["document_type"],
                    file_path=fpath,
                    version=p_info["version"],
                    approval_status="APPROVED",
                    approved_by=p_info["approved_by"],
                    content_text=content
                )
                db.add(policy)
    db.commit()

    # 5. Seed Disruption Cases
    for d_data in SYNTHETIC_DISRUPTIONS:
        existing = db.query(Disruption).filter(Disruption.title == d_data["title"]).first()
        if not existing:
            disruption = Disruption(**d_data)
            db.add(disruption)
    db.commit()

    # 6. Index Approved Policies into RAG Vector Store
    from backend.app.rag.retriever import PolicyRetriever, vector_store
    retriever = PolicyRetriever(vector_store)
    # Clear existing vectors to ensure clean sync with approved documents
    vector_store.clear()
    policies = db.query(PolicySource).filter(PolicySource.approval_status == "APPROVED").all()
    for policy in policies:
        retriever.index_policy_document(
            title=policy.title,
            content=policy.content_text,
            version=policy.version,
            doc_type=policy.document_type
        )
