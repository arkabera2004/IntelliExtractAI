import React from 'react';
import { ConfidenceField } from '@/types/extraction';
import { ConfidenceBadge } from './ConfidenceBadge';

interface FieldCardProps {
  label: string;
  field: ConfidenceField;
}

export const FieldCard: React.FC<FieldCardProps> = ({ label, field }) => {
  return (
    <div className="bg-white p-4 rounded-lg border border-slate-200 shadow-sm hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between mb-2">
        <label className="text-sm font-semibold text-slate-700">{label}</label>
        <ConfidenceBadge level={field.confidence} />
      </div>

      <div className="mb-2">
        {field.value === null ? (
          <p className="text-slate-400 italic text-sm">Not extracted</p>
        ) : Array.isArray(field.value) ? (
          <ul className="list-disc list-inside text-sm text-slate-900">
            {field.value.map((item, idx) => (
              <li key={idx}>{typeof item === 'string' ? item : JSON.stringify(item)}</li>
            ))}
          </ul>
        ) : typeof field.value === 'object' ? (
          <pre className="bg-slate-50 p-2 rounded text-xs overflow-auto text-slate-900">
            {JSON.stringify(field.value, null, 2)}
          </pre>
        ) : (
          <p className="text-slate-900 text-sm font-medium">{String(field.value)}</p>
        )}
      </div>

      {field.note && (
        <p className="text-xs text-slate-500 italic border-t pt-2">{field.note}</p>
      )}
    </div>
  );
};

export default FieldCard;
