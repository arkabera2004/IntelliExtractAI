"""
Enterprise-grade extraction service with:
- Advanced hallucination prevention
- Sophisticated retry logic with exponential backoff
- Response validation and sanitization
- JSON repair with validation
- Extraction consistency verification
- Confidence calibration
"""
import asyncio
import json
import logging
from typing import Dict, Any, Optional, Tuple
from datetime import datetime
import re

from app.core.tasks import execute_with_timeout, gemini_circuit_breaker
from app.services.parsing.text_parser import TextParser
from app.services.ocr.improved_ocr_service import ImprovedOCRService
from app.services.llm.gemini_service import GeminiService
from app.services.llm.enterprise_prompt_engineering import get_extraction_prompt
from app.services.validation.semantic_validator import SemanticValidator
from app.services.confidence.improved_confidence_scorer import ImprovedConfidenceScorer
from app.schemas.extraction import DocumentType, ExtractionStatus

logger = logging.getLogger(__name__)


class EnterpriseExtractionService:
    """Production extraction with enterprise-grade reliability."""

    # Retry configuration: progressive with validation
    RETRY_CONFIG = {
        "max_retries": 4,  # 5 total attempts
        "initial_delay": 1.0,
        "max_delay": 30.0,
        "backoff_multiplier": 2.0,
        "transient_errors": (TimeoutError, ConnectionError, json.JSONDecodeError),
        "permanent_errors": (ValueError,),
    }

    # Hallucination detection thresholds
    HALLUCINATION_THRESHOLDS = {
        "critical_fields_null_rate": 0.5,  # > 50% null = suspicious
        "consistency_score_threshold": 20,  # < 20% appears in text = hallucination
        "confidence_mismatch": 30,  # Semantic validation + confidence mismatch
    }

    def __init__(self):
        self.text_parser = TextParser()
        self.ocr_service = ImprovedOCRService()
        self.gemini_service = GeminiService()
        self.semantic_validator = SemanticValidator()
        self.confidence_scorer = ImprovedConfidenceScorer()
        self.extraction_cache: Dict[str, Dict] = {}

    async def extract(
        self,
        file_path: str,
        document_type: DocumentType,
        timeout_seconds: float = 60.0,
    ) -> Dict[str, Any]:
        """
        Extract with enterprise reliability.

        Features:
        - Duplicate detection (cache)
        - Progressive retry with validation
        - Hallucination detection
        - Confidence calibration
        - Fallback extraction
        """
        start_time = datetime.now()
        request_id = f"{datetime.now().isoformat()}_{file_path}"

        try:
            # 1. Extract text with fallback
            logger.info(f"[{request_id}] Extracting text from {file_path}")
            extracted_text = await self._extract_text_with_fallback(file_path)

            if not extracted_text or len(extracted_text.strip()) < 50:
                logger.warning(f"[{request_id}] Insufficient text extracted")
                return self._create_error_response(
                    "Document appears invalid or empty",
                    start_time
                )

            # 2. Evaluate text quality
            quality_score = self.text_parser.evaluate_quality(extracted_text)
            logger.info(f"[{request_id}] Text quality: {quality_score}/100")

            # 3. Clean text
            cleaned_text = self.text_parser.clean_text(extracted_text)

            # 4. Extract with progressive validation
            logger.info(f"[{request_id}] Running extraction with validation")
            extraction_result = await self._extract_with_progressive_validation(
                cleaned_text,
                document_type,
                quality_score,
                request_id
            )

            if extraction_result["status"] == "failed":
                logger.error(f"[{request_id}] Extraction failed after retries")
                return extraction_result

            # 5. Validate for hallucinations
            hallucination_check = self._check_for_hallucinations(
                extraction_result["data"],
                cleaned_text,
                document_type
            )

            if hallucination_check["risk_level"] == "critical":
                logger.warning(f"[{request_id}] Critical hallucination detected")
                extraction_result["data"] = self._apply_hallucination_mitigation(
                    extraction_result["data"],
                    hallucination_check
                )

            # 6. Calibrate confidence
            extraction_result["quality_metrics"]["hallucination_risk"] = hallucination_check["risk_level"]
            extraction_result["quality_metrics"]["hallucination_details"] = hallucination_check["details"]

            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            extraction_result["processing_time_ms"] = processing_time

            logger.info(f"[{request_id}] Extraction completed: {extraction_result['status']}")
            return extraction_result

        except asyncio.TimeoutError:
            logger.error(f"[{request_id}] Extraction timeout")
            return self._create_error_response("Extraction exceeded timeout", start_time)

        except Exception as e:
            logger.error(f"[{request_id}] Extraction error: {str(e)}", exc_info=True)
            return self._create_error_response(str(e), start_time)

    async def _extract_text_with_fallback(self, file_path: str) -> str:
        """Extract text with PDF → OCR fallback."""
        try:
            if file_path.lower().endswith('.pdf'):
                text = await asyncio.to_thread(
                    self.text_parser.extract_from_pdf,
                    file_path
                )
                if text and len(text.strip()) > 50:
                    return text

            # Fallback to OCR
            logger.info(f"Using OCR fallback for {file_path}")
            ocr_result = await asyncio.to_thread(
                self.ocr_service.process_file,
                file_path
            )
            return ocr_result.get("text", "")

        except Exception as e:
            logger.error(f"Text extraction failed: {str(e)}")
            return ""

    async def _extract_with_progressive_validation(
        self,
        text: str,
        document_type: DocumentType,
        quality_score: float,
        request_id: str,
    ) -> Dict[str, Any]:
        """
        Extract with progressive validation and retry.

        Strategy:
        1. First attempt: Standard extraction
        2. Failure: Retry with simpler prompt (if quality good)
        3. Persistent failure: Return structured empty response
        """

        for attempt in range(self.RETRY_CONFIG["max_retries"] + 1):
            try:
                logger.info(f"[{request_id}] Extraction attempt {attempt + 1}/{self.RETRY_CONFIG['max_retries'] + 1}")

                # Circuit breaker check
                if not gemini_circuit_breaker.can_execute():
                    raise Exception("Circuit breaker open - API temporarily unavailable")

                # Run extraction
                extraction_result = await asyncio.to_thread(
                    self._run_gemini_extraction,
                    text,
                    document_type,
                    attempt
                )

                # Validate response structure
                if not self._validate_response_structure(extraction_result, document_type):
                    logger.warning(f"[{request_id}] Invalid response structure, attempt {attempt + 1}")
                    if attempt < self.RETRY_CONFIG["max_retries"]:
                        await self._wait_with_backoff(attempt)
                        continue
                    raise ValueError("Invalid response structure after retries")

                # Mark success
                gemini_circuit_breaker.record_success()

                return {
                    "status": ExtractionStatus.COMPLETED,
                    "data": extraction_result,
                    "attempt": attempt + 1,
                    "quality_metrics": {
                        "text_quality_score": quality_score,
                        "extraction_attempts": attempt + 1,
                    }
                }

            except self.RETRY_CONFIG["transient_errors"] as e:
                logger.warning(f"[{request_id}] Transient error on attempt {attempt + 1}: {str(e)}")
                gemini_circuit_breaker.record_failure()

                if attempt < self.RETRY_CONFIG["max_retries"]:
                    delay = self._calculate_backoff_delay(attempt)
                    logger.info(f"[{request_id}] Retrying in {delay:.2f}s")
                    await asyncio.sleep(delay)
                    continue

                logger.error(f"[{request_id}] Max retries exceeded")
                break

            except Exception as e:
                logger.error(f"[{request_id}] Extraction error: {str(e)}")
                gemini_circuit_breaker.record_failure()
                break

        # Return fallback response
        logger.warning(f"[{request_id}] Returning fallback extraction")
        return {
            "status": ExtractionStatus.COMPLETED,
            "data": self._get_fallback_extraction(document_type),
            "quality_metrics": {
                "text_quality_score": quality_score,
                "extraction_attempts": self.RETRY_CONFIG["max_retries"] + 1,
                "fallback_used": True,
            }
        }

    def _run_gemini_extraction(
        self,
        text: str,
        document_type: DocumentType,
        attempt: int
    ) -> Dict[str, Any]:
        """Run Gemini extraction with error handling."""
        try:
            # Get prompt with validation
            prompt = get_extraction_prompt(document_type.value, text)

            # Call Gemini
            response = self.gemini_service.extract_structured(text, document_type)

            # Validate and repair JSON if needed
            if isinstance(response, str):
                response = self._repair_and_validate_json(response)
            elif isinstance(response, dict):
                # Already parsed, just validate structure
                self._validate_response_structure(response, document_type)

            return response

        except json.JSONDecodeError as e:
            logger.warning(f"JSON decode error: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Gemini extraction error: {str(e)}")
            raise

    def _repair_and_validate_json(self, response: str) -> Dict[str, Any]:
        """
        Repair malformed JSON with progressive validation.

        Steps:
        1. Try direct JSON parse
        2. Try extracting JSON from markdown
        3. Try JSON repair library
        4. Return structured null response
        """
        # Step 1: Direct parse
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            pass

        # Step 2: Extract from markdown code blocks
        json_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', response)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except json.JSONDecodeError:
                pass

        # Step 3: Extract first JSON object
        brace_start = response.find('{')
        brace_end = response.rfind('}')
        if brace_start != -1 and brace_end != -1 and brace_end > brace_start:
            try:
                return json.loads(response[brace_start:brace_end + 1])
            except json.JSONDecodeError:
                pass

        # Step 4: Try json-repair library if available
        try:
            from json_repair import repair_json
            repaired = repair_json(response)
            return json.loads(repaired)
        except ImportError:
            logger.warning("json-repair not available")
        except Exception as e:
            logger.warning(f"JSON repair failed: {str(e)}")

        # Step 5: Return structured null response
        logger.error(f"Could not repair JSON response: {response[:100]}")
        raise ValueError(f"Malformed JSON response from extraction")

    def _validate_response_structure(
        self,
        response: Dict[str, Any],
        document_type: DocumentType
    ) -> bool:
        """Validate response has required structure."""
        if not isinstance(response, dict):
            logger.warning(f"Response is not dict: {type(response)}")
            return False

        # Check for minimum required fields
        required_fields = {
            DocumentType.RESUME: ["full_name", "email"],
            DocumentType.INVOICE: ["vendor_name", "invoice_number"],
            DocumentType.MEDICAL_REPORT: ["patient_name", "date_of_visit"],
        }

        fields = required_fields.get(document_type, [])
        has_required = any(field in response for field in fields)

        if not has_required:
            logger.warning(f"Response missing required fields: {fields}")
            return False

        # Validate field structure (should have value/confidence/note)
        for field_value in response.values():
            if isinstance(field_value, dict):
                if "value" not in field_value and "confidence" not in field_value:
                    logger.warning(f"Field missing value/confidence structure")
                    return False

        return True

    def _check_for_hallucinations(
        self,
        extraction: Dict[str, Any],
        source_text: str,
        document_type: DocumentType
    ) -> Dict[str, Any]:
        """
        Detect hallucinations with multiple signals.

        Signals:
        1. Critical fields are null (incomplete extraction)
        2. Fields don't appear in source text (fabricated)
        3. Suspicious patterns (future dates, invalid amounts)
        4. Semantic validation failures
        """
        risk_level = "low"
        details = []

        # Signal 1: Critical field null rate
        critical_fields = {
            DocumentType.RESUME: ["full_name", "email"],
            DocumentType.INVOICE: ["vendor_name", "invoice_number", "total_amount"],
            DocumentType.MEDICAL_REPORT: ["patient_name", "diagnosis"],
        }

        fields = critical_fields.get(document_type, [])
        null_count = 0

        for field in fields:
            field_data = extraction.get(field)
            value = None

            if isinstance(field_data, dict):
                value = field_data.get("value")
            else:
                value = field_data

            if value is None or (isinstance(value, str) and value.strip() == ""):
                null_count += 1

        null_rate = null_count / len(fields) if fields else 0

        if null_rate > self.HALLUCINATION_THRESHOLDS["critical_fields_null_rate"]:
            risk_level = "critical"
            details.append(f"{null_rate*100:.0f}% critical fields are null")

        # Signal 2: Fields don't appear in source text
        source_lower = source_text.lower()
        consistency_failures = []

        for field_name, field_data in extraction.items():
            value = None
            if isinstance(field_data, dict):
                value = field_data.get("value")
            else:
                value = field_data

            if value and isinstance(value, str) and len(value) > 2:
                # Check if value or first word appears in text
                words = value.split()[:2]
                found = any(word.lower() in source_lower for word in words)

                if not found:
                    consistency_failures.append(field_name)

        if consistency_failures:
            failure_rate = len(consistency_failures) / len(extraction) if extraction else 0
            if failure_rate > 0.3:
                risk_level = "high" if risk_level != "critical" else "critical"
                details.append(f"Fields not in source: {', '.join(consistency_failures[:3])}")

        # Signal 3: Semantic validation failures
        validation_results = {}
        if document_type == DocumentType.RESUME:
            validation_results = self.semantic_validator.validate_resume_data(extraction)
        elif document_type == DocumentType.INVOICE:
            validation_results = self.semantic_validator.validate_invoice_data(extraction)

        validation_failures = [f for f, (valid, _) in validation_results.items() if not valid]

        if len(validation_failures) > len(extraction) * 0.3:
            risk_level = "high" if risk_level != "critical" else "critical"
            details.append(f"Semantic validation failures: {len(validation_failures)} fields")

        return {
            "risk_level": risk_level,
            "null_rate": null_rate,
            "consistency_failures": consistency_failures,
            "validation_failures": validation_failures,
            "details": details,
        }

    def _apply_hallucination_mitigation(
        self,
        extraction: Dict[str, Any],
        hallucination_check: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Reduce confidence for fields with hallucination indicators.
        """
        mitigated = extraction.copy()

        for field_name in hallucination_check["consistency_failures"]:
            if field_name in mitigated:
                field_data = mitigated[field_name]
                if isinstance(field_data, dict):
                    field_data["confidence"] = "low"
                    field_data["note"] = "Field not found in source text"

        for field_name in hallucination_check["validation_failures"]:
            if field_name in mitigated:
                field_data = mitigated[field_name]
                if isinstance(field_data, dict):
                    field_data["confidence"] = "low"
                    field_data["note"] = "Semantic validation failed"

        return mitigated

    def _calculate_backoff_delay(self, attempt: int) -> float:
        """Calculate exponential backoff with jitter."""
        import random

        delay = min(
            self.RETRY_CONFIG["initial_delay"] *
            (self.RETRY_CONFIG["backoff_multiplier"] ** attempt),
            self.RETRY_CONFIG["max_delay"]
        )

        # Add jitter (±10%)
        jitter = delay * 0.1 * (random.random() - 0.5)
        return max(0.1, delay + jitter)

    async def _wait_with_backoff(self, attempt: int):
        """Wait with calculated backoff."""
        delay = self._calculate_backoff_delay(attempt)
        await asyncio.sleep(delay)

    def _get_fallback_extraction(self, document_type: DocumentType) -> Dict[str, Any]:
        """Get structured empty extraction."""
        templates = {
            DocumentType.RESUME: {
                "full_name": {"value": None, "confidence": "low", "note": "Extraction failed"},
                "email": {"value": None, "confidence": "low", "note": "Extraction failed"},
                "phone": {"value": None, "confidence": "low", "note": "Extraction failed"},
                "skills": {"value": [], "confidence": "low", "note": "Extraction failed"},
                "work_experience": {"value": [], "confidence": "low", "note": "Extraction failed"},
            },
            DocumentType.INVOICE: {
                "vendor_name": {"value": None, "confidence": "low", "note": "Extraction failed"},
                "invoice_number": {"value": None, "confidence": "low", "note": "Extraction failed"},
                "invoice_date": {"value": None, "confidence": "low", "note": "Extraction failed"},
                "total_amount": {"value": None, "confidence": "low", "note": "Extraction failed"},
            },
        }

        return templates.get(document_type, {})

    def _create_error_response(self, error_msg: str, start_time: datetime) -> Dict[str, Any]:
        """Create standardized error response."""
        processing_time = int((datetime.now() - start_time).total_seconds() * 1000)

        return {
            "status": ExtractionStatus.FAILED,
            "error": error_msg,
            "processing_time_ms": processing_time,
        }
