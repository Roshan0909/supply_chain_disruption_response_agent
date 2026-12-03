"""Pydantic schemas for InventoryItem entity (Core Entity #4)."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class InventoryItemBase(BaseModel):
    sku: str = Field(..., max_length=50)
    name: str = Field(..., max_length=150)
    category: str = Field(..., max_length=50)
    current_stock: int = Field(default=0, ge=0)
    safety_stock: int = Field(default=100, ge=0)
    reorder_level: int = Field(default=200, ge=0)
    unit_cost: float = Field(..., gt=0.0)
    warehouse_location: str
    daily_demand_rate: int = Field(default=20, gt=0)


class InventoryItemCreate(InventoryItemBase):
    pass


class InventoryItemResponse(InventoryItemBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
