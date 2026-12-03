"""Standalone database initialization and seeding script (BRD Section 11 Deliverable).

Usage:
    python -m backend.init_db
"""
from backend.app.core.database import Base, engine, SessionLocal
from backend.app.services.user_service import seed_default_users
from backend.app.services.seed_data import seed_synthetic_data


def initialize_database():
    """Create all 11 BRD SQLAlchemy tables and seed demo accounts, entities, and approved policies."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_default_users(db)
        seed_synthetic_data(db)
        print("[init_db] Database tables initialized and synthetic BRD datasets seeded successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    initialize_database()
