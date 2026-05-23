import React, { useCallback, useState, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Upload, File, CheckCircle, AlertCircle, Loader } from 'lucide-react';
import { SUPPORTED_FILE_TYPES, MAX_FILE_SIZE_MB, DOCUMENT_TYPE_LABELS } from '@/constants/api';
import { DocumentType } from '@/types/extraction';

interface PremiumUploadAreaProps {
  onFileSelect: (file: File, documentType: DocumentType) => void;
  isLoading?: boolean;
  selectedType: DocumentType;
  onTypeChange: (type: DocumentType) => void;
}

export const PremiumUploadArea: React.FC<PremiumUploadAreaProps> = ({
  onFileSelect,
  isLoading = false,
  selectedType,
  onTypeChange,
}) => {
  const [dragActive, setDragActive] = useState(false);
  const [error, setError] = useState<string>('');
  const [uploadProgress, setUploadProgress] = useState(0);
  const fileInputRef = useRef<HTMLInputElement>(null);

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
    <motion.div
      className="space-y-6"
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
    >
      {/* Document Type Selector */}
      <div className="space-y-3">
        <label className="block text-sm font-semibold text-slate-900">Document Type</label>
        <div className="grid grid-cols-3 gap-3">
          {Object.entries(DOCUMENT_TYPE_LABELS).map(([value, label]) => (
            <motion.button
              key={value}
              onClick={() => onTypeChange(value as DocumentType)}
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
              className={`px-4 py-3 rounded-lg font-medium transition-all relative overflow-hidden ${
                selectedType === value
                  ? 'bg-gradient-to-r from-blue-600 to-blue-700 text-white shadow-lg shadow-blue-600/20'
                  : 'bg-white border border-slate-200 text-slate-700 hover:border-slate-300 hover:bg-slate-50'
              }`}
              disabled={isLoading}
            >
              <motion.div
                className="absolute inset-0 bg-gradient-to-r from-transparent via-white to-transparent opacity-0"
                animate={selectedType === value ? { x: ['100%', '-100%'] } : {}}
                transition={{ duration: 2, repeat: Infinity }}
              />
              <span className="relative">{label}</span>
            </motion.button>
          ))}
        </div>
      </div>

      {/* Upload Area */}
      <motion.div
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
        className={`relative border-2 border-dashed rounded-2xl p-12 transition-all cursor-pointer ${
          dragActive
            ? 'border-blue-500 bg-blue-50/50 scale-105'
            : 'border-slate-300 bg-white hover:border-slate-400 hover:bg-slate-50/50'
        } ${isLoading ? 'opacity-50 cursor-not-allowed' : ''}`}
        animate={dragActive ? { scale: 1.02 } : { scale: 1 }}
      >
        {/* Animated background gradient */}
        <motion.div
          className="absolute inset-0 rounded-2xl opacity-0"
          animate={dragActive ? { opacity: 0.1 } : { opacity: 0 }}
          style={{
            background: 'linear-gradient(135deg, #3B82F6 0%, #8B5CF6 100%)',
          }}
        />

        <input
          ref={fileInputRef}
          type="file"
          onChange={handleFileInput}
          accept={SUPPORTED_FILE_TYPES.join(',')}
          disabled={isLoading}
          className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
        />

        <div className="flex flex-col items-center justify-center text-center relative z-10">
          <motion.div
            animate={dragActive ? { y: -10 } : { y: 0 }}
            transition={{ type: 'spring', stiffness: 300 }}
          >
            <motion.div
              className="mb-4 p-4 rounded-full bg-gradient-to-br from-blue-100 to-blue-50 inline-flex"
              animate={isLoading ? { rotate: 360 } : {}}
              transition={isLoading ? { duration: 2, repeat: Infinity, ease: 'linear' } : {}}
            >
              {isLoading ? (
                <Loader className="text-blue-600" size={32} />
              ) : (
                <Upload className="text-blue-600" size={32} />
              )}
            </motion.div>
          </motion.div>

          <motion.h3
            className="text-lg font-semibold text-slate-900 mb-2"
            animate={dragActive ? { scale: 1.05 } : { scale: 1 }}
          >
            {isLoading ? 'Uploading...' : 'Drop your file here'}
          </motion.h3>

          <p className="text-sm text-slate-600 mb-4">
            or click to browse from your computer
          </p>

          <div className="flex flex-wrap items-center justify-center gap-2 text-xs text-slate-500">
            <span className="px-3 py-1 bg-slate-100 rounded-full">
              {SUPPORTED_FILE_TYPES.join(', ')}
            </span>
            <span className="px-3 py-1 bg-slate-100 rounded-full">
              Max {MAX_FILE_SIZE_MB}MB
            </span>
          </div>

          {/* Upload Progress Bar */}
          <AnimatePresence>
            {isLoading && uploadProgress > 0 && (
              <motion.div
                className="w-full mt-6 max-w-xs"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
              >
                <div className="h-1 bg-slate-200 rounded-full overflow-hidden">
                  <motion.div
                    className="h-full bg-gradient-to-r from-blue-600 to-blue-700"
                    animate={{ width: `${uploadProgress}%` }}
                    transition={{ duration: 0.3 }}
                  />
                </div>
                <p className="text-xs text-slate-600 mt-2">{uploadProgress}% uploaded</p>
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </motion.div>

      {/* Error Message */}
      <AnimatePresence>
        {error && (
          <motion.div
            className="p-4 bg-red-50 border border-red-200 rounded-lg flex items-start gap-3"
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
          >
            <AlertCircle className="text-red-600 flex-shrink-0 mt-0.5" size={20} />
            <div>
              <p className="font-medium text-red-900">Upload Error</p>
              <p className="text-sm text-red-700 mt-1">{error}</p>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Info Box */}
      <motion.div
        className="p-4 bg-blue-50 border border-blue-200 rounded-lg"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.3 }}
      >
        <p className="text-sm text-blue-900">
          💡 <span className="font-medium">Pro Tip:</span> Use high-quality scans or digital PDFs for best results. Our AI supports multi-page documents.
        </p>
      </motion.div>
    </motion.div>
  );
};

export default PremiumUploadArea;
