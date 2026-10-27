import React from 'react';
import { Download, FileSpreadsheet } from 'lucide-react';

/**
 * Komponen reusable untuk aksi ekspor berkas tabular (CSV dan XLSX).
 * Sesuai prinsip DRY, komponen ini dapat digunakan pada berbagai halaman dashboard
 * yang menyajikan data tabular dan membutuhkan fitur ekspor.
 *
 * @param {Function} onExportCSV - Handler klik ekspor CSV
 * @param {Function} onExportXLSX - Handler klik ekspor XLSX
 * @param {boolean} disabled - Status disable saat data kosong atau loading
 * @param {boolean} showCSV - Flag menampilkan tombol CSV (default: true)
 * @param {boolean} showXLSX - Flag menampilkan tombol XLSX (default: true)
 * @param {string} csvLabel - Label teks tombol CSV (default: "Ekspor CSV")
 * @param {string} xlsxLabel - Label teks tombol XLSX (default: "Ekspor XLSX")
 * @param {string} csvTitle - Tooltip pada tombol CSV
 * @param {string} xlsxTitle - Tooltip pada tombol XLSX
 * @param {string} className - Kelas CSS tambahan
 */
const ExportButtons = ({
  onExportCSV,
  onExportXLSX,
  disabled = false,
  showCSV = true,
  showXLSX = true,
  csvLabel = 'Ekspor CSV',
  xlsxLabel = 'Ekspor XLSX',
  csvTitle = 'Ekspor seluruh hasil filter saat ini ke CSV',
  xlsxTitle = 'Ekspor seluruh hasil filter saat ini ke Excel (XLSX) beserta sheet informasi metadata',
  className = ''
}) => {
  return (
    <div className={`flex items-center gap-2 ${className}`}>
      {showCSV && (
        <button
          type="button"
          onClick={onExportCSV}
          disabled={disabled}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-white border border-gray-300 rounded-lg text-sm font-semibold text-gray-700 hover:bg-gray-50 hover:text-primary hover:border-primary shadow-sm transition-all focus:outline-none focus:ring-2 focus:ring-primary/20 disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer"
          title={csvTitle}
        >
          <Download size={16} />
          <span>{csvLabel}</span>
        </button>
      )}
      {showXLSX && (
        <button
          type="button"
          onClick={onExportXLSX}
          disabled={disabled}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-white border border-gray-300 rounded-lg text-sm font-semibold text-emerald-700 hover:bg-emerald-50 hover:border-emerald-600 shadow-sm transition-all focus:outline-none focus:ring-2 focus:ring-emerald-600/20 disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer"
          title={xlsxTitle}
        >
          <FileSpreadsheet size={16} />
          <span>{xlsxLabel}</span>
        </button>
      )}
    </div>
  );
};

export default ExportButtons;
