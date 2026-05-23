import asyncio
import re
from pathlib import Path
from typing import Optional
from app.core.logging import get_logger

logger = get_logger("text_parser")


class TextParser:
    """Text extraction and parsing service."""

    async def extract_from_pdf(self, file_path: str) -> str:
        """Extract text from PDF."""
        return await asyncio.to_thread(self._extract_pdf_sync, file_path)

    def _extract_pdf_sync(self, file_path: str) -> str:
        """Synchronous PDF extraction."""
        try:
            import fitz

            text = []
            pdf = fitz.open(file_path)

            for page in pdf:
                page_text = page.get_text()
                if page_text:
                    text.append(page_text)

            pdf.close()
            return "\n\n".join(text)

        except Exception as e:
            logger.error(f"PDF extraction error: {str(e)}")
            return ""

    async def extract_from_txt(self, file_path: str) -> str:
        """Extract text from TXT file."""
        return await asyncio.to_thread(self._extract_txt_sync, file_path)

    def _extract_txt_sync(self, file_path: str) -> str:
        """Synchronous TXT extraction."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            logger.error(f"TXT extraction error: {str(e)}")
            return ""

    def clean_text(self, text: str) -> str:
        """Clean extracted text."""
        try:
            # Remove extra whitespace
            text = re.sub(r'\s+', ' ', text)

            # Remove control characters
            text = ''.join(char for char in text if ord(char) >= 32 or char in '\n\t')

            # Remove URLs
            text = re.sub(r'http[s]?://\S+', '', text)

            # Normalize line breaks
            text = text.replace('\r\n', '\n').replace('\r', '\n')

            # Remove leading/trailing whitespace
            text = text.strip()

            return text

        except Exception as e:
            logger.error(f"Text cleaning error: {str(e)}")
            return text

    def evaluate_quality(self, text: str) -> int:
        """Evaluate extracted text quality (0-100)."""
        try:
            if not text or len(text.strip()) < 10:
                return 0

            # Length score
            length_score = min(100, len(text) // 10)

            # Word count score
            words = text.split()
            word_score = min(100, len(words) // 2)

            # Check for common document elements
            common_elements = 0
            patterns = {
                r'\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b': 10,  # Email
                r'\b\d{3}-?\d{3}-?\d{4}\b': 10,  # Phone
                r'\b(?:19|20)\d{2}\b': 5,  # Year
                r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b': 5,  # Month
            }

            for pattern, score in patterns.items():
                if re.search(pattern, text):
                    common_elements += score

            common_score = min(100, common_elements)

            # Calculate average
            quality_score = int((length_score + word_score + common_score) / 3)

            return max(0, min(100, quality_score))

        except Exception as e:
            logger.error(f"Quality evaluation error: {str(e)}")
            return 50
