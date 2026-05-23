import os
from datetime import datetime
from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.core.config import get_settings, get_upload_dir
from app.core.logging import get_logger
from app.core.security import validate_upload_file, sanitize_filename
from app.database.session import get_db
from app.models.extraction import Extraction, ExtractionStatus
from app.schemas.extraction import (
    ExtractionRequest,
    ExtractionResponse,
    ExtractionListResponse,
)
from app.repositories.extraction_repository import ExtractionRepository
from app.services.extraction.extraction_service import ExtractionService

logger = get_logger("extraction_routes")
settings = get_settings()

router = APIRouter(prefix="/extractions", tags=["extractions"])
extraction_service = ExtractionService()


async def process_extraction_background(
    extraction_id: str,
    file_path: str,
    document_type: str,
    db_url: str
):
    """Process extraction in the background."""
    from app.database.session import SessionLocal

    try:
        db = SessionLocal()

        # Update status to processing
        ExtractionRepository.update_status(db, extraction_id, ExtractionStatus.PROCESSING.value)

        # Run extraction
        try:
            logger.info(f"Starting background extraction for {extraction_id}")
            result = await extraction_service.extract(file_path, document_type)

            if result["status"] == "success":
                logger.info(f"Extraction successful for {extraction_id}")
                ExtractionRepository.update_result(db, extraction_id, result)
            else:
                error_msg = result.get("error", "Unknown error")
                logger.error(f"Extraction failed for {extraction_id}: {error_msg}")
                ExtractionRepository.update_error(db, extraction_id, error_msg)

        except Exception as e:
            logger.error(f"Background extraction error for {extraction_id}: {str(e)}", exc_info=True)
            ExtractionRepository.update_error(db, extraction_id, str(e))
        finally:
            db.close()

    except Exception as e:
        logger.error(f"Background process error: {str(e)}", exc_info=True)


@router.post("", response_model=ExtractionResponse)
async def upload_and_extract(
    file: UploadFile = File(...),
    document_type: str = Form(...),
    db: Session = Depends(get_db),
):
    """Upload document and start extraction."""
    import asyncio
    import threading

    try:
        # Validate inputs - detailed validation
        logger.info(f"Upload request received")
        logger.info(f"  File: {file.filename if file else 'None'}")
        logger.info(f"  Document Type: {document_type}")

        if not file:
            logger.error("File is missing from request")
            raise HTTPException(status_code=400, detail="File is required")

        if not file.filename:
            logger.error("File has no filename")
            raise HTTPException(status_code=400, detail="File must have a filename")

        if not document_type or not document_type.strip():
            logger.error("Document type is missing or empty")
            raise HTTPException(status_code=400, detail="document_type is required and cannot be empty")

        # Validate document_type value
        valid_types = ["resume", "invoice", "medical_report"]
        if document_type not in valid_types:
            logger.error(f"Invalid document type: {document_type}")
            raise HTTPException(
                status_code=400,
                detail=f"Invalid document_type. Must be one of: {', '.join(valid_types)}"
            )

        # Validate file
        contents = await file.read()

        if not contents:
            logger.error("File is empty")
            raise HTTPException(status_code=400, detail="File is empty")

        logger.info(f"File size: {len(contents)} bytes")

        valid, message = validate_upload_file(file.filename, len(contents))

        if not valid:
            logger.warning(f"File validation failed: {message}")
            raise HTTPException(status_code=400, detail=message)

        # Save file
        filename = sanitize_filename(file.filename)
        upload_dir = get_upload_dir()
        file_path = upload_dir / filename

        logger.info(f"Saving file to: {file_path}")
        try:
            with open(file_path, "wb") as f:
                f.write(contents)
            logger.info(f"File saved successfully, size: {len(contents)} bytes")
        except Exception as e:
            logger.error(f"Failed to save file: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")

        # Create extraction record
        extraction = Extraction(
            filename=filename,
            document_type=document_type,
            status=ExtractionStatus.PENDING.value,
        )

        extraction = ExtractionRepository.create(db, extraction)
        logger.info(f"Created extraction record {extraction.id}")

        # Start background extraction task
        try:
            asyncio.create_task(
                process_extraction_background(
                    extraction.id,
                    str(file_path),
                    document_type,
                    settings.DATABASE_URL
                )
            )
            logger.info(f"Started background extraction for {extraction.id}")
        except Exception as e:
            logger.error(f"Failed to start background extraction: {str(e)}")

        # Return response immediately with PENDING status
        return ExtractionResponse(
            id=extraction.id,
            filename=extraction.filename,
            document_type=extraction.document_type,
            status=extraction.status,
            extraction_result=extraction.extraction_result,
            error_message=extraction.error_message,
            processing_time_ms=extraction.processing_time_ms,
            created_at=extraction.created_at,
            updated_at=extraction.updated_at,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


@router.get("", response_model=ExtractionListResponse)
async def list_extractions(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    document_type: str = Query(None),
    db: Session = Depends(get_db),
):
    """List all extractions."""
    try:
        if document_type:
            items, total = ExtractionRepository.list_by_type(db, document_type, skip, limit)
        else:
            items, total = ExtractionRepository.list_all(db, skip, limit)

        return ExtractionListResponse(
            items=[
                ExtractionResponse(
                    id=item.id,
                    filename=item.filename,
                    document_type=item.document_type,
                    status=item.status,
                    extraction_result=item.extraction_result,
                    error_message=item.error_message,
                    processing_time_ms=item.processing_time_ms,
                    created_at=item.created_at,
                    updated_at=item.updated_at,
                )
                for item in items
            ],
            total=total,
            page=skip // limit + 1,
            page_size=limit,
        )

    except Exception as e:
        logger.error(f"List error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to list extractions")


@router.get("/{extraction_id}", response_model=ExtractionResponse)
async def get_extraction(
    extraction_id: str,
    db: Session = Depends(get_db),
):
    """Get extraction by ID."""
    try:
        extraction = ExtractionRepository.get_by_id(db, extraction_id)

        if not extraction:
            raise HTTPException(status_code=404, detail="Extraction not found")

        return ExtractionResponse(
            id=extraction.id,
            filename=extraction.filename,
            document_type=extraction.document_type,
            status=extraction.status,
            extraction_result=extraction.extraction_result,
            error_message=extraction.error_message,
            processing_time_ms=extraction.processing_time_ms,
            created_at=extraction.created_at,
            updated_at=extraction.updated_at,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get extraction")


@router.delete("/{extraction_id}")
async def delete_extraction(
    extraction_id: str,
    db: Session = Depends(get_db),
):
    """Delete extraction."""
    try:
        extraction = ExtractionRepository.get_by_id(db, extraction_id)

        if not extraction:
            raise HTTPException(status_code=404, detail="Extraction not found")

        ExtractionRepository.delete(db, extraction_id)

        return {"message": "Extraction deleted successfully"}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Delete error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to delete extraction")
