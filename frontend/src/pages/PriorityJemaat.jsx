import React, { useState, useEffect, useMemo } from 'react';
import { createPortal } from 'react-dom';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { getMembers, getKunjungan, getMetadata } from '../services/api';
import { extractSheetParams, fetchGoogleSheetsDirect, parseVisitsCsv } from '../utils/sheetSync';
import RiskBadge from '../components/RiskBadge';
import { 
  ArrowRight, CheckCircle, Clock, FileSpreadsheet, Download, 
  ExternalLink, X, Info, HelpCircle, RefreshCw, Settings, Link2 
} from 'lucide-react';
import CustomSelect from '../components/CustomSelect';
import { PriorityJemaatSkeleton } from '../components/skeleton';
import StatusFilterTabs from '../components/StatusFilterTabs';
import SortableTh from '../components/SortableTh';
import { compareMembers, getSortedWilayahOptions } from '../utils/sortHelpers';
import { UI_LABELS } from '../constants/labels';

const formatWIBDateTime = (date = new Date()) => {
  return new Intl.DateTimeFormat('id-ID', {
    timeZone: 'Asia/Jakarta',
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false
  }).format(date) + ' WIB';
};

const PriorityJemaat = () => {
  const [data, setData] = useState(null);
  const [selectedModel, setSelectedModel] = useState('random_forest');
  const [kunjunganData, setKunjunganData] = useState(() => {
    const cached = localStorage.getItem('gkb_kunjungan_cache');
    if (cached) {
      try {
        return JSON.parse(cached);
      } catch {
        return null;
      }
    }
    return null;
  });
  const [loading, setLoading] = useState(true);
  const [expandedRow, setExpandedRow] = useState(null);
  const [isSheetsModalOpen, setIsSheetsModalOpen] = useState(false);

  // 1 Link Real-Time Google Sheets State
  const [sheetUrl, setSheetUrl] = useState(() => localStorage.getItem('gkb_kunjungan_sheet_url') || '');
  const [tempSheetUrl, setTempSheetUrl] = useState('');
  const [isSyncing, setIsSyncing] = useState(false);
  const [syncFeedback, setSyncFeedback] = useState(null);
  const [lastSynced, setLastSynced] = useState(() => localStorage.getItem('gkb_kunjungan_last_synced') || '');

  const [searchParams, setSearchParams] = useSearchParams();
  const navigate = useNavigate();

  // URL query params
  const rawStatus = searchParams.get('status');
  const legacyTab = searchParams.get('tab');
  // Default to 'semua' (D5), fallback legacy 'arsip' -> 'tidak-aktif'
  const currentStatus = rawStatus || (legacyTab === 'arsip' ? 'tidak-aktif' : 'semua');
  const search = searchParams.get('search') || '';
  const wilayah = searchParams.get('wilayah') || '';
  const kunjunganFilter = searchParams.get('kunjungan') || '';
  const currentPage = parseInt(searchParams.get('page'), 10) || 1;

  // Sorting params
  const defaultSortField = currentStatus === 'tidak-aktif' ? 'nomor' : 'urutan';
  const sortField = searchParams.get('sort') || defaultSortField;
  const sortDir = searchParams.get('dir') || (sortField === 'probability' ? 'desc' : 'asc');

  const itemsPerPage = 10;

  const updateFilters = (key, value) => {
    const newParams = new URLSearchParams(searchParams);
    if (value) {
      newParams.set(key, value);
    } else {
      newParams.delete(key);
    }
    // Clean up legacy tab param if present
    newParams.delete('tab');
    newParams.delete('riskClass');
    newParams.delete('modelChoice');

    // Reset to page 1 on filter/status change
    if (key !== 'page') {
      newParams.set('page', '1');
    }
    setSearchParams(newParams);
  };

  const handleStatusChange = (newStatus) => {
    const newParams = new URLSearchParams(searchParams);
    if (newStatus && newStatus !== 'semua') {
      newParams.set('status', newStatus);
    } else {
      newParams.delete('status');
    }
    newParams.delete('tab');
    newParams.delete('riskClass');
    newParams.set('page', '1');
    setSearchParams(newParams);
  };

  const handleSort = (field) => {
    const newParams = new URLSearchParams(searchParams);
    // Kolom 'probability' dan 'kunjungan' klik pertama paling intuitif adalah 'desc':
    // - probability: Tertinggi dahulu
    // - kunjungan: Sudah Dikunjungi dahulu
    const defaultInitialDir = (field === 'probability' || field === 'kunjungan') ? 'desc' : 'asc';
    const oppositeDir = defaultInitialDir === 'asc' ? 'desc' : 'asc';

    if (sortField === field) {
      if (sortDir === defaultInitialDir) {
        // Klik ke-2: balik arah pengurutan
        newParams.set('dir', oppositeDir);
      } else {
        // Klik ke-3: reset ke default urutan peringkat prioritas
        newParams.delete('sort');
        newParams.delete('dir');
      }
    } else {
      // Klik ke-1 pada kolom baru: gunakan arah default intuitif
      newParams.set('sort', field);
      newParams.set('dir', defaultInitialDir);
    }
    newParams.set('page', '1');
    setSearchParams(newParams);
  };

  const getSortTitle = (field, label) => {
    if (sortField !== field) {
      if (field === 'kunjungan') return 'Klik untuk mengurutkan (Sudah Dikunjungi dahulu)';
      if (field === 'status') return 'Klik untuk mengurutkan (Berisiko dahulu)';
      if (field === 'probability') return 'Klik untuk mengurutkan (Probabilitas Tertinggi dahulu)';
      if (field === 'nomor') return 'Klik untuk mengurutkan nomor ID jemaat (Kecil ke Besar)';
      if (field === 'wilayah') return 'Klik untuk mengurutkan kode wilayah (Wilayah 1–12, Luar Kota, Tidak Diketahui)';
      return `Klik untuk mengurutkan ${label}`;
    }
    // Sedang aktif
    if (field === 'kunjungan') {
      return sortDir === 'desc'
        ? 'Urutan aktif: Sudah Dikunjungi dahulu. Klik untuk mengubah ke Belum Dikunjungi dahulu.'
        : 'Urutan aktif: Belum Dikunjungi dahulu. Klik untuk mereset urutan.';
    }
    if (field === 'status') {
      return sortDir === 'asc'
        ? 'Urutan aktif: Berisiko dahulu. Klik untuk mengubah ke Aman dahulu.'
        : 'Urutan aktif: Aman dahulu. Klik untuk mereset urutan.';
    }
    if (field === 'probability') {
      return sortDir === 'desc'
        ? 'Urutan aktif: Probabilitas Tertinggi dahulu. Klik untuk Terendah dahulu.'
        : 'Urutan aktif: Probabilitas Terendah dahulu. Klik untuk mereset urutan.';
    }
    return `Urutan aktif: ${sortDir === 'asc' ? 'Kecil ke Besar (Naik)' : 'Besar ke Kecil (Turun)'}. Klik untuk beralih atau reset.`;
  };

  /**
   * Dual-Path Synchronization:
   * 1. Coba Client-Side Direct Fetch terlebih dahulu via Google Visualization API (instan, 200ms, bebas sandbox).
   * 2. Jika bukan Google Sheets atau direct fetch gagal, gunakan Backend Python API.
   */
  const refreshKunjungan = async (targetUrl = sheetUrl) => {
    setIsSyncing(true);
    try {
      // Jalur 1: Client-Side Direct Fetch (Prioritas Utama untuk Google Sheets)
      if (targetUrl && targetUrl.includes('docs.google.com/spreadsheets')) {
        const directRes = await fetchGoogleSheetsDirect(targetUrl);
        if (directRes.success && directRes.csvText) {
          const parsed = parseVisitsCsv(directRes.csvText);
          if (parsed.success) {
            const resultData = {
              connected: true,
              source: 'google_sheets_client',
              sheet_view_url: targetUrl,
              visits: parsed.visits,
              total_recorded: parsed.total_recorded,
              total_visited: parsed.total_visited
            };
            setKunjunganData(resultData);
            localStorage.setItem('gkb_kunjungan_cache', JSON.stringify(resultData));

            const nowStr = formatWIBDateTime();
            setLastSynced(nowStr);
            localStorage.setItem('gkb_kunjungan_last_synced', nowStr);
            
            // Beritahu backend secara asinkron sebagai pelengkap
            getKunjungan(targetUrl).catch(() => null);
            return resultData;
          }
        } else if (directRes.error) {
          console.warn('Client direct fetch error:', directRes.error);
        }
      }

      // Jalur 2: Backend API Fallback
      const res = await getKunjungan(targetUrl || null);
      if (res && res.connected) {
        setKunjunganData(res);
        localStorage.setItem('gkb_kunjungan_cache', JSON.stringify(res));

        const nowStr = formatWIBDateTime();
        setLastSynced(nowStr);
        localStorage.setItem('gkb_kunjungan_last_synced', nowStr);
        return res;
      }
      return res;
    } catch (e) {
      console.error('Error fetching kunjungan:', e);
      return null;
    } finally {
      setIsSyncing(false);
    }
  };

  useEffect(() => {
    const fetchData = async () => {
      setLoading(true);
      try {
        const [membersResult, metaResult] = await Promise.all([
          getMembers({ sort_by: 'active' }),
          getMetadata().catch(() => null)
        ]);
        setData(membersResult);
        if (metaResult?.selected_model) {
          setSelectedModel(metaResult.selected_model);
        }

        // Ambil kunjungan terkini
        await refreshKunjungan(sheetUrl);

        // Restore scroll position after data is loaded
        setTimeout(() => {
          const savedScroll = sessionStorage.getItem('priorityScroll');
          if (savedScroll) {
            const main = document.getElementById('main-scroll-container');
            if (main) main.scrollTop = parseInt(savedScroll, 10);
          }
        }, 100);
      } catch (error) {
        console.error('Error fetching priority data:', error);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  useEffect(() => {
    const handleScroll = (e) => {
      sessionStorage.setItem('priorityScroll', e.target.scrollTop);
    };
    const main = document.getElementById('main-scroll-container');
    if (main) main.addEventListener('scroll', handleScroll);
    return () => {
      if (main) main.removeEventListener('scroll', handleScroll);
    };
  }, []);

  const handleOpenModal = () => {
    setTempSheetUrl(sheetUrl);
    setSyncFeedback(null);
    setIsSheetsModalOpen(true);
  };

  const handleSaveSheetUrl = async (e) => {
    if (e) e.preventDefault();
    const trimmed = tempSheetUrl.trim();
    if (trimmed) {
      let isAllowedSheetsUrl;
      try {
        const parsed = new URL(trimmed);
        isAllowedSheetsUrl =
          parsed.protocol === 'https:' &&
          parsed.hostname.toLowerCase() === 'docs.google.com' &&
          Boolean(extractSheetParams(trimmed));
      } catch {
        isAllowedSheetsUrl = false;
      }

      if (!isAllowedSheetsUrl) {
        setSyncFeedback({
          type: 'warning',
          text: 'URL tidak valid. Hanya tautan HTTPS resmi Google Sheets (https://docs.google.com/spreadsheets/d/...) yang diizinkan.'
        });
        return;
      }

      localStorage.setItem('gkb_kunjungan_sheet_url', trimmed);
      setSheetUrl(trimmed);
      const res = await refreshKunjungan(trimmed);
      if (res && res.connected && res.total_recorded > 0) {
        setSyncFeedback({
          type: 'success',
          text: `Berhasil terhubung ke Google Sheets! (${res.total_visited} jemaat berstatus dikunjungi).`
        });
      } else if (res && res.error) {
        setSyncFeedback({
          type: 'warning',
          text: res.error
        });
      } else {
        setSyncFeedback({
          type: 'warning',
          text: 'Tautan disimpan. Pastikan hak akses di Google Drive disetel "Siapa saja yang memiliki link dapat melihat/mengedit".'
        });
      }
    } else {
      localStorage.removeItem('gkb_kunjungan_sheet_url');
      localStorage.removeItem('gkb_kunjungan_cache');
      localStorage.removeItem('gkb_kunjungan_last_synced');
      setSheetUrl('');
      setLastSynced('');
      await refreshKunjungan(null);
      setSyncFeedback({
        type: 'info',
        text: 'Tautan dibersihkan. Menggunakan data file template lokal.'
      });
    }
  };

  const handleManualSync = async () => {
    const res = await refreshKunjungan(sheetUrl);
    if (res && res.connected && res.total_recorded > 0) {
      setSyncFeedback({
        type: 'success',
        text: `Data berhasil diperbarui! (${res.total_visited} kunjungan tercatat).`
      });
      setTimeout(() => setSyncFeedback(null), 4000);
    } else if (res && res.error) {
      setSyncFeedback({
        type: 'error',
        text: res.error
      });
      setTimeout(() => setSyncFeedback(null), 6000);
    } else {
      setSyncFeedback({
        type: 'error',
        text: 'Tidak dapat memperbarui dari Google Sheets. Pastikan akses sharing disetel "Siapa saja yang memiliki link".'
      });
      setTimeout(() => setSyncFeedback(null), 5000);
    }
  };

  const activeClsKey = selectedModel === 'xgboost' ? 'xgb_class' : 'rf_class';
  const activeProbKey = selectedModel === 'xgboost' ? 'xgb_probability' : 'rf_probability';

  // Compute counts and authoritative global rankMap
  const { rankMap, counts } = useMemo(() => {
    if (!data || !data.members) {
      return { rankMap: new Map(), counts: { semua: 0, berisiko: 0, aman: 0, tidakAktif: 0 } };
    }

    let berisiko = 0;
    let aman = 0;
    let tidakAktif = 0;
    const map = new Map();

    data.members.forEach((m, idx) => {
      const cls = m[activeClsKey];
      if (cls === 'Berisiko') berisiko++;
      else if (cls === 'Aman') aman++;
      else if (cls === 'Tidak Aktif') tidakAktif++;

      const rank = m.ranking ?? (idx + 1);
      map.set(m.nomor, rank);
    });

    return {
      rankMap: map,
      counts: {
        semua: data.members.length,
        berisiko,
        aman,
        tidakAktif
      }
    };
  }, [data, activeClsKey]);

  const visitsMap = useMemo(() => kunjunganData?.visits || {}, [kunjunganData]);

  // TPW visit statistics for Berisiko cohort
  const tpwStats = useMemo(() => {
    if (!data || !data.members) return { totalBerisiko: 0, visitedBerisiko: 0, percent: 0 };
    const berisikoList = data.members.filter(m => m[activeClsKey] === 'Berisiko');
    const totalBerisiko = berisikoList.length;
    const visitedBerisiko = berisikoList.filter(m => visitsMap[m.nomor]?.visited).length;
    const percent = totalBerisiko > 0 ? Math.round((visitedBerisiko / totalBerisiko) * 100) : 0;
    return { totalBerisiko, visitedBerisiko, percent };
  }, [data, visitsMap, activeClsKey]);

  // Filter members
  const filtered = useMemo(() => {
    if (!data || !data.members) return [];

    let result = data.members;

    // Filter by status
    if (currentStatus === 'berisiko') {
      result = result.filter((m) => m[activeClsKey] === 'Berisiko');
    } else if (currentStatus === 'aman') {
      result = result.filter((m) => m[activeClsKey] === 'Aman');
    } else if (currentStatus === 'tidak-aktif') {
      result = result.filter((m) => m[activeClsKey] === 'Tidak Aktif');
    }

    // Filter by search (Nomor)
    if (search) {
      result = result.filter((m) => m.nomor.includes(search));
    }

    // Filter by Wilayah
    if (wilayah) {
      result = result.filter((m) => m.wilayah === wilayah);
    }

    // Filter by TPW visit status
    if (kunjunganFilter === 'sudah') {
      result = result.filter((m) => visitsMap[m.nomor]?.visited);
    } else if (kunjunganFilter === 'belum') {
      result = result.filter((m) => !visitsMap[m.nomor]?.visited);
    }

    // Apply sorting
    const sorted = [...result];
    sorted.sort((a, b) =>
      compareMembers({
        a,
        b,
        field: sortField,
        direction: sortDir,
        rankMap,
        visitsMap,
        selectedModel
      })
    );

    return sorted;
  }, [data, currentStatus, search, wilayah, kunjunganFilter, sortField, sortDir, rankMap, visitsMap, activeClsKey, selectedModel]);

  if (loading) return <PriorityJemaatSkeleton />;
  if (!data) return <div className="text-red-500">{UI_LABELS.FAILED_LOAD_DATA}</div>;

  const wilayahOptions = getSortedWilayahOptions(data.members);

  // Search options for react-select (sorted numerically)
  const memberSearchOptions = data.members
    .map((m) => m.nomor)
    .sort((a, b) => parseInt(a, 10) - parseInt(b, 10))
    .map((nomor) => ({ value: nomor, label: nomor }));

  // Pagination calculations
  const totalItems = filtered.length;
  const totalPages = Math.ceil(totalItems / itemsPerPage) || 1;
  const startIndex = (currentPage - 1) * itemsPerPage;
  const currentData = filtered.slice(startIndex, startIndex + itemsPerPage);

  const renderPagination = () => {
    if (totalPages <= 1) return null;

    const pages = [];
    const maxVisible = 3;
    let startPage = Math.max(1, currentPage - 1);
    let endPage = Math.min(totalPages, startPage + maxVisible - 1);

    if (endPage - startPage < maxVisible - 1) {
      startPage = Math.max(1, endPage - maxVisible + 1);
    }

    for (let i = startPage; i <= endPage; i++) {
      pages.push(i);
    }

    return (
      <div className="flex items-center justify-center space-x-2 py-4 border-t border-gray-100">
        <button
          disabled={currentPage === 1}
          onClick={() => updateFilters('page', Math.max(1, currentPage - 1))}
          className="px-3 py-1.5 border border-gray-200 text-sm font-medium rounded-md text-gray-700 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed bg-white"
        >
          {UI_LABELS.PAGINATION_PREV}
        </button>

        {startPage > 1 && (
          <>
            <button
              onClick={() => updateFilters('page', 1)}
              className="w-8 h-8 flex items-center justify-center border border-gray-200 text-sm font-medium rounded-md text-gray-600 hover:bg-gray-50 bg-white"
            >
              1
            </button>
            {startPage > 2 && <span className="text-gray-400 px-1">...</span>}
          </>
        )}

        {pages.map((p) => (
          <button
            key={p}
            onClick={() => updateFilters('page', p)}
            className={`w-8 h-8 flex items-center justify-center border text-sm font-medium rounded-md transition-colors ${
              currentPage === p
                ? 'bg-primary border-primary text-white font-bold'
                : 'border-gray-200 text-gray-600 hover:bg-gray-50 bg-white'
            }`}
          >
            {p}
          </button>
        ))}

        {endPage < totalPages && (
          <>
            {endPage < totalPages - 1 && <span className="text-gray-400 px-1">...</span>}
            <button
              onClick={() => updateFilters('page', totalPages)}
              className="w-8 h-8 flex items-center justify-center border border-gray-200 text-sm font-medium rounded-md text-gray-600 hover:bg-gray-50 bg-white"
            >
              {totalPages}
            </button>
          </>
        )}

        <button
          disabled={currentPage === totalPages}
          onClick={() => updateFilters('page', Math.min(totalPages, currentPage + 1))}
          className="px-3 py-1.5 border border-gray-200 text-sm font-medium rounded-md text-gray-700 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed bg-white"
        >
          {UI_LABELS.PAGINATION_NEXT}
        </button>
      </div>
    );
  };

  return (
    <div className="max-w-6xl mx-auto">
      {/* Header Banner */}
      <div className="bg-gradient-to-r from-primary to-secondary px-8 py-6 rounded-xl shadow-sm mb-6">
        <h1 className="text-3xl font-bold text-white mb-2">{UI_LABELS.NAV_PRIORITY}</h1>
        <p className="text-purple-200 text-lg">
          Daftar jemaat diurutkan berdasarkan probabilitas risiko keaktifan dari tinggi ke rendah.
        </p>
      </div>

      {/* Status Segmented Tabs */}
      <StatusFilterTabs
        currentStatus={currentStatus}
        onChange={handleStatusChange}
        counts={counts}
      />

      {/* TPW Pastoral Visit Action Banner & Google Sheets Integration Card */}
      <div className="bg-gradient-to-r from-emerald-50 via-teal-50 to-white border border-emerald-200 rounded-xl p-5 mb-6 shadow-sm">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
          {/* Sisi Kiri: Informasi & Progres Kunjungan */}
          <div className="lg:col-span-7">
            <div className="flex items-center gap-2 mb-2 flex-wrap">
              <span className="px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider bg-emerald-800 text-white shrink-0 whitespace-nowrap shadow-xs">
                TPW Pastoral Care
              </span>
              {sheetUrl ? (
                <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800 border border-emerald-300 shrink-0 whitespace-nowrap">
                  <span className="w-2 h-2 rounded-full bg-emerald-600 animate-pulse shrink-0"></span>
                  Google Sheets Realtime
                </span>
              ) : (
                <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium bg-gray-100 text-gray-700 border border-gray-300 shrink-0 whitespace-nowrap">
                  Data File Lokal
                </span>
              )}
              {lastSynced && (
                <span 
                  className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-white text-gray-700 border border-emerald-200/90 shadow-2xs shrink-0 whitespace-nowrap"
                  title="Waktu sinkronisasi data terakhir dari Google Sheets"
                >
                  <Clock size={12} className="text-emerald-600 shrink-0" />
                  <span>Terakhir Sinkron: <strong className="text-gray-900 font-semibold">{lastSynced}</strong></span>
                </span>
              )}
            </div>

            <h3 className="text-xl font-bold text-gray-900 tracking-tight">
              Progres Kunjungan Jemaat Berisiko
            </h3>
            <p className="text-sm text-gray-600 mt-1">
              <strong className="text-gray-900 font-semibold">{tpwStats.visitedBerisiko}</strong> dari{' '}
              <strong className="text-gray-900 font-semibold">{tpwStats.totalBerisiko}</strong> jemaat berisiko telah dikunjungi ({tpwStats.percent}% selesai).
            </p>

            <div className="w-full max-w-md bg-gray-200 rounded-full h-2.5 mt-2.5 overflow-hidden">
              <div 
                className="bg-gradient-to-r from-emerald-600 to-teal-600 h-2.5 rounded-full transition-all duration-500 ease-out" 
                style={{ width: `${tpwStats.percent}%` }}
              ></div>
            </div>

            {/* Fixed min-height feedback slot so banner height never jumps */}
            <div className="min-h-[22px] mt-2 flex items-center">
              {syncFeedback && (
                <p className={`text-xs font-medium transition-all ${
                  syncFeedback.type === 'success' ? 'text-emerald-700 font-semibold' :
                  syncFeedback.type === 'warning' ? 'text-amber-700 font-semibold' :
                  syncFeedback.type === 'error' ? 'text-rose-700 font-semibold' : 'text-blue-700'
                }`}>
                  {syncFeedback.text}
                </p>
              )}
            </div>
          </div>

          {/* Sisi Kanan: Action Buttons Toolbar Simetris (2-Row Balanced Grid) */}
          <div className="lg:col-span-5 flex flex-col gap-2.5 w-full">
            {sheetUrl ? (
              <>
                {/* Baris 1: Aksi Utama Google Sheets & Pengaturan */}
                <div className="flex items-center gap-2 w-full">
                  <a
                    href={sheetUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex-1 inline-flex items-center justify-center gap-2 px-4 py-2.5 bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs sm:text-sm rounded-xl shadow-sm transition-all whitespace-nowrap"
                    title="Buka lembar kerja Google Sheets di tab baru"
                  >
                    <ExternalLink size={15} className="shrink-0" />
                    <span>Buka Google Sheets TPW</span>
                  </a>
                  <button
                    onClick={handleOpenModal}
                    className="p-2.5 bg-white border border-gray-300 hover:bg-gray-50 text-gray-700 rounded-xl shadow-sm transition-all shrink-0 hover:border-gray-400"
                    title="Pengaturan tautan Google Sheets"
                  >
                    <Settings size={17} />
                  </button>
                </div>

                {/* Baris 2: Sinkronisasi Realtime & Unduh Template Resmi */}
                <div className="flex items-center gap-2 w-full">
                  <button
                    onClick={handleManualSync}
                    disabled={isSyncing}
                    className="flex-1 inline-flex items-center justify-center gap-1.5 px-3 py-2 bg-white border border-emerald-300 hover:bg-emerald-50 text-emerald-800 font-semibold text-xs sm:text-sm rounded-xl shadow-sm transition-all whitespace-nowrap disabled:opacity-60"
                    title="Tarik pembaruan data terbaru dari Google Sheets"
                  >
                    <RefreshCw size={14} className={`shrink-0 ${isSyncing ? 'animate-spin' : ''}`} />
                    <span>{isSyncing ? 'Menyinkronkan...' : 'Sinkronkan'}</span>
                  </button>
                  <a
                    href="/sheets/Template_Kunjungan_TPW.xlsx"
                    download="Template_Kunjungan_TPW.xlsx"
                    className="flex-1 inline-flex items-center justify-center gap-1.5 px-3 py-2 bg-white border border-gray-300 hover:bg-gray-50 text-gray-700 font-medium text-xs sm:text-sm rounded-xl shadow-sm transition-all whitespace-nowrap hover:border-gray-400"
                    title={`Unduh berkas template Excel resmi (${counts.semua.toLocaleString('id-ID')} data jemaat, dropdown otomatis, format tanggal)`}
                  >
                    <Download size={14} className="shrink-0" />
                    <span>Unduh Template (.xlsx)</span>
                  </a>
                </div>
              </>
            ) : (
              <div className="flex flex-col gap-2 w-full">
                <button
                  onClick={handleOpenModal}
                  className="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs sm:text-sm rounded-xl shadow-sm hover:shadow transition-all whitespace-nowrap"
                >
                  <Link2 size={16} />
                  <span>Hubungkan Google Sheets</span>
                </button>
                <a
                  href="/sheets/Template_Kunjungan_TPW.xlsx"
                  download="Template_Kunjungan_TPW.xlsx"
                  className="w-full inline-flex items-center justify-center gap-1.5 px-3.5 py-2 bg-white border border-gray-300 hover:bg-gray-50 text-gray-700 font-medium text-xs sm:text-sm rounded-xl shadow-sm transition-all whitespace-nowrap text-center"
                  title="Unduh berkas template Excel resmi (935 data jemaat, dropdown otomatis, format tanggal)"
                >
                  <Download size={14} className="shrink-0" />
                  <span>Unduh Template (.xlsx)</span>
                </a>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Filters Form Row */}
      <div className="bg-white p-4 sm:p-6 rounded-xl shadow-sm border border-gray-200 mb-6 flex flex-wrap gap-4 items-end">
        <div className="flex-1 md:max-w-[400px] min-w-[200px] w-full">
          <label className="block text-sm font-medium text-gray-700 mb-1">
            {UI_LABELS.SEARCH_NUMBER_LABEL}
          </label>
          <CustomSelect
            options={memberSearchOptions}
            value={search ? { value: search, label: search } : null}
            onChange={(opt) => updateFilters('search', opt ? opt.value : '')}
            isClearable={true}
            blurInputOnSelect={true}
            placeholder={UI_LABELS.SEARCH_NUMBER_PLACEHOLDER}
          />
        </div>

        <div className="w-full sm:w-48 z-20">
          <label className="block text-sm font-medium text-gray-700 mb-1">
            {UI_LABELS.FILTER_REGION_LABEL}
          </label>
          <CustomSelect
            options={wilayahOptions}
            value={wilayahOptions.find((o) => o.value === wilayah) || wilayahOptions[0]}
            onChange={(selected) => updateFilters('wilayah', selected.value)}
            isSearchable={false}
          />
        </div>

        <div className="w-full sm:w-56 z-20">
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Filter Kunjungan TPW
          </label>
          <CustomSelect
            options={[
              { value: '', label: 'Semua Status Kunjungan' },
              { value: 'belum', label: 'Belum Dikunjungi' },
              { value: 'sudah', label: 'Sudah Dikunjungi' }
            ]}
            value={
              kunjunganFilter === 'sudah' 
                ? { value: 'sudah', label: 'Sudah Dikunjungi' } 
                : kunjunganFilter === 'belum' 
                  ? { value: 'belum', label: 'Belum Dikunjungi' } 
                  : { value: '', label: 'Semua Status Kunjungan' }
            }
            onChange={(selected) => updateFilters('kunjungan', selected ? selected.value : '')}
            isSearchable={false}
          />
        </div>
      </div>

      {/* Status Hasil Filter */}
      <div className="mb-3 px-1 text-sm text-gray-600 font-medium">
        Menampilkan <span className="text-gray-900 font-bold">{filtered.length}</span> jemaat sesuai filter aktif
      </div>

      {/* Main Table */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead className="bg-gradient-to-r from-primary to-secondary text-white">
              <tr>
                <SortableTh
                  field="urutan"
                  currentSort={sortField}
                  currentDirection={sortDir}
                  onSort={handleSort}
                  label={UI_LABELS.COL_RANK}
                  title={getSortTitle('urutan', UI_LABELS.COL_RANK)}
                />
                <SortableTh
                  field="nomor"
                  currentSort={sortField}
                  currentDirection={sortDir}
                  onSort={handleSort}
                  label={UI_LABELS.COL_NUMBER}
                  title={getSortTitle('nomor', UI_LABELS.COL_NUMBER)}
                />
                <SortableTh
                  field="wilayah"
                  currentSort={sortField}
                  currentDirection={sortDir}
                  onSort={handleSort}
                  label={UI_LABELS.COL_REGION}
                  title={getSortTitle('wilayah', UI_LABELS.COL_REGION)}
                />
                <SortableTh
                  field="probability"
                  currentSort={sortField}
                  currentDirection={sortDir}
                  onSort={handleSort}
                  label={UI_LABELS.COL_PROBABILITY}
                  title={getSortTitle('probability', UI_LABELS.COL_PROBABILITY)}
                />
                <SortableTh
                  field="status"
                  currentSort={sortField}
                  currentDirection={sortDir}
                  onSort={handleSort}
                  label={UI_LABELS.COL_STATUS}
                  title={getSortTitle('status', UI_LABELS.COL_STATUS)}
                />
                <SortableTh
                  field="kunjungan"
                  currentSort={sortField}
                  currentDirection={sortDir}
                  onSort={handleSort}
                  label="Status Kunjungan TPW"
                  title={getSortTitle('kunjungan', 'Status Kunjungan TPW')}
                />
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {currentData.map((m) => {
                const urutan = rankMap.get(m.nomor);
                const prob = m[activeProbKey];
                const status = m[activeClsKey];
                const isExpanded = expandedRow === m.nomor;
                const visit = visitsMap[m.nomor];

                return (
                  <React.Fragment key={m.nomor}>
                    <tr
                      onClick={() => setExpandedRow(isExpanded ? null : m.nomor)}
                      className={`transition-colors cursor-pointer ${
                        isExpanded ? 'bg-purple-50' : 'hover:bg-gray-50'
                      }`}
                    >
                      <td className="px-6 py-4 text-sm font-medium text-gray-500">{urutan}</td>
                      <td className="px-6 py-4 text-sm font-semibold text-gray-900">{m.nomor}</td>
                      <td className="px-6 py-4 text-sm text-gray-600">
                        {m.wilayah === 'Unknown' ? UI_LABELS.UNKNOWN : m.wilayah}
                      </td>
                      <td className="px-6 py-4 text-sm font-bold text-gray-700">
                        {status === 'Tidak Aktif' ? (
                          <span className="text-gray-400 font-normal">N/A</span>
                        ) : (
                          `${(prob * 100).toFixed(2)}%`
                        )}
                      </td>
                      <td className="px-6 py-4 text-sm">
                        <RiskBadge status={status} />
                      </td>
                      <td className="px-6 py-4 text-sm">
                        {visit?.visited ? (
                          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
                            <CheckCircle size={13} className="text-emerald-600 shrink-0" />
                            <span>Sudah Dikunjungi{visit.tanggal ? ` (${visit.tanggal})` : ''}</span>
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-amber-50 text-amber-700 border border-amber-200">
                            <Clock size={13} className="text-amber-500 shrink-0" />
                            <span>Belum Dikunjungi</span>
                          </span>
                        )}
                      </td>
                    </tr>
                    {isExpanded && (
                      <tr className="bg-gray-50 border-b border-gray-100">
                        <td colSpan={6} className="px-6 py-4">
                          <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 bg-white p-4 rounded-lg border border-gray-200 shadow-sm">
                            <div className="text-sm text-gray-600 leading-relaxed">
                              Buka profil detail untuk melihat faktor penentu klasifikasi, tren 21 bulan, dan riwayat presensi jemaat{' '}
                              <strong>{m.nomor}</strong>.
                              {visit?.petugas && (
                                <span className="block text-xs text-purple-700 mt-1">
                                  Pelayan TPW: <strong>{visit.petugas}</strong> &bull; {visit.catatan ? `Catatan: "${visit.catatan}"` : 'Belum ada catatan khusus'}
                                </span>
                              )}
                            </div>
                            <button
                              onClick={() => navigate(`/member?id=${m.nomor}`)}
                              className="inline-flex items-center space-x-2 px-4 py-2 bg-gradient-to-r from-primary to-secondary text-white hover:opacity-90 rounded-lg font-semibold shadow-sm transition-opacity text-sm shrink-0"
                            >
                              <span>Lihat Detail Jemaat</span>
                              <ArrowRight size={16} />
                            </button>
                          </div>
                        </td>
                      </tr>
                    )}
                  </React.Fragment>
                );
              })}
              {currentData.length === 0 && (
                <tr>
                  <td colSpan={6} className="px-6 py-8 text-center text-gray-500">
                    {UI_LABELS.EMPTY_FILTER_RESULT}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
        {renderPagination()}
      </div>

      {/* Modal Integrasi 1 Link Google Sheets TPW */}
      {isSheetsModalOpen && createPortal(
        <div 
          className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4 animate-fade-in" 
          onClick={() => setIsSheetsModalOpen(false)}
        >
          <div 
            className="bg-white rounded-2xl shadow-2xl max-w-2xl w-full p-6 sm:p-7 max-h-[90vh] overflow-y-auto" 
            onClick={e => e.stopPropagation()}
          >
            <div className="flex items-start justify-between pb-4 border-b border-gray-100">
              <div className="flex items-center gap-3">
                <div className="p-2.5 bg-emerald-100 text-emerald-800 rounded-xl">
                  <FileSpreadsheet size={24} />
                </div>
                <div>
                  <h3 className="text-xl font-bold text-gray-900">Integrasi 1 Link Google Sheets TPW (Realtime)</h3>
                  <p className="text-xs text-gray-500 mt-0.5">
                    Hubungkan 1 tautan Google Sheets agar tim TPW di lapangan dan dasbor selalu sinkron.
                  </p>
                </div>
              </div>
              <button 
                onClick={() => setIsSheetsModalOpen(false)} 
                className="text-gray-400 hover:text-gray-600 p-1.5 rounded-lg hover:bg-gray-100 transition-colors"
              >
                <X size={20} />
              </button>
            </div>

            <div className="space-y-4 my-5 text-sm text-gray-600">
              <div className="bg-emerald-50/70 p-4 rounded-xl border border-emerald-200">
                <h4 className="font-bold text-emerald-950 mb-1 flex items-center gap-2 text-sm">
                  <CheckCircle size={16} className="text-emerald-700" />
                  Konsep: 1 Link Realtime untuk Semua
                </h4>
                <p className="text-xs text-emerald-900 leading-relaxed">
                  Seluruh pelayan TPW membuka dan mengedit link Google Sheets yang sama dari HP atau laptop masing-masing tanpa perlu membuat akun atau login. Dasbor web akan otomatis membaca pembaruan secara langsung.
                </p>
              </div>

              {/* 3 Langkah Mudah */}
              <div className="space-y-3">
                {/* Langkah 1 */}
                <div className="p-3.5 rounded-xl border border-gray-200 bg-gray-50/50 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div className="flex gap-3 items-start">
                    <div className="w-7 h-7 rounded-full bg-purple-700 text-white font-bold flex items-center justify-center shrink-0 text-xs">
                      1
                    </div>
                    <div>
                      <h5 className="font-bold text-gray-900 text-sm">Unduh Berkas Template Excel Resmi</h5>
                      <p className="text-xs text-gray-500 mt-0.5 leading-relaxed">
                        Template ini sudah berisi <strong>{counts.semua.toLocaleString('id-ID')} data jemaat unik</strong>, dropdown status kunjungan otomatis, format tanggal, dan kolom nama petugas TPW.
                      </p>
                    </div>
                  </div>
                  <a
                    href="/sheets/Template_Kunjungan_TPW.xlsx"
                    download="Template_Kunjungan_TPW.xlsx"
                    className="inline-flex items-center justify-center gap-1.5 px-3 py-1.5 bg-white border border-gray-300 hover:bg-gray-50 text-gray-700 font-semibold text-xs rounded-lg shadow-sm shrink-0 transition-all"
                  >
                    <Download size={14} />
                    <span>Unduh .xlsx</span>
                  </a>
                </div>

                {/* Langkah 2 */}
                <div className="p-3.5 rounded-xl border border-gray-200 bg-gray-50/50 flex gap-3 items-start">
                  <div className="w-7 h-7 rounded-full bg-purple-700 text-white font-bold flex items-center justify-center shrink-0 text-xs">
                    2
                  </div>
                  <div>
                    <h5 className="font-bold text-gray-900 text-sm">Unggah ke Google Drive & Setel Akses Sharing</h5>
                    <p className="text-xs text-gray-500 mt-0.5 leading-relaxed">
                      Buka <a href="https://drive.google.com" target="_blank" rel="noopener noreferrer" className="text-purple-700 font-semibold underline">drive.google.com</a>, tarik (<em>drag &amp; drop</em>) file Excel tersebut, lalu buka dengan <strong>Google Sheets</strong>. Klik tombol <strong>&ldquo;Bagikan&rdquo; (Share)</strong> di pojok kanan atas, ubah akses menjadi <span className="text-emerald-700 font-semibold">&ldquo;Siapa saja yang memiliki link dapat mengedit&rdquo;</span> (<em>Anyone with the link can edit</em>), lalu klik <strong>&ldquo;Salin Link&rdquo;</strong> (<em>Copy Link</em>).
                    </p>
                  </div>
                </div>

                {/* Langkah 3 */}
                <div className="p-3.5 rounded-xl border border-emerald-300 bg-emerald-50/40">
                  <div className="flex gap-3 items-start mb-2.5">
                    <div className="w-7 h-7 rounded-full bg-emerald-700 text-white font-bold flex items-center justify-center shrink-0 text-xs">
                      3
                    </div>
                    <div>
                      <h5 className="font-bold text-gray-900 text-sm">Tempelkan Link Google Sheets & Simpan</h5>
                      <p className="text-xs text-gray-500 mt-0.5 leading-relaxed">
                        Tempelkan tautan yang disalin di bawah ini. Tautan ini akan disimpan secara otomatis di peramban Anda.
                      </p>
                    </div>
                  </div>

                  <form onSubmit={handleSaveSheetUrl} className="space-y-2.5 pt-1">
                    <div className="relative">
                      <input
                        type="url"
                        value={tempSheetUrl}
                        onChange={(e) => setTempSheetUrl(e.target.value)}
                        placeholder="Contoh: https://docs.google.com/spreadsheets/d/1abc.../edit"
                        className="w-full pl-9 pr-3 py-2 text-xs sm:text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500 text-gray-800 bg-white"
                      />
                      <Link2 size={16} className="absolute left-3 top-2.5 text-gray-400" />
                    </div>

                    {syncFeedback && (
                      <div className={`p-2.5 rounded-lg text-xs font-medium ${
                        syncFeedback.type === 'success' ? 'bg-emerald-100 text-emerald-800 border border-emerald-200' :
                        syncFeedback.type === 'warning' ? 'bg-amber-100 text-amber-800 border border-amber-200' :
                        syncFeedback.type === 'error' ? 'bg-rose-100 text-rose-800 border border-rose-200' :
                        'bg-blue-100 text-blue-800 border border-blue-200'
                      }`}>
                        {syncFeedback.text}
                      </div>
                    )}

                    <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                      <div className="flex items-center gap-2">
                        {sheetUrl && (
                          <button
                            type="button"
                            onClick={() => {
                              setTempSheetUrl('');
                              localStorage.removeItem('gkb_kunjungan_sheet_url');
                              localStorage.removeItem('gkb_kunjungan_cache');
                              setSheetUrl('');
                              refreshKunjungan(null);
                              setSyncFeedback({ type: 'info', text: 'Tautan dibersihkan. Menggunakan data file lokal.' });
                            }}
                            className="text-xs text-rose-600 hover:text-rose-700 underline font-medium"
                          >
                            Reset ke Data Lokal
                          </button>
                        )}
                        {tempSheetUrl && (
                          <a
                            href={tempSheetUrl}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 text-xs text-purple-700 hover:text-purple-800 font-semibold"
                          >
                            <span>Buka di Tab Baru</span>
                            <ExternalLink size={12} />
                          </a>
                        )}
                      </div>
                      <button
                        type="submit"
                        disabled={isSyncing}
                        className="inline-flex items-center gap-1.5 px-4 py-2 bg-emerald-700 hover:bg-emerald-800 text-white font-semibold text-xs sm:text-sm rounded-lg shadow-sm transition-all disabled:opacity-50"
                      >
                        <RefreshCw size={14} className={isSyncing ? 'animate-spin' : ''} />
                        <span>{isSyncing ? 'Menyimpan...' : 'Simpan & Sinkronkan'}</span>
                      </button>
                    </div>
                  </form>
                </div>
              </div>
            </div>

            <div className="pt-3 border-t border-gray-100 flex justify-end">
              <button
                onClick={() => setIsSheetsModalOpen(false)}
                className="px-5 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 font-semibold rounded-lg text-sm transition-all"
              >
                Selesai / Tutup
              </button>
            </div>
          </div>
        </div>,
        document.body
      )}
    </div>
  );
};

export default PriorityJemaat;
