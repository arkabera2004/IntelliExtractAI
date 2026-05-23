from sqlalchemy import Column, String, JSON, Enum, Integer
from sqlalchemy.dialects.sqlite import JSON as SQLITE_JSON
from app.database.base import Base, TimestampMixin
import uuid
import enum


class DocumentType(str, enum.Enum):
    """Supported document types."""
    RESUME = "resume"
    INVOICE = "invoice"
    MEDICAL_REPORT = "medical_report"


class ExtractionStatus(str, enum.Enum):
    """Extraction status."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Extraction(Base, TimestampMixin):
    """Document extraction record."""
    __tablename__ = "extractions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    filename = Column(String(255), nullable=False)
    document_type = Column(String(50), nullable=False)
    status = Column(String(50), default=ExtractionStatus.PENDING.value, nullable=False)

    # Extraction results
    raw_text = Column(String, nullable=True)
    extraction_result = Column(SQLITE_JSON, nullable=True)

    # Processing metadata
    processing_time_ms = Column(Integer, nullable=True)
    extraction_quality_score = Column(Integer, nullable=True)
    used_ocr = Column(Integer, default=False, nullable=False)

    # Error tracking
    error_message = Column(String, nullable=True)
    retry_count = Column(Integer, default=0, nullable=False)

    def __repr__(self):
        return f"<Extraction {self.id} - {self.filename} ({self.document_type})>"
