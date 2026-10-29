import React from 'react';

/**
 * LoadingScreen - Komponen full-screen loading berkonsep Branded Minimalist Gradient Spinner (Opsi A).
 * Tampilan bersih, ringan, dan elegan dengan spinner SVG bergradasi ungu (#7A3691) ke magenta (#CD2179).
 * 
 * @param {string} message - Judul status verifikasi/loading
 * @param {string} submessage - Deskripsi pelengkap status
 */
const LoadingScreen = ({
  message = 'Memeriksa sesi...',
  submessage = 'Menghubungkan ke sistem dashboard...'
}) => {
  return (
    <div className="flex min-h-screen w-full flex-col items-center justify-center bg-bg p-4 font-sans select-none">
      <div className="flex flex-col items-center animate-in fade-in duration-300">
        
        {/* Logo GKB dengan Soft Shadow */}
        <div className="relative mb-6">
          <img
            src="/logo.jpg"
            alt="Logo GKB"
            className="h-14 w-14 rounded-full object-contain p-0.5 shadow-sm ring-1 ring-gray-200/80 bg-white"
          />
        </div>

        {/* Minimalist SVG Gradient Spinner */}
        <div className="relative mb-5 flex items-center justify-center">
          <svg
            className="h-10 w-10 animate-spin"
            viewBox="0 0 50 50"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
          >
            <defs>
              <linearGradient id="gkb-spinner-gradient" x1="0%" y1="0%" x2="100%" y2="100%">
                <stop offset="0%" stopColor="#7A3691" />
                <stop offset="100%" stopColor="#CD2179" />
              </linearGradient>
            </defs>
            {/* Background Track Circle */}
            <circle
              cx="25"
              cy="25"
              r="20"
              stroke="#E5E7EB"
              strokeWidth="4"
              strokeLinecap="round"
            />
            {/* Active Spinning Gradient Arc */}
            <circle
              cx="25"
              cy="25"
              r="20"
              stroke="url(#gkb-spinner-gradient)"
              strokeWidth="4"
              strokeLinecap="round"
              strokeDasharray="80 120"
            />
          </svg>
        </div>

        {/* Status Message */}
        <h2 className="text-sm font-semibold text-gray-700 tracking-normal">
          {message}
        </h2>

        {/* Submessage */}
        {submessage && (
          <p className="mt-1 text-xs text-gray-400">
            {submessage}
          </p>
        )}
      </div>
    </div>
  );
};

export default LoadingScreen;
