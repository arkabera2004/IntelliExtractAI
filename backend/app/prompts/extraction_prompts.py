import json


def get_extraction_prompt(document_type: str, text: str) -> str:
    """Get extraction prompt for document type."""

    if document_type == "resume":
        return get_resume_prompt(text)
    elif document_type == "invoice":
        return get_invoice_prompt(text)
    elif document_type == "medical_report":
        return get_medical_prompt(text)
    else:
        raise ValueError(f"Unknown document type: {document_type}")


def get_resume_prompt(text: str) -> str:
    """Get resume extraction prompt."""
    return f"""You are an expert resume parser. Extract structured data from the following resume text.

CRITICAL RULES:
1. ONLY extract information explicitly stated in the document
2. NEVER fabricate or guess values
3. If a field is not clearly present, set value to null
4. Return VALID JSON only
5. Each field must have: value (extracted or null), confidence ("high"/"medium"/"low"), note (explanation)

Resume text:
---
{text}
---

Extract and return ONLY this JSON structure (no other text):
{{
  "full_name": {{"value": string or null, "confidence": "high"|"medium"|"low", "note": "explanation"}},
  "email": {{"value": string or null, "confidence": "high"|"medium"|"low", "note": "explanation"}},
  "phone": {{"value": string or null, "confidence": "high"|"medium"|"low", "note": "explanation"}},
  "linkedin": {{"value": string or null, "confidence": "high"|"medium"|"low", "note": "explanation"}},
  "github": {{"value": string or null, "confidence": "high"|"medium"|"low", "note": "explanation"}},
  "skills": {{"value": array of strings or null, "confidence": "high"|"medium"|"low", "note": "explanation"}},
  "education": {{"value": array of objects or null, "confidence": "high"|"medium"|"low", "note": "explanation"}},
  "certifications": {{"value": array of strings or null, "confidence": "high"|"medium"|"low", "note": "explanation"}},
  "work_experience": {{"value": array of objects or null, "confidence": "high"|"medium"|"low", "note": "explanation"}},
  "projects": {{"value": array of objects or null, "confidence": "high"|"medium"|"low", "note": "explanation"}}
}}"""


def get_invoice_prompt(text: str) -> str:
    """Get invoice extraction prompt."""
    return f"""You are an expert invoice parser. Extract structured data from the following invoice text.

CRITICAL RULES:
1. ONLY extract information explicitly stated in the document
2. NEVER fabricate or guess values
3. If a field is not clearly present, set value to null
4. Return VALID JSON only
5. Each field must have: value (extracted or null), confidence ("high"/"medium"/"low"), note (explanation)
6. For dates, use format YYYY-MM-DD
7. For amounts, use numeric values (not strings)

Invoice text:
---
{text}
---

Extract and return ONLY this JSON structure (no other text):
{{
  "vendor_name": {{"value": string or null, "confidence": "high"|"medium"|"low", "note": "explanation"}},
  "invoice_number": {{"value": string or null, "confidence": "high"|"medium"|"low", "note": "explanation"}},
  "invoice_date": {{"value": string (YYYY-MM-DD) or null, "confidence": "high"|"medium"|"low", "note": "explanation"}},
  "due_date": {{"value": string (YYYY-MM-DD) or null, "confidence": "high"|"medium"|"low", "note": "explanation"}},
  "subtotal": {{"value": number or null, "confidence": "high"|"medium"|"low", "note": "explanation"}},
  "tax": {{"value": number or null, "confidence": "high"|"medium"|"low", "note": "explanation"}},
  "total_amount": {{"value": number or null, "confidence": "high"|"medium"|"low", "note": "explanation"}},
  "payment_method": {{"value": string or null, "confidence": "high"|"medium"|"low", "note": "explanation"}},
  "line_items": {{"value": array of {{description: string, quantity: number, unit_price: number, total: number}} or null, "confidence": "high"|"medium"|"low", "note": "explanation"}}
}}"""


def get_medical_prompt(text: str) -> str:
    """Get medical report extraction prompt."""
    return f"""You are an expert medical document parser. Extract structured data from the following medical report text.

CRITICAL RULES:
1. ONLY extract information explicitly stated in the document
2. NEVER fabricate or guess values
3. If a field is not clearly present, set value to null
4. Return VALID JSON only
5. Each field must have: value (extracted or null), confidence ("high"/"medium"|"low"), note (explanation)
6. Preserve clinical terminology exactly as written

Medical report text:
---
{text}
---

Extract and return ONLY this JSON structure (no other text):
{{
  "patient_name": {{"value": string or null, "confidence": "high"|"medium"|"low", "note": "explanation"}},
  "patient_id": {{"value": string or null, "confidence": "high"|"medium"|"low", "note": "explanation"}},
  "report_date": {{"value": string (YYYY-MM-DD) or null, "confidence": "high"|"medium"|"low", "note": "explanation"}},
  "doctor_name": {{"value": string or null, "confidence": "high"|"medium"|"low", "note": "explanation"}},
  "diagnosis": {{"value": string or null, "confidence": "high"|"medium"|"low", "note": "explanation"}},
  "observations": {{"value": string or null, "confidence": "high"|"medium"|"low", "note": "explanation"}},
  "recommendations": {{"value": string or null, "confidence": "high"|"medium"|"low", "note": "explanation"}},
  "test_results": {{"value": object or null, "confidence": "high"|"medium"|"low", "note": "explanation"}}
}}"""
