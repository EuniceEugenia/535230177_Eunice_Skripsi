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
 * Normalisasi nilai teks profil jemaat (mis. gender/alamat) dengan fallback aman.
 */
export const formatMemberField = (val, fallback = 'Tidak Diketahui') => {
  if (val === null || val === undefined) return fallback;
  const trimmed = String(val).trim();
  return trimmed ? trimmed : fallback;
};

/**
 * Ekspor data Priority Jemaat ke format CSV
 */
export const exportPriorityCSV = ({
  statusFilter,
  activeTab,
  modelChoice = 'Random Forest',
  filtered,
  rankMap
}) => {
  const { filenameTimestamp } = getWIBTimestamp();
  const effectiveStatus = statusFilter || (activeTab === 'arsip' ? 'tidak-aktif' : 'semua');

  let filename = '';
  let headers = [];
  let rows = [];

  if (effectiveStatus === 'tidak-aktif') {
    filename = `GKB_PriorityJemaat_TidakAktif_${filenameTimestamp}.csv`;
    headers = [
      'Urutan',
      'Nomor',
      'Gender',
      'Wilayah',
      'Alamat',
      'Status',
      'Keterangan'
    ];

    rows = filtered.map(m => [
      rankMap.get(m.nomor) || '',
      m.nomor,
      formatMemberField(m.gender),
      m.wilayah,
      formatMemberField(m.alamat),
      'Tidak Aktif',
      'Kehadiran Ibadah Umum 2025 = 0 kali'
    ]);
  } else {
    const statusSlug = effectiveStatus === 'berisiko' ? 'Berisiko' : (effectiveStatus === 'aman' ? 'Aman' : 'Semua');
    filename = `GKB_PriorityJemaat_${statusSlug}_${filenameTimestamp}.csv`;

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
      const prob = m.rf_probability != null ? m.rf_probability : m.probability;
      const riskClass = m.rf_class || m.risk_class;
      const probStr = (riskClass === 'Tidak Aktif' || prob == null) ? 'N/A' : `${(prob * 100).toFixed(2)}%`;

      return [
        urutan,
        m.nomor,
        formatMemberField(m.gender),
        m.wilayah,
        formatMemberField(m.alamat),
        probStr,
        riskClass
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
  statusFilter,
  activeTab,
  modelChoice = 'Random Forest',
  filtered,
  rankMap,
  filters = {},
  modelMetrics = null
}) => {
  const XLSX = await import('xlsx/xlsx.mjs');
  const { filenameTimestamp, displayTimestamp } = getWIBTimestamp();
  const effectiveStatus = statusFilter || (activeTab === 'arsip' ? 'tidak-aktif' : 'semua');

  let filename = '';
  let dataForSheet = [];

  if (effectiveStatus === 'tidak-aktif') {
    filename = `GKB_PriorityJemaat_TidakAktif_${filenameTimestamp}.xlsx`;
    dataForSheet = filtered.map(m => ({
      'Urutan': rankMap.get(m.nomor) || '',
      'Nomor': m.nomor,
      'Gender': formatMemberField(m.gender),
      'Wilayah': m.wilayah,
      'Alamat': formatMemberField(m.alamat),
      'Status': 'Tidak Aktif',
      'Keterangan': 'Kehadiran Ibadah Umum 2025 = 0 kali'
    }));
  } else {
    const statusSlug = effectiveStatus === 'berisiko' ? 'Berisiko' : (effectiveStatus === 'aman' ? 'Aman' : 'Semua');
    filename = `GKB_PriorityJemaat_${statusSlug}_${filenameTimestamp}.xlsx`;

    dataForSheet = filtered.map(m => {
      const urutan = rankMap.get(m.nomor) || '';
      const prob = m.rf_probability != null ? m.rf_probability : m.probability;
      const riskClass = m.rf_class || m.risk_class;
      const probStr = (riskClass === 'Tidak Aktif' || prob == null) ? 'N/A' : `${(prob * 100).toFixed(2)}%`;

      return {
        'Urutan': urutan,
        'Nomor': m.nomor,
        'Gender': formatMemberField(m.gender),
        'Wilayah': m.wilayah,
        'Alamat': formatMemberField(m.alamat),
        'Probability Berisiko': probStr,
        'Prediksi Risiko': riskClass
      };
    });
  }

  const wsData = XLSX.utils.json_to_sheet(dataForSheet);

  // Lebar kolom pada sheet data
  if (effectiveStatus === 'tidak-aktif') {
    wsData['!cols'] = [
      { wch: 8 },  // Urutan
      { wch: 10 }, // Nomor
      { wch: 10 }, // Gender
      { wch: 12 }, // Wilayah
      { wch: 38 }, // Alamat
      { wch: 15 }, // Status
      { wch: 40 }  // Keterangan
    ];
  } else {
    wsData['!cols'] = [
      { wch: 8 },  // Urutan
      { wch: 10 }, // Nomor
      { wch: 10 }, // Gender
      { wch: 12 }, // Wilayah
      { wch: 38 }, // Alamat
      { wch: 22 }, // Probability Berisiko
      { wch: 18 }  // Prediksi Risiko
    ];
  }

  // 2. Metadata Sheet
  let thresholdVal = 'N/A';
  if (effectiveStatus !== 'tidak-aktif' && modelMetrics) {
    if (modelMetrics.random_forest) {
      thresholdVal = String(modelMetrics.random_forest.threshold);
    } else if (modelMetrics.xgboost) {
      thresholdVal = String(modelMetrics.xgboost.threshold);
    }
  }

  const categoryLabel = effectiveStatus === 'berisiko'
    ? 'Jemaat Berisiko'
    : (effectiveStatus === 'aman'
      ? 'Jemaat Aman'
      : (effectiveStatus === 'tidak-aktif' ? 'Arsip Jemaat (Tidak Aktif)' : 'Semua Jemaat'));

  const metadataRows = [
    { 'Parameter': 'Nama Sistem', 'Nilai': 'Dashboard Presensi Jemaat GKB' },
    { 'Parameter': 'Halaman', 'Nilai': 'Prioritas Jemaat' },
    { 'Parameter': 'Filter Status', 'Nilai': categoryLabel },
    { 'Parameter': 'Model Prediksi', 'Nilai': effectiveStatus === 'tidak-aktif' ? 'N/A (Aturan Komputasional: Kehadiran 2025 = 0)' : modelChoice },
    { 'Parameter': 'Threshold Keputusan', 'Nilai': thresholdVal },
    { 'Parameter': 'Filter Wilayah', 'Nilai': filters.wilayah || 'Semua Wilayah' },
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
