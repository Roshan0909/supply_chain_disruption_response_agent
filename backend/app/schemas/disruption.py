"""Pydantic schemas for Disruption entity (Core Entity #2)."""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict


class DisruptionBase(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    disruption_type: str = Field(..., description="supplier_outage, inventory_shortage, logistics_delay")
    affected_item_sku: str = Field(..., min_length=2, max_length=50)
    affected_supplier_name: Optional[str] = None
    severity: str = Field(default="HIGH", description="LOW, MEDIUM, HIGH, CRITICAL")
    impact_description: str = Field(..., min_length=5)
    required_units: int = Field(default=1000, gt=0)
    target_delivery_days: int = Field(default=7, gt=0)
    max_approved_budget: int = Field(default=50000, gt=0)


class DisruptionCreate(DisruptionBase):
    pass


class DisruptionResponse(DisruptionBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    reported_by: str
    created_at: datetime
