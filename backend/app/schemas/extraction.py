from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime


class ConfidenceField(BaseModel):
    """Field with confidence score."""
    value: Optional[Any] = None
    confidence: Literal["high", "medium", "low"] = "medium"
    note: str = ""


class ResumeData(BaseModel):
    """Resume extraction schema."""
    full_name: ConfidenceField
    email: ConfidenceField
    phone: ConfidenceField
    linkedin: ConfidenceField
    github: ConfidenceField
    skills: ConfidenceField
    education: ConfidenceField
    certifications: ConfidenceField
    work_experience: ConfidenceField
    projects: ConfidenceField


class InvoiceLineItem(BaseModel):
    """Invoice line item."""
    description: str
    quantity: float
    unit_price: float
    total: float


class InvoiceData(BaseModel):
    """Invoice extraction schema."""
    vendor_name: ConfidenceField
    invoice_number: ConfidenceField
    invoice_date: ConfidenceField
    due_date: ConfidenceField
    subtotal: ConfidenceField
    tax: ConfidenceField
    total_amount: ConfidenceField
    payment_method: ConfidenceField
    line_items: ConfidenceField = Field(default_factory=lambda: ConfidenceField(value=[], confidence="medium"))


class MedicalReportData(BaseModel):
    """Medical report extraction schema."""
    patient_name: ConfidenceField
    patient_id: ConfidenceField
    report_date: ConfidenceField
    doctor_name: ConfidenceField
    diagnosis: ConfidenceField
    observations: ConfidenceField
    recommendations: ConfidenceField
    test_results: ConfidenceField


class ExtractionRequest(BaseModel):
    """Extract document request."""
    document_type: Literal["resume", "invoice", "medical_report"]


class ExtractionResponse(BaseModel):
    """Extract document response."""
    id: str
    filename: str
    document_type: str
    status: str
    extraction_result: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    processing_time_ms: Optional[int] = None
    created_at: datetime
    updated_at: datetime


class ExtractionListResponse(BaseModel):
    """List of extractions."""
    items: List[ExtractionResponse]
    total: int
    page: int
    page_size: int


class HealthResponse(BaseModel):
    """Health check response."""
    status: str = "healthy"
    version: str
    database: str = "connected"


class ErrorResponse(BaseModel):
    """Error response."""
    detail: str
    status_code: int
