from typing import Dict, Any
from app.core.logging import get_logger

logger = get_logger("schema_validator")


class SchemaValidator:
    """Schema validation service."""

    def validate(self, data: Dict[str, Any], document_type: str) -> Dict[str, Any]:
        """Validate extracted data against schema."""
        try:
            if document_type == "resume":
                return self._validate_resume(data)
            elif document_type == "invoice":
                return self._validate_invoice(data)
            elif document_type == "medical_report":
                return self._validate_medical_report(data)
            else:
                raise ValueError(f"Unknown document type: {document_type}")

        except Exception as e:
            logger.error(f"Validation error: {str(e)}")
            raise

    def _validate_resume(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate resume data."""
        required_fields = [
            "full_name", "email", "phone", "linkedin", "github",
            "skills", "education", "certifications", "work_experience", "projects"
        ]

        validated = {}
        for field in required_fields:
            if field in data:
                value = data[field]
                # Ensure it has the right structure
                if isinstance(value, dict) and "value" in value:
                    validated[field] = value
                else:
                    validated[field] = self._wrap_value(value)
            else:
                validated[field] = self._wrap_value(None)

        return validated

    def _validate_invoice(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate invoice data."""
        required_fields = [
            "vendor_name", "invoice_number", "invoice_date", "due_date",
            "subtotal", "tax", "total_amount", "payment_method", "line_items"
        ]

        validated = {}
        for field in required_fields:
            if field in data:
                value = data[field]
                if isinstance(value, dict) and "value" in value:
                    validated[field] = value
                else:
                    validated[field] = self._wrap_value(value)
            else:
                validated[field] = self._wrap_value(None)

        return validated

    def _validate_medical_report(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate medical report data."""
        required_fields = [
            "patient_name", "patient_id", "report_date", "doctor_name",
            "diagnosis", "observations", "recommendations", "test_results"
        ]

        validated = {}
        for field in required_fields:
            if field in data:
                value = data[field]
                if isinstance(value, dict) and "value" in value:
                    validated[field] = value
                else:
                    validated[field] = self._wrap_value(value)
            else:
                validated[field] = self._wrap_value(None)

        return validated

    def _wrap_value(self, value: Any) -> Dict[str, Any]:
        """Wrap value in confidence structure."""
        return {
            "value": value,
            "confidence": "low" if value is None else "medium",
            "note": "Unable to extract with confidence" if value is None else ""
        }
