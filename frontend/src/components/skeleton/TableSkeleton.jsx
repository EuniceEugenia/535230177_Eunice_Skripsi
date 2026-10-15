import React from 'react';
import Skeleton from './Skeleton';

const TableSkeleton = ({ rows = 5, cols = 5 }) => (
  <div className="overflow-x-auto border border-gray-200 rounded-xl bg-white">
    <div className="bg-gray-50 border-b border-gray-200 px-6 py-4 flex gap-6 items-center">
      {Array.from({ length: cols }).map((_, i) => (
        <Skeleton key={i} className="h-4 flex-1 rounded" />
      ))}
    </div>
    <div className="divide-y divide-gray-100">
      {Array.from({ length: rows }).map((_, rIdx) => (
        <div key={rIdx} className="px-6 py-4 flex gap-6 items-center">
          {Array.from({ length: cols }).map((_, cIdx) => (
            <Skeleton key={cIdx} className="h-5 flex-1 rounded" />
          ))}
        </div>
      ))}
    </div>
  </div>
);

export default TableSkeleton;
