export type DocumentType = 'resume' | 'invoice' | 'medical_report';
export type ExtractionStatus = 'pending' | 'processing' | 'completed' | 'failed';
export type ConfidenceLevel = 'high' | 'medium' | 'low';

export interface ConfidenceField {
  value: any;
  confidence: ConfidenceLevel;
  note: string;
}

export interface ResumeData {
  full_name: ConfidenceField;
  email: ConfidenceField;
  phone: ConfidenceField;
  linkedin: ConfidenceField;
  github: ConfidenceField;
  skills: ConfidenceField;
  education: ConfidenceField;
  certifications: ConfidenceField;
  work_experience: ConfidenceField;
  projects: ConfidenceField;
}

export interface InvoiceLineItem {
  description: string;
  quantity: number;
  unit_price: number;
  total: number;
}

export interface InvoiceData {
  vendor_name: ConfidenceField;
  invoice_number: ConfidenceField;
  invoice_date: ConfidenceField;
  due_date: ConfidenceField;
  subtotal: ConfidenceField;
  tax: ConfidenceField;
  total_amount: ConfidenceField;
  payment_method: ConfidenceField;
  line_items: ConfidenceField;
}

export interface MedicalReportData {
  patient_name: ConfidenceField;
  patient_id: ConfidenceField;
  report_date: ConfidenceField;
  doctor_name: ConfidenceField;
  diagnosis: ConfidenceField;
  observations: ConfidenceField;
  recommendations: ConfidenceField;
  test_results: ConfidenceField;
}

export interface Extraction {
  id: string;
  filename: string;
  document_type: DocumentType;
  status: ExtractionStatus;
  extraction_result?: ResumeData | InvoiceData | MedicalReportData | null;
  error_message?: string | null;
  processing_time_ms?: number | null;
  created_at: string;
  updated_at: string;
}

export interface ExtractionListResponse {
  items: Extraction[];
  total: number;
  page: number;
  page_size: number;
}
