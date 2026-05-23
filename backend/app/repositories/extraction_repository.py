from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.models.extraction import Extraction, ExtractionStatus
from app.core.logging import get_logger

logger = get_logger("extraction_repository")


class ExtractionRepository:
    """Repository for extraction data access."""

    @staticmethod
    def create(db: Session, extraction: Extraction) -> Extraction:
        """Create new extraction record."""
        try:
            db.add(extraction)
            db.commit()
            db.refresh(extraction)
            logger.info(f"Created extraction {extraction.id}")
            return extraction
        except Exception as e:
            db.rollback()
            logger.error(f"Error creating extraction: {str(e)}")
            raise

    @staticmethod
    def get_by_id(db: Session, extraction_id: str) -> Optional[Extraction]:
        """Get extraction by ID."""
        return db.query(Extraction).filter(Extraction.id == extraction_id).first()

    @staticmethod
    def list_all(
        db: Session,
        skip: int = 0,
        limit: int = 20
    ) -> tuple[List[Extraction], int]:
        """List all extractions with pagination."""
        query = db.query(Extraction).order_by(desc(Extraction.created_at))
        total = query.count()
        items = query.offset(skip).limit(limit).all()
        return items, total

    @staticmethod
    def list_by_type(
        db: Session,
        document_type: str,
        skip: int = 0,
        limit: int = 20
    ) -> tuple[List[Extraction], int]:
        """List extractions by document type."""
        query = db.query(Extraction).filter(
            Extraction.document_type == document_type
        ).order_by(desc(Extraction.created_at))
        total = query.count()
        items = query.offset(skip).limit(limit).all()
        return items, total

    @staticmethod
    def update_status(
        db: Session,
        extraction_id: str,
        status: str
    ) -> Optional[Extraction]:
        """Update extraction status."""
        try:
            extraction = db.query(Extraction).filter(
                Extraction.id == extraction_id
            ).first()

            if extraction:
                extraction.status = status
                db.commit()
                db.refresh(extraction)
                logger.info(f"Updated extraction {extraction_id} status to {status}")

            return extraction

        except Exception as e:
            db.rollback()
            logger.error(f"Error updating extraction status: {str(e)}")
            raise

    @staticmethod
    def update_result(
        db: Session,
        extraction_id: str,
        result: dict
    ) -> Optional[Extraction]:
        """Update extraction result."""
        try:
            extraction = db.query(Extraction).filter(
                Extraction.id == extraction_id
            ).first()

            if extraction:
                extraction.extraction_result = result.get("data")
                extraction.status = ExtractionStatus.COMPLETED.value
                extraction.processing_time_ms = result.get("processing_time_ms")
                extraction.extraction_quality_score = result.get("quality_score")
                extraction.used_ocr = result.get("used_ocr", False)

                db.commit()
                db.refresh(extraction)
                logger.info(f"Updated extraction {extraction_id} with result")

            return extraction

        except Exception as e:
            db.rollback()
            logger.error(f"Error updating extraction result: {str(e)}")
            raise

    @staticmethod
    def update_error(
        db: Session,
        extraction_id: str,
        error_message: str
    ) -> Optional[Extraction]:
        """Update extraction with error."""
        try:
            extraction = db.query(Extraction).filter(
                Extraction.id == extraction_id
            ).first()

            if extraction:
                extraction.error_message = error_message
                extraction.status = ExtractionStatus.FAILED.value
                db.commit()
                db.refresh(extraction)
                logger.error(f"Recorded error for extraction {extraction_id}")

            return extraction

        except Exception as e:
            db.rollback()
            logger.error(f"Error updating extraction error: {str(e)}")
            raise

    @staticmethod
    def increment_retry_count(db: Session, extraction_id: str) -> Optional[Extraction]:
        """Increment retry count."""
        try:
            extraction = db.query(Extraction).filter(
                Extraction.id == extraction_id
            ).first()

            if extraction:
                extraction.retry_count += 1
                db.commit()
                db.refresh(extraction)

            return extraction

        except Exception as e:
            db.rollback()
            logger.error(f"Error incrementing retry count: {str(e)}")
            raise

    @staticmethod
    def delete(db: Session, extraction_id: str) -> bool:
        """Delete extraction record."""
        try:
            extraction = db.query(Extraction).filter(
                Extraction.id == extraction_id
            ).first()

            if extraction:
                db.delete(extraction)
                db.commit()
                logger.info(f"Deleted extraction {extraction_id}")
                return True

            return False

        except Exception as e:
            db.rollback()
            logger.error(f"Error deleting extraction: {str(e)}")
            raise
