import React from 'react';

const KpiCard = ({ title, value, icon, badgeText, badgeColor, trendText, trendColor, onClick }) => {
  return (
    <div 
      className={`bg-card border border-gray-100 rounded-2xl p-6 shadow-sm flex flex-col justify-between relative ${onClick ? 'cursor-pointer hover:border-primary hover:shadow-md transition-all' : ''}`}
      onClick={onClick}
    >
      {/* Decorative corner background (optional subtle color) */}
      <div className="absolute inset-0 overflow-hidden rounded-2xl pointer-events-none">
        <div className={`absolute -top-6 -right-6 w-24 h-24 rounded-full opacity-10 ${badgeColor === 'red' ? 'bg-red-500' : badgeColor === 'green' ? 'bg-green-500' : 'bg-primary'}`}></div>
      </div>
      
      <div className="flex justify-between items-start mb-4 relative z-10">
        <h3 className="text-gray-800 text-base font-bold uppercase tracking-wider max-w-[80%] leading-snug">{title}</h3>
        {icon && (
          <div className={`p-2.5 rounded-full flex items-center justify-center ${badgeColor === 'red' ? 'bg-red-50 text-red-500' : badgeColor === 'green' ? 'bg-green-50 text-green-600' : 'bg-purple-50 text-primary'}`}>
            {icon}
          </div>
        )}
      </div>
      
      <div className="flex justify-between items-end relative z-10 mt-2">
        <div className="text-4xl leading-none font-bold font-sans text-gray-900 tracking-tight">{value}</div>
        
        {badgeText && (
          <div className={`px-4 py-1.5 rounded-lg text-base font-bold ${badgeColor === 'red' ? 'bg-red-50 text-red-600' : 'bg-green-50 text-green-700'}`}>
            {badgeText}
          </div>
        )}
      </div>

      {trendText && (
        <div className={`text-sm mt-3 font-medium relative z-10 ${trendColor === 'green' ? 'text-green-600' : 'text-gray-500'}`}>
          {trendText}
        </div>
      )}
    </div>
  );
};

export default KpiCard;
