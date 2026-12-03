"""FastAPI dependency injection for authentication and role-based authorization (RBAC)."""
from typing import List, Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.security import decode_access_token
from backend.app.models.user import User
from backend.app.schemas.user import UserRole
from backend.app.services.user_service import get_user_by_username

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> User:
    """Validate bearer token and return authenticated User record."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate authentication credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    payload = decode_access_token(token)
    if payload is None:
        raise credentials_exception
    
    username: str = payload.get("sub")
    if username is None:
        raise credentials_exception
    
    user = get_user_by_username(db, username=username)
    if user is None or not user.is_active:
        raise credentials_exception
    
    return user


def require_roles(allowed_roles: List[UserRole]):
    """Factory creating an endpoint dependency that strictly enforces allowed UserRole(s)."""
    def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access forbidden: User role '{current_user.role.value}' does not have required permissions for this action. Allowed: {[r.value for r in allowed_roles]}."
            )
        return current_user
    return role_checker


# Specific role dependencies for convenience
require_scm = require_roles([UserRole.SUPPLY_CHAIN_MANAGER])
require_domain_expert = require_roles([UserRole.DOMAIN_EXPERT])
require_admin = require_roles([UserRole.ADMIN])
require_compliance = require_roles([UserRole.COMPLIANCE_REVIEWER])
require_manager_or_admin = require_roles([UserRole.SUPPLY_CHAIN_MANAGER, UserRole.ADMIN])
require_any_staff = require_roles([
    UserRole.BUSINESS_USER,
    UserRole.SUPPLY_CHAIN_MANAGER,
    UserRole.DOMAIN_EXPERT,
    UserRole.ADMIN,
    UserRole.COMPLIANCE_REVIEWER
])
