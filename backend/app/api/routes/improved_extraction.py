"""
Production API routes with:
- Request validation
- Rate limiting preparation
- Proper pagination
- Error standardization
- Request logging
"""
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Query, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import ValidationError
import logging
from typing import Optional
import asyncio
from datetime import datetime

from app.schemas.extraction import (
    DocumentType,
    ExtractionRequest,
    ExtractionResponse,
    ExtractionListResponse,
)
from app.services.extraction.improved_extraction_service import ImprovedExtractionService
from app.repositories.improved_extraction_repository import ImprovedExtractionRepository
from app.core.security import validate_upload_file, sanitize_filename
from app.core.config import settings, get_upload_dir

logger = logging.getLogger(__name__)
router = APIRouter()

extraction_service = ImprovedExtractionService()


# Standard error response
class ErrorResponse:
    def __init__(self, code: str, message: str, details: Optional[dict] = None):
        self.code = code
        self.message = message
        self.details = details or {}


@router.post("/extractions")
async def create_extraction(
    file: UploadFile = File(...),
    document_type: DocumentType = Form(...),
    background_tasks: BackgroundTasks = BackgroundTasks(),
):
    """
    Upload and extract from document.

    Validation:
    - File size < 50MB
    - Supported file types: PDF, PNG, JPG, JPEG, BMP, TIFF
    - Document type must be valid enum
    """

    request_id = f"{datetime.now().isoformat()}_{file.filename}"

    try:
        # 1. Validate document type
        try:
            doc_type = DocumentType(document_type)
        except ValueError:
            logger.warning(f"Invalid document type: {document_type}")
            raise HTTPException(
                status_code=400,
                detail={
                    "code": "INVALID_DOCUMENT_TYPE",
                    "message": f"Invalid document type: {document_type}. Must be one of: {', '.join([dt.value for dt in DocumentType])}",
                }
            )

        # 2. Validate file
        logger.info(f"Validating file upload: {file.filename}")
        is_valid, validation_message = validate_upload_file(file.filename, len(file_content) if file_content else 0)
        if not is_valid:
            logger.warning(f"File validation failed: {validation_message}")
            raise HTTPException(status_code=400, detail={
                "code": "FILE_VALIDATION_ERROR",
                "message": validation_message,
            })

        # 3. Verify file magic bytes (not just extension)
        file_content = await file.read()
        if not _verify_file_magic_bytes(file_content, file.filename):
            logger.warning(f"File magic bytes verification failed: {file.filename}")
            raise HTTPException(status_code=400, detail={
                "code": "INVALID_FILE_TYPE",
                "message": "File type does not match content. Possible upload spoofing.",
            })

        # 4. Save file securely
        sanitized_filename_str = sanitize_filename(file.filename)
        upload_dir = get_upload_dir()
        file_path = str(upload_dir / sanitized_filename_str)

        with open(file_path, 'wb') as f:
            f.write(file_content)

        logger.info(f"File saved: {file_path}")

        # 5. Create extraction record (status: pending)
        extraction_record = ImprovedExtractionRepository.create(
            document_type=doc_type,
            file_path=file_path,
            original_filename=sanitized_filename_str,
            status="pending",
            file_size_bytes=len(file_content)
        )

        logger.info(f"Created extraction record: {extraction_record.id}")

        # 6. Run extraction asynchronously
        background_tasks.add_task(
            _process_extraction,
            extraction_record.id,
            file_path,
            doc_type
        )

        return {
            "id": str(extraction_record.id),
            "status": "pending",
            "document_type": doc_type.value,
            "created_at": extraction_record.created_at.isoformat(),
        }

    except HTTPException:
        raise
    except ValidationError as e:
        logger.error(f"Validation error: {str(e)}")
        raise HTTPException(
            status_code=422,
            detail={
                "code": "VALIDATION_ERROR",
                "message": "Request validation failed",
                "errors": e.errors(),
            }
        )
    except Exception as e:
        logger.error(f"Unexpected error in create_extraction: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail={
                "code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred during extraction",
            }
        )


async def _process_extraction(extraction_id: str, file_path: str, document_type: DocumentType):
    """Background task to process extraction."""
    try:
        logger.info(f"Starting extraction processing: {extraction_id}")

        # Update status to processing
        ImprovedExtractionRepository.update_status(extraction_id, "processing")

        # Run extraction
        result = await extraction_service.extract(
            file_path,
            document_type,
            timeout_seconds=60.0
        )

        if result['status'] == 'completed':
            # Save result
            ImprovedExtractionRepository.update_result(extraction_id, result['data'])
            ImprovedExtractionRepository.update_status(extraction_id, "completed")
            logger.info(f"Extraction completed: {extraction_id}")
        else:
            # Save error
            error_msg = result.get('error', 'Unknown error')
            ImprovedExtractionRepository.update_error(extraction_id, error_msg)
            ImprovedExtractionRepository.update_status(extraction_id, "failed")
            logger.error(f"Extraction failed: {extraction_id} - {error_msg}")

    except Exception as e:
        logger.error(f"Error in background extraction task: {str(e)}", exc_info=True)
        ImprovedExtractionRepository.update_error(extraction_id, str(e))
        ImprovedExtractionRepository.update_status(extraction_id, "failed")


@router.get("/extractions")
async def list_extractions(
    skip: int = Query(0, ge=0, description="Number of results to skip"),
    limit: int = Query(10, ge=1, le=100, description="Max results per page"),
    document_type: Optional[DocumentType] = Query(None, description="Filter by document type"),
    status: Optional[str] = Query(None, description="Filter by status"),
):
    """
    List extractions with pagination.

    Pagination: Uses skip/limit pattern
    Filters: By document_type and status
    """

    try:
        logger.info(f"Listing extractions: skip={skip}, limit={limit}")

        if document_type:
            extractions, total = ImprovedExtractionRepository.list_paginated(
                skip=skip,
                limit=limit,
                document_type=document_type,
                status=status
            )
        else:
            extractions, total = ImprovedExtractionRepository.list_paginated(
                skip=skip,
                limit=limit,
                status=status
            )

        return {
            "items": [
                {
                    "id": str(e.id),
                    "status": e.status,
                    "document_type": e.document_type.value,
                    "created_at": e.created_at.isoformat(),
                    "updated_at": e.updated_at.isoformat(),
                }
                for e in extractions
            ],
            "total": total,
            "skip": skip,
            "limit": limit,
            "has_more": (skip + limit) < total,
        }

    except Exception as e:
        logger.error(f"Error listing extractions: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail={
                "code": "LIST_ERROR",
                "message": "Failed to list extractions",
            }
        )


@router.get("/extractions/{extraction_id}")
async def get_extraction(extraction_id: str):
    """Get extraction result by ID."""

    try:
        logger.info(f"Getting extraction: {extraction_id}")

        extraction = ImprovedExtractionRepository.get_by_id(extraction_id)

        if not extraction:
            logger.warning(f"Extraction not found: {extraction_id}")
            raise HTTPException(
                status_code=404,
                detail={
                    "code": "NOT_FOUND",
                    "message": f"Extraction {extraction_id} not found",
                }
            )

        response = {
            "id": str(extraction.id),
            "status": extraction.status,
            "document_type": extraction.document_type.value,
            "created_at": extraction.created_at.isoformat(),
            "updated_at": extraction.updated_at.isoformat(),
        }

        if extraction.status == "completed" and extraction.extraction_result:
            response["data"] = extraction.extraction_result

        if extraction.status == "failed" and extraction.error_message:
            response["error"] = extraction.error_message

        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting extraction: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail={
                "code": "RETRIEVE_ERROR",
                "message": "Failed to retrieve extraction",
            }
        )


@router.delete("/extractions/{extraction_id}")
async def delete_extraction(extraction_id: str):
    """Delete extraction by ID."""

    try:
        logger.info(f"Deleting extraction: {extraction_id}")

        extraction = ImprovedExtractionRepository.get_by_id(extraction_id)

        if not extraction:
            raise HTTPException(
                status_code=404,
                detail={
                    "code": "NOT_FOUND",
                    "message": f"Extraction {extraction_id} not found",
                }
            )

        ImprovedExtractionRepository.delete(extraction_id)
        logger.info(f"Extraction deleted: {extraction_id}")

        return {
            "id": extraction_id,
            "deleted": True,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting extraction: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail={
                "code": "DELETE_ERROR",
                "message": "Failed to delete extraction",
            }
        )


@router.get("/extractions/{extraction_id}/status")
async def get_extraction_status(extraction_id: str):
    """Get extraction status only (lightweight polling)."""

    try:
        extraction = ImprovedExtractionRepository.get_by_id(extraction_id)

        if not extraction:
            raise HTTPException(status_code=404)

        return {
            "id": extraction_id,
            "status": extraction.status,
            "updated_at": extraction.updated_at.isoformat(),
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting status: {str(e)}")
        raise HTTPException(status_code=500)


def _verify_file_magic_bytes(file_content: bytes, filename: str) -> bool:
    """
    Verify file type by magic bytes to prevent spoofing.
    """
    # PDF magic bytes: %PDF
    if filename.lower().endswith('.pdf'):
        return file_content.startswith(b'%PDF')

    # PNG magic bytes: 89 50 4E 47
    if filename.lower().endswith('.png'):
        return file_content.startswith(b'\x89PNG\r\n\x1a\n')

    # JPEG magic bytes: FF D8
    if filename.lower().endswith(('.jpg', '.jpeg')):
        return file_content.startswith(b'\xff\xd8')

    # If unknown extension, accept
    return True
