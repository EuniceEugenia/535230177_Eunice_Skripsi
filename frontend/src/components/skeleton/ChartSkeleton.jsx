import React from 'react';
import Skeleton from './Skeleton';

const ChartSkeleton = ({ height = '320px', title = '' }) => (
  <div className="bg-gray-50 rounded-xl p-6 flex flex-col justify-between">
    <div className="flex items-center justify-between mb-4">
      {title ? (
        <span className="font-semibold text-gray-700">{title}</span>
      ) : (
        <Skeleton className="h-5 w-44 rounded-md" />
      )}
      <Skeleton className="h-9 w-32 rounded-lg" />
    </div>
    <div 
      className="w-full flex items-end justify-between gap-3 px-4 py-6 border border-dashed border-gray-200 rounded-lg bg-white/70"
      style={{ height }}
    >
      <Skeleton className="h-[30%] w-full rounded-t" />
      <Skeleton className="h-[65%] w-full rounded-t" />
      <Skeleton className="h-[45%] w-full rounded-t" />
      <Skeleton className="h-[80%] w-full rounded-t" />
      <Skeleton className="h-[55%] w-full rounded-t" />
      <Skeleton className="h-[70%] w-full rounded-t" />
    </div>
    <div className="mt-4 flex gap-3">
      <Skeleton className="h-3 w-28 rounded" />
      <Skeleton className="h-3 w-36 rounded" />
    </div>
  </div>
);

export default ChartSkeleton;
