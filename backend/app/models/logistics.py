"""SQLAlchemy model for LogisticsOption entity (Core Entity #5 from BRD Section 9)."""
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, DateTime
from backend.app.core.database import Base


class LogisticsOption(Base):
    """Logistics transit options including carrier SLA, transport mode, and transit duration."""
    __tablename__ = "logistics_options"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    route_code = Column(String(50), unique=True, index=True, nullable=False)
    carrier_name = Column(String(100), nullable=False)
    transport_mode = Column(String(50), nullable=False)  # AIR_EXPRESS, SEA_FREIGHT, ROAD_EXPEDITED, RAIL_INTERMODAL
    origin = Column(String(100), nullable=False)
    destination = Column(String(100), nullable=False)
    transit_days = Column(Integer, nullable=False)
    cost_per_unit = Column(Float, nullable=False)
    max_capacity_units = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    def __repr__(self):
        return f"<LogisticsOption route='{self.route_code}' mode='{self.transport_mode}' days={self.transit_days}>"
