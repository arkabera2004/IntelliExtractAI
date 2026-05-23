import React, { useCallback, useState } from 'react';
import { Upload, File } from 'lucide-react';
import { SUPPORTED_FILE_TYPES, MAX_FILE_SIZE_MB, DOCUMENT_TYPE_LABELS } from '@/constants/api';
import { DocumentType } from '@/types/extraction';

interface FileUploadAreaProps {
  onFileSelect: (file: File, documentType: DocumentType) => void;
  isLoading?: boolean;
  selectedType: DocumentType;
  onTypeChange: (type: DocumentType) => void;
}

export const FileUploadArea: React.FC<FileUploadAreaProps> = ({
  onFileSelect,
  isLoading = false,
  selectedType,
  onTypeChange,
}) => {
  const [dragActive, setDragActive] = useState(false);
  const [error, setError] = useState<string>('');

  const handleDrag = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  }, []);

  const validateFile = (file: File): boolean => {
    setError('');

    const ext = `.${file.name.split('.').pop()?.toLowerCase()}`;
    if (!SUPPORTED_FILE_TYPES.includes(ext)) {
      setError(`File type ${ext} not supported. Allowed: ${SUPPORTED_FILE_TYPES.join(', ')}`);
      return false;
    }

    const sizeMB = file.size / (1024 * 1024);
    if (sizeMB > MAX_FILE_SIZE_MB) {
      setError(`File size ${sizeMB.toFixed(1)}MB exceeds ${MAX_FILE_SIZE_MB}MB limit`);
      return false;
    }

    return true;
  };

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    const files = e.dataTransfer.files;
    if (files && files[0]) {
      const file = files[0];
      if (validateFile(file)) {
        onFileSelect(file, selectedType);
      }
    }
  }, [selectedType, onFileSelect]);

  const handleFileInput = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      if (validateFile(file)) {
        onFileSelect(file, selectedType);
      }
    }
  };

  return (
    <div className="space-y-4">
      {/* Document Type Selector */}
      <div>
        <label className="block text-sm font-semibold text-slate-700 mb-2">Document Type</label>
        <div className="grid grid-cols-3 gap-2">
          {Object.entries(DOCUMENT_TYPE_LABELS).map(([value, label]) => (
            <button
              key={value}
              onClick={() => onTypeChange(value as DocumentType)}
              className={`px-4 py-2 rounded-lg font-medium transition-all ${
                selectedType === value
                  ? 'bg-blue-600 text-white shadow-lg'
                  : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
              }`}
              disabled={isLoading}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* Upload Area */}
      <div
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
        className={`relative border-2 border-dashed rounded-xl p-8 transition-all ${
          dragActive
            ? 'border-blue-500 bg-blue-50'
            : 'border-slate-300 bg-slate-50 hover:border-slate-400'
        } ${isLoading ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'}`}
      >
        <input
          type="file"
          onChange={handleFileInput}
          accept={SUPPORTED_FILE_TYPES.join(',')}
          disabled={isLoading}
          className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
        />

        <div className="flex flex-col items-center justify-center text-center">
          <Upload className="mb-3 text-slate-400" size={40} />
          <h3 className="text-lg font-semibold text-slate-900 mb-1">Drop your file here</h3>
          <p className="text-sm text-slate-600">
            or click to browse from your computer
          </p>
          <p className="text-xs text-slate-500 mt-2">
            Supported: {SUPPORTED_FILE_TYPES.join(', ')} • Max {MAX_FILE_SIZE_MB}MB
          </p>
        </div>
      </div>

      {/* Error Message */}
      {error && (
        <div className="p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-700">
          {error}
        </div>
      )}
    </div>
  );
};
