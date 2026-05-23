import asyncio
from pathlib import Path
from typing import Optional
from app.core.logging import get_logger
from app.core.config import get_settings
from PIL import Image
import pytesseract

logger = get_logger("ocr_service")
settings = get_settings()


class OCRService:
    """OCR processing service."""

    async def process_file(self, file_path: str) -> str:
        """Process file with OCR."""
        return await asyncio.to_thread(self._process_file_sync, file_path)

    def _process_file_sync(self, file_path: str) -> str:
        """Synchronous OCR processing."""
        try:
            ext = Path(file_path).suffix.lower()

            # Handle images directly
            if ext in [".png", ".jpg", ".jpeg"]:
                image = Image.open(file_path)
                return self._extract_text_from_image(image)

            # Handle PDFs by converting to images first
            elif ext == ".pdf":
                return self._extract_from_pdf_with_ocr(file_path)

            return ""

        except Exception as e:
            logger.error(f"OCR processing error: {str(e)}")
            return ""

    def _extract_text_from_image(self, image: Image.Image) -> str:
        """Extract text from PIL image."""
        try:
            # Preprocess image for better OCR
            processed = self._preprocess_image(image)

            # Extract text with Tesseract
            text = pytesseract.image_to_string(
                processed,
                lang=settings.OCR_LANGUAGE,
                config="--psm 6"
            )

            return text.strip()

        except Exception as e:
            logger.error(f"Image OCR error: {str(e)}")
            return ""

    def _extract_from_pdf_with_ocr(self, pdf_path: str) -> str:
        """Extract text from PDF using OCR."""
        try:
            import fitz

            text = []
            pdf = fitz.open(pdf_path)

            for page_num, page in enumerate(pdf):
                try:
                    # Convert page to image
                    pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # 2x zoom for better OCR
                    image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

                    # Extract text
                    page_text = self._extract_text_from_image(image)
                    if page_text:
                        text.append(page_text)

                except Exception as e:
                    logger.warning(f"Error processing PDF page {page_num}: {str(e)}")

            pdf.close()
            return "\n\n".join(text)

        except Exception as e:
            logger.error(f"PDF OCR error: {str(e)}")
            return ""

    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        """Preprocess image for better OCR accuracy."""
        try:
            # Convert to grayscale
            if image.mode != 'L':
                image = image.convert('L')

            # Enhance contrast
            from PIL import ImageEnhance
            enhancer = ImageEnhance.Contrast(image)
            image = enhancer.enhance(2)

            # Resize if too small
            if image.width < 600:
                new_size = (image.width * 2, image.height * 2)
                image = image.resize(new_size, Image.Resampling.LANCZOS)

            return image

        except Exception as e:
            logger.warning(f"Image preprocessing error: {str(e)}")
            return image
