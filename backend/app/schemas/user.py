"""Pydantic schemas for User entity and Authentication (BRD Role-Based Access Control)."""
from enum import Enum
from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class UserRole(str, Enum):
    """The five operational application roles specified in BRD Section 4 & Acceptance Criteria."""
    BUSINESS_USER = "business_user"
    SUPPLY_CHAIN_MANAGER = "supply_chain_manager"
    DOMAIN_EXPERT = "domain_expert"
    ADMIN = "admin"
    COMPLIANCE_REVIEWER = "compliance_reviewer"


# Mapping from UserRole to human-readable label
ROLE_LABELS = {
    UserRole.BUSINESS_USER: "Business User / Reviewer",
    UserRole.SUPPLY_CHAIN_MANAGER: "Supply-Chain Manager",
    UserRole.DOMAIN_EXPERT: "Domain Expert",
    UserRole.ADMIN: "Administrator",
    UserRole.COMPLIANCE_REVIEWER: "Compliance / Safety Reviewer",
}


class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: str = Field(..., min_length=5, max_length=100)
    role: UserRole
    full_name: Optional[str] = None
    is_active: bool = True


class UserCreate(UserBase):
    password: str = Field(..., min_length=6)


class UserResponse(UserBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    role_label: Optional[str] = None


class LoginRequest(BaseModel):
    username: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: UserRole
    role_label: str
    username: str
    user_id: int


class TokenData(BaseModel):
    username: Optional[str] = None
    role: Optional[UserRole] = None
