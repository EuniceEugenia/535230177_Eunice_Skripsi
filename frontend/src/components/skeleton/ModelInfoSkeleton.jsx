import React from 'react';
import Skeleton from './Skeleton';
import ChartSkeleton from './ChartSkeleton';

const ModelInfoSkeleton = () => (
  <div className="max-w-6xl mx-auto space-y-8">
    {/* Title */}
    <div className="space-y-2">
      <Skeleton className="h-8 w-72 rounded-lg" />
      <Skeleton className="h-4 w-full max-w-xl rounded" />
    </div>

    {/* Visual Diagnostic 2 Columns */}
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
      <div className="bg-gradient-to-r from-primary/70 to-secondary/70 px-6 py-4">
        <Skeleton className="h-6 w-48 rounded bg-white/40" />
      </div>
      <div className="p-6 grid grid-cols-1 md:grid-cols-2 gap-8">
        <div className="bg-gray-50 rounded-xl p-6 space-y-4">
          <div className="flex justify-between items-center mb-2">
            <Skeleton className="h-5 w-36 rounded" />
            <Skeleton className="h-9 w-32 rounded-lg" />
          </div>
          <div className="grid grid-cols-2 gap-3 w-64 h-64 mx-auto py-2">
            <Skeleton className="rounded-lg h-full" />
            <Skeleton className="rounded-lg h-full" />
            <Skeleton className="rounded-lg h-full" />
            <Skeleton className="rounded-lg h-full" />
          </div>
        </div>
        <ChartSkeleton height="320px" title="ROC Curve Comparison" />
      </div>
    </div>

    {/* Metrics Table Placeholder */}
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 space-y-4">
      <Skeleton className="h-6 w-52 rounded" />
      <div className="space-y-3">
        <Skeleton className="h-12 w-full rounded-lg" />
        <Skeleton className="h-12 w-full rounded-lg" />
      </div>
    </div>
  </div>
);

export default ModelInfoSkeleton;
