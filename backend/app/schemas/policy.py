"""Pydantic schemas for PolicySource entity (Core Entity #6)."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class PolicySourceBase(BaseModel):
    title: str = Field(..., max_length=200)
    document_type: str = Field(..., description="CONTRACT, SOP, POLICY")
    file_path: str = Field(..., max_length=255)
    version: str = Field(default="1.0", max_length=20)
    approval_status: str = Field(default="APPROVED", description="APPROVED, DRAFT, ARCHIVED")
    approved_by: str = Field(default="Domain Expert", max_length=100)
    content_text: str


class PolicySourceCreate(PolicySourceBase):
    pass


class PolicySourceResponse(PolicySourceBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    approved_at: datetime
