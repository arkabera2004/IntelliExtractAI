import { useMutation, useQuery, useQueryClient } from 'react-query';
import { apiClient } from '@/services/api';
import { Extraction, ExtractionListResponse, DocumentType } from '@/types/extraction';

export function useUploadExtraction() {
  const queryClient = useQueryClient();

  return useMutation(
    ({ file, documentType }: { file: File; documentType: DocumentType }) =>
      apiClient.uploadAndExtract(file, documentType),
    {
      onSuccess: () => {
        queryClient.invalidateQueries('extractions');
      },
    }
  );
}

export function useExtractions(skip: number = 0, limit: number = 20, documentType?: string) {
  return useQuery(
    ['extractions', skip, limit, documentType],
    () => apiClient.getExtractions(skip, limit, documentType),
    {
      keepPreviousData: true,
      staleTime: 5000,
    }
  );
}

export function useExtraction(extractionId: string) {
  return useQuery(
    ['extraction', extractionId],
    () => apiClient.getExtraction(extractionId),
    {
      enabled: !!extractionId,
      refetchInterval: (data) => {
        if (!data || data.status === 'processing') {
          return 2000; // Poll every 2 seconds if still processing
        }
        return false;
      },
    }
  );
}

export function useDeleteExtraction() {
  const queryClient = useQueryClient();

  return useMutation(
    (extractionId: string) => apiClient.deleteExtraction(extractionId),
    {
      onSuccess: () => {
        queryClient.invalidateQueries('extractions');
      },
    }
  );
}
