import re
from typing import Dict, Any
from app.core.logging import get_logger

logger = get_logger("confidence_scorer")


class ConfidenceScorer:
    """Confidence scoring for extracted fields."""

    def score_extraction(
        self,
        data: Dict[str, Any],
        document_type: str,
        quality_score: int
    ) -> Dict[str, Any]:
        """Apply confidence scoring to extracted data."""
        try:
            scored_data = {}

            for field_name, field_data in data.items():
                if isinstance(field_data, dict) and "value" in field_data:
                    value = field_data["value"]
                    confidence = self._calculate_confidence(
                        field_name,
                        value,
                        document_type,
                        quality_score
                    )

                    scored_data[field_name] = {
                        "value": value,
                        "confidence": confidence,
                        "note": field_data.get("note", "")
                    }
                else:
                    scored_data[field_name] = field_data

            return scored_data

        except Exception as e:
            logger.error(f"Confidence scoring error: {str(e)}")
            return data

    def _calculate_confidence(
        self,
        field_name: str,
        value: Any,
        document_type: str,
        quality_score: int
    ) -> str:
        """Calculate confidence level for a field."""

        # If value is None or empty
        if value is None or (isinstance(value, str) and not value.strip()):
            return "low"

        # High confidence patterns
        high_confidence_patterns = {
            "resume": {
                "email": r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$',
                "phone": r'^[\d\s\-\+\(\)]{10,}$',
                "full_name": r'^[a-zA-Z\s]{3,}$',
            },
            "invoice": {
                "invoice_number": r'^[A-Z0-9\-]{3,}$',
                "total_amount": r'^\d+\.?\d{0,2}$',
                "invoice_date": r'^\d{1,2}/\d{1,2}/\d{4}$|^\d{4}-\d{1,2}-\d{1,2}$',
            }
        }

        # Check if field matches high confidence pattern
        if document_type in high_confidence_patterns:
            patterns = high_confidence_patterns[document_type]
            if field_name in patterns:
                pattern = patterns[field_name]
                if isinstance(value, str) and re.match(pattern, value.strip()):
                    return "high"

        # Check list/array fields
        if isinstance(value, (list, dict)):
            if value:
                return "high"
            return "low"

        # Quality score based confidence
        if quality_score >= 80:
            return "high"
        elif quality_score >= 50:
            return "medium"
        else:
            return "low"
