"""
Production extraction repository with pagination and filtering.
"""
from typing import List, Tuple, Optional
from sqlalchemy import desc, and_
import logging

from app.database.session import SessionLocal
from app.models.improved_extraction import Extraction
from app.schemas.extraction import DocumentType, ExtractionStatus

logger = logging.getLogger(__name__)


class ImprovedExtractionRepository:
    """Data access layer for extractions with pagination."""

    @staticmethod
    def create(
        document_type: DocumentType,
        file_path: str,
        original_filename: str,
        status: str = "pending",
        file_size_bytes: Optional[int] = None,
    ) -> Extraction:
        """Create new extraction record."""
        db = SessionLocal()
        try:
            extraction = Extraction(
                document_type=document_type,
                file_path=file_path,
                original_filename=original_filename,
                status=status,
                file_size_bytes=file_size_bytes,
            )
            db.add(extraction)
            db.commit()
            db.refresh(extraction)
            logger.debug(f"Created extraction: {extraction.id}")
            return extraction
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to create extraction: {str(e)}")
            raise
        finally:
            db.close()

    @staticmethod
    def get_by_id(extraction_id: str) -> Optional[Extraction]:
        """Get extraction by ID."""
        db = SessionLocal()
        try:
            return db.query(Extraction).filter(Extraction.id == extraction_id).first()
        except Exception as e:
            logger.error(f"Failed to get extraction {extraction_id}: {str(e)}")
            return None
        finally:
            db.close()

    @staticmethod
    def list_paginated(
        skip: int = 0,
        limit: int = 10,
        document_type: Optional[DocumentType] = None,
        status: Optional[str] = None,
    ) -> Tuple[List[Extraction], int]:
        """
        List extractions with pagination and filtering.

        Returns:
            (extractions, total_count)
        """
        db = SessionLocal()
        try:
            query = db.query(Extraction)

            # Apply filters
            filters = []
            if document_type:
                filters.append(Extraction.document_type == document_type)
            if status:
                filters.append(Extraction.status == status)

            if filters:
                query = query.filter(and_(*filters))

            # Get total count before pagination
            total = query.count()

            # Order by created_at descending, apply pagination
            extractions = (
                query.order_by(desc(Extraction.created_at))
                .offset(skip)
                .limit(limit)
                .all()
            )

            logger.debug(f"Listed extractions: skip={skip}, limit={limit}, total={total}")
            return extractions, total

        except Exception as e:
            logger.error(f"Failed to list extractions: {str(e)}")
            return [], 0
        finally:
            db.close()

    @staticmethod
    def list_all() -> List[Extraction]:
        """List all extractions (use with caution)."""
        db = SessionLocal()
        try:
            return db.query(Extraction).order_by(desc(Extraction.created_at)).all()
        except Exception as e:
            logger.error(f"Failed to list all extractions: {str(e)}")
            return []
        finally:
            db.close()

    @staticmethod
    def list_by_type(document_type: DocumentType) -> List[Extraction]:
        """List extractions by document type."""
        db = SessionLocal()
        try:
            return (
                db.query(Extraction)
                .filter(Extraction.document_type == document_type)
                .order_by(desc(Extraction.created_at))
                .all()
            )
        except Exception as e:
            logger.error(f"Failed to list extractions by type: {str(e)}")
            return []
        finally:
            db.close()

    @staticmethod
    def list_by_status(status: str) -> List[Extraction]:
        """List extractions by status."""
        db = SessionLocal()
        try:
            return (
                db.query(Extraction)
                .filter(Extraction.status == status)
                .order_by(desc(Extraction.created_at))
                .all()
            )
        except Exception as e:
            logger.error(f"Failed to list extractions by status: {str(e)}")
            return []
        finally:
            db.close()

    @staticmethod
    def update_status(extraction_id: str, status: str) -> bool:
        """Update extraction status."""
        db = SessionLocal()
        try:
            db.query(Extraction).filter(Extraction.id == extraction_id).update(
                {"status": status}, synchronize_session=False
            )
            db.commit()
            logger.debug(f"Updated extraction {extraction_id} status to {status}")
            return True
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to update extraction status: {str(e)}")
            return False
        finally:
            db.close()

    @staticmethod
    def update_result(extraction_id: str, result: dict) -> bool:
        """Update extraction result."""
        db = SessionLocal()
        try:
            extraction = db.query(Extraction).filter(Extraction.id == extraction_id).first()
            if extraction:
                extraction.extraction_result = result
                extraction.quality_score = result.get('quality_metrics', {}).get('text_quality_score')
                extraction.confidence_level = result.get('quality_metrics', {}).get('extraction_confidence')
                extraction.processing_time_ms = result.get('processing_time_ms')
                extraction.used_ocr = result.get('quality_metrics', {}).get('used_ocr', False)
                db.commit()
                logger.debug(f"Updated extraction {extraction_id} result")
                return True
            return False
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to update extraction result: {str(e)}")
            return False
        finally:
            db.close()

    @staticmethod
    def update_error(extraction_id: str, error_message: str) -> bool:
        """Update extraction error."""
        db = SessionLocal()
        try:
            db.query(Extraction).filter(Extraction.id == extraction_id).update(
                {"error_message": error_message}, synchronize_session=False
            )
            db.commit()
            logger.debug(f"Updated extraction {extraction_id} error")
            return True
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to update extraction error: {str(e)}")
            return False
        finally:
            db.close()

    @staticmethod
    def increment_retry_count(extraction_id: str) -> bool:
        """Increment retry count for failed extraction."""
        db = SessionLocal()
        try:
            extraction = db.query(Extraction).filter(Extraction.id == extraction_id).first()
            if extraction:
                extraction.retry_count += 1
                db.commit()
                logger.debug(f"Incremented retry count for {extraction_id} to {extraction.retry_count}")
                return True
            return False
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to increment retry count: {str(e)}")
            return False
        finally:
            db.close()

    @staticmethod
    def delete(extraction_id: str) -> bool:
        """Delete extraction."""
        db = SessionLocal()
        try:
            db.query(Extraction).filter(Extraction.id == extraction_id).delete()
            db.commit()
            logger.debug(f"Deleted extraction {extraction_id}")
            return True
        except Exception as e:
            db.rollback()
            logger.error(f"Failed to delete extraction: {str(e)}")
            return False
        finally:
            db.close()

    @staticmethod
    def get_stats() -> dict:
        """Get extraction statistics."""
        db = SessionLocal()
        try:
            total = db.query(Extraction).count()
            completed = db.query(Extraction).filter(Extraction.status == "completed").count()
            failed = db.query(Extraction).filter(Extraction.status == "failed").count()
            pending = db.query(Extraction).filter(
                Extraction.status.in_(["pending", "processing"])
            ).count()

            return {
                "total": total,
                "completed": completed,
                "failed": failed,
                "pending": pending,
                "completion_rate": (completed / total * 100) if total > 0 else 0,
            }
        except Exception as e:
            logger.error(f"Failed to get stats: {str(e)}")
            return {}
        finally:
            db.close()
