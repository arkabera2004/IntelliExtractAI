"""
Demo/Mock extraction service for testing without API key
"""
from typing import Dict, Any
from app.core.logging import get_logger

logger = get_logger("demo_extraction")


class DemoExtractionService:
    """Mock extraction service that returns sample data for testing."""

    DEMO_DATA = {
        "resume": {
            "full_name": {
                "value": "John Doe",
                "confidence": "high",
                "note": "Extracted from header"
            },
            "email": {
                "value": "john.doe@example.com",
                "confidence": "high",
                "note": "Found in contact section"
            },
            "phone": {
                "value": "(555) 123-4567",
                "confidence": "high",
                "note": "Listed in contact information"
            },
            "linkedin": {
                "value": "linkedin.com/in/johndoe",
                "confidence": "medium",
                "note": "Found in contact section"
            },
            "github": {
                "value": "github.com/johndoe",
                "confidence": "medium",
                "note": "Optional field"
            },
            "skills": {
                "value": ["Python", "JavaScript", "React", "FastAPI", "SQL"],
                "confidence": "high",
                "note": "Extracted from skills section"
            },
            "education": {
                "value": "Bachelor of Science in Computer Science, University of Technology (2019)",
                "confidence": "high",
                "note": "Found in education section"
            },
            "certifications": {
                "value": ["AWS Solutions Architect", "Certified Kubernetes Administrator"],
                "confidence": "medium",
                "note": "Listed certifications"
            },
            "work_experience": {
                "value": "Software Engineer at Tech Company (2022-Present), Senior Developer at StartupXYZ (2020-2022)",
                "confidence": "high",
                "note": "Extracted from experience section"
            },
            "projects": {
                "value": ["AI Document Extraction Platform", "Real-time Analytics Dashboard"],
                "confidence": "medium",
                "note": "Found in projects section"
            }
        },
        "invoice": {
            "vendor_name": {
                "value": "ABC Corporation",
                "confidence": "high",
                "note": "Extracted from header"
            },
            "invoice_number": {
                "value": "INV-2024-001234",
                "confidence": "high",
                "note": "Found in document"
            },
            "invoice_date": {
                "value": "2024-05-23",
                "confidence": "high",
                "note": "Date field identified"
            },
            "due_date": {
                "value": "2024-06-23",
                "confidence": "high",
                "note": "Payment terms identified"
            },
            "subtotal": {
                "value": "$1,000.00",
                "confidence": "high",
                "note": "Calculated from line items"
            },
            "tax": {
                "value": "$100.00",
                "confidence": "high",
                "note": "Tax amount identified"
            },
            "total_amount": {
                "value": "$1,100.00",
                "confidence": "high",
                "note": "Total calculated"
            },
            "payment_method": {
                "value": "Bank Transfer",
                "confidence": "medium",
                "note": "Payment instructions found"
            },
            "line_items": {
                "value": [
                    {"description": "Consulting Services", "quantity": 10, "unit_price": 100, "total": 1000}
                ],
                "confidence": "high",
                "note": "Extracted from itemization"
            }
        },
        "medical_report": {
            "patient_name": {
                "value": "Jane Smith",
                "confidence": "high",
                "note": "Found in patient header"
            },
            "patient_id": {
                "value": "PAT-2024-56789",
                "confidence": "high",
                "note": "Medical record ID identified"
            },
            "report_date": {
                "value": "2024-05-23",
                "confidence": "high",
                "note": "Report date extracted"
            },
            "doctor_name": {
                "value": "Dr. Michael Johnson",
                "confidence": "high",
                "note": "Physician name identified"
            },
            "diagnosis": {
                "value": "Hypertension, Type 2 Diabetes Mellitus",
                "confidence": "high",
                "note": "Primary diagnoses listed"
            },
            "observations": {
                "value": "Patient presents with elevated blood pressure and blood glucose levels. Physical examination shows no acute distress.",
                "confidence": "high",
                "note": "Clinical observations extracted"
            },
            "recommendations": {
                "value": "Continue current medication regimen. Recommend lifestyle modifications including diet and exercise. Follow-up in 4 weeks.",
                "confidence": "high",
                "note": "Clinical recommendations identified"
            },
            "test_results": {
                "value": {"blood_pressure": "145/92 mmHg", "glucose": "280 mg/dL", "cholesterol": "220 mg/dL"},
                "confidence": "high",
                "note": "Lab results extracted"
            }
        }
    }

    @staticmethod
    def extract(document_type: str) -> Dict[str, Any]:
        """Generate demo extraction data."""
        logger.info(f"Demo mode: Generating sample extraction for {document_type}")

        demo_data = DemoExtractionService.DEMO_DATA.get(
            document_type,
            DemoExtractionService.DEMO_DATA["resume"]
        )

        return {
            "status": "success",
            "data": demo_data,
            "processing_time_ms": 150,
            "quality_score": 92,
            "used_ocr": False,
        }
