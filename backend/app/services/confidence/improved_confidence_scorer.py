"""
Production-grade confidence scoring with semantic validation.
Prevents accepting hallucinated data with high confidence.
"""
from typing import Dict, Any, Tuple
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class ConfidenceLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ImprovedConfidenceScorer:
    """
    Confidence scoring that considers:
    - Pattern matching (email/phone/date formats)
    - Semantic validation results
    - Text consistency (field appears in source)
    - Field importance (critical vs optional)
    - Extraction method (LLM vs OCR)
    """

    # Field importance weights (critical fields reduce confidence if invalid)
    FIELD_IMPORTANCE = {
        # Resume fields
        'full_name': 'critical',
        'email': 'critical',
        'phone': 'important',
        'skills': 'important',
        'work_experience': 'important',
        'linkedin': 'optional',
        'github': 'optional',
        'certifications': 'optional',

        # Invoice fields
        'vendor_name': 'critical',
        'invoice_number': 'critical',
        'invoice_date': 'critical',
        'total_amount': 'critical',
        'due_date': 'important',
        'tax': 'important',
        'subtotal': 'important',

        # Medical fields
        'patient_name': 'critical',
        'date_of_visit': 'critical',
        'diagnosis': 'important',
        'medications': 'important',
    }

    @staticmethod
    def score_field(
        field_name: str,
        field_value: Any,
        validation_result: Tuple[bool, Any],
        consistency_score: float,
        extraction_method: str = "llm",  # "llm" or "ocr"
    ) -> Tuple[ConfidenceLevel, Dict[str, Any]]:
        """
        Score individual field confidence.

        Args:
            field_name: Name of the field
            field_value: The extracted value
            validation_result: (is_valid, error_msg) from semantic validator
            consistency_score: 0-100 score from text consistency check
            extraction_method: How the field was extracted

        Returns:
            (confidence_level, detailed_breakdown)
        """

        breakdown = {
            'field_name': field_name,
            'value': field_value,
            'factors': {},
        }

        # Base score
        score = 50  # Start at medium

        # Factor 1: Semantic validation (30 points)
        is_valid, validation_error = validation_result
        validation_factor = 30 if is_valid else -20
        breakdown['factors']['semantic_validation'] = {
            'score': validation_factor,
            'valid': is_valid,
            'error': validation_error
        }
        score += validation_factor

        # Factor 2: Text consistency (20 points)
        consistency_factor = (consistency_score / 100) * 20
        breakdown['factors']['consistency'] = {
            'score': consistency_factor,
            'consistency_score': consistency_score
        }
        score += consistency_factor

        # Factor 3: Field importance
        # If critical field, consistency matters more
        importance = self.FIELD_IMPORTANCE.get(field_name, 'optional')
        if importance == 'critical' and consistency_score < 50:
            score -= 15
            breakdown['factors']['importance_penalty'] = -15
        elif importance == 'important' and consistency_score < 30:
            score -= 10
            breakdown['factors']['importance_penalty'] = -10

        # Factor 4: Extraction method
        if extraction_method == "ocr":
            score -= 10  # OCR less reliable than LLM
            breakdown['factors']['extraction_method'] = -10
        else:
            breakdown['factors']['extraction_method'] = 0

        # Factor 5: Value characteristics
        if field_value is None or (isinstance(field_value, str) and field_value.strip() == ""):
            # Empty value - set to low confidence
            score = 20
            breakdown['factors']['value_empty'] = -30
        elif isinstance(field_value, str):
            # Length check - very short or very long values are suspicious
            if len(field_value) < 2:
                score -= 15
                breakdown['factors']['value_too_short'] = -15
            elif len(field_value) > 200:
                score -= 10
                breakdown['factors']['value_too_long'] = -10

        # Clamp score between 0-100
        score = max(0, min(100, score))

        # Map score to confidence level
        if score >= 75:
            confidence = ConfidenceLevel.HIGH
        elif score >= 50:
            confidence = ConfidenceLevel.MEDIUM
        else:
            confidence = ConfidenceLevel.LOW

        breakdown['final_score'] = score
        breakdown['confidence_level'] = confidence

        logger.debug(f"Field '{field_name}' scored {score} ({confidence}): {breakdown}")

        return confidence, breakdown

    @staticmethod
    def score_extraction(
        extraction_data: Dict[str, Any],
        validation_results: Dict[str, Tuple[bool, Any]],
        consistency_results: Dict[str, float],
        extraction_method: str = "llm",
        text_quality_score: float = 70,
    ) -> Dict[str, Any]:
        """
        Score entire extraction result.

        Returns comprehensive breakdown with field scores.
        """
        field_scores = {}
        critical_failures = 0
        important_failures = 0

        for field_name, field_data in extraction_data.items():
            # Extract value from ConfidenceField structure
            if isinstance(field_data, dict):
                field_value = field_data.get('value')
            else:
                field_value = field_data

            # Get validation result
            validation_result = validation_results.get(field_name, (True, None))

            # Get consistency score
            consistency = consistency_results.get(field_name, 50.0)

            # Score the field
            confidence, breakdown = ImprovedConfidenceScorer.score_field(
                field_name,
                field_value,
                validation_result,
                consistency,
                extraction_method
            )

            field_scores[field_name] = {
                'confidence': confidence,
                'breakdown': breakdown
            }

            # Track critical/important failures
            if not validation_result[0]:
                importance = ImprovedConfidenceScorer.FIELD_IMPORTANCE.get(field_name, 'optional')
                if importance == 'critical':
                    critical_failures += 1
                elif importance == 'important':
                    important_failures += 1

        # Calculate overall extraction confidence
        if critical_failures > 0:
            overall_confidence = ConfidenceLevel.LOW
        elif important_failures >= 2:
            overall_confidence = ConfidenceLevel.LOW
        elif important_failures >= 1:
            overall_confidence = ConfidenceLevel.MEDIUM
        else:
            # Calculate from field averages
            high_count = sum(1 for s in field_scores.values() if s['confidence'] == ConfidenceLevel.HIGH)
            low_count = sum(1 for s in field_scores.values() if s['confidence'] == ConfidenceLevel.LOW)

            if high_count / len(field_scores) >= 0.7:
                overall_confidence = ConfidenceLevel.HIGH
            elif low_count / len(field_scores) >= 0.3:
                overall_confidence = ConfidenceLevel.LOW
            else:
                overall_confidence = ConfidenceLevel.MEDIUM

        return {
            'overall_confidence': overall_confidence,
            'field_scores': field_scores,
            'critical_failures': critical_failures,
            'important_failures': important_failures,
            'text_quality_score': text_quality_score,
            'extraction_method': extraction_method,
            'recommendation': ImprovedConfidenceScorer._get_recommendation(
                overall_confidence,
                critical_failures,
                important_failures
            )
        }

    @staticmethod
    def _get_recommendation(
        overall_confidence: ConfidenceLevel,
        critical_failures: int,
        important_failures: int
    ) -> str:
        """Provide recommendation for extraction result."""

        if overall_confidence == ConfidenceLevel.HIGH and critical_failures == 0:
            return "Ready for use - high confidence in extraction"
        elif overall_confidence == ConfidenceLevel.MEDIUM or important_failures > 0:
            return "Review recommended - some fields may need verification"
        else:
            return "Manual review required - extraction quality is low"
