export const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
export const API_V1_PREFIX = '/api/v1';
export const API_ENDPOINT = `${API_BASE_URL}${API_V1_PREFIX}`;

export const DOCUMENT_TYPES = {
  RESUME: 'resume',
  INVOICE: 'invoice',
  MEDICAL_REPORT: 'medical_report',
} as const;

export const DOCUMENT_TYPE_LABELS = {
  resume: 'Resume',
  invoice: 'Invoice',
  medical_report: 'Medical Report',
} as const;

export const SUPPORTED_FILE_TYPES = ['.pdf', '.txt', '.png', '.jpg', '.jpeg'];

export const MAX_FILE_SIZE_MB = 50;

export const EXTRACTION_STATUS = {
  PENDING: 'pending',
  PROCESSING: 'processing',
  COMPLETED: 'completed',
  FAILED: 'failed',
} as const;
