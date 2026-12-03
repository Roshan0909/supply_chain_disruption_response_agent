"""Comprehensive verification tests for Phase 2: Authentication and RBAC (5 Roles)."""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.app.core.database import Base
from backend.app.models.user import User
from backend.app.schemas.user import UserRole, UserCreate
from backend.app.services.user_service import (
    seed_default_users, authenticate_user, create_user, get_user_by_username
)
from backend.app.core.security import create_access_token, decode_access_token, verify_password
from backend.app.main import app, lifespan
from backend.app.api.auth import login, get_current_user_profile, list_users, create_new_user, verify_manager_gate, verify_expert_gate, verify_compliance_gate
from backend.app.schemas.user import LoginRequest
from fastapi import HTTPException


# Use in-memory SQLite database for isolated and ultra-fast testing
TEST_DATABASE_URL = "sqlite:///:memory:"
test_engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(scope="module")
def db():
    """Create test tables and seed the 5 operational roles."""
    Base.metadata.create_all(bind=test_engine)
    session = TestingSessionLocal()
    seed_default_users(session)
    yield session
    session.close()
    Base.metadata.drop_all(bind=test_engine)


def test_seed_users_created(db):
    """Verify that all 5 mandatory BRD roles are pre-seeded in the database."""
    roles = [
        UserRole.BUSINESS_USER,
        UserRole.SUPPLY_CHAIN_MANAGER,
        UserRole.DOMAIN_EXPERT,
        UserRole.ADMIN,
        UserRole.COMPLIANCE_REVIEWER
    ]
    for role in roles:
        user = db.query(User).filter(User.role == role).first()
        assert user is not None, f"User with role {role.value} was not found"
        assert user.is_active is True
        assert verify_password("Password123!", user.hashed_password)


def test_authentication_success_and_token_generation(db):
    """Verify login authentication returns valid JWT with proper role claims."""
    login_req = LoginRequest(username="manager", password="Password123!")
    token_response = login(login_req, db=db)
    
    assert "access_token" in token_response
    assert token_response["token_type"] == "bearer"
    assert token_response["role"] == UserRole.SUPPLY_CHAIN_MANAGER
    assert token_response["role_label"] == "Supply-Chain Manager"
    
    # Verify token payload
    payload = decode_access_token(token_response["access_token"])
    assert payload["sub"] == "manager"
    assert payload["role"] == UserRole.SUPPLY_CHAIN_MANAGER.value


def test_authentication_failure(db):
    """Verify invalid credentials return HTTP 401 Unauthorized."""
    login_req = LoginRequest(username="manager", password="WrongPassword!")
    with pytest.raises(HTTPException) as exc_info:
        login(login_req, db=db)
    assert exc_info.value.status_code == 401
    assert "Incorrect username or password" in exc_info.value.detail


def test_get_current_user_profile(db):
    """Verify /me returns complete role and profile metadata."""
    manager = get_user_by_username(db, "manager")
    profile = get_current_user_profile(current_user=manager)
    assert profile["username"] == "manager"
    assert profile["role"] == UserRole.SUPPLY_CHAIN_MANAGER
    assert profile["role_label"] == "Supply-Chain Manager"


def test_rbac_manager_gate_authorized(db):
    """Verify Supply-Chain Manager can pass manager gate."""
    manager = get_user_by_username(db, "manager")
    res = verify_manager_gate(user=manager)
    assert "Supply-Chain Manager verified" in res["message"]


def test_rbac_manager_gate_forbidden_for_business_user(db):
    """Verify Business User is strictly blocked from manager approval gate."""
    from backend.app.api.deps import require_scm
    business_user = get_user_by_username(db, "business_user")
    checker = require_scm
    with pytest.raises(HTTPException) as exc_info:
        checker(current_user=business_user)
    assert exc_info.value.status_code == 403
    assert "Access forbidden" in exc_info.value.detail


def test_rbac_domain_expert_gate(db):
    """Verify Domain Expert gate allows expert and blocks non-expert."""
    from backend.app.api.deps import require_domain_expert
    expert = get_user_by_username(db, "expert")
    manager = get_user_by_username(db, "manager")
    
    # Expert allowed
    res = verify_expert_gate(user=expert)
    assert "Domain Expert verified" in res["message"]
    
    # Manager blocked from expert-only domain/knowledge configuration
    checker = require_domain_expert
    with pytest.raises(HTTPException) as exc_info:
        checker(current_user=manager)
    assert exc_info.value.status_code == 403


def test_rbac_compliance_gate(db):
    """Verify Compliance Reviewer gate allows compliance reviewer and blocks others."""
    from backend.app.api.deps import require_compliance
    compliance_user = get_user_by_username(db, "compliance")
    business_user = get_user_by_username(db, "business_user")
    
    # Compliance reviewer allowed
    res = verify_compliance_gate(user=compliance_user)
    assert "Compliance Reviewer verified" in res["message"]
    
    # Business user blocked
    checker = require_compliance
    with pytest.raises(HTTPException) as exc_info:
        checker(current_user=business_user)
    assert exc_info.value.status_code == 403


def test_admin_user_management(db):
    """Verify Admin can list users and register new users, but non-admin is blocked."""
    from backend.app.api.deps import require_admin
    admin = get_user_by_username(db, "admin")
    analyst = get_user_by_username(db, "business_user")
    
    # Admin can list users
    users = list_users(skip=0, limit=10, db=db, admin_user=admin)
    assert len(users) >= 5
    
    # Admin can create a new user
    new_user_payload = UserCreate(
        username="new_planner",
        email="planner@enterprise.com",
        full_name="New Planner",
        role=UserRole.BUSINESS_USER,
        password="SecurePassword123!"
    )
    created = create_new_user(user_in=new_user_payload, db=db, admin_user=admin)
    assert created["username"] == "new_planner"
    assert created["role"] == UserRole.BUSINESS_USER
    
    # Non-admin is blocked by dependency
    admin_checker = require_admin
    with pytest.raises(HTTPException) as exc_info:
        admin_checker(current_user=analyst)
    assert exc_info.value.status_code == 403
