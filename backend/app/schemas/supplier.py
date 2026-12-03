"""Pydantic schemas for Supplier entity (Core Entity #3)."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class SupplierBase(BaseModel):
    name: str = Field(..., max_length=150)
    code: str = Field(..., max_length=50)
    is_allowlisted: bool = True
    rating: float = Field(default=4.5, ge=0.0, le=5.0)
    base_lead_time_days: int = Field(..., gt=0)
    capacity_units: int = Field(..., gt=0)
    unit_cost_multiplier: float = Field(default=1.0, gt=0.0)
    contract_ref: str = Field(..., max_length=100)
    contact_email: str
    location_country: str


class SupplierCreate(SupplierBase):
    pass


class SupplierResponse(SupplierBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
