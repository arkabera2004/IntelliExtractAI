import React from 'react';

export const SkeletonLoader: React.FC = () => {
  return (
    <div className="space-y-4">
      {[...Array(5)].map((_, i) => (
        <div key={i} className="bg-gradient-to-r from-slate-200 to-slate-100 rounded-lg h-20 animate-pulse" />
      ))}
    </div>
  );
};

export const FieldCardSkeleton: React.FC = () => {
  return (
    <div className="bg-white p-4 rounded-lg border border-slate-200 animate-pulse space-y-3">
      <div className="h-4 bg-slate-200 rounded w-1/3"></div>
      <div className="h-3 bg-slate-100 rounded w-full"></div>
      <div className="h-3 bg-slate-100 rounded w-5/6"></div>
      <div className="h-2 bg-slate-100 rounded w-1/4"></div>
    </div>
  );
};

// Default export for backward compatibility
const Skeleton = SkeletonLoader;
export default Skeleton;
