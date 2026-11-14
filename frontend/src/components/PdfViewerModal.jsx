import React, { useEffect } from 'react';
import { BookOpen, Download, ExternalLink, X } from 'lucide-react';

const PDF_PATH = '/docs/User_Manual_GKB_Attendance_Risk_Dashboard.pdf';

const PdfViewerModal = ({ isOpen, onClose }) => {
  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.key === 'Escape' && isOpen) {
        onClose();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  return (
    <div 
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-2 sm:p-4 md:p-6 animate-in fade-in duration-200"
      onClick={onClose}
    >
      <div 
        className="bg-white rounded-2xl shadow-2xl flex flex-col w-full max-w-5xl h-[92vh] overflow-hidden border border-gray-200"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header Modal */}
        <div className="px-5 py-3.5 bg-gradient-to-r from-primary via-purple-700 to-secondary text-white flex items-center justify-between shrink-0 shadow-sm">
          <div className="flex items-center space-x-3 min-w-0">
            <div className="p-2 bg-white/10 rounded-lg shrink-0">
              <BookOpen size={20} className="text-white" />
            </div>
            <div className="min-w-0">
              <h2 className="text-base sm:text-lg font-bold truncate leading-tight">
                Buku Panduan Pengguna (User Manual Book)
              </h2>
              <p className="text-xs text-purple-200 truncate">
                Sistem Peringatan Dini Penurunan Keaktifan Presensi Jemaat &bull; Format Standar A4
              </p>
            </div>
          </div>

          <div className="flex items-center space-x-2 shrink-0">
            {/* Tombol Unduh PDF */}
            <a
              href={PDF_PATH}
              download="User_Manual_GKB_Attendance_Risk_Dashboard.pdf"
              className="inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-white/20 hover:bg-white/30 text-white text-xs font-semibold transition-colors shadow-sm"
              title="Unduh Berkas PDF"
            >
              <Download size={14} />
              <span className="hidden sm:inline">Unduh PDF</span>
            </a>

            {/* Tombol Buka di Tab Baru */}
            <a
              href={PDF_PATH}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-white/20 hover:bg-white/30 text-white text-xs font-semibold transition-colors shadow-sm"
              title="Buka PDF di Tab Baru"
            >
              <ExternalLink size={14} />
              <span className="hidden sm:inline">Tab Baru</span>
            </a>

            {/* Tombol Tutup */}
            <button
              onClick={onClose}
              className="p-1.5 rounded-lg text-white/80 hover:text-white hover:bg-white/20 transition-colors ml-1"
              title="Tutup (Esc)"
              aria-label="Tutup Modal"
            >
              <X size={20} />
            </button>
          </div>
        </div>

        {/* Area Tampilan PDF */}
        <div className="flex-1 w-full bg-gray-100 relative overflow-hidden">
          <iframe
            src={`${PDF_PATH}#toolbar=1&navpanes=1`}
            className="w-full h-full border-0"
            title="Pratinjau Dokumen Buku Panduan PDF"
          />
        </div>

        {/* Footer Modal Ringkas */}
        <div className="px-5 py-2.5 bg-gray-50 border-t border-gray-200 flex flex-col sm:flex-row items-center justify-between text-xs text-gray-500 shrink-0 gap-1">
          <span>Gereja Kristus Bogor &bull; Skripsi Teknik Informatika 2026/2027</span>
          <span className="text-[11px] text-gray-400">
            Jika pratinjau tidak muncul di peramban Anda, silakan klik tombol <strong>Unduh PDF</strong> di atas.
          </span>
        </div>
      </div>
    </div>
  );
};

export default PdfViewerModal;

