"""User database operations, authentication service, and default seed accounts."""
from typing import Optional, List
from sqlalchemy.orm import Session
from backend.app.models.user import User
from backend.app.schemas.user import UserCreate, UserRole, ROLE_LABELS
from backend.app.core.security import get_password_hash, verify_password


def get_user_by_id(db: Session, user_id: int) -> Optional[User]:
    """Retrieve user by primary key."""
    return db.query(User).filter(User.id == user_id).first()


def get_user_by_username(db: Session, username: str) -> Optional[User]:
    """Retrieve user by unique username."""
    return db.query(User).filter(User.username == username).first()


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    """Retrieve user by unique email."""
    return db.query(User).filter(User.email == email).first()


def get_all_users(db: Session, skip: int = 0, limit: int = 100) -> List[User]:
    """List users for admin management."""
    return db.query(User).offset(skip).limit(limit).all()


def create_user(db: Session, user_in: UserCreate) -> User:
    """Create a new user with bcrypt-hashed password."""
    db_user = User(
        username=user_in.username,
        email=user_in.email,
        full_name=user_in.full_name,
        role=user_in.role,
        is_active=user_in.is_active,
        hashed_password=get_password_hash(user_in.password),
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def authenticate_user(db: Session, username: str, password: str) -> Optional[User]:
    """Verify username and password credentials."""
    user = get_user_by_username(db, username)
    if not user:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    if not user.is_active:
        return None
    return user


# Pre-defined demonstration accounts for each of the 5 operational roles in BRD Section 4
DEFAULT_ACCOUNTS = [
    {
        "username": "business_user",
        "email": "analyst@enterprise.com",
        "full_name": "Bob Analyst (Business User)",
        "role": UserRole.BUSINESS_USER,
        "password": "Password123!",
    },
    {
        "username": "manager",
        "email": "manager@enterprise.com",
        "full_name": "Sarah Chen (Supply-Chain Manager)",
        "role": UserRole.SUPPLY_CHAIN_MANAGER,
        "password": "Password123!",
    },
    {
        "username": "expert",
        "email": "expert@enterprise.com",
        "full_name": "Dr. David Miller (Domain Expert)",
        "role": UserRole.DOMAIN_EXPERT,
        "password": "Password123!",
    },
    {
        "username": "admin",
        "email": "admin@enterprise.com",
        "full_name": "Alice Administrator",
        "role": UserRole.ADMIN,
        "password": "Password123!",
    },
    {
        "username": "compliance",
        "email": "compliance@enterprise.com",
        "full_name": "Elena Rostova (Compliance / Safety Reviewer)",
        "role": UserRole.COMPLIANCE_REVIEWER,
        "password": "Password123!",
    },
]


def seed_default_users(db: Session):
    """Seed default operational accounts if they do not exist."""
    for account_data in DEFAULT_ACCOUNTS:
        existing = get_user_by_username(db, account_data["username"])
        if not existing:
            user_create = UserCreate(**account_data)
            create_user(db, user_create)
