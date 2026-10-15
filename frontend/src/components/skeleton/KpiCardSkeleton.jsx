import React from 'react';
import Skeleton from './Skeleton';

const KpiCardSkeleton = () => (
  <div className="bg-card border border-gray-100 rounded-2xl p-6 shadow-sm flex flex-col justify-between">
    <div className="flex justify-between items-start mb-4">
      <Skeleton className="h-5 w-32 rounded-md" />
      <Skeleton className="h-10 w-10 rounded-full" />
    </div>
    <div className="flex justify-between items-end mt-2">
      <Skeleton className="h-9 w-20 rounded-lg" />
      <Skeleton className="h-8 w-16 rounded-lg" />
    </div>
    <div className="mt-3">
      <Skeleton className="h-4 w-40 rounded" />
    </div>
  </div>
);

export default KpiCardSkeleton;
