import { create } from 'zustand';

interface UIStore {
  selectedDocumentType: string;
  setSelectedDocumentType: (type: string) => void;

  uploadedFile: File | null;
  setUploadedFile: (file: File | null) => void;

  currentExtractionId: string | null;
  setCurrentExtractionId: (id: string | null) => void;

  showHistory: boolean;
  setShowHistory: (show: boolean) => void;
}

export const useUIStore = create<UIStore>((set) => ({
  selectedDocumentType: 'resume',
  setSelectedDocumentType: (type) => set({ selectedDocumentType: type }),

  uploadedFile: null,
  setUploadedFile: (file) => set({ uploadedFile: file }),

  currentExtractionId: null,
  setCurrentExtractionId: (id) => set({ currentExtractionId: id }),

  showHistory: false,
  setShowHistory: (show) => set({ showHistory: show }),
}));
