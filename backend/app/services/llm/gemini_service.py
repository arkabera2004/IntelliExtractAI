import asyncio
import json
from typing import Dict, Any
from app.core.logging import get_logger
from app.core.config import get_settings
from app.prompts.extraction_prompts import get_extraction_prompt

logger = get_logger("gemini_service")
settings = get_settings()


class GeminiService:
    """Gemini AI extraction service with production-grade error handling."""

    # Use gemini-2.5-flash - the latest and most capable model
    PRIMARY_MODEL = "gemini-2.5-flash"

    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.model = settings.GEMINI_MODEL or self.PRIMARY_MODEL
        self.temperature = settings.GEMINI_TEMPERATURE
        self._validate_configuration()

    def _validate_configuration(self):
        """Validate that Gemini API is properly configured."""
        if not self.api_key or self.api_key == "your_gemini_api_key_here":
            logger.warning(
                "⚠️  GEMINI_API_KEY not configured. "
                "Set GEMINI_API_KEY environment variable with your API key from "
                "https://makersuite.google.com/app/apikey"
            )
        if not self.model:
            logger.warning("GEMINI_MODEL not configured, will use defaults")


    async def extract_structured(
        self,
        text: str,
        document_type: str
    ) -> Dict[str, Any]:
        """Extract structured data using Gemini API.

        Args:
            text: Extracted text from document
            document_type: Type of document (resume, invoice, medical_report)

        Returns:
            Dictionary with extracted fields and confidence scores

        Raises:
            ValueError: If API key not configured or response invalid
            Exception: If API call fails
        """
        if not self.api_key or self.api_key == "your_gemini_api_key_here":
            raise ValueError(
                "GEMINI_API_KEY not configured. Please set it in environment variables. "
                "Get your key from: https://makersuite.google.com/app/apikey"
            )

        return await asyncio.to_thread(
            self._extract_sync,
            text,
            document_type
        )

    def _extract_sync(
        self,
        text: str,
        document_type: str
    ) -> Dict[str, Any]:
        """Synchronous extraction with Gemini API using gemini-2.5-flash."""
        try:
            import google.generativeai as genai

            # Configure API
            genai.configure(api_key=self.api_key)

            logger.info(f"Using model: {self.model}")
            model = genai.GenerativeModel(self.model)

            # Get extraction prompt
            prompt = get_extraction_prompt(document_type, text)

            # Call Gemini API
            logger.info(f"Calling Gemini API for {document_type} extraction...")
            response = model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=self.temperature,
                    max_output_tokens=4096,
                ),
                safety_settings=[
                    {
                        "category": genai.types.HarmCategory.HARM_CATEGORY_HARASSMENT,
                        "threshold": genai.types.HarmBlockThreshold.BLOCK_NONE,
                    },
                    {
                        "category": genai.types.HarmCategory.HARM_CATEGORY_HATE_SPEECH,
                        "threshold": genai.types.HarmBlockThreshold.BLOCK_NONE,
                    },
                ],
            )

            logger.info(f"✅ Successfully extracted using {self.model}")

            # Validate response
            if not response or not hasattr(response, 'text'):
                raise ValueError("Invalid response from Gemini API")

            response_text = response.text

            if not response_text or len(response_text.strip()) == 0:
                logger.error("Empty response from Gemini API")
                raise ValueError("Empty response from Gemini API")

            # Extract JSON from response
            json_str = self._extract_json_from_response(response_text)

            if not json_str:
                logger.error(f"No JSON found in Gemini response: {response_text[:200]}")
                raise ValueError("Failed to extract JSON from API response")

            # Parse JSON with repair
            result = self._parse_json_with_repair(json_str)

            logger.debug(f"Successfully extracted {len(result)} fields from document")
            return result

        except ImportError:
            logger.error("google-generativeai package not installed")
            raise ValueError("Google Generative AI library not installed. Install with: pip install google-generativeai")
        except ValueError:
            raise  # Re-raise ValueError as-is
        except Exception as e:
            logger.error(f"❌ Gemini API error: {str(e)}", exc_info=True)
            raise

    def _extract_json_from_response(self, response: str) -> str:
        """Extract JSON object from LLM response.

        Handles responses that may contain JSON within text.
        """
        try:
            response = response.strip()

            # Look for opening brace
            start = response.find('{')
            if start == -1:
                logger.warning("No opening brace found in response")
                return ""

            # Find matching closing brace
            depth = 0
            for i in range(start, len(response)):
                if response[i] == '{':
                    depth += 1
                elif response[i] == '}':
                    depth -= 1
                    if depth == 0:
                        json_str = response[start:i+1]
                        logger.debug(f"Extracted JSON of {len(json_str)} characters")
                        return json_str

            logger.warning("No matching closing brace found")
            return ""

        except Exception as e:
            logger.error(f"Error extracting JSON from response: {str(e)}")
            return ""

    def _parse_json_with_repair(self, json_str: str) -> Dict[str, Any]:
        """Parse JSON with automatic repair for malformed responses.

        Uses json-repair library to fix common JSON issues.
        """
        try:
            # First try standard JSON parsing
            result = json.loads(json_str)
            logger.debug("Successfully parsed JSON without repair")
            return result

        except json.JSONDecodeError as e:
            logger.debug(f"Standard JSON parsing failed: {str(e)}")
            try:
                # Try json-repair for malformed JSON
                from json_repair import repair_json
                repaired = repair_json(json_str)
                result = json.loads(repaired)
                logger.info("Successfully repaired malformed JSON")
                return result

            except Exception as repair_error:
                logger.error(f"JSON repair failed: {str(repair_error)}")
                # Return minimal valid response
                logger.warning("Returning empty object due to JSON parsing failure")
                return {}
