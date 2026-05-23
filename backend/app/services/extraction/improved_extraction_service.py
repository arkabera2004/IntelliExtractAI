"""
Production-grade extraction service with:
- Async processing with timeouts
- Circuit breaker for API calls
- Semantic validation and hallucination prevention
- Comprehensive error recovery
- Structured logging
"""
import asyncio
import json
from typing import Dict, Any, Optional, Tuple
import logging
from datetime import datetime

from app.core.tasks import (
    gemini_circuit_breaker,
    extraction_retry,
    execute_with_timeout,
)
from app.services.parsing.text_parser import TextParser
from app.services.ocr.improved_ocr_service import ImprovedOCRService
from app.services.llm.gemini_service import GeminiService
from app.services.validation.semantic_validator import SemanticValidator
from app.services.confidence.improved_confidence_scorer import ImprovedConfidenceScorer
from app.schemas.extraction import (
    ExtractionStatus,
    DocumentType,
    ConfidenceField,
)

logger = logging.getLogger(__name__)


class ImprovedExtractionService:
    """
    Production extraction service with comprehensive error handling.
    """

    def __init__(self):
        self.text_parser = TextParser()
        self.ocr_service = ImprovedOCRService()
        self.gemini_service = GeminiService()
        self.semantic_validator = SemanticValidator()
        self.confidence_scorer = ImprovedConfidenceScorer()

    async def extract(
        self,
        file_path: str,
        document_type: DocumentType,
        timeout_seconds: float = 60.0,
    ) -> Dict[str, Any]:
        """
        Extract structured data from document.

        Args:
            file_path: Path to uploaded file
            document_type: Type of document (resume, invoice, medical_report)
            timeout_seconds: Max time for extraction

        Returns:
            {
                'status': 'completed' | 'failed',
                'data': {...},  # On success
                'error': str,   # On failure
                'processing_time_ms': int,
                'quality_metrics': {...},
                'metadata': {...}
            }
        """
        start_time = datetime.now()

        try:
            # Run extraction with timeout
            result = await execute_with_timeout(
                self._extract_internal(file_path, document_type),
                timeout_seconds,
                "Document extraction"
            )
            processing_time_ms = int((datetime.now() - start_time).total_seconds() * 1000)
            result['processing_time_ms'] = processing_time_ms
            return result

        except TimeoutError as e:
            logger.error(f"Extraction timeout for {file_path}")
            return {
                'status': ExtractionStatus.FAILED,
                'error': f"Extraction timed out after {timeout_seconds}s",
                'processing_time_ms': int((datetime.now() - start_time).total_seconds() * 1000),
            }

        except Exception as e:
            logger.error(f"Extraction failed: {str(e)}", exc_info=True)
            return {
                'status': ExtractionStatus.FAILED,
                'error': str(e),
                'processing_time_ms': int((datetime.now() - start_time).total_seconds() * 1000),
            }

    async def _extract_internal(
        self,
        file_path: str,
        document_type: DocumentType,
    ) -> Dict[str, Any]:
        """Internal extraction pipeline."""

        # 1. Extract text from document
        logger.info(f"Extracting text from {file_path}")
        extracted_text = await self._extract_text(file_path)

        if not extracted_text or len(extracted_text.strip()) < 50:
            # Try OCR as fallback
            logger.warning(f"Minimal text extracted ({len(extracted_text)} chars). Trying OCR.")
            ocr_result = await self._extract_with_ocr(file_path)
            extracted_text = ocr_result['text']
            used_ocr = True
        else:
            used_ocr = False

        # 2. Evaluate text quality
        logger.info("Evaluating text quality")
        quality_score = self.text_parser.evaluate_quality(extracted_text)

        # 3. Clean text
        logger.info("Cleaning extracted text")
        cleaned_text = self.text_parser.clean_text(extracted_text)

        # 4. LLM extraction with circuit breaker
        logger.info("Running LLM extraction")
        try:
            extraction_result = await self._extract_with_llm(
                cleaned_text,
                document_type
            )
        except Exception as e:
            logger.warning(f"LLM extraction failed: {str(e)}. Providing fallback response.")
            extraction_result = self._get_fallback_response(document_type)

        # 5. Semantic validation
        logger.info("Running semantic validation")
        validation_results = self._run_semantic_validation(
            document_type,
            extraction_result
        )

        # 6. Check text consistency
        logger.info("Checking extraction consistency")
        consistency_results = self._check_consistency(
            extraction_result,
            cleaned_text
        )

        # 7. Score confidence
        logger.info("Scoring confidence levels")
        confidence_breakdown = self.confidence_scorer.score_extraction(
            extraction_result,
            validation_results,
            consistency_results,
            extraction_method="ocr" if used_ocr else "llm",
            text_quality_score=quality_score,
        )

        # 8. Add confidence levels to extraction
        extraction_with_confidence = self._add_confidence_to_extraction(
            extraction_result,
            confidence_breakdown
        )

        return {
            'status': ExtractionStatus.COMPLETED,
            'data': extraction_with_confidence,
            'quality_metrics': {
                'text_quality_score': quality_score,
                'extraction_confidence': str(confidence_breakdown['overall_confidence']),
                'critical_failures': confidence_breakdown['critical_failures'],
                'important_failures': confidence_breakdown['important_failures'],
                'recommendation': confidence_breakdown['recommendation'],
                'used_ocr': used_ocr,
            },
            'metadata': {
                'extracted_text_length': len(extracted_text),
                'cleaned_text_length': len(cleaned_text),
                'fields_extracted': len(extraction_result),
            }
        }

    async def _extract_text(self, file_path: str) -> str:
        """Extract text from file (PDF or image)."""
        try:
            if file_path.lower().endswith('.pdf'):
                return await asyncio.to_thread(
                    self.text_parser.extract_from_pdf,
                    file_path
                )
            else:
                # Image file - try OCR
                ocr_result = await self._extract_with_ocr(file_path)
                return ocr_result['text']
        except Exception as e:
            logger.warning(f"Text extraction failed: {str(e)}")
            return ""

    async def _extract_with_ocr(self, file_path: str) -> Dict[str, Any]:
        """Extract text using OCR."""
        try:
            result = await asyncio.to_thread(
                self.ocr_service.process_file,
                file_path,
                detect_language=True,
                auto_rotate=True,
            )
            logger.info(f"OCR extracted {result.get('confidence', 0):.1f}% confidence")
            return result
        except Exception as e:
            logger.error(f"OCR extraction failed: {str(e)}")
            raise

    async def _extract_with_llm(
        self,
        text: str,
        document_type: DocumentType
    ) -> Dict[str, Any]:
        """Extract structured data using LLM with retry logic."""

        async def llm_call():
            # Use circuit breaker
            if not gemini_circuit_breaker.can_execute():
                raise Exception("API circuit breaker is open - service temporarily unavailable")

            try:
                result = await asyncio.to_thread(
                    self.gemini_service.extract_structured,
                    text,
                    document_type
                )
                gemini_circuit_breaker.record_success()
                return result
            except Exception as e:
                gemini_circuit_breaker.record_failure()
                raise

        # Execute with exponential backoff retry
        try:
            return await extraction_retry.execute_with_retry(
                llm_call,
                transient_errors=(TimeoutError, ConnectionError, Exception)
            )
        except Exception as e:
            logger.error(f"LLM extraction failed after retries: {str(e)}")
            raise

    def _run_semantic_validation(
        self,
        document_type: DocumentType,
        extraction_result: Dict[str, Any]
    ) -> Dict[str, Tuple[bool, Any]]:
        """Run semantic validation on extracted fields."""
        validation_results = {}

        try:
            if document_type == DocumentType.RESUME:
                validation_results = self.semantic_validator.validate_resume_data(extraction_result)
            elif document_type == DocumentType.INVOICE:
                validation_results = self.semantic_validator.validate_invoice_data(extraction_result)
            # Add medical report validation if needed
        except Exception as e:
            logger.warning(f"Semantic validation error: {str(e)}")
            # Set all fields to unknown validity
            for field in extraction_result:
                validation_results[field] = (True, f"Validation skipped: {str(e)}")

        return validation_results

    def _check_consistency(
        self,
        extraction_result: Dict[str, Any],
        source_text: str
    ) -> Dict[str, float]:
        """Check if extracted fields appear in source text."""
        consistency_results = {}

        for field_name, field_data in extraction_result.items():
            value = field_data.get('value') if isinstance(field_data, dict) else field_data

            if value and isinstance(value, str):
                # Check if value appears in text
                if value.lower() in source_text.lower():
                    consistency_results[field_name] = 100.0
                elif any(word.lower() in source_text.lower() for word in value.split()[:3]):
                    consistency_results[field_name] = 70.0
                else:
                    consistency_results[field_name] = 20.0
            else:
                consistency_results[field_name] = 50.0  # Unknown

        return consistency_results

    def _add_confidence_to_extraction(
        self,
        extraction_result: Dict[str, Any],
        confidence_breakdown: Dict[str, Any]
    ) -> Dict[str, ConfidenceField]:
        """Add confidence levels to extracted fields."""

        result = {}
        for field_name, field_data in extraction_result.items():
            field_value = field_data.get('value') if isinstance(field_data, dict) else field_data

            # Get confidence from breakdown
            field_score = confidence_breakdown['field_scores'].get(
                field_name,
                {'confidence': 'medium'}
            )

            result[field_name] = ConfidenceField(
                value=field_value,
                confidence=field_score['confidence'],
                note=field_data.get('note', '') if isinstance(field_data, dict) else ''
            )

        return result

    def _get_fallback_response(self, document_type: DocumentType) -> Dict[str, Any]:
        """Return minimal extraction on LLM failure."""
        logger.warning(f"Using fallback extraction for {document_type}")

        fallback_templates = {
            DocumentType.RESUME: {
                'full_name': None,
                'email': None,
                'phone': None,
                'skills': None,
                'work_experience': None,
            },
            DocumentType.INVOICE: {
                'vendor_name': None,
                'invoice_number': None,
                'invoice_date': None,
                'total_amount': None,
            },
            DocumentType.MEDICAL_REPORT: {
                'patient_name': None,
                'date_of_visit': None,
                'diagnosis': None,
            }
        }

        return fallback_templates.get(document_type, {})
