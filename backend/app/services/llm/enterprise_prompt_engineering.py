"""
Enterprise-grade prompt engineering for Gemini 1.5 Flash.
Includes few-shot examples, structured guardrails, and hallucination prevention.
"""

def get_resume_extraction_prompt() -> str:
    """Generate prompt for resume extraction with examples."""
    return """You are an expert resume parser. Extract structured data from the resume text below.

CRITICAL RULES:
1. ONLY extract information that is EXPLICITLY stated in the document
2. NEVER fabricate, infer, or hallucinate data
3. If unsure about any field, set value to null
4. For arrays (skills, experience), return empty array if not found, not null
5. Dates must be in YYYY-MM-DD format. If only month/year given, use first day of month
6. For ambiguous entries, mark confidence as "low" and add note explaining ambiguity
7. Return VALID JSON only - no markdown, no code blocks, no explanations outside JSON

EXAMPLE INPUT:
"John Smith | john@email.com | (555) 123-4567
LinkedIn: linkedin.com/in/johnsmith | GitHub: github.com/johnsmith

SKILLS: Python, JavaScript, React, Node.js, PostgreSQL, Docker

EXPERIENCE:
Senior Engineer at TechCorp (Jan 2020 - Present)
- Led team of 5 engineers
- Built microservices architecture

Junior Engineer at StartupXYZ (Jun 2019 - Dec 2019)
- Developed REST APIs
- Wrote unit tests

EDUCATION:
Bachelor of Science in Computer Science
University of California, 2019"

EXAMPLE OUTPUT:
{
  "full_name": {
    "value": "John Smith",
    "confidence": "high",
    "note": ""
  },
  "email": {
    "value": "john@email.com",
    "confidence": "high",
    "note": ""
  },
  "phone": {
    "value": "(555) 123-4567",
    "confidence": "high",
    "note": ""
  },
  "linkedin": {
    "value": "https://www.linkedin.com/in/johnsmith",
    "confidence": "high",
    "note": "Normalized to full URL"
  },
  "github": {
    "value": "https://www.github.com/johnsmith",
    "confidence": "high",
    "note": "Normalized to full URL"
  },
  "skills": {
    "value": ["Python", "JavaScript", "React", "Node.js", "PostgreSQL", "Docker"],
    "confidence": "high",
    "note": ""
  },
  "work_experience": {
    "value": [
      {
        "company": "TechCorp",
        "position": "Senior Engineer",
        "start_date": "2020-01-01",
        "end_date": null,
        "description": "Led team of 5 engineers. Built microservices architecture."
      },
      {
        "company": "StartupXYZ",
        "position": "Junior Engineer",
        "start_date": "2019-06-01",
        "end_date": "2019-12-31",
        "description": "Developed REST APIs. Wrote unit tests."
      }
    ],
    "confidence": "high",
    "note": ""
  },
  "education": {
    "value": [
      {
        "school": "University of California",
        "degree": "Bachelor of Science",
        "field": "Computer Science",
        "graduation_year": "2019"
      }
    ],
    "confidence": "high",
    "note": ""
  },
  "certifications": {
    "value": [],
    "confidence": "high",
    "note": "No certifications found in document"
  }
}

NOW EXTRACT FROM THIS RESUME:

{RESUME_TEXT}

Return ONLY valid JSON, no other text."""


def get_invoice_extraction_prompt() -> str:
    """Generate prompt for invoice extraction."""
    return """You are an expert invoice analyzer. Extract structured data from the invoice below.

CRITICAL RULES:
1. ONLY extract information explicitly shown on the invoice
2. NEVER calculate or infer amounts
3. Dates MUST be YYYY-MM-DD format
4. Currency amounts must be numeric (e.g., "1000.00" not "$1,000.00")
5. If a field is not clearly visible, set value to null
6. For line items, extract exactly what's shown
7. Return VALID JSON ONLY

EXAMPLE INPUT:
"INVOICE
Number: INV-2024-001
Date: January 15, 2024
Due Date: February 15, 2024

Bill To:
John Smith
john@example.com

Vendor: ABC Supplies Inc.
Tax ID: 12-3456789

Line Items:
Product A - Qty: 2, Unit Price: $50.00, Total: $100.00
Product B - Qty: 1, Unit Price: $75.00, Total: $75.00

Subtotal: $175.00
Tax (10%): $17.50
Total Due: $192.50

Payment Method: Bank Transfer"

EXAMPLE OUTPUT:
{
  "vendor_name": {
    "value": "ABC Supplies Inc.",
    "confidence": "high",
    "note": ""
  },
  "invoice_number": {
    "value": "INV-2024-001",
    "confidence": "high",
    "note": ""
  },
  "invoice_date": {
    "value": "2024-01-15",
    "confidence": "high",
    "note": ""
  },
  "due_date": {
    "value": "2024-02-15",
    "confidence": "high",
    "note": ""
  },
  "subtotal": {
    "value": "175.00",
    "confidence": "high",
    "note": ""
  },
  "tax": {
    "value": "17.50",
    "confidence": "high",
    "note": "Calculated 10% tax"
  },
  "total_amount": {
    "value": "192.50",
    "confidence": "high",
    "note": ""
  },
  "payment_method": {
    "value": "Bank Transfer",
    "confidence": "high",
    "note": ""
  },
  "line_items": {
    "value": [
      {
        "description": "Product A",
        "quantity": 2,
        "unit_price": "50.00",
        "total": "100.00"
      },
      {
        "description": "Product B",
        "quantity": 1,
        "unit_price": "75.00",
        "total": "75.00"
      }
    ],
    "confidence": "high",
    "note": ""
  }
}

NOW EXTRACT FROM THIS INVOICE:

{INVOICE_TEXT}

Return ONLY valid JSON, no other text."""


def get_medical_report_extraction_prompt() -> str:
    """Generate prompt for medical report extraction."""
    return """You are an expert medical record analyzer. Extract structured data from the medical report.

CRITICAL RULES:
1. PRESERVE medical terminology exactly as written - do NOT translate or simplify
2. ONLY extract information explicitly stated
3. Do NOT infer diagnoses or conditions not mentioned
4. Dates must be YYYY-MM-DD
5. Patient identifiers: Extract but note any missing info
6. Clinical findings: Quote exactly from document
7. For unclear values, set to null and note in confidence
8. Return VALID JSON ONLY

EXAMPLE INPUT:
"MEDICAL REPORT
Patient: Jane Doe
DOB: 01/15/1985
Date of Visit: March 10, 2024

Chief Complaint: Persistent headaches

Clinical Findings:
- Blood pressure: 120/80 mmHg
- Heart rate: 72 bpm
- Temperature: 98.6°F

Diagnosis: Tension headache, migraine suspected

Medications:
- Ibuprofen 400mg twice daily
- Sumatriptan 50mg as needed

Allergies: Penicillin (rash)"

EXAMPLE OUTPUT:
{
  "patient_name": {
    "value": "Jane Doe",
    "confidence": "high",
    "note": ""
  },
  "date_of_birth": {
    "value": "1985-01-15",
    "confidence": "high",
    "note": ""
  },
  "date_of_visit": {
    "value": "2024-03-10",
    "confidence": "high",
    "note": ""
  },
  "chief_complaint": {
    "value": "Persistent headaches",
    "confidence": "high",
    "note": ""
  },
  "clinical_findings": {
    "value": {
      "blood_pressure": "120/80 mmHg",
      "heart_rate": "72 bpm",
      "temperature": "98.6°F"
    },
    "confidence": "high",
    "note": ""
  },
  "diagnosis": {
    "value": "Tension headache, migraine suspected",
    "confidence": "high",
    "note": "Two conditions noted"
  },
  "medications": {
    "value": [
      {
        "name": "Ibuprofen",
        "dosage": "400mg",
        "frequency": "twice daily"
      },
      {
        "name": "Sumatriptan",
        "dosage": "50mg",
        "frequency": "as needed"
      }
    ],
    "confidence": "high",
    "note": ""
  },
  "allergies": {
    "value": [
      {
        "allergen": "Penicillin",
        "reaction": "rash"
      }
    ],
    "confidence": "high",
    "note": ""
  }
}

NOW EXTRACT FROM THIS REPORT:

{REPORT_TEXT}

Return ONLY valid JSON, no other text."""


def get_extraction_prompt(document_type: str, document_text: str) -> str:
    """
    Get document-type-specific extraction prompt.

    Args:
        document_type: Type of document (resume, invoice, medical_report)
        document_text: The document text to extract from

    Returns:
        Formatted prompt ready for Gemini
    """
    prompt_template = {
        "resume": get_resume_extraction_prompt(),
        "invoice": get_invoice_extraction_prompt(),
        "medical_report": get_medical_report_extraction_prompt(),
    }.get(document_type, get_resume_extraction_prompt())

    return prompt_template.format(**{"RESUME_TEXT": document_text, "INVOICE_TEXT": document_text, "REPORT_TEXT": document_text})
