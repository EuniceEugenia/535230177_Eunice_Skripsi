import React from 'react';

const RiskBadge = ({ status }) => {
  if (status === 'Berisiko') {
    return (
      <span className="inline-flex items-center px-4 py-1.5 rounded-full text-base font-bold bg-pink-50 text-risk border border-pink-200">
        {status}
      </span>
    );
  }
  if (status === 'Tidak Aktif' || status === 'Sudah Tidak Aktif') {
    return (
      <span className="inline-flex items-center px-4 py-1.5 rounded-full text-base font-bold bg-gray-100 text-gray-500 border border-gray-200">
        {status}
      </span>
    );
  }
  return (
    <span className="inline-flex items-center px-4 py-1.5 rounded-full text-base font-bold bg-emerald-50 text-safe border border-emerald-200">
      {status}
    </span>
  );
};

export default RiskBadge;
