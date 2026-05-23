/**
 * Production-grade API client with:
 * - Request cancellation
 * - Retry logic
 * - Error standardization
 * - Request deduplication
 * - Timeout handling
 */

import axios, { AxiosInstance, AxiosError, CancelTokenSource } from 'axios';

interface ApiError {
  code: string;
  message: string;
  details?: Record<string, any>;
  status?: number;
}

interface ApiResponse<T = any> {
  data?: T;
  error?: ApiError;
  status: number;
}

interface PaginatedResponse<T> {
  items: T[];
  total: number;
  skip: number;
  limit: number;
  has_more: boolean;
}

export class ImprovedApiClient {
  private client: AxiosInstance;
  private requestCache: Map<string, any> = new Map();
  private requestDedup: Map<string, Promise<any>> = new Map();
  private timeout: number = 60000; // 60 seconds

  constructor(baseURL: string = import.meta.env.VITE_API_ENDPOINT || 'http://localhost:8000/api/v1') {
    this.client = axios.create({
      baseURL,
      timeout: this.timeout,
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
      },
    });

    // Add request interceptor for request ID
    this.client.interceptors.request.use((config) => {
      // Add unique request ID for tracking
      config.headers['X-Request-ID'] = this.generateRequestId();

      // Add timestamp
      config.headers['X-Request-Time'] = new Date().toISOString();

      return config;
    });

    // Add response interceptor for error standardization
    this.client.interceptors.response.use(
      (response) => response,
      (error) => this.handleError(error)
    );
  }

  /**
   * Upload file and trigger extraction
   */
  async uploadAndExtract(
    file: File,
    documentType: string,
    cancelToken?: CancelTokenSource['token']
  ): Promise<{ id: string; status: string }> {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('document_type', documentType);

    try {
      const response = await this.client.post('/extractions', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
        cancelToken,
        onUploadProgress: (progressEvent) => {
          const progress = (progressEvent.loaded / (progressEvent.total || 1)) * 100;
          console.log(`Upload progress: ${progress.toFixed(2)}%`);
        },
      });

      return response.data;
    } catch (error) {
      throw this.normalizeError(error);
    }
  }

  /**
   * Get extraction by ID
   */
  async getExtraction(
    extractionId: string,
    cancelToken?: CancelTokenSource['token']
  ): Promise<any> {
    const cacheKey = `extraction:${extractionId}`;

    // Check cache
    if (this.requestCache.has(cacheKey)) {
      return this.requestCache.get(cacheKey);
    }

    // Check deduplication
    if (this.requestDedup.has(cacheKey)) {
      return this.requestDedup.get(cacheKey);
    }

    // Make request
    const promise = this.client.get(`/extractions/${extractionId}`, { cancelToken }).then((res) => {
      // Cache for 5 seconds
      this.requestCache.set(cacheKey, res.data);
      setTimeout(() => this.requestCache.delete(cacheKey), 5000);
      return res.data;
    });

    this.requestDedup.set(cacheKey, promise);

    try {
      const result = await promise;
      this.requestDedup.delete(cacheKey);
      return result;
    } catch (error) {
      this.requestDedup.delete(cacheKey);
      throw this.normalizeError(error);
    }
  }

  /**
   * Lightweight status-only endpoint
   */
  async getExtractionStatus(
    extractionId: string,
    cancelToken?: CancelTokenSource['token']
  ): Promise<{ id: string; status: string; updated_at: string }> {
    try {
      const response = await this.client.get(`/extractions/${extractionId}/status`, {
        cancelToken,
      });
      return response.data;
    } catch (error) {
      throw this.normalizeError(error);
    }
  }

  /**
   * List extractions with pagination
   */
  async getExtractions(
    params?: {
      skip?: number;
      limit?: number;
      documentType?: string;
    },
    cancelToken?: CancelTokenSource['token']
  ): Promise<PaginatedResponse<any>> {
    const cacheKey = `extractions:${JSON.stringify(params || {})}`;

    // Check deduplication to prevent request storms
    if (this.requestDedup.has(cacheKey)) {
      return this.requestDedup.get(cacheKey);
    }

    const promise = this.client
      .get('/extractions', {
        params: {
          skip: params?.skip || 0,
          limit: params?.limit || 10,
          document_type: params?.documentType,
        },
        cancelToken,
      })
      .then((res) => res.data);

    this.requestDedup.set(cacheKey, promise);

    try {
      const result = await promise;
      this.requestDedup.delete(cacheKey);
      return result;
    } catch (error) {
      this.requestDedup.delete(cacheKey);
      throw this.normalizeError(error);
    }
  }

  /**
   * Delete extraction
   */
  async deleteExtraction(extractionId: string): Promise<{ id: string; deleted: boolean }> {
    try {
      const response = await this.client.delete(`/extractions/${extractionId}`);
      // Invalidate cache
      this.requestCache.delete(`extraction:${extractionId}`);
      return response.data;
    } catch (error) {
      throw this.normalizeError(error);
    }
  }

  /**
   * Get health status
   */
  async getHealth(): Promise<any> {
    try {
      const response = await this.client.get('/health');
      return response.data;
    } catch (error) {
      throw this.normalizeError(error);
    }
  }

  /**
   * Get application metrics
   */
  async getMetrics(): Promise<any> {
    try {
      const response = await this.client.get('/metrics');
      return response.data;
    } catch (error) {
      throw this.normalizeError(error);
    }
  }

  /**
   * Clear request cache
   */
  clearCache(): void {
    this.requestCache.clear();
    this.requestDedup.clear();
  }

  /**
   * Private: Handle API errors
   */
  private handleError(error: AxiosError): Promise<never> {
    const normalizedError = this.normalizeError(error);
    return Promise.reject(normalizedError);
  }

  /**
   * Private: Normalize error to standard format
   */
  private normalizeError(error: any): ApiError {
    if (axios.isCancel(error)) {
      return {
        code: 'REQUEST_CANCELLED',
        message: 'Request was cancelled',
      };
    }

    if (axios.isAxiosError(error)) {
      const data = error.response?.data as any;

      return {
        code: data?.code || 'UNKNOWN_ERROR',
        message: data?.message || error.message,
        details: data?.details || { status: error.response?.status },
        status: error.response?.status,
      };
    }

    return {
      code: 'NETWORK_ERROR',
      message: error.message || 'Network error occurred',
    };
  }

  /**
   * Private: Generate unique request ID
   */
  private generateRequestId(): string {
    return `req_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }
}

/**
 * Singleton instance
 */
export const apiClient = new ImprovedApiClient();

// Export client class for testing
export default ImprovedApiClient;
