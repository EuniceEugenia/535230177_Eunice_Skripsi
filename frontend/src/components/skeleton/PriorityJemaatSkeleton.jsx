import React from 'react';
import Skeleton from './Skeleton';
import TableSkeleton from './TableSkeleton';

const PriorityJemaatSkeleton = () => (
  <div className="space-y-6 max-w-7xl mx-auto">
    {/* Header */}
    <div className="space-y-2">
      <Skeleton className="h-8 w-64 rounded-lg" />
      <Skeleton className="h-4 w-96 max-w-full rounded" />
    </div>

    {/* Tabs */}
    <div className="flex gap-2 border-b border-gray-200 pb-2">
      <Skeleton className="h-9 w-36 rounded-lg" />
      <Skeleton className="h-9 w-40 rounded-lg" />
    </div>

    {/* Filters bar */}
    <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm flex flex-wrap gap-4 items-center justify-between">
      <Skeleton className="h-10 w-64 rounded-lg" />
      <div className="flex gap-3 flex-wrap">
        <Skeleton className="h-10 w-36 rounded-lg" />
        <Skeleton className="h-10 w-36 rounded-lg" />
        <Skeleton className="h-10 w-40 rounded-lg" />
      </div>
    </div>

    {/* Table */}
    <TableSkeleton rows={10} cols={6} />

    {/* Pagination footer */}
    <div className="flex justify-between items-center pt-2">
      <Skeleton className="h-4 w-40 rounded" />
      <div className="flex gap-2">
        <Skeleton className="h-8 w-8 rounded" />
        <Skeleton className="h-8 w-8 rounded" />
        <Skeleton className="h-8 w-8 rounded" />
      </div>
    </div>
  </div>
);

export default PriorityJemaatSkeleton;
