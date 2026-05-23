import axios, { AxiosInstance } from 'axios';
import { API_BASE_URL, API_V1_PREFIX } from '@/constants/api';
import { Extraction, ExtractionListResponse, DocumentType } from '@/types/extraction';

const API_ENDPOINT = `${API_BASE_URL}${API_V1_PREFIX}`;

class ApiClient {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: API_ENDPOINT,
      timeout: 120000, // 2 minutes timeout for large file uploads
    });

    // Request interceptor to set Content-Type for non-FormData requests
    this.client.interceptors.request.use((config) => {
      // Only set Content-Type for non-FormData requests
      if (!(config.data instanceof FormData)) {
        config.headers['Content-Type'] = 'application/json';
      }
      return config;
    });

    // Error interceptor
    this.client.interceptors.response.use(
      (response) => response,
      (error) => {
        // Better error handling
        if (error.response) {
          // Server responded with error status
          console.error('API Error:', error.response.status, error.response.data);
        } else if (error.request) {
          // Request made but no response
          console.error('API Error: No response from server', error.request);
        } else {
          console.error('API Error:', error.message);
        }
        return Promise.reject(error);
      }
    );
  }

  async uploadAndExtract(file: File, documentType: DocumentType): Promise<Extraction> {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('document_type', documentType);

    try {
      console.log('Uploading file:', {
        filename: file.name,
        size: file.size,
        type: file.type,
        documentType: documentType,
      });

      // Post with explicit FormData headers (let axios set Content-Type with boundary)
      const response = await this.client.post<Extraction>('/extractions', formData, {
        headers: {
          // Don't set Content-Type - let axios handle it with FormData
          // It will automatically set: Content-Type: multipart/form-data; boundary=...
        },
      });

      console.log('Upload successful:', response.data);
      return response.data;
    } catch (error: any) {
      console.error('Upload error details:', {
        status: error.response?.status,
        statusText: error.response?.statusText,
        data: error.response?.data,
        message: error.message,
      });

      if (error.response?.status === 422) {
        throw new Error('Invalid file or document type. Please check and try again.');
      } else if (error.response?.status === 400) {
        throw new Error(error.response?.data?.detail || 'Bad request. Please check your file.');
      } else if (error.response?.status === 413) {
        throw new Error('File is too large. Maximum size is 50MB.');
      }

      if (error instanceof Error) {
        throw new Error(`Upload failed: ${error.message}`);
      }
      throw error;
    }
  }

  async getExtractions(skip: number = 0, limit: number = 20, documentType?: string): Promise<ExtractionListResponse> {
    try {
      const params: any = { skip, limit };
      if (documentType) {
        params.document_type = documentType;
      }

      const response = await this.client.get<ExtractionListResponse>('/extractions', { params });
      return response.data;
    } catch (error) {
      if (error instanceof Error) {
        throw new Error(`Failed to fetch extractions: ${error.message}`);
      }
      throw error;
    }
  }

  async getExtraction(extractionId: string): Promise<Extraction> {
    try {
      if (!extractionId) {
        throw new Error('Extraction ID is required');
      }
      const response = await this.client.get<Extraction>(`/extractions/${extractionId}`);
      return response.data;
    } catch (error) {
      if (error instanceof Error) {
        throw new Error(`Failed to fetch extraction: ${error.message}`);
      }
      throw error;
    }
  }

  async deleteExtraction(extractionId: string): Promise<void> {
    try {
      if (!extractionId) {
        throw new Error('Extraction ID is required');
      }
      await this.client.delete(`/extractions/${extractionId}`);
    } catch (error) {
      if (error instanceof Error) {
        throw new Error(`Failed to delete extraction: ${error.message}`);
      }
      throw error;
    }
  }
}

export const apiClient = new ApiClient();
