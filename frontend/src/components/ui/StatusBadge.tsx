import React from 'react';
import { ExtractionStatus } from '@/types/extraction';
import { CheckCircle, Clock, AlertCircle, Loader } from 'lucide-react';

interface StatusBadgeProps {
  status: ExtractionStatus;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status }) => {
  const config = {
    pending: {
      bg: 'bg-slate-100',
      text: 'text-slate-700',
      icon: Clock,
      label: 'Pending',
    },
    processing: {
      bg: 'bg-blue-100',
      text: 'text-blue-700',
      icon: Loader,
      label: 'Processing',
    },
    completed: {
      bg: 'bg-green-100',
      text: 'text-green-700',
      icon: CheckCircle,
      label: 'Completed',
    },
    failed: {
      bg: 'bg-red-100',
      text: 'text-red-700',
      icon: AlertCircle,
      label: 'Failed',
    },
  };

  const { bg, text, icon: Icon, label } = config[status];

  return (
    <span className={`inline-flex items-center gap-1 px-3 py-1 rounded-full text-sm font-medium ${bg} ${text}`}>
      <Icon size={16} className={status === 'processing' ? 'animate-spin' : ''} />
      {label}
    </span>
  );
};

export default StatusBadge;
