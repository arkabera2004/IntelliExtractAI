import { useState } from 'react';
import { useQuery } from 'react-query';
import { useNavigate } from 'react-router-dom';
import { apiClient } from '@/services/api';
import { DocumentType } from '@/types/extraction';
import StatusBadge from '@/components/ui/StatusBadge';
import Skeleton, { FieldCardSkeleton } from '@/components/ui/Skeleton';
import { DOCUMENT_TYPE_LABELS } from '@/constants/api';
import { Eye, Trash2, Download } from 'lucide-react';

export default function HistoryPage() {
  const [selectedType, setSelectedType] = useState<DocumentType | undefined>();
  const [page, setPage] = useState(1);
  const navigate = useNavigate();
  const limit = 20;

  const { data, isLoading, error, refetch } = useQuery(
    ['extractions', page, selectedType],
    () =>
      apiClient.getExtractions((page - 1) * limit, limit, selectedType),
    { keepPreviousData: true }
  );

  const handleDelete = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (confirm('Delete this extraction?')) {
      await apiClient.deleteExtraction(id);
      refetch();
    }
  };

  const handleDownload = (item: any, e: React.MouseEvent) => {
    e.stopPropagation();
    const json = JSON.stringify(item, null, 2);
    const blob = new Blob([json], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `extraction-${item.id}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold">Extraction History</h1>
        <p className="text-slate-600 dark:text-slate-400 mt-2">
          View and manage all your document extractions
        </p>
      </div>

      {/* Filters */}
      <div className="flex gap-2 flex-wrap">
        <button
          onClick={() => {
            setSelectedType(undefined);
            setPage(1);
          }}
          className={`px-4 py-2 rounded-lg font-medium transition-colors ${
            !selectedType
              ? 'bg-blue-600 text-white'
              : 'bg-slate-200 dark:bg-slate-700 text-slate-900 dark:text-white'
          }`}
        >
          All
        </button>
        {Object.entries(DOCUMENT_TYPE_LABELS).map(([key, label]) => (
          <button
            key={key}
            onClick={() => {
              setSelectedType(key as DocumentType);
              setPage(1);
            }}
            className={`px-4 py-2 rounded-lg font-medium transition-colors ${
              selectedType === key
                ? 'bg-blue-600 text-white'
                : 'bg-slate-200 dark:bg-slate-700 text-slate-900 dark:text-white'
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {/* Table */}
      <div className="card overflow-hidden">
        {isLoading && !data ? (
          <div className="p-6 space-y-4">
            {[1, 2, 3].map((i) => (
              <FieldCardSkeleton key={i} />
            ))}
          </div>
        ) : error || !data || data.items.length === 0 ? (
          <div className="p-12 text-center text-slate-500">
            <p>No extractions found</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="border-b border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800">
                <tr>
                  <th className="px-6 py-3 text-left text-sm font-semibold">Filename</th>
                  <th className="px-6 py-3 text-left text-sm font-semibold">Type</th>
                  <th className="px-6 py-3 text-left text-sm font-semibold">Status</th>
                  <th className="px-6 py-3 text-left text-sm font-semibold">Created</th>
                  <th className="px-6 py-3 text-right text-sm font-semibold">Actions</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((item) => (
                  <tr
                    key={item.id}
                    onClick={() => navigate(`/results/${item.id}`)}
                    className="border-b border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-800/50 cursor-pointer transition-colors"
                  >
                    <td className="px-6 py-4 text-sm truncate">{item.filename}</td>
                    <td className="px-6 py-4 text-sm capitalize">{item.document_type.replace('_', ' ')}</td>
                    <td className="px-6 py-4">
                      <StatusBadge status={item.status} />
                    </td>
                    <td className="px-6 py-4 text-sm text-slate-600 dark:text-slate-400">
                      {new Date(item.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-6 py-4">
                      <div className="flex justify-end gap-2">
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            navigate(`/results/${item.id}`);
                          }}
                          className="p-2 hover:bg-blue-50 dark:hover:bg-blue-900/20 rounded-lg transition-colors text-blue-600 dark:text-blue-400"
                        >
                          <Eye className="w-4 h-4" />
                        </button>
                        <button
                          onClick={(e) => handleDownload(item, e)}
                          className="p-2 hover:bg-slate-100 dark:hover:bg-slate-700 rounded-lg transition-colors"
                        >
                          <Download className="w-4 h-4" />
                        </button>
                        <button
                          onClick={(e) => handleDelete(item.id, e)}
                          className="p-2 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-lg transition-colors text-red-600 dark:text-red-400"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Pagination */}
      {data && data.total > limit && (
        <div className="flex justify-center gap-2">
          <button
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            disabled={page === 1}
            className="px-4 py-2 rounded-lg border border-slate-200 dark:border-slate-700 disabled:opacity-50"
          >
            Previous
          </button>
          <span className="px-4 py-2">
            Page {page} of {Math.ceil(data.total / limit)}
          </span>
          <button
            onClick={() => setPage((p) => (page < Math.ceil(data.total / limit) ? p + 1 : p))}
            disabled={page === Math.ceil(data.total / limit)}
            className="px-4 py-2 rounded-lg border border-slate-200 dark:border-slate-700 disabled:opacity-50"
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
}
