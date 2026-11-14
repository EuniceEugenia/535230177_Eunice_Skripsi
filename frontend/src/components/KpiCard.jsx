import React from 'react';
import { Link } from 'react-router-dom';

const KpiCard = ({ title, value, icon, badgeText, badgeColor, onClick, to }) => {
  const getBadgeStyle = () => {
    if (badgeColor === 'red') return 'bg-red-50 text-red-600';
    if (badgeColor === 'green') return 'bg-green-50 text-green-700';
    return 'bg-gray-100 text-gray-700';
  };

  const isInteractive = Boolean(onClick || to);
  const commonClasses = `bg-card border border-gray-100 rounded-2xl p-6 shadow-sm flex flex-col justify-between relative group hover:z-30 focus-within:z-30 ${
    isInteractive ? 'cursor-pointer hover:border-primary hover:shadow-md hover:-translate-y-0.5 transition-all' : ''
  }`;

  const content = (
    <>
      {/* Decorative corner background */}
      <div className="absolute inset-0 overflow-hidden rounded-2xl pointer-events-none">
        <div
          className={`absolute -top-6 -right-6 w-24 h-24 rounded-full opacity-10 transition-transform group-hover:scale-110 ${
            badgeColor === 'red' ? 'bg-red-500' : badgeColor === 'green' ? 'bg-green-500' : 'bg-primary'
          }`}
        ></div>
      </div>

      <div className="flex justify-between items-start mb-4 relative z-20">
        <h3 className="text-gray-800 text-base font-bold uppercase tracking-wider max-w-[80%] leading-snug">{title}</h3>
        {icon && (
          <div
            className={`p-2.5 rounded-full flex items-center justify-center transition-transform group-hover:scale-105 ${
              badgeColor === 'red'
                ? 'bg-red-50 text-red-500'
                : badgeColor === 'green'
                ? 'bg-green-50 text-green-600'
                : 'bg-purple-50 text-primary'
            }`}
          >
            {icon}
          </div>
        )}
      </div>

      <div className="flex justify-between items-end relative z-10 mt-2">
        <div className="text-4xl leading-none font-bold font-sans text-gray-900 tracking-tight">{value}</div>

        {badgeText && (
          <div className={`px-4 py-1.5 rounded-lg text-base font-bold ${getBadgeStyle()}`}>
            {badgeText}
          </div>
        )}
      </div>
    </>
  );

  if (to) {
    return (
      <Link to={to} className={commonClasses} aria-label="Lihat daftar jemaat">
        {content}
      </Link>
    );
  }

  return (
    <div className={commonClasses} onClick={onClick}>
      {content}
    </div>
  );
};

export default KpiCard;
