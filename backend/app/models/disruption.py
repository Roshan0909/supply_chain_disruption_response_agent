"""SQLAlchemy model for Disruption entity (Core Entity #2 from BRD Section 9)."""
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from backend.app.core.database import Base


class Disruption(Base):
    """Synthetic disruption signal representing supply chain breakdown events."""
    __tablename__ = "disruptions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    title = Column(String(200), nullable=False)
    disruption_type = Column(String(50), nullable=False, index=True)  # supplier_outage, inventory_shortage, logistics_delay
    affected_item_sku = Column(String(50), nullable=False, index=True)
    affected_supplier_name = Column(String(150), nullable=True)
    severity = Column(String(20), nullable=False, default="HIGH")  # LOW, MEDIUM, HIGH, CRITICAL
    impact_description = Column(Text, nullable=False)
    required_units = Column(Integer, nullable=False, default=1000)
    target_delivery_days = Column(Integer, nullable=False, default=7)
    max_approved_budget = Column(Integer, nullable=False, default=50000)
    status = Column(String(50), nullable=False, default="RECEIVED")  # RECEIVED, IN_ANALYSIS, PENDING_APPROVAL, APPROVED, REJECTED, MANUAL_REVIEW
    reported_by = Column(String(50), nullable=False, default="system")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationship to workflow executions
    workflow_runs = relationship("WorkflowRun", back_populates="disruption", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Disruption id={self.id} sku='{self.affected_item_sku}' severity='{self.severity}'>"
