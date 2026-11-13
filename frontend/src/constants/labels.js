/**
 * Centralized Indonesian labels and glossary for user-facing UI text.
 * Technical identifiers, API routes, and standard borrowed terms (e.g., Filter) remain intact.
 */

export const UI_LABELS = {
  // Navigation & Page Titles
  DASHBOARD_TITLE: 'Dashboard Presensi Jemaat GKB',
  NAV_OVERVIEW: 'Ringkasan',
  NAV_PRIORITY: 'Prioritas Jemaat',
  NAV_MEMBER: 'Detail Jemaat',
  NAV_MODELS: 'Informasi Model',
  NAV_ABOUT: 'Tentang',
  NAV_LOGOUT: 'Keluar',

  // Status Filter Tabs
  STATUS_ALL: 'Semua',
  STATUS_RISK: 'Berisiko',
  STATUS_SAFE: 'Aman',
  STATUS_INACTIVE: 'Tidak Aktif',

  // Priority Table Headers
  COL_RANK: 'Peringkat',
  COL_NUMBER: 'Nomor',
  COL_REGION: 'Wilayah',
  COL_PROBABILITY: 'Probabilitas Berisiko',
  COL_STATUS: 'Prediksi Risiko',
  COL_VISIT: 'Kunjungan',

  // Filter Form Controls
  SEARCH_NUMBER_LABEL: 'Cari Nomor Jemaat',
  SEARCH_NUMBER_PLACEHOLDER: 'Ketik Nomor Jemaat...',
  FILTER_REGION_LABEL: 'Filter Wilayah',
  ALL_REGIONS: 'Semua Wilayah',
  ALL_STATUSES: 'Semua Status',

  // Pagination
  PAGINATION_PREV: 'Sebelumnya',
  PAGINATION_NEXT: 'Berikutnya',

  // Common Feedback
  LOADING_DATA: 'Memuat data...',
  FAILED_LOAD_DATA: 'Gagal memuat data. Silakan muat ulang halaman.',
  EMPTY_FILTER_RESULT: 'Tidak ada data jemaat yang sesuai filter.',
  NO_HOLIDAY_ATTENDANCE: 'Tidak ada kehadiran yang tercatat pada momen Hari Raya di tahun 2025.',
  UNKNOWN: 'Tidak Diketahui',

  // Model Names
  SELECTED_MODEL_NAME: 'Random Forest',
  SELECTED_ALGORITHM_TITLE: 'Algoritma Terpilih (Random Forest)',
};

export const FEATURE_LABELS_ID = {
  "Gender": "Jenis Kelamin",
  "Wilayah": "Wilayah Domisili",
  "Total_Hadir_2024": "Total Hadir 2024",
  "Total_Hadir_2025": "Total Hadir 2025",
  "Active_Months_2025": "Bulan Aktif 2025",
  "Variability_2025": "Variabilitas Presensi 2025",
  "Trend_H2_H1_2025": "Tren Semester 2 vs 1 (2025)",
  "Rasio_Hari_Raya": "Rasio Kehadiran Hari Raya",
  "Total_Hadir_Komisi_2025": "Kehadiran Komisi 2025",
  "Jumlah_Anak_Aktif_2025": "Jumlah Anak Aktif 2025",
  "Anak_Berhenti": "Anak Berhenti Hadir"
};

