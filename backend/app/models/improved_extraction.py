"""
Production-grade database models with indexes and optimization.
"""
from sqlalchemy import (
    Column,
    String,
    Enum,
    DateTime,
    JSON,
    Text,
    Index,
    Integer,
    Float,
    Boolean,
)
from sqlalchemy.dialects.sqlite import JSON as SQLiteJSON
from datetime import datetime
import uuid

from app.database.base import Base, TimestampMixin
from app.schemas.extraction import DocumentType, ExtractionStatus


class Extraction(Base, TimestampMixin):
    """
    Production extraction model with:
    - Proper indexing for common queries
    - JSON field for flexible result storage
    - Retry tracking
    - Quality metrics
    """

    __tablename__ = "extractions"

    id = Column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
        index=True
    )

    # Core fields
    document_type = Column(Enum(DocumentType), nullable=False, index=True)
    status = Column(
        Enum(ExtractionStatus),
        nullable=False,
        default=ExtractionStatus.PENDING,
        index=True  # Frequently queried
    )

    # File info
    file_path = Column(String(512), nullable=False)
    original_filename = Column(String(256), nullable=False)
    file_size_bytes = Column(Integer, nullable=True)

    # Extraction data (JSON for flexibility)
    extraction_result = Column(SQLiteJSON, nullable=True)

    # Quality metrics
    quality_score = Column(Float, nullable=True)
    confidence_level = Column(String(50), nullable=True)

    # Error handling
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)

    # Metadata
    processed_at = Column(DateTime, nullable=True)
    processing_time_ms = Column(Integer, nullable=True)

    # Additional metadata
    extracted_text_preview = Column(Text, nullable=True)  # First 500 chars for preview
    language = Column(String(10), nullable=True)
    used_ocr = Column(Boolean, default=False)

    # Indexing for common queries
    __table_args__ = (
        # Composite index for common list queries
        Index('idx_status_created', 'status', 'created_at'),
        Index('idx_document_type_created', 'document_type', 'created_at'),
        Index('idx_status_document_type', 'status', 'document_type'),
        # Single indexes for filtering
        Index('idx_created_at', 'created_at'),
        Index('idx_updated_at', 'updated_at'),
    )

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            'id': self.id,
            'document_type': self.document_type.value if self.document_type else None,
            'status': self.status.value if self.status else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'extraction_result': self.extraction_result,
            'error_message': self.error_message,
            'quality_score': self.quality_score,
            'confidence_level': self.confidence_level,
            'processing_time_ms': self.processing_time_ms,
            'used_ocr': self.used_ocr,
        }

    def __repr__(self) -> str:
        return f"<Extraction id={self.id} status={self.status} type={self.document_type}>"
