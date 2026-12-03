"""Pydantic schemas for LogisticsOption entity (Core Entity #5)."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class LogisticsOptionBase(BaseModel):
    route_code: str = Field(..., max_length=50)
    carrier_name: str = Field(..., max_length=100)
    transport_mode: str = Field(..., description="AIR_EXPRESS, SEA_FREIGHT, ROAD_EXPEDITED, RAIL_INTERMODAL")
    origin: str
    destination: str
    transit_days: int = Field(..., gt=0)
    cost_per_unit: float = Field(..., ge=0.0)
    max_capacity_units: int = Field(..., gt=0)


class LogisticsOptionCreate(LogisticsOptionBase):
    pass


class LogisticsOptionResponse(LogisticsOptionBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
