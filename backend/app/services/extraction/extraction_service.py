import asyncio
import time
from typing import Optional, Dict, Any
from app.core.logging import get_logger
from app.core.config import get_settings
from app.services.ocr.ocr_service import OCRService
from app.services.parsing.text_parser import TextParser
from app.services.llm.gemini_service import GeminiService
from app.services.llm.demo_extraction import DemoExtractionService
from app.services.validation.schema_validator import SchemaValidator
from app.services.confidence.confidence_scorer import ConfidenceScorer

logger = get_logger("extraction_service")
settings = get_settings()


class ExtractionService:
    """Main document extraction orchestration service."""

    def __init__(self):
        self.ocr_service = OCRService()
        self.text_parser = TextParser()
        self.llm_service = GeminiService()
        self.validator = SchemaValidator()
        self.confidence_scorer = ConfidenceScorer()
        self.demo_service = DemoExtractionService()

    async def extract(
        self,
        file_path: str,
        document_type: str
    ) -> Dict[str, Any]:
        """Extract structured data from document."""
        start_time = time.time()
        used_ocr = False

        try:
            logger.info(f"Starting extraction for {file_path} as {document_type}")

            # Step 1: Extract text
            extracted_text = await self.extract_text(file_path)

            if not extracted_text or len(extracted_text.strip()) < 10:
                logger.warning(f"Text extraction failed for {file_path}, attempting OCR")
                extracted_text = await self.ocr_service.process_file(file_path)
                used_ocr = True

            if not extracted_text:
                raise ValueError("Could not extract text from document")

            # Step 2: Evaluate extraction quality
            quality_score = self.text_parser.evaluate_quality(extracted_text)
            logger.info(f"Text quality score: {quality_score}")

            # Step 3: Clean text
            cleaned_text = self.text_parser.clean_text(extracted_text)

            # Step 4: Use demo mode or real extraction
            if settings.DEMO_MODE:
                logger.info("Using DEMO MODE for extraction")
                result = self.demo_service.extract(document_type)
                processing_time = int((time.time() - start_time) * 1000)
                result["processing_time_ms"] = processing_time
                return result

            # Step 5: Send to Gemini for structured extraction
            logger.info(f"Sending to Gemini for {document_type} extraction")
            gemini_response = await self.llm_service.extract_structured(
                text=cleaned_text,
                document_type=document_type
            )

            # Step 6: Validate and score results
            validation_result = self.validator.validate(
                data=gemini_response,
                document_type=document_type
            )

            # Step 7: Apply confidence scoring
            scored_result = self.confidence_scorer.score_extraction(
                data=validation_result,
                document_type=document_type,
                quality_score=quality_score
            )

            processing_time = int((time.time() - start_time) * 1000)

            return {
                "status": "success",
                "data": scored_result,
                "processing_time_ms": processing_time,
                "quality_score": quality_score,
                "used_ocr": used_ocr,
            }

        except Exception as e:
            logger.error(f"Extraction failed: {str(e)}", exc_info=True)
            processing_time = int((time.time() - start_time) * 1000)
            return {
                "status": "error",
                "error": str(e),
                "processing_time_ms": processing_time,
            }

    async def extract_text(self, file_path: str) -> str:
        """Extract text from file using appropriate method."""
        try:
            from pathlib import Path
            ext = Path(file_path).suffix.lower()

            if ext == ".pdf":
                return await self.text_parser.extract_from_pdf(file_path)
            elif ext == ".txt":
                return await self.text_parser.extract_from_txt(file_path)
            elif ext in [".png", ".jpg", ".jpeg"]:
                return await self.ocr_service.process_file(file_path)
            else:
                raise ValueError(f"Unsupported file type: {ext}")

        except Exception as e:
            logger.error(f"Text extraction error: {str(e)}")
            return ""

