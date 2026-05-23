"""
Semantic validation to prevent hallucinations.
Validates extracted data against patterns and constraints.
"""
import re
from datetime import datetime
from typing import Any, Dict, Optional, Tuple
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class ValidationLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class SemanticValidator:
    """Validates extracted fields semantically to catch hallucinations."""

    # Email validation (RFC 5322 simplified)
    EMAIL_PATTERN = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'

    # Phone patterns (US, international)
    PHONE_PATTERNS = [
        r'^\+?1?\s*\(?([0-9]{3})\)?[-.\s]?([0-9]{3})[-.\s]?([0-9]{4})$',  # US
        r'^\+?[1-9]\d{1,14}$',  # E.164 international
    ]

    # URL validation
    URL_PATTERN = r'^https?://[^\s/$.?#].[^\s]*$'

    # LinkedIn URL
    LINKEDIN_PATTERN = r'^https://www\.linkedin\.com/in/[a-zA-Z0-9-]+/?$'

    # GitHub URL
    GITHUB_PATTERN = r'^https://github\.com/[a-zA-Z0-9_-]+/?$'

    # Date patterns (YYYY-MM-DD, MM/DD/YYYY, etc.)
    DATE_PATTERNS = [
        (r'^\d{4}-\d{2}-\d{2}$', '%Y-%m-%d'),
        (r'^\d{2}/\d{2}/\d{4}$', '%m/%d/%Y'),
        (r'^\d{1,2}\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4}$', None),
    ]

    # Currency amount validation
    CURRENCY_PATTERN = r'^\d+(?:\.\d{2})?$'

    # Invoice number (alphanumeric with hyphens/underscores)
    INVOICE_NUMBER_PATTERN = r'^[A-Z0-9_-]{3,}$'

    @staticmethod
    def validate_email(value: str) -> Tuple[bool, Optional[str]]:
        """Validate email format and basic deliverability checks."""
        if not value or not isinstance(value, str):
            return False, "Email must be a non-empty string"

        value = value.strip().lower()
        if not re.match(SemanticValidator.EMAIL_PATTERN, value):
            return False, "Invalid email format"

        # Check for common typos
        if value.endswith(('.cm', '.co')):
            return True, "Email format valid but possible typo in domain"

        return True, None

    @staticmethod
    def validate_phone(value: str) -> Tuple[bool, Optional[str]]:
        """Validate phone number format."""
        if not value or not isinstance(value, str):
            return False, "Phone must be a non-empty string"

        value = re.sub(r'[^\d+]', '', value)  # Extract only digits and +

        for pattern in SemanticValidator.PHONE_PATTERNS:
            if re.match(pattern, value):
                return True, None

        return False, "Phone number format not recognized"

    @staticmethod
    def validate_url(value: str, expected_domain: Optional[str] = None) -> Tuple[bool, Optional[str]]:
        """Validate URL format."""
        if not value or not isinstance(value, str):
            return False, "URL must be a non-empty string"

        if not re.match(SemanticValidator.URL_PATTERN, value):
            return False, "Invalid URL format"

        if expected_domain and expected_domain not in value.lower():
            return False, f"URL domain mismatch. Expected: {expected_domain}"

        return True, None

    @staticmethod
    def validate_linkedin(value: str) -> Tuple[bool, Optional[str]]:
        """Validate LinkedIn profile URL."""
        if not value:
            return True, None  # Optional field

        if not isinstance(value, str):
            return False, "LinkedIn URL must be string"

        if not re.match(SemanticValidator.LINKEDIN_PATTERN, value):
            return False, "Invalid LinkedIn URL format"

        return True, None

    @staticmethod
    def validate_github(value: str) -> Tuple[bool, Optional[str]]:
        """Validate GitHub profile URL."""
        if not value:
            return True, None  # Optional field

        if not isinstance(value, str):
            return False, "GitHub URL must be string"

        if not re.match(SemanticValidator.GITHUB_PATTERN, value):
            return False, "Invalid GitHub URL format"

        return True, None

    @staticmethod
    def validate_date(value: str) -> Tuple[bool, Optional[str]]:
        """Validate date format and that it's a reasonable date."""
        if not value or not isinstance(value, str):
            return False, "Date must be a non-empty string"

        value = value.strip()

        for pattern, date_format in SemanticValidator.DATE_PATTERNS:
            if re.match(pattern, value):
                if date_format:
                    try:
                        parsed = datetime.strptime(value, date_format)
                        # Check if date is reasonable (not too far in future)
                        if parsed.year > datetime.now().year + 10:
                            return False, f"Date {value} is too far in future"
                        return True, None
                    except ValueError:
                        return False, "Date parsing failed"
                return True, None

        return False, "Date format not recognized"

    @staticmethod
    def validate_currency_amount(value: str) -> Tuple[bool, Optional[str]]:
        """Validate currency amount format."""
        if not value or not isinstance(value, str):
            return False, "Amount must be a non-empty string"

        value = value.strip()

        if not re.match(SemanticValidator.CURRENCY_PATTERN, value):
            return False, "Invalid currency amount format (expected: 1000.00)"

        try:
            amount = float(value)
            if amount < 0:
                return False, "Amount cannot be negative"
            if amount > 999999999:
                return False, "Amount exceeds reasonable limit"
            return True, None
        except ValueError:
            return False, "Amount conversion to float failed"

    @staticmethod
    def validate_invoice_number(value: str) -> Tuple[bool, Optional[str]]:
        """Validate invoice number format."""
        if not value or not isinstance(value, str):
            return False, "Invoice number must be non-empty string"

        value = value.strip().upper()

        if not re.match(SemanticValidator.INVOICE_NUMBER_PATTERN, value):
            return False, "Invoice number must contain at least 3 alphanumeric characters"

        return True, None

    @staticmethod
    def validate_skills_array(value: list) -> Tuple[bool, Optional[str]]:
        """Validate skills array."""
        if not isinstance(value, list):
            return False, "Skills must be an array"

        if len(value) == 0:
            return False, "Skills array cannot be empty"

        if len(value) > 50:
            return False, "Too many skills listed (max 50)"

        for skill in value:
            if not isinstance(skill, str):
                return False, "All skills must be strings"
            if len(skill) > 100:
                return False, f"Skill '{skill[:50]}...' exceeds length limit"

        return True, None

    @staticmethod
    def check_extraction_consistency(
        extracted_data: Dict[str, Any],
        extracted_text: str
    ) -> Tuple[float, str]:
        """
        Check if extracted fields appear in original text.
        Returns (consistency_score, issues).
        """
        extracted_text_lower = extracted_text.lower()
        found_fields = 0
        checked_fields = 0

        issues = []

        # Check simple string fields
        string_fields = [
            'full_name', 'email', 'phone', 'vendor_name',
            'invoice_number', 'position', 'company'
        ]

        for field in string_fields:
            if field in extracted_data:
                value = extracted_data[field]
                if isinstance(value, dict):
                    value = value.get('value')

                if value and isinstance(value, str):
                    checked_fields += 1
                    # Simple check: does first word/key part appear?
                    first_word = value.split()[0].lower() if value else ""
                    if first_word and first_word in extracted_text_lower:
                        found_fields += 1
                    elif len(value) > 5 and value.lower() in extracted_text_lower:
                        found_fields += 1
                    else:
                        issues.append(f"{field}: '{value}' not found in text")

        if checked_fields == 0:
            return 0.5, "No checkable fields found"

        consistency_score = (found_fields / checked_fields) * 100

        if consistency_score < 30:
            return consistency_score, "Low extraction consistency - likely hallucination"
        elif consistency_score < 60:
            return consistency_score, "Moderate consistency - manual review recommended"

        return consistency_score, "Good extraction consistency"

    @staticmethod
    def validate_resume_data(data: Dict[str, Any]) -> Dict[str, Tuple[bool, Optional[str]]]:
        """Validate all resume fields."""
        validations = {}

        if 'full_name' in data:
            value = data['full_name'].get('value') if isinstance(data['full_name'], dict) else data['full_name']
            if value:
                validations['full_name'] = (
                    bool(value and isinstance(value, str) and len(value) > 2),
                    None if (value and isinstance(value, str) and len(value) > 2) else "Invalid name"
                )

        if 'email' in data:
            value = data['email'].get('value') if isinstance(data['email'], dict) else data['email']
            validations['email'] = SemanticValidator.validate_email(value) if value else (True, None)

        if 'phone' in data:
            value = data['phone'].get('value') if isinstance(data['phone'], dict) else data['phone']
            validations['phone'] = SemanticValidator.validate_phone(value) if value else (True, None)

        if 'linkedin' in data:
            value = data['linkedin'].get('value') if isinstance(data['linkedin'], dict) else data['linkedin']
            validations['linkedin'] = SemanticValidator.validate_linkedin(value) if value else (True, None)

        if 'github' in data:
            value = data['github'].get('value') if isinstance(data['github'], dict) else data['github']
            validations['github'] = SemanticValidator.validate_github(value) if value else (True, None)

        return validations

    @staticmethod
    def validate_invoice_data(data: Dict[str, Any]) -> Dict[str, Tuple[bool, Optional[str]]]:
        """Validate all invoice fields."""
        validations = {}

        if 'invoice_number' in data:
            value = data['invoice_number'].get('value') if isinstance(data['invoice_number'], dict) else data['invoice_number']
            validations['invoice_number'] = SemanticValidator.validate_invoice_number(value) if value else (False, "Invoice number required")

        if 'invoice_date' in data:
            value = data['invoice_date'].get('value') if isinstance(data['invoice_date'], dict) else data['invoice_date']
            validations['invoice_date'] = SemanticValidator.validate_date(value) if value else (True, None)

        if 'due_date' in data:
            value = data['due_date'].get('value') if isinstance(data['due_date'], dict) else data['due_date']
            validations['due_date'] = SemanticValidator.validate_date(value) if value else (True, None)

        # Validate amounts
        for field in ['subtotal', 'tax', 'total_amount']:
            if field in data:
                value = data[field].get('value') if isinstance(data[field], dict) else data[field]
                validations[field] = SemanticValidator.validate_currency_amount(str(value)) if value else (True, None)

        return validations
