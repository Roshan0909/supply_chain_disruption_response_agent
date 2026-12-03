"""Authentication and user management REST API endpoints."""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.security import create_access_token
from backend.app.schemas.user import (
    LoginRequest, Token, UserResponse, UserCreate, UserRole, ROLE_LABELS
)
from backend.app.models.user import User
from backend.app.services.user_service import (
    authenticate_user, get_all_users, create_user, get_user_by_username, get_user_by_email, DEFAULT_ACCOUNTS
)
from backend.app.api.deps import get_current_user, require_roles, require_admin, require_scm, require_domain_expert, require_compliance

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication & RBAC"])


@router.post("/login", response_model=Token)
def login(login_req: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate user with username and password, returning JWT access token with role details."""
    user = authenticate_user(db, username=login_req.username, password=login_req.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token = create_access_token(
        data={"sub": user.username, "role": user.role.value, "user_id": user.id}
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "role": user.role,
        "role_label": ROLE_LABELS.get(user.role, user.role.value),
        "username": user.username,
        "user_id": user.id,
    }


@router.get("/me", response_model=UserResponse)
def get_current_user_profile(current_user: User = Depends(get_current_user)):
    """Return the profile and role privileges of the currently authenticated user."""
    user_dict = {
        "id": current_user.id,
        "username": current_user.username,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "role": current_user.role,
        "role_label": ROLE_LABELS.get(current_user.role, current_user.role.value),
        "is_active": current_user.is_active,
        "created_at": current_user.created_at,
    }
    return user_dict


@router.get("/demo-accounts")
def list_demo_accounts():
    """Returns the pre-configured accounts for each of the 5 BRD operational roles."""
    return [
        {
            "username": acc["username"],
            "role": acc["role"].value,
            "role_label": ROLE_LABELS[acc["role"]],
            "full_name": acc["full_name"],
            "password": acc["password"],
            "email": acc["email"],
        }
        for acc in DEFAULT_ACCOUNTS
    ]


@router.get("/users", response_model=List[UserResponse])
def list_users(
    skip: int = 0, 
    limit: int = 100, 
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin)
):
    """Admin-only endpoint to list all users in the system."""
    users = get_all_users(db, skip=skip, limit=limit)
    res = []
    for u in users:
        res.append({
            "id": u.id,
            "username": u.username,
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role,
            "role_label": ROLE_LABELS.get(u.role, u.role.value),
            "is_active": u.is_active,
            "created_at": u.created_at,
        })
    return res


@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_new_user(
    user_in: UserCreate, 
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin)
):
    """Admin-only endpoint to register a new user and assign an operational role."""
    if get_user_by_username(db, user_in.username):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Username '{user_in.username}' is already registered."
        )
    if get_user_by_email(db, user_in.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Email '{user_in.email}' is already registered."
        )
    user = create_user(db, user_in)
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "role_label": ROLE_LABELS.get(user.role, user.role.value),
        "is_active": user.is_active,
        "created_at": user.created_at,
    }


# Role-permission verification endpoints (used by test suite to verify RBAC enforcement)
@router.get("/rbac-test/manager-only")
def verify_manager_gate(user: User = Depends(require_scm)):
    """Verifies that only Supply-Chain Managers can reach approval endpoints."""
    return {"message": "Access granted: Supply-Chain Manager verified", "username": user.username}


@router.get("/rbac-test/domain-expert-only")
def verify_expert_gate(user: User = Depends(require_domain_expert)):
    """Verifies that only Domain Experts can manage knowledge/policy endpoints."""
    return {"message": "Access granted: Domain Expert verified", "username": user.username}


@router.get("/rbac-test/compliance-only")
def verify_compliance_gate(user: User = Depends(require_compliance)):
    """Verifies that only Compliance Reviewers can audit security and approvals."""
    return {"message": "Access granted: Compliance Reviewer verified", "username": user.username}
