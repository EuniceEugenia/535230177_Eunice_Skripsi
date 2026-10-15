import React from 'react';
import Skeleton from './Skeleton';
import KpiCardSkeleton from './KpiCardSkeleton';
import TableSkeleton from './TableSkeleton';

const PageSkeleton = () => (
  <div className="space-y-6 max-w-7xl mx-auto">
    <div className="flex flex-col gap-2">
      <Skeleton className="h-9 w-64 rounded-lg" />
      <Skeleton className="h-4 w-96 max-w-full rounded" />
    </div>
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
      <KpiCardSkeleton />
      <KpiCardSkeleton />
      <KpiCardSkeleton />
      <KpiCardSkeleton />
    </div>
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 space-y-4">
      <Skeleton className="h-6 w-48 rounded" />
      <TableSkeleton rows={4} cols={5} />
    </div>
  </div>
);

export default PageSkeleton;
