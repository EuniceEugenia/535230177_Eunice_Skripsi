import React from 'react';
import { Users, AlertTriangle, CheckCircle, XCircle } from 'lucide-react';

const StatusFilterTabs = ({ currentStatus = 'semua', onChange, counts = {} }) => {
  const tabs = [
    {
      id: 'semua',
      label: 'Semua Jemaat',
      icon: <Users size={16} />,
      count: counts.semua ?? 0,
      badgeColor: 'bg-purple-100 text-purple-800'
    },
    {
      id: 'berisiko',
      label: 'Berisiko',
      icon: <AlertTriangle size={16} className="text-risk" />,
      count: counts.berisiko ?? 0,
      badgeColor: 'bg-pink-100 text-risk'
    },
    {
      id: 'aman',
      label: 'Aman',
      icon: <CheckCircle size={16} className="text-safe" />,
      count: counts.aman ?? 0,
      badgeColor: 'bg-emerald-100 text-emerald-800'
    },
    {
      id: 'tidak-aktif',
      label: 'Tidak Aktif',
      icon: <XCircle size={16} className="text-gray-500" />,
      count: counts.tidakAktif ?? 0,
      badgeColor: 'bg-gray-100 text-gray-700'
    }
  ];

  return (
    <div className="flex space-x-2 border-b border-gray-200 mb-6 overflow-x-auto no-scrollbar">
      {tabs.map((tab) => {
        const isActive = currentStatus === tab.id;
        return (
          <button
            key={tab.id}
            type="button"
            onClick={() => onChange(tab.id)}
            className={`py-3 sm:py-3.5 px-4 sm:px-6 text-sm sm:text-base font-semibold border-b-2 transition-all whitespace-nowrap inline-flex items-center gap-2 ${
              isActive
                ? 'border-primary text-primary bg-purple-50/40 rounded-t-lg'
                : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
            }`}
          >
            {tab.icon}
            <span>{tab.label}</span>
            <span
              className={`text-xs px-2 py-0.5 rounded-full font-bold transition-colors ${
                isActive ? 'bg-primary text-white' : tab.badgeColor
              }`}
            >
              {tab.count.toLocaleString('id-ID')}
            </span>
          </button>
        );
      })}
    </div>
  );
};

export default StatusFilterTabs;

