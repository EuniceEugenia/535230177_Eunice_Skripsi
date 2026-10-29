/**
 * Mendapatkan timestamp zona waktu Asia/Jakarta (WIB).
 * Menghasilkan:
 * - filenameTimestamp: YYYYMMDD_HHmmss
 * - displayTimestamp: DD/MM/YYYY HH:mm:ss WIB
 */
export const getWIBTimestamp = (date = new Date()) => {
  const formatter = new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Asia/Jakarta',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false
  });

  const parts = formatter.formatToParts(date);
  const partMap = {};
  parts.forEach(p => { partMap[p.type] = p.value; });

  const dateStr = `${partMap.year}${partMap.month}${partMap.day}`;
  const timeStr = `${partMap.hour}${partMap.minute}${partMap.second}`;

  return {
    filenameTimestamp: `${dateStr}_${timeStr}`,
    displayTimestamp: `${partMap.day}/${partMap.month}/${partMap.year} ${partMap.hour}:${partMap.minute}:${partMap.second} WIB`
  };
};

/**
 * Sanitasi nilai sel untuk CSV guna mencegah Formula Injection (CWE-1236)
 * dan menangani karakter khusus (koma, tanda petik ganda, newline).
 */
export const sanitizeForCSV = (val) => {
  if (val === null || val === undefined) return '';
  let str = String(val);

  // Cegah CSV Formula Injection jika sel diawali karakter operasi spreadsheet
  if (/^[=+\-@\t\r]/.test(str)) {
    str = `'${str}`;
  }

  // Jika mengandung tanda petik ganda, koma, atau newline, bungkus dengan tanda petik ganda
  if (/[",\n\r]/.test(str)) {
    str = `"${str.replace(/"/g, '""')}"`;
  }

  return str;
};

/**
 * Trigger pengunduhan file dari Blob di browser
 */
export const downloadBlob = (blob, filename) => {
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.setAttribute('download', filename);
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  setTimeout(() => URL.revokeObjectURL(url), 1000);
};

/**
 * Ekspor data Priority Jemaat ke format CSV
 */
export const exportPriorityCSV = ({ activeTab, modelChoice, filtered, rankMap }) => {
  const { filenameTimestamp } = getWIBTimestamp();

  let filename = '';
  let headers = [];
  let rows = [];

  if (activeTab === 'target') {
    const modelSlug = modelChoice === 'Random Forest' ? 'RandomForest' : 'XGBoost';
    filename = `GKB_PriorityJemaat_TargetFollowUp_${modelSlug}_${filenameTimestamp}.csv`;

    headers = [
      'Urutan',
      'Nomor',
      'Gender',
      'Wilayah',
      'Alamat',
      'Probability Berisiko',
      'Prediksi Risiko'
    ];

    rows = filtered.map(m => {
      const urutan = rankMap.get(m.nomor) || '';
      const prob = modelChoice === 'Random Forest' ? m.rf_probability : m.xgb_probability;
      const riskClass = modelChoice === 'Random Forest' ? m.rf_class : m.xgb_class;
      const probStr = prob != null ? `${(prob * 100).toFixed(2)}%` : 'N/A';
      const genderStr = (m.gender && String(m.gender).trim()) ? String(m.gender).trim() : 'Tidak Diketahui';
      const alamatStr = (m.alamat && String(m.alamat).trim()) ? String(m.alamat).trim() : 'Tidak Diketahui';

      return [
        urutan,
        m.nomor,
        genderStr,
        m.wilayah,
        alamatStr,
        probStr,
        riskClass
      ];
    });
  } else {
    // Tab Arsip Jemaat (Tidak Aktif)
    filename = `GKB_PriorityJemaat_ArsipTidakAktif_${filenameTimestamp}.csv`;

    headers = [
      'Urutan',
      'Nomor',
      'Gender',
      'Wilayah',
      'Alamat',
      'Status',
      'Keterangan'
    ];

    rows = filtered.map(m => {
      const genderStr = (m.gender && String(m.gender).trim()) ? String(m.gender).trim() : 'Tidak Diketahui';
      const alamatStr = (m.alamat && String(m.alamat).trim()) ? String(m.alamat).trim() : 'Tidak Diketahui';
      return [
        rankMap.get(m.nomor) || '',
        m.nomor,
        genderStr,
        m.wilayah,
        alamatStr,
        'Tidak Aktif',
        'Kehadiran Ibadah Umum 2025 = 0 kali'
      ];
    });
  }

  // Baris header yang telah disanitasi
  const headerLine = headers.map(sanitizeForCSV).join(',');
  // Baris-baris data yang telah disanitasi
  const dataLines = rows.map(row => row.map(sanitizeForCSV).join(','));

  // BOM UTF-8 (\uFEFF) agar Microsoft Excel membuka CSV dengan encoding UTF-8 tanpa karakter rusak
  const csvContent = '\uFEFF' + [headerLine, ...dataLines].join('\r\n');
  const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
  downloadBlob(blob, filename);

  return { filename, totalRows: rows.length };
};

/**
 * Ekspor data Priority Jemaat ke format XLSX (Excel) dengan multi-sheet (Data + Metadata)
 */
export const exportPriorityXLSX = async ({
  activeTab,
  modelChoice,
  filtered,
  rankMap,
  filters = {},
  modelMetrics = null
}) => {
  const XLSX = await import('xlsx/xlsx.mjs');
  const { filenameTimestamp, displayTimestamp } = getWIBTimestamp();

  const modelSlug = modelChoice === 'Random Forest' ? 'RandomForest' : 'XGBoost';
  const filename = activeTab === 'target'
    ? `GKB_PriorityJemaat_TargetFollowUp_${modelSlug}_${filenameTimestamp}.xlsx`
    : `GKB_PriorityJemaat_ArsipTidakAktif_${filenameTimestamp}.xlsx`;

  // 1. Data Sheet
  let dataForSheet = [];
  if (activeTab === 'target') {
    dataForSheet = filtered.map(m => {
      const urutan = rankMap.get(m.nomor) || '';
      const prob = modelChoice === 'Random Forest' ? m.rf_probability : m.xgb_probability;
      const riskClass = modelChoice === 'Random Forest' ? m.rf_class : m.xgb_class;
      const probStr = prob != null ? `${(prob * 100).toFixed(2)}%` : 'N/A';
      const genderStr = (m.gender && String(m.gender).trim()) ? String(m.gender).trim() : 'Tidak Diketahui';
      const alamatStr = (m.alamat && String(m.alamat).trim()) ? String(m.alamat).trim() : 'Tidak Diketahui';

      return {
        'Urutan': urutan,
        'Nomor': m.nomor,
        'Gender': genderStr,
        'Wilayah': m.wilayah,
        'Alamat': alamatStr,
        'Probability Berisiko': probStr,
        'Prediksi Risiko': riskClass
      };
    });
  } else {
    dataForSheet = filtered.map(m => {
      const genderStr = (m.gender && String(m.gender).trim()) ? String(m.gender).trim() : 'Tidak Diketahui';
      const alamatStr = (m.alamat && String(m.alamat).trim()) ? String(m.alamat).trim() : 'Tidak Diketahui';
      return {
        'Urutan': rankMap.get(m.nomor) || '',
        'Nomor': m.nomor,
        'Gender': genderStr,
        'Wilayah': m.wilayah,
        'Alamat': alamatStr,
        'Status': 'Tidak Aktif',
        'Keterangan': 'Kehadiran Ibadah Umum 2025 = 0 kali'
      };
    });
  }

  const wsData = XLSX.utils.json_to_sheet(dataForSheet);

  // Lebar kolom pada sheet data
  if (activeTab === 'target') {
    wsData['!cols'] = [
      { wch: 8 },  // Urutan
      { wch: 10 }, // Nomor
      { wch: 10 }, // Gender
      { wch: 12 }, // Wilayah
      { wch: 38 }, // Alamat
      { wch: 22 }, // Probability Berisiko
      { wch: 18 }  // Prediksi Risiko
    ];
  } else {
    wsData['!cols'] = [
      { wch: 8 },  // Urutan
      { wch: 10 }, // Nomor
      { wch: 10 }, // Gender
      { wch: 12 }, // Wilayah
      { wch: 38 }, // Alamat
      { wch: 15 }, // Status
      { wch: 40 }  // Keterangan
    ];
  }

  // 2. Metadata Sheet
  let thresholdVal = 'N/A';
  if (activeTab === 'target' && modelMetrics) {
    if (modelChoice === 'Random Forest' && modelMetrics.random_forest) {
      thresholdVal = String(modelMetrics.random_forest.threshold);
    } else if (modelChoice === 'XGBoost' && modelMetrics.xgboost) {
      thresholdVal = String(modelMetrics.xgboost.threshold);
    }
  }

  const metadataRows = [
    { 'Parameter': 'Nama Sistem', 'Nilai': 'GKB Attendance Risk Dashboard' },
    { 'Parameter': 'Halaman', 'Nilai': 'Priority Jemaat' },
    { 'Parameter': 'Kategori / Tab', 'Nilai': activeTab === 'target' ? 'Target Follow-Up (Berisiko & Aman)' : 'Arsip Jemaat (Tidak Aktif)' },
    { 'Parameter': 'Model Prediksi', 'Nilai': activeTab === 'target' ? modelChoice : 'N/A (Aturan Komputasional: Kehadiran 2025 = 0)' },
    { 'Parameter': 'Threshold Keputusan', 'Nilai': thresholdVal },
    { 'Parameter': 'Filter Wilayah', 'Nilai': filters.wilayah || 'Semua Wilayah' },
    { 'Parameter': 'Filter Status Risiko', 'Nilai': activeTab === 'target' ? (filters.riskClass || 'Semua Status') : 'Tidak Aktif' },
    { 'Parameter': 'Filter Pencarian Nomor', 'Nilai': filters.search || 'Tidak Ada' },
    { 'Parameter': 'Total Baris Terekspor', 'Nilai': dataForSheet.length },
    { 'Parameter': 'Waktu Ekspor (WIB)', 'Nilai': displayTimestamp },
    { 'Parameter': 'Catatan Metodologi', 'Nilai': 'Prediksi risiko dihasilkan oleh model komputasional sebagai alat bantu penentuan prioritas tindak lanjut pelayanan, bukan penetapan status mutlak jemaat.' }
  ];

  const wsMeta = XLSX.utils.json_to_sheet(metadataRows);
  wsMeta['!cols'] = [
    { wch: 25 },
    { wch: 75 }
  ];

  // Susun Workbook
  const wb = XLSX.utils.book_new();
  XLSX.utils.book_append_sheet(wb, wsData, 'Data Jemaat');
  XLSX.utils.book_append_sheet(wb, wsMeta, 'Informasi Ekspor');

  // Trigger download
  XLSX.writeFile(wb, filename);

  return { filename, totalRows: dataForSheet.length };
};
