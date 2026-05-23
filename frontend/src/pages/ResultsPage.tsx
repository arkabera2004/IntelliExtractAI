import { useParams, useNavigate } from 'react-router-dom';
import { useQuery } from 'react-query';
import { apiClient } from '@/services/api';
import { Extraction, DocumentType } from '@/types/extraction';
import FieldCard from '@/components/ui/FieldCard';
import Skeleton, { SkeletonLoader } from '@/components/ui/Skeleton';
import StatusBadge from '@/components/ui/StatusBadge';
import { ArrowLeft, Download, Trash2, Home } from 'lucide-react';

export default function ResultsPage() {
  const { extractionId } = useParams<{ extractionId: string }>();
  const navigate = useNavigate();

  const { data: extraction, isLoading, error, refetch } = useQuery(
    ['extraction', extractionId],
    () => apiClient.getExtraction(extractionId!),
    {
      enabled: !!extractionId,
      // Refetch while processing, stop when completed or failed
      refetchInterval: (data) => {
        if (!data) return 2000; // Poll while loading
        if (data.status === 'processing' || data.status === 'pending') {
          return 2000; // Poll every 2 seconds while processing
        }
        return false; // Stop polling when done
      },
      refetchIntervalInBackground: true,
    }
  );

  const handleDelete = async () => {
    if (confirm('Are you sure you want to delete this extraction?')) {
      await apiClient.deleteExtraction(extractionId!);
      navigate('/history');
    }
  };

  const downloadJSON = () => {
    if (!extraction) return;
    const json = JSON.stringify(extraction, null, 2);
    const blob = new Blob([json], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `extraction-${extractionId}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (isLoading) {
    return (
      <div className="space-y-6">
        <SkeletonLoader />
      </div>
    );
  }

  if (error || !extraction) {
    return (
      <div className="text-center py-12">
        <p className="text-red-600 dark:text-red-400 mb-4">Failed to load extraction result</p>
        <button
          onClick={() => navigate('/')}
          className="btn-primary"
        >
          Back to Home
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <button
            onClick={() => navigate('/')}
            className="p-2 hover:bg-slate-100 dark:hover:bg-slate-800 rounded-lg transition-colors"
          >
            <Home className="w-5 h-5" />
          </button>
          <div>
            <h1 className="text-3xl font-bold text-slate-900 dark:text-white">Extraction Results</h1>
            <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">{extraction.filename}</p>
          </div>
        </div>
        <StatusBadge status={extraction.status} />
      </div>

      {/* Metadata */}
      <div className="card p-6 grid md:grid-cols-2 gap-6">
        <div>
          <p className="text-sm text-slate-600 dark:text-slate-400">Document Type</p>
          <p className="text-lg font-semibold capitalize">{extraction.document_type.replace('_', ' ')}</p>
        </div>
        <div>
          <p className="text-sm text-slate-600 dark:text-slate-400">Processing Time</p>
          <p className="text-lg font-semibold">{extraction.processing_time_ms}ms</p>
        </div>
        <div>
          <p className="text-sm text-slate-600 dark:text-slate-400">Created At</p>
          <p className="text-lg font-semibold">{new Date(extraction.created_at).toLocaleString()}</p>
        </div>
        <div>
          <p className="text-sm text-slate-600 dark:text-slate-400">ID</p>
          <p className="text-sm font-mono text-slate-700 dark:text-slate-300 truncate">{extraction.id}</p>
        </div>
      </div>

      {/* Extraction Results */}
      {extraction.status === 'completed' && extraction.extraction_result && (
        <div className="space-y-4">
          <h2 className="text-2xl font-bold">Extracted Data</h2>
          <div className="grid md:grid-cols-2 gap-4">
            {Object.entries(extraction.extraction_result).map(([key, field]: [string, any]) => (
              <FieldCard key={key} label={key} field={field} />
            ))}
          </div>
        </div>
      )}

      {extraction.status === 'failed' && extraction.error_message && (
        <div className="card p-6 bg-red-50 dark:bg-red-900/20 border-red-200 dark:border-red-800">
          <p className="text-red-700 dark:text-red-400 font-semibold mb-2">Extraction Failed</p>
          <p className="text-red-600 dark:text-red-500 text-sm">{extraction.error_message}</p>
        </div>
      )}

      {extraction.status === 'processing' && (
        <div className="card p-6 bg-blue-50 dark:bg-blue-900/20 border-blue-200 dark:border-blue-800">
          <p className="text-blue-700 dark:text-blue-400">Processing your document...</p>
        </div>
      )}

      {/* Actions */}
      <div className="flex gap-4 pt-6 border-t border-slate-200 dark:border-slate-700">
        <button
          onClick={downloadJSON}
          className="btn-primary flex items-center gap-2"
        >
          <Download className="w-4 h-4" />
          Download JSON
        </button>
        <button
          onClick={handleDelete}
          className="px-4 py-2 rounded-lg font-semibold transition-colors bg-red-50 dark:bg-red-900/20 text-red-600 dark:text-red-400 hover:bg-red-100 dark:hover:bg-red-900/40 flex items-center gap-2"
        >
          <Trash2 className="w-4 h-4" />
          Delete
        </button>
        <button
          onClick={() => navigate('/history')}
          className="btn-secondary"
        >
          View History
        </button>
      </div>
    </div>
  );
}
