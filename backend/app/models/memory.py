from sqlalchemy import Column, Integer, String, DateTime, Text, JSON, ForeignKey
from app.core.database import Base


class Memory(Base):
    """Memory entry model."""
    __tablename__ = "memories"
    
    id = Column(Integer, primary_key=True, index=True)
    bank_id = Column(Integer, ForeignKey("memory_banks.id"), nullable=False, index=True)
    content = Column(Text, nullable=False)
    mode = Column(String(20), nullable=False, default="append")  # "append" or "replace"
    tags = Column(JSON, nullable=True, default=None)
    extra_data = Column(JSON, nullable=True, default=None)  # Renamed from metadata to avoid conflict
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
