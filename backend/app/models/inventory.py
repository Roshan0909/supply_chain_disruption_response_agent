"""SQLAlchemy model for InventoryItem entity (Core Entity #4 from BRD Section 9)."""
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, DateTime
from backend.app.core.database import Base


class InventoryItem(Base):
    """Inventory tracking for stock on hand, safety thresholds, and replenishment demand."""
    __tablename__ = "inventory_items"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    sku = Column(String(50), unique=True, index=True, nullable=False)
    name = Column(String(150), nullable=False)
    category = Column(String(50), nullable=False)
    current_stock = Column(Integer, nullable=False, default=0)
    safety_stock = Column(Integer, nullable=False, default=100)
    reorder_level = Column(Integer, nullable=False, default=200)
    unit_cost = Column(Float, nullable=False)
    warehouse_location = Column(String(100), nullable=False)
    daily_demand_rate = Column(Integer, nullable=False, default=20)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def __repr__(self):
        return f"<InventoryItem sku='{self.sku}' stock={self.current_stock}>"
