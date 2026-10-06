import React from 'react';

const GradientCard = ({ title, children, className = '' }) => {
  return (
    <div className={`bg-white rounded-xl shadow-sm border border-gray-200 ${className}`}>
      <div className="bg-gradient-to-r from-primary to-secondary px-6 py-4 border-b border-transparent rounded-t-[11px]">
        <h2 className="text-xl font-bold text-white m-0 leading-tight">{title}</h2>
      </div>
      <div className="p-6">
        {children}
      </div>
    </div>
  );
};

export default GradientCard;
