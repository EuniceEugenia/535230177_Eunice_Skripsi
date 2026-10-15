import React from 'react';
import Skeleton from './Skeleton';
import KpiCardSkeleton from './KpiCardSkeleton';
import TableSkeleton from './TableSkeleton';

const OverviewSkeleton = () => (
  <div className="space-y-8 max-w-7xl mx-auto">
    {/* Header */}
    <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 border-b border-gray-200 pb-5">
      <div className="space-y-2">
        <Skeleton className="h-9 w-72 rounded-lg" />
        <Skeleton className="h-4 w-96 max-w-full rounded" />
      </div>
      <div className="flex gap-3">
        <Skeleton className="h-10 w-44 rounded-lg" />
        <Skeleton className="h-10 w-40 rounded-lg" />
      </div>
    </div>

    {/* 4 KPI Cards */}
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
      <KpiCardSkeleton />
      <KpiCardSkeleton />
      <KpiCardSkeleton />
      <KpiCardSkeleton />
    </div>

    {/* Table Section */}
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
      <div className="bg-gradient-to-r from-primary/70 to-secondary/70 px-6 py-4 flex justify-between items-center">
        <Skeleton className="h-6 w-56 rounded bg-white/40" />
      </div>
      <div className="p-6">
        <TableSkeleton rows={6} cols={5} />
      </div>
    </div>
  </div>
);

export default OverviewSkeleton;
