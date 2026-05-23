import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useMutation } from 'react-query';
import PremiumUploadArea from '@/components/upload/PremiumUploadArea';
import { apiClient } from '@/services/api';
import { Extraction, DocumentType } from '@/types/extraction';
import { FileCheck, Zap, Shield } from 'lucide-react';

export default function HomePage() {
  const [isLoading, setIsLoading] = useState(false);
  const [selectedType, setSelectedType] = useState<DocumentType>('resume');
  const navigate = useNavigate();

  const uploadMutation = useMutation(
    async ({ file, documentType }: { file: File; documentType: DocumentType }) => {
      setIsLoading(true);
      return apiClient.uploadAndExtract(file, documentType);
    },
    {
      onSuccess: (data: Extraction) => {
        setIsLoading(false);
        navigate(`/results/${data.id}`);
      },
      onError: (error: any) => {
        setIsLoading(false);
        console.error('Upload error:', error);
      },
    }
  );

  return (
    <div className="space-y-12">
      {/* Hero Section */}
      <section className="text-center space-y-4 py-12">
        <h1 className="text-5xl md:text-6xl font-bold bg-gradient-to-r from-blue-600 to-cyan-600 bg-clip-text text-transparent">
          Intellify
        </h1>
        <p className="text-xl text-slate-600 dark:text-slate-400">
          Enterprise AI-Powered Document Extraction
        </p>
        <p className="text-slate-500 dark:text-slate-500 max-w-2xl mx-auto">
          Extract structured data from documents with industry-leading accuracy. Powered by advanced OCR, Gemini AI, and confidence scoring.
        </p>
      </section>

      {/* Upload Section */}
      <section>
        <PremiumUploadArea
          isLoading={isLoading}
          selectedType={selectedType}
          onTypeChange={setSelectedType}
          onFileSelect={(file, docType) => uploadMutation.mutate({ file, documentType: docType })}
        />
        {uploadMutation.isError && (
          <div className="mt-4 p-4 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg text-red-700 dark:text-red-400">
            <p className="font-semibold">Upload failed. Please try again.</p>
            <p className="text-sm mt-1">
              {uploadMutation.error?.message || 'An error occurred during upload'}
            </p>
          </div>
        )}
      </section>

      {/* Features Section */}
      <section className="grid md:grid-cols-3 gap-8 py-12">
        <div className="card p-6 space-y-4">
          <FileCheck className="w-12 h-12 text-blue-600" />
          <h3 className="text-lg font-semibold">Multiple Formats</h3>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Support for PDF, TXT, PNG, JPG, and JPEG files with automatic format detection.
          </p>
        </div>

        <div className="card p-6 space-y-4">
          <Zap className="w-12 h-12 text-yellow-600" />
          <h3 className="text-lg font-semibold">Lightning Fast</h3>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Enterprise-grade performance with millisecond-level extraction times.
          </p>
        </div>

        <div className="card p-6 space-y-4">
          <Shield className="w-12 h-12 text-green-600" />
          <h3 className="text-lg font-semibold">Confidence Scoring</h3>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Advanced confidence metrics on every extracted field for quality assurance.
          </p>
        </div>
      </section>
    </div>
  );
}
