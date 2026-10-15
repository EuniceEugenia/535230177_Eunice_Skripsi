import React from 'react';
import { Info } from 'lucide-react';

const TooltipIcon = ({ text }) => (
  <div className="group relative inline-block ml-1 align-middle">
    <Info className="w-4 h-4 text-gray-400 hover:text-primary cursor-help" />
    <div className="opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200 absolute z-50 w-56 sm:w-64 p-2.5 bg-gray-900 text-white text-xs rounded-md shadow-lg bottom-full left-1/2 -translate-x-8 mb-2 pointer-events-none">
      {text}
      <div className="absolute top-full left-8 -translate-x-1/2 border-4 border-transparent border-t-gray-900"></div>
    </div>
  </div>
);

export default TooltipIcon;
