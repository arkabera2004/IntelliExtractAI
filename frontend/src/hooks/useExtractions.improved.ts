/**
 * Production-grade extraction hooks with:
 * - Exponential backoff for polling
 * - Request cancellation on unmount
 * - Error recovery
 * - Request deduplication
 */

import { useQuery, useMutation, UseQueryOptions, UseMutationOptions } from '@tanstack/react-query';
import { useEffect, useRef, useCallback } from 'react';
import axios, { AxiosError, CancelTokenSource } from 'axios';
import { ApiClient } from '@/services/api';
import { Extraction, ExtractionListResponse } from '@/types/extraction';

const apiClient = new ApiClient();

// Exponential backoff configuration
const POLL_CONFIG = {
  INITIAL_INTERVAL_MS: 1000,
  MAX_INTERVAL_MS: 30000,
  BACKOFF_MULTIPLIER: 1.5,
  JITTER_FACTOR: 0.1,
};

/**
 * Hook to upload and extract from document
 */
export const useUploadExtraction = () => {
  const cancelSourceRef = useRef<CancelTokenSource | null>(null);

  const mutation = useMutation({
    mutationFn: async ({ file, documentType }: { file: File; documentType: string }) => {
      // Cancel previous request if exists
      if (cancelSourceRef.current) {
        cancelSourceRef.current.cancel('New upload started');
      }

      // Create new cancel token
      cancelSourceRef.current = axios.CancelToken.source();

      return apiClient.uploadAndExtract(file, documentType, cancelSourceRef.current.token);
    },
    onSuccess: (data) => {
      console.log('Upload successful:', data);
    },
    onError: (error: AxiosError) => {
      if (!axios.isCancel(error)) {
        console.error('Upload failed:', error);
      }
    },
  });

  // Cancel on unmount
  useEffect(() => {
    return () => {
      if (cancelSourceRef.current) {
        cancelSourceRef.current.cancel('Component unmounted');
      }
    };
  }, []);

  return mutation;
};

/**
 * Hook for polling extraction status with exponential backoff
 */
export const useExtractionPolling = (extractionId: string | null, enabled: boolean = true) => {
  const intervalRef = useRef<NodeJS.Timeout | null>(null);
  const pollCountRef = useRef(0);

  // Calculate next poll interval with exponential backoff
  const getNextInterval = (pollCount: number): number => {
    let interval = Math.min(
      POLL_CONFIG.INITIAL_INTERVAL_MS * Math.pow(POLL_CONFIG.BACKOFF_MULTIPLIER, pollCount),
      POLL_CONFIG.MAX_INTERVAL_MS
    );

    // Add jitter to prevent thundering herd
    const jitter = interval * POLL_CONFIG.JITTER_FACTOR * (Math.random() - 0.5);
    interval = Math.max(0, interval + jitter);

    return Math.floor(interval);
  };

  const query = useQuery<Extraction>({
    queryKey: ['extraction', extractionId],
    queryFn: async () => {
      if (!extractionId) throw new Error('No extraction ID');

      // Use lightweight status endpoint for polling
      const response = await apiClient.getExtractionStatus(extractionId);
      return response as Extraction;
    },
    enabled: !!extractionId && enabled,
    // Don't auto-refetch - we'll manage polling manually for backoff
    refetchInterval: false,
    retry: (failureCount) => {
      // Retry transient errors up to 5 times
      if (failureCount >= 5) return false;
      return true;
    },
  });

  // Manual polling with exponential backoff
  useEffect(() => {
    if (!extractionId || !enabled || !query.data) return;

    // Stop polling if extraction is complete or failed
    if (query.data.status !== 'pending' && query.data.status !== 'processing') {
      if (intervalRef.current) clearInterval(intervalRef.current);
      return;
    }

    // Setup polling interval
    const interval = getNextInterval(pollCountRef.current);

    intervalRef.current = setInterval(async () => {
      pollCountRef.current++;
      query.refetch();
    }, interval);

    return () => {
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, [extractionId, enabled, query]);

  // Reset poll count when extraction completes
  useEffect(() => {
    if (query.data?.status && !['pending', 'processing'].includes(query.data.status)) {
      pollCountRef.current = 0;
    }
  }, [query.data?.status]);

  return query;
};

/**
 * Hook to get extraction result
 */
export const useExtraction = (extractionId: string | null, pollUntilComplete: boolean = false) => {
  const cancelSourceRef = useRef<CancelTokenSource | null>(null);

  const query = useQuery({
    queryKey: ['extraction-detail', extractionId],
    queryFn: async () => {
      if (!extractionId) throw new Error('No extraction ID');

      if (cancelSourceRef.current) {
        cancelSourceRef.current.cancel('New request');
      }
      cancelSourceRef.current = axios.CancelToken.source();

      return apiClient.getExtraction(extractionId, cancelSourceRef.current.token);
    },
    enabled: !!extractionId,
    staleTime: pollUntilComplete ? 0 : 5 * 60 * 1000, // 5 min if not polling
    gcTime: 10 * 60 * 1000, // 10 min (formerly cacheTime)
    retry: 3,
  });

  // Optional: use polling hook if requested
  const polling = useExtractionPolling(extractionId, pollUntilComplete);

  useEffect(() => {
    return () => {
      if (cancelSourceRef.current) {
        cancelSourceRef.current.cancel('Component unmounted');
      }
    };
  }, []);

  return pollUntilComplete ? polling : query;
};

/**
 * Hook to list extractions with pagination
 */
export const useExtractions = (
  skip: number = 0,
  limit: number = 10,
  documentType?: string,
  options?: UseQueryOptions<ExtractionListResponse>
) => {
  const cancelSourceRef = useRef<CancelTokenSource | null>(null);

  const query = useQuery<ExtractionListResponse>({
    queryKey: ['extractions', skip, limit, documentType],
    queryFn: async () => {
      if (cancelSourceRef.current) {
        cancelSourceRef.current.cancel('New request');
      }
      cancelSourceRef.current = axios.CancelToken.source();

      return apiClient.getExtractions(
        { skip, limit, documentType },
        cancelSourceRef.current.token
      );
    },
    staleTime: 30 * 1000, // 30s
    gcTime: 5 * 60 * 1000, // 5 min
    ...options,
  });

  useEffect(() => {
    return () => {
      if (cancelSourceRef.current) {
        cancelSourceRef.current.cancel('Component unmounted');
      }
    };
  }, []);

  return query;
};

/**
 * Hook to delete extraction
 */
export const useDeleteExtraction = () => {
  return useMutation({
    mutationFn: (extractionId: string) => apiClient.deleteExtraction(extractionId),
    onSuccess: (_, extractionId) => {
      console.log('Deletion successful:', extractionId);
    },
  });
};

/**
 * Hook with retry logic and automatic backoff
 */
export const useExtractionWithRetry = (extractionId: string | null) => {
  const maxRetries = 5;
  const retryCountRef = useRef(0);

  const query = useQuery({
    queryKey: ['extraction-retry', extractionId],
    queryFn: async () => {
      if (!extractionId) throw new Error('No extraction ID');
      return apiClient.getExtraction(extractionId);
    },
    enabled: !!extractionId,
    retry: (failureCount, error) => {
      // Don't retry 404s (not found)
      if (axios.isAxiosError(error) && error.response?.status === 404) {
        return false;
      }

      if (failureCount >= maxRetries) {
        retryCountRef.current = 0;
        return false;
      }

      retryCountRef.current = failureCount + 1;
      return true;
    },
    retryDelay: (attemptIndex) => {
      // Exponential backoff: 1s, 2s, 4s, 8s, 16s
      return Math.min(1000 * Math.pow(2, attemptIndex), 16000);
    },
  });

  return {
    ...query,
    retryCount: retryCountRef.current,
  };
};
