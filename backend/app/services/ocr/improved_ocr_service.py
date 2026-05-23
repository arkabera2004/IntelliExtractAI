"""
Production-grade OCR service with advanced preprocessing.
Handles skewed documents, language detection, and multi-page PDFs.
"""
import cv2
import numpy as np
import pytesseract
from PIL import Image
from typing import Optional, Dict, Any
import logging
import io

logger = logging.getLogger(__name__)


class ImprovedOCRService:
    """Enhanced OCR with preprocessing for real-world documents."""

    # Tesseract PSM modes (page segmentation mode)
    PSM_MODES = {
        'auto': 3,           # Auto detect
        'single_column': 4,  # Single column of text
        'single_block': 6,   # Uniform block of text
        'single_line': 8,    # Single line
        'raw_line': 11,      # Sparse text
        'document': 13,      # Raw text (default)
    }

    def __init__(self, tesseract_cmd: Optional[str] = None):
        """Initialize OCR service."""
        if tesseract_cmd:
            pytesseract.pytesseract.pytesseract_cmd = tesseract_cmd

    def process_file(
        self,
        file_path: str,
        detect_language: bool = True,
        auto_rotate: bool = True,
        quality_estimate: bool = True,
    ) -> Dict[str, Any]:
        """
        Process document file with OCR.

        Returns:
            {
                'text': extracted_text,
                'confidence': overall_confidence_score (0-100),
                'language': detected_language,
                'pages_processed': num_pages,
                'quality': quality_estimate,
                'metadata': additional_metadata
            }
        """

        extracted_text = ""
        page_results = []

        if file_path.lower().endswith('.pdf'):
            text, results = self._process_pdf(file_path, auto_rotate, quality_estimate)
            extracted_text = text
            page_results = results
        else:
            # Single image file
            image = Image.open(file_path)
            text, result = self._process_image(image, auto_rotate, quality_estimate)
            extracted_text = text
            page_results = [result]

        # Detect language if requested
        detected_language = None
        if detect_language and extracted_text:
            detected_language = self._detect_language(extracted_text)

        # Calculate overall confidence
        overall_confidence = np.mean([r['confidence'] for r in page_results]) if page_results else 0

        return {
            'text': extracted_text,
            'confidence': float(overall_confidence),
            'language': detected_language,
            'pages_processed': len(page_results),
            'quality': quality_estimate,
            'metadata': {
                'page_results': page_results,
                'total_words': len(extracted_text.split()),
            }
        }

    def _process_pdf(
        self,
        file_path: str,
        auto_rotate: bool,
        quality_estimate: bool,
    ) -> tuple:
        """Process PDF file with page-by-page OCR."""
        try:
            import fitz  # PyMuPDF
        except ImportError:
            logger.warning("PyMuPDF not available, falling back to PDF processing")
            # Fallback: read first page only
            return self._process_pdf_fallback(file_path), []

        doc = fitz.open(file_path)
        all_text = []
        page_results = []

        for page_num, page in enumerate(doc):
            try:
                # Render page to image
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # 2x zoom for better OCR
                image_data = pix.tobytes("ppm")
                image = Image.open(io.BytesIO(image_data))

                text, result = self._process_image(image, auto_rotate, quality_estimate)
                all_text.append(text)
                result['page_number'] = page_num + 1
                page_results.append(result)

                logger.debug(f"Processed PDF page {page_num + 1}: {len(text)} chars, confidence {result['confidence']:.1f}%")

            except Exception as e:
                logger.error(f"Error processing PDF page {page_num + 1}: {str(e)}")
                page_results.append({
                    'page_number': page_num + 1,
                    'error': str(e),
                    'confidence': 0
                })

        doc.close()
        combined_text = "\n\n".join(all_text)
        return combined_text, page_results

    def _process_pdf_fallback(self, file_path: str) -> str:
        """Fallback PDF processing without PyMuPDF."""
        try:
            import pdfplumber
            with pdfplumber.open(file_path) as pdf:
                text = ""
                for page in pdf.pages:
                    text += page.extract_text() or ""
                    text += "\n\n"
                return text
        except ImportError:
            logger.warning("No PDF library available")
            return ""

    def _process_image(
        self,
        image: Image.Image,
        auto_rotate: bool,
        quality_estimate: bool,
    ) -> tuple:
        """Process single image with preprocessing and OCR."""

        # Convert PIL to numpy array for OpenCV processing
        cv_image = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)

        # 1. Auto-rotate if needed
        if auto_rotate:
            cv_image, rotation_angle = self._auto_rotate_image(cv_image)
        else:
            rotation_angle = 0

        # 2. Preprocessing pipeline
        processed_image = self._preprocess_image(cv_image)

        # 3. Run OCR
        text = pytesseract.image_to_string(
            processed_image,
            lang='eng+fra+deu+spa',  # Multi-language support
            config='--psm 3 --oem 3'  # Auto PSM + LSTM model
        )

        # 4. Get confidence data
        config_dict = pytesseract.image_to_data(processed_image, output_type=pytesseract.Output.DICT)
        confidences = [int(conf) for conf in config_dict['conf'] if int(conf) > 0]
        avg_confidence = np.mean(confidences) if confidences else 0

        result = {
            'confidence': float(avg_confidence),
            'rotation_applied': rotation_angle,
            'preprocessing': 'applied',
            'word_count': len(text.split()),
        }

        if quality_estimate:
            result['quality_issues'] = self._estimate_quality_issues(text, avg_confidence)

        return text, result

    def _preprocess_image(self, cv_image: np.ndarray) -> Image.Image:
        """
        Apply preprocessing pipeline to improve OCR accuracy.

        Steps:
        1. Convert to grayscale
        2. Denoising
        3. Contrast enhancement
        4. Binarization
        """

        # 1. Grayscale conversion
        if len(cv_image.shape) == 3:
            gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
        else:
            gray = cv_image

        # 2. Denoising - remove small noise while preserving text
        denoised = cv2.fastNlMeansDenoising(gray, h=10, templateWindowSize=7, searchWindowSize=21)

        # 3. Contrast enhancement using CLAHE (Contrast Limited Adaptive Histogram Equalization)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(denoised)

        # 4. Adaptive binarization for varying lighting
        binary = cv2.adaptiveThreshold(
            enhanced,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            blockSize=11,
            C=2
        )

        # 5. Morphological operations to clean up
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
        cleaned = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
        cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_OPEN, kernel)

        # Convert back to PIL
        return Image.fromarray(cleaned)

    def _auto_rotate_image(self, cv_image: np.ndarray) -> tuple:
        """
        Detect and auto-rotate skewed documents.
        Returns (rotated_image, rotation_angle)
        """
        try:
            gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 100, 200)

            # Hough line detection
            lines = cv2.HoughLines(edges, 1, np.pi / 180, 100)

            if lines is None or len(lines) == 0:
                return cv_image, 0

            # Calculate angle from detected lines
            angles = []
            for line in lines:
                rho, theta = line[0]
                angle = np.degrees(theta) - 90
                if abs(angle) < 45:  # Filter extreme angles
                    angles.append(angle)

            if not angles:
                return cv_image, 0

            # Get median angle (more robust than mean)
            median_angle = np.median(angles)

            # If angle is small, skip rotation
            if abs(median_angle) < 1:
                return cv_image, 0

            # Apply rotation
            height, width = cv_image.shape[:2]
            center = (width // 2, height // 2)
            matrix = cv2.getRotationMatrix2D(center, median_angle, 1.0)
            rotated = cv2.warpAffine(
                cv_image,
                matrix,
                (width, height),
                borderMode=cv2.BORDER_REFLECT,
                flags=cv2.INTER_CUBIC
            )

            logger.debug(f"Applied rotation correction: {median_angle:.2f} degrees")
            return rotated, median_angle

        except Exception as e:
            logger.warning(f"Auto-rotation failed: {str(e)}")
            return cv_image, 0

    def _detect_language(self, text: str) -> Optional[str]:
        """Detect document language using textstat or simple heuristics."""
        try:
            from textblob import TextBlob
            blob = TextBlob(text)
            language = blob.detect_language()
            return language
        except ImportError:
            # Fallback to simple character-based detection
            if any(ord(c) > 127 for c in text):
                return "multilingual"
            return "en"
        except Exception as e:
            logger.warning(f"Language detection failed: {str(e)}")
            return None

    def _estimate_quality_issues(self, text: str, confidence: float) -> list:
        """Estimate quality issues with extraction."""
        issues = []

        if confidence < 50:
            issues.append("Low OCR confidence - image may be unclear")

        if len(text.split()) < 10:
            issues.append("Very little text extracted - check document validity")

        if text.count('\n') > len(text) / 20:
            issues.append("Excessive line breaks - layout may be complex")

        # Check for common OCR errors (l vs 1, O vs 0)
        suspicious_patterns = [
            (r'1{2,}', 'Possible "I" misread as "1"'),
            (r'O{2,}', 'Possible "0" misread as "O"'),
        ]

        import re
        for pattern, issue in suspicious_patterns:
            if re.search(pattern, text):
                issues.append(f"Potential OCR error: {issue}")

        return issues
