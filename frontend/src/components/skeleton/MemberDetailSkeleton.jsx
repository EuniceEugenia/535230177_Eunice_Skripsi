import React from 'react';
import Skeleton from './Skeleton';

const MemberDetailSkeleton = () => (
  <div className="space-y-6">
    {/* Profile Card Header */}
    <div className="bg-gradient-to-r from-purple-800/60 to-pink-800/60 p-6 rounded-xl shadow-sm">
      <Skeleton className="h-8 w-60 rounded-lg bg-white/40 mb-3" />
      <div className="flex gap-4">
        <Skeleton className="h-4 w-28 rounded bg-white/30" />
        <Skeleton className="h-4 w-36 rounded bg-white/30" />
        <Skeleton className="h-4 w-52 rounded bg-white/30" />
      </div>
    </div>

    {/* Features Grid */}
    <div>
      <Skeleton className="h-6 w-52 rounded mb-3" />
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-4">
        {Array.from({ length: 10 }).map((_, i) => (
          <div key={i} className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm space-y-2">
            <Skeleton className="h-3 w-20 rounded" />
            <Skeleton className="h-7 w-16 rounded" />
            <Skeleton className="h-3 w-24 rounded" />
          </div>
        ))}
      </div>
    </div>

    {/* Prediction Card */}
    <div className="bg-white p-6 rounded-xl border border-gray-200 shadow-sm space-y-4">
      <Skeleton className="h-6 w-48 rounded" />
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="p-4 rounded-lg bg-gray-50 border border-gray-100 space-y-2">
          <Skeleton className="h-4 w-32 rounded" />
          <Skeleton className="h-8 w-24 rounded" />
        </div>
        <div className="p-4 rounded-lg bg-gray-50 border border-gray-100 space-y-2">
          <Skeleton className="h-4 w-32 rounded" />
          <Skeleton className="h-8 w-24 rounded" />
        </div>
      </div>
    </div>

    {/* SHAP Chart Placeholder */}
    <div className="bg-white p-6 rounded-xl border border-gray-200 shadow-sm space-y-4">
      <div className="flex justify-between items-center">
        <Skeleton className="h-6 w-56 rounded" />
        <Skeleton className="h-9 w-36 rounded-lg" />
      </div>
      <div className="h-80 w-full bg-gray-50 rounded-lg border border-dashed border-gray-200 flex items-center justify-center">
        <Skeleton className="h-64 w-[90%] rounded" />
      </div>
    </div>
  </div>
);

export default MemberDetailSkeleton;
