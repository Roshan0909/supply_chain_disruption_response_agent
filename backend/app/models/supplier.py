"""SQLAlchemy model for Supplier entity (Core Entity #3 from BRD Section 9)."""
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime
from backend.app.core.database import Base


class Supplier(Base):
    """Supplier registry tracking allowlist status, contractual lead times, and capacity."""
    __tablename__ = "suppliers"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(150), unique=True, index=True, nullable=False)
    code = Column(String(50), unique=True, index=True, nullable=False)
    is_allowlisted = Column(Boolean, default=True, nullable=False)
    rating = Column(Float, default=4.5, nullable=False)
    base_lead_time_days = Column(Integer, nullable=False)
    capacity_units = Column(Integer, nullable=False)
    unit_cost_multiplier = Column(Float, default=1.0, nullable=False)
    contract_ref = Column(String(100), nullable=False)
    contact_email = Column(String(100), nullable=False)
    location_country = Column(String(50), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def __repr__(self):
        return f"<Supplier id={self.id} code='{self.code}' allowlisted={self.is_allowlisted}>"
