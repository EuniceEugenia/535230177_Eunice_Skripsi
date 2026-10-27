import React, { useState, useEffect } from 'react';
import { X, ZoomIn } from 'lucide-react';

const ZoomableImageCard = ({
  title,
  src,
  alt = title,
  maxHeight = 'max-h-[350px]',
  children = null,
  className = ''
}) => {
  const [isOpen, setIsOpen] = useState(false);

  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.key === 'Escape') setIsOpen(false);
    };
    if (isOpen) {
      window.addEventListener('keydown', handleKeyDown);
    }
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen]);

  return (
    <>
      <div className={`border border-gray-200 rounded-xl overflow-hidden shadow-sm flex flex-col bg-gray-50/50 ${className}`}>
        {/* Amber/Yellow Gradient Header */}
        <div className="bg-gradient-to-r from-[#F59E0B] to-[#F5D230] border-b border-transparent px-5 py-3 flex justify-between items-center">
          <h3 className="font-bold text-white drop-shadow-md text-sm sm:text-base truncate pr-2" title={title}>
            {title}
          </h3>
          <button
            type="button"
            onClick={() => setIsOpen(true)}
            className="text-xs text-white bg-white/20 hover:bg-white/30 font-semibold px-2.5 py-1 rounded-md shadow-sm backdrop-blur-sm border border-white/30 transition-colors flex items-center gap-1.5 flex-shrink-0 cursor-pointer"
            title="Klik untuk memperbesar gambar"
          >
            <ZoomIn className="w-3.5 h-3.5 drop-shadow-md" />
            <span className="drop-shadow-md">Klik untuk perbesar</span>
          </button>
        </div>

        {/* Card Body & Image */}
        <div className="p-4 flex-1 flex flex-col justify-center">
          <div 
            className="flex-1 flex items-center justify-center cursor-pointer hover:bg-gray-100/80 rounded-lg p-1 transition-colors group relative"
            onClick={() => setIsOpen(true)}
            title="Klik untuk memperbesar gambar"
          >
            <img 
              src={src} 
              alt={alt} 
              className={`w-full h-auto ${maxHeight} object-contain rounded-lg shadow-sm group-hover:scale-[1.01] transition-transform duration-200`} 
              loading="lazy"
            />
          </div>

          {/* Optional Extra Elements (e.g. guide/notes below image) */}
          {children}
        </div>
      </div>

      {/* Fullscreen Lightbox Modal */}
      {isOpen && (
        <div 
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4 sm:p-8"
          onClick={() => setIsOpen(false)}
        >
          <div className="relative max-w-6xl w-full h-full flex flex-col items-center justify-center">
            <button 
              type="button"
              className="absolute top-4 right-4 sm:-top-2 sm:-right-2 text-white bg-black/60 hover:bg-black p-2 rounded-full transition-colors z-10 cursor-pointer"
              onClick={() => setIsOpen(false)}
              title="Tutup (Esc)"
            >
              <X size={24} />
            </button>
            <img 
              src={src} 
              alt={`${alt} (Fullscreen)`} 
              className="max-w-full max-h-full object-contain rounded-lg shadow-2xl cursor-default"
              onClick={(e) => e.stopPropagation()}
            />
          </div>
        </div>
      )}
    </>
  );
};

export default ZoomableImageCard;
