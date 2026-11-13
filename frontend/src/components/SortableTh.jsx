import React from 'react';
import { ArrowUp, ArrowDown, ArrowUpDown } from 'lucide-react';

const SortableTh = ({ field, currentSort, currentDirection, onSort, label, title, className = '' }) => {
  const isActive = currentSort === field;
  return (
    <th
      onClick={() => onSort(field)}
      title={title}
      className={`px-6 py-4 font-semibold text-sm cursor-pointer select-none group transition-colors hover:bg-white/10 ${className}`}
      aria-sort={isActive ? (currentDirection === 'asc' ? 'ascending' : 'descending') : 'none'}
    >
      <div className="inline-flex items-center gap-1.5">
        <span>{label}</span>
        <span className="text-white/70 group-hover:text-white transition-colors">
          {isActive ? (
            currentDirection === 'asc' ? (
              <ArrowUp size={14} className="text-white font-bold" />
            ) : (
              <ArrowDown size={14} className="text-white font-bold" />
            )
          ) : (
            <ArrowUpDown size={14} className="opacity-40 group-hover:opacity-100" />
          )}
        </span>
      </div>
    </th>
  );
};

export default SortableTh;

