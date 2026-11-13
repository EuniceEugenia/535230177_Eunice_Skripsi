import React from 'react';
import { Info } from 'lucide-react';

const TooltipIcon = ({ text }) => (
  <div className="group relative inline-block ml-1 align-middle">
    <Info className="w-4 h-4 text-gray-400 hover:text-primary cursor-help" />
    <div className="opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200 absolute z-50 w-64 p-3 bg-gray-900/95 backdrop-blur-md text-white text-xs rounded-xl shadow-2xl bottom-full left-1/2 -translate-x-12 mb-2 pointer-events-none border border-gray-700 leading-relaxed">
      {text}
      <div className="absolute top-full left-12 -translate-x-1/2 w-2 h-2 bg-gray-900 rotate-45 border-b border-r border-gray-700 -mt-1"></div>
    </div>
  </div>
);

export default TooltipIcon;
