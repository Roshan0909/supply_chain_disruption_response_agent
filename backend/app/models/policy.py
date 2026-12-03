"""SQLAlchemy model for PolicySource entity (Core Entity #6 from BRD Section 9)."""
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, DateTime
from backend.app.core.database import Base


class PolicySource(Base):
    """Approved enterprise policy, contract, or SOP document governing response actions."""
    __tablename__ = "policy_sources"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    title = Column(String(200), nullable=False)
    document_type = Column(String(50), nullable=False)  # CONTRACT, SOP, POLICY
    file_path = Column(String(255), nullable=False)
    version = Column(String(20), nullable=False, default="1.0")
    approval_status = Column(String(50), nullable=False, default="APPROVED")  # APPROVED, DRAFT, ARCHIVED
    approved_by = Column(String(100), nullable=False, default="Domain Expert")
    approved_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    content_text = Column(Text, nullable=False)

    def __repr__(self):
        return f"<PolicySource id={self.id} title='{self.title}' status='{self.approval_status}'>"
