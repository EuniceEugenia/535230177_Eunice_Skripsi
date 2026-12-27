import React, { useState, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import {
  Database,
  Upload,
  Download,
  CheckCircle,
  AlertTriangle,
  XCircle,
  RefreshCw,
  RotateCcw,
  ShieldAlert,
  FileSpreadsheet,
  History,
  ChevronDown,
  ChevronUp,
  ArrowRight,
  Sparkles,
  Server,
} from 'lucide-react';
import {
  getAdminStatus,
  downloadAdminTemplate,
  validateAdminDataset,
  retrainModels,
  rollbackModels,
} from '../services/api';
import { PageSkeleton } from '../components/skeleton';

const formatDateTime = (isoStr) => {
  if (!isoStr) return '-';
  try {
    return new Intl.DateTimeFormat('id-ID', {
      day: '2-digit',
      month: 'short',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    }).format(new Date(isoStr));
  } catch {
    return isoStr;
  }
};

const formatPct = (val) => (typeof val === 'number' ? `${(val * 100).toFixed(2)}%` : '-');

const AdminDataManagement = () => {
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Upload state
  const [uploadMode, setUploadMode] = useState('structured'); // 'structured' | 'raw_gerejasoft'
  const [labelMode, setLabelMode] = useState('auto');
  const [structuredFile, setStructuredFile] = useState(null);
  const [rawFiles, setRawFiles] = useState({
    file_prev: null,
    file_base: null,
    file_target: null,
    file_pw: null,
    file_usindah: null,
  });
  const [anakPrevFiles, setAnakPrevFiles] = useState([]);
  const [anakBaseFiles, setAnakBaseFiles] = useState([]);

  // Dynamic rolling-window period metadata (Mode 2 defaults to Auto from Excel dates)
  const [featurePeriodLabel, setFeaturePeriodLabel] = useState('10 Nov – 31 Des 2024 & Jan – Des 2025');
  const [targetPeriodLabel, setTargetPeriodLabel] = useState('1 Jan – 19 Jul 2026 (29 Minggu)');
  const [weeksBase, setWeeksBase] = useState('');
  const [weeksTarget, setWeeksTarget] = useState('');
  const [startPrevDate, setStartPrevDate] = useState('');
  const [cutoffTargetDate, setCutoffTargetDate] = useState('');
  const [dropRatioPct, setDropRatioPct] = useState(50);
  const [showAdvancedRawParams, setShowAdvancedRawParams] = useState(false);

  // Validation & retraining states
  const [validating, setValidating] = useState(false);
  const [validationResult, setValidationResult] = useState(null);
  const [retraining, setRetraining] = useState(false);
  const [retrainReport, setRetrainReport] = useState(null);
  const [retrainError, setRetrainError] = useState('');

  // Rollback modal state
  const [rollbackConfirmOpen, setRollbackConfirmOpen] = useState(false);
  const [rollingBack, setRollingBack] = useState(false);
  const [rollbackMsg, setRollbackMsg] = useState('');

  // Expandable 11-feature reference guide
  const [showSchemaGuide, setShowSchemaGuide] = useState(false);

  const loadStatus = useCallback(async () => {
    try {
      const data = await getAdminStatus();
      setStatus(data);
      if (data?.periods?.feature_period_label) {
        setFeaturePeriodLabel(data.periods.feature_period_label);
      }
      if (data?.periods?.target_period_label) {
        setTargetPeriodLabel(data.periods.target_period_label);
      }
    } catch (err) {
      setError(err?.response?.data?.detail || 'Gagal memuat status panel Administrator.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    Promise.resolve().then(() => loadStatus());
  }, [loadStatus]);

  const handleValidate = async (e) => {
    e.preventDefault();
    setValidating(true);
    setValidationResult(null);
    setRetrainReport(null);
    setRetrainError('');

    try {
      const fd = new FormData();
      fd.append('upload_mode', uploadMode);
      fd.append('label_mode', labelMode);
      fd.append('weeks_base', weeksBase ? String(weeksBase) : '0');
      fd.append('weeks_target', weeksTarget ? String(weeksTarget) : '0');
      fd.append('drop_ratio', String(dropRatioPct / 100));
      if (startPrevDate) fd.append('start_prev_date', startPrevDate);
      if (cutoffTargetDate) fd.append('cutoff_target_date', cutoffTargetDate);

      if (uploadMode === 'structured') {
        if (!structuredFile) {
          setValidationResult({
            valid: false,
            errors: ['Silakan pilih berkas CSV atau Excel (.xlsx) terlebih dahulu.'],
            warnings: [],
            summary: {},
            preview: [],
          });
          setValidating(false);
          return;
        }
        fd.append('file', structuredFile);
      } else {
        if (!rawFiles.file_prev || !rawFiles.file_base || !rawFiles.file_target) {
          setValidationResult({
            valid: false,
            errors: [
              'Mode Ekspor Mentah Gerejasoft memerlukan minimal 3 berkas wajib: Ibadah Umum Periode Awal, Periode Dasar, dan Periode Target.',
            ],
            warnings: [],
            summary: {},
            preview: [],
          });
          setValidating(false);
          return;
        }
        Object.entries(rawFiles).forEach(([k, f]) => {
          if (f) fd.append(k, f);
        });
        anakPrevFiles.forEach((f) => fd.append('files_anak_prev', f));
        anakBaseFiles.forEach((f) => fd.append('files_anak_base', f));
      }

      const res = await validateAdminDataset(fd);
      setValidationResult(res);
    } catch (err) {
      setValidationResult({
        valid: false,
        errors: [err?.response?.data?.detail || 'Terjadi kesalahan saat memvalidasi dataset.'],
        warnings: [],
        summary: {},
        preview: [],
      });
    } finally {
      setValidating(false);
    }
  };

  const handleRetrain = async () => {
    if (!validationResult?.valid || !validationResult?.validation_token) return;
    setRetraining(true);
    setRetrainError('');
    setRetrainReport(null);

    try {
      const fd = new FormData();
      fd.append('validation_token', validationResult.validation_token);
      fd.append('label_mode', labelMode);
      fd.append('feature_period_label', featurePeriodLabel);
      fd.append('target_period_label', targetPeriodLabel);

      const report = await retrainModels(fd);
      setRetrainReport(report);
      setValidationResult(null);
      await loadStatus();
    } catch (err) {
      setRetrainError(err?.response?.data?.detail || 'Gagal melatih ulang model.');
    } finally {
      setRetraining(false);
    }
  };

  const handleRollback = async (backupId = 'baseline_skripsi') => {
    setRollingBack(true);
    setRollbackMsg('');
    try {
      const res = await rollbackModels(backupId);
      setRollbackMsg(
        `Berhasil memulihkan snapshot '${res.restored_backup_id}' (${res.population} jemaat, model aktif: ${
          res.selected_model === 'random_forest' ? 'Random Forest' : 'XGBoost'
        }).`
      );
      setRetrainReport(null);
      setRollbackConfirmOpen(false);
      await loadStatus();
    } catch (err) {
      setRollbackMsg(err?.response?.data?.detail || 'Gagal memulihkan model.');
    } finally {
      setRollingBack(false);
    }
  };

  if (loading) return <PageSkeleton />;
  if (error) {
    return (
      <div className="max-w-4xl mx-auto p-6 bg-rose-50 border border-rose-200 rounded-2xl text-rose-800 text-sm">
        {error}
      </div>
    );
  }

  const ds = status?.dataset_summary || {};
  const activeKey = status?.selected_model || 'random_forest';
  const activeMetrics = status?.models?.[activeKey] || {};
  const canRetrain = Boolean(status?.can_retrain);

  return (
    <div className="max-w-6xl mx-auto pb-12 font-sans space-y-6">
      {/* Header Banner */}
      <div className="bg-gradient-to-r from-primary via-purple-700 to-secondary px-8 py-7 rounded-2xl shadow-sm text-white">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-semibold bg-white/15 border border-white/25 mb-2">
              <Database size={14} />
              <span>Panel Administrator &bull; Rolling-Window Model Update</span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight">
              Kelola Data &amp; Pembaruan Model Klasifikasi
            </h1>
            <p className="text-purple-100 text-xs sm:text-sm mt-1 max-w-2xl leading-relaxed">
              Unggah dataset periode baru, lakukan validasi skema 11 fitur dan audit anti-kebocoran data, lalu latih ulang
              kedua kandidat model (Random Forest &amp; XGBoost) secara otomatis dengan hot-reload dasbor.
            </p>
          </div>
          <div className="flex flex-col items-start md:items-end gap-2 shrink-0">
            <span
              className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold border ${
                canRetrain
                  ? 'bg-emerald-500/20 text-emerald-100 border-emerald-300/40'
                  : 'bg-amber-500/25 text-amber-100 border-amber-300/40'
              }`}
            >
              <Server size={13} />
              {canRetrain ? 'Backend Lokal Aktif (Retraining Penuh)' : 'Mode Serverless (Validate & Preview)'}
            </span>
            {canRetrain && (
              <button
                type="button"
                onClick={() => setRollbackConfirmOpen(true)}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-white/15 hover:bg-white/25 border border-white/30 text-white text-xs font-semibold transition-all"
              >
                <RotateCcw size={14} />
                <span>Pulihkan Model Baseline Skripsi</span>
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Read-Only Notice for Vercel Serverless */}
      {!canRetrain && status?.readonly_notice && (
        <div className="bg-amber-50 border-l-4 border-amber-500 p-4 rounded-r-xl text-xs text-amber-900 flex items-start gap-3">
          <AlertTriangle size={18} className="text-amber-600 shrink-0 mt-0.5" />
          <div>
            <strong className="block mb-0.5">Informasi Lingkungan Serverless (Read-Only):</strong>
            {status.readonly_notice}
          </div>
        </div>
      )}

      {rollbackMsg && (
        <div className="bg-emerald-50 border border-emerald-200 p-4 rounded-xl text-xs text-emerald-900 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2 font-semibold">
            <CheckCircle size={16} className="text-emerald-600" />
            <span>{rollbackMsg}</span>
          </div>
          <Link to="/overview" className="text-primary font-bold hover:underline shrink-0">
            Lihat Ringkasan &rarr;
          </Link>
        </div>
      )}

      {/* Active Model & Dataset KPI Strip */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm">
          <span className="text-[11px] font-bold text-gray-500 uppercase">Populasi Dataset Aktif</span>
          <div className="text-2xl font-extrabold text-gray-900 mt-1">
            {(ds.total_members || 0).toLocaleString('id-ID')} <span className="text-xs font-medium text-gray-500">Jemaat</span>
          </div>
          <div className="text-[11px] text-gray-500 mt-1">
            Rasio Kelas: {ds.imbalance_ratio_aman_pct ?? '-'}% Aman : {ds.imbalance_ratio_risk_pct ?? '-'}% Berisiko
          </div>
        </div>

        <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm">
          <span className="text-[11px] font-bold text-gray-500 uppercase">Model Terpilih Aktif</span>
          <div className="text-xl font-extrabold text-primary mt-1">{status?.selected_model_label || 'Random Forest'}</div>
          <div className="text-[11px] text-gray-500 mt-1">
            Ambang (&tau;): <strong>{activeMetrics.threshold ?? '-'}</strong> &bull; {ds.encoded_feature_count || 25} Kolom Encoded
          </div>
        </div>

        <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm">
          <span className="text-[11px] font-bold text-gray-500 uppercase">Performa Test Set (N={ds.test_size || '-'})</span>
          <div className="text-2xl font-extrabold text-primary mt-1">{formatPct(activeMetrics.f1_score)}</div>
          <div className="text-[11px] text-gray-500 mt-1">
            F1-Score &bull; Recall: <strong>{formatPct(activeMetrics.recall)}</strong> &bull; AUC: <strong>{formatPct(activeMetrics.roc_auc)}</strong>
          </div>
        </div>

        <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm">
          <span className="text-[11px] font-bold text-gray-500 uppercase">Pembaruan Terakhir</span>
          <div className="text-sm font-bold text-gray-900 mt-1.5">{formatDateTime(status?.generated_at)}</div>
          <div className="text-[11px] text-gray-500 mt-1 truncate" title={status?.source_filename}>
            Sumber: {status?.source_filename}
          </div>
        </div>
      </div>

      {/* Anti-Data Leakage & Non-Time-Series Rolling Window Callout */}
      <div className="bg-purple-50/70 border border-purple-200 rounded-xl p-4 flex items-start gap-3 text-xs text-gray-700">
        <ShieldAlert size={18} className="text-primary shrink-0 mt-0.5" />
        <div className="leading-relaxed">
          <strong className="text-purple-900">Aturan Anti-Kebocoran Data &amp; Pembaruan Berkelanjutan (Rolling-Window):</strong>{' '}
          Sistem ini menggunakan <em>klasifikasi tabular supervisi</em> (bukan <em>time-series forecasting</em>). Untuk penggunaan
          berkelanjutan antar-tahun (mis. periode fitur 2025–2026 &rarr; target 2027), pastikan seluruh 11 fitur prediktif hanya
          berasal dari periode historis <strong>sebelum</strong> periode target. Validator mendukung nama kolom baku skripsi maupun
          alias agnostik-tahun (<code>Total_Hadir_Periode_Dasar</code>, <code>Active_Months</code>, dst.), dan otomatis mengabaikan kolom
          terlarang (<code>Sesi Ibadah</code> / <code>Jam Check-in</code>).
        </div>
      </div>

      {/* Upload & Validation Card */}
      <div className="bg-white border border-gray-200 rounded-2xl shadow-sm overflow-hidden">
        <div className="px-6 py-4 bg-gray-50 border-b border-gray-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-bold text-gray-900 flex items-center gap-2">
              <Upload size={18} className="text-primary" />
              Langkah 1 — Unggah &amp; Validasi Dataset Baru
            </h2>
            <p className="text-xs text-gray-500 mt-0.5">
              Pilih unggahan terstruktur 1 berkas (Mode 1) atau ekspor mentah Gerejasoft multi-file (Mode 2).
            </p>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => downloadAdminTemplate('xlsx')}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-white border border-gray-300 hover:bg-gray-50 text-gray-700 font-semibold text-xs rounded-lg shadow-2xs"
            >
              <Download size={14} /> Template .xlsx
            </button>
            <button
              type="button"
              onClick={() => downloadAdminTemplate('csv')}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-white border border-gray-300 hover:bg-gray-50 text-gray-700 font-semibold text-xs rounded-lg shadow-2xs"
            >
              <Download size={14} /> Template .csv
            </button>
          </div>
        </div>

        <form onSubmit={handleValidate} className="p-6 space-y-5">
          {/* Upload Mode Switcher */}
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => {
                setUploadMode('structured');
                setValidationResult(null);
              }}
              className={`px-4 py-2 rounded-xl text-xs sm:text-sm font-semibold border transition-all ${
                uploadMode === 'structured'
                  ? 'bg-primary text-white border-primary shadow-xs'
                  : 'bg-white text-gray-600 border-gray-200 hover:bg-gray-50'
              }`}
            >
              Mode 1: Dataset Terstruktur (1 File CSV / XLSX)
            </button>
            <button
              type="button"
              disabled={!canRetrain}
              onClick={() => {
                setUploadMode('raw_gerejasoft');
                setValidationResult(null);
              }}
              className={`px-4 py-2 rounded-xl text-xs sm:text-sm font-semibold border transition-all disabled:opacity-50 ${
                uploadMode === 'raw_gerejasoft'
                  ? 'bg-primary text-white border-primary shadow-xs'
                  : 'bg-white text-gray-600 border-gray-200 hover:bg-gray-50'
              }`}
            >
              Mode 2: Ekspor Mentah Gerejasoft GKB (Multi-File XLSX)
            </button>
          </div>

          {uploadMode === 'structured' ? (
            <div className="space-y-4">
              <div className="border-2 border-dashed border-purple-200 hover:border-primary/60 rounded-xl p-6 bg-purple-50/20 text-center transition-colors">
                <FileSpreadsheet size={32} className="mx-auto text-primary mb-2" />
                <label className="block text-sm font-semibold text-gray-800 mb-1 cursor-pointer">
                  Pilih atau Tarik Berkas Dataset (.csv atau .xlsx)
                </label>
                <p className="text-xs text-gray-500 mb-3">
                  Wajib memuat kolom <code>Nomor</code>, 11 atribut input model, serta kolom target (<code>Risiko_Turun</code> atau <code>Total_Hadir_2026</code>).
                </p>
                <input
                  type="file"
                  accept=".csv,.xlsx,.xls"
                  onChange={(e) => {
                    setStructuredFile(e.target.files?.[0] || null);
                    setValidationResult(null);
                  }}
                  className="block mx-auto text-xs text-gray-600 file:mr-3 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-primary file:text-white hover:file:bg-purple-800 cursor-pointer"
                />
                {structuredFile && (
                  <p className="mt-2 text-xs font-bold text-emerald-700">
                    Berkas terpilih: {structuredFile.name} ({(structuredFile.size / 1024).toFixed(1)} KB)
                  </p>
                )}
              </div>

              {/* Label Source Option */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 bg-gray-50 p-4 rounded-xl border border-gray-200">
                <div>
                  <label className="block text-xs font-bold text-gray-700 mb-1">Sumber Label Target</label>
                  <select
                    value={labelMode}
                    onChange={(e) => setLabelMode(e.target.value)}
                    className="w-full px-3 py-2 text-xs border border-gray-300 rounded-lg bg-white"
                  >
                    <option value="auto">Otomatis (Prioritas Kolom Risiko_Turun)</option>
                    <option value="verified">Kolom Risiko_Turun Terverifikasi GKB (0/1)</option>
                    <option value="rule_based">Konstruksi Standar GKB (dari Total_Hadir_2026)</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-bold text-gray-700 mb-1">Label Periode Fitur (Ditampilkan di UI)</label>
                  <input
                    type="text"
                    value={featurePeriodLabel}
                    onChange={(e) => setFeaturePeriodLabel(e.target.value)}
                    className="w-full px-3 py-2 text-xs border border-gray-300 rounded-lg bg-white"
                    placeholder="Contoh: 2025 & 2026"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-gray-700 mb-1">Label Periode Target / Evaluasi</label>
                  <input
                    type="text"
                    value={targetPeriodLabel}
                    onChange={(e) => setTargetPeriodLabel(e.target.value)}
                    className="w-full px-3 py-2 text-xs border border-gray-300 rounded-lg bg-white"
                    placeholder="Contoh: Jan – Jul 2027 (29 Minggu)"
                  />
                </div>
              </div>
            </div>
          ) : (
            <div className="space-y-4">
              <div className="bg-emerald-50 border border-emerald-200 rounded-xl px-4 py-3 text-xs text-emerald-900 leading-relaxed">
                <strong>Mode Otomatis (Default untuk Data Masa Depan):</strong> Cukup unggah berkas ekspor mentah Excel dari Gerejasoft
                (seperti yang ada di folder <code>dataset/raw/</code>). Sistem otomatis membaca seluruh tanggal Minggu dan menghitung jumlah
                minggu aktual tanpa perlu mengisi tanggal <em>cutoff</em> secara manual. Jemaat sangat baru yang belum memiliki kehadiran
                pada periode dasar otomatis dikecualikan dari prioritas penurunan (&gt;50%).
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {[
                  {
                    key: 'file_prev',
                    label: '1. Ibadah Umum Periode Awal (.xlsx) *',
                    hint: 'Contoh: Laporan 2024.xlsx',
                  },
                  {
                    key: 'file_base',
                    label: '2. Ibadah Umum Periode Dasar (.xlsx) *',
                    hint: 'Contoh: Laporan 2025.xlsx',
                  },
                  {
                    key: 'file_target',
                    label: '3. Ibadah Umum Periode Target (.xlsx) *',
                    hint: 'Contoh: Laporan 2026.xlsx',
                  },
                  {
                    key: 'file_pw',
                    label: '4. Presensi Komisi PW (.xlsx — Opsional)',
                    hint: 'Contoh: Persekutuan Wanita 2025-2026.xlsx',
                  },
                  {
                    key: 'file_usindah',
                    label: '5. Presensi Komisi Usindah (.xlsx — Opsional)',
                    hint: 'Contoh: Persekutuan Usindah 2024-2026.xlsx',
                  },
                ].map((slot) => (
                  <div key={slot.key} className="p-3.5 rounded-xl border border-gray-200 bg-gray-50/70">
                    <label className="block text-xs font-bold text-gray-700 mb-0.5">{slot.label}</label>
                    <p className="text-[11px] text-gray-400 mb-2">{slot.hint}</p>
                    <input
                      type="file"
                      accept=".xlsx,.xls"
                      onChange={(e) => {
                        setRawFiles((prev) => ({ ...prev, [slot.key]: e.target.files?.[0] || null }));
                        setValidationResult(null);
                      }}
                      className="block w-full text-[11px] text-gray-600 file:mr-2 file:py-1.5 file:px-3 file:rounded-md file:border-0 file:text-[11px] file:font-semibold file:bg-purple-100 file:text-primary"
                    />
                  </div>
                ))}

                {/* Multi-file Anak & Remaja slots */}
                <div className="p-3.5 rounded-xl border border-gray-200 bg-gray-50/70">
                  <label className="block text-xs font-bold text-gray-700 mb-0.5">
                    6. Anak &amp; Remaja Periode Awal (Opsional — Multi-File)
                  </label>
                  <p className="text-[11px] text-gray-400 mb-2">
                    Pilih banyak berkas .xlsx dari folder Anak/Remaja periode awal
                  </p>
                  <input
                    type="file"
                    multiple
                    accept=".xlsx,.xls"
                    onChange={(e) => {
                      setAnakPrevFiles(Array.from(e.target.files || []));
                      setValidationResult(null);
                    }}
                    className="block w-full text-[11px] text-gray-600 file:mr-2 file:py-1.5 file:px-3 file:rounded-md file:border-0 file:text-[11px] file:font-semibold file:bg-purple-100 file:text-primary"
                  />
                  {anakPrevFiles.length > 0 && (
                    <p className="mt-1.5 text-[11px] font-semibold text-emerald-700">
                      {anakPrevFiles.length} berkas terpilih
                    </p>
                  )}
                </div>

                <div className="p-3.5 rounded-xl border border-gray-200 bg-gray-50/70 md:col-span-2">
                  <label className="block text-xs font-bold text-gray-700 mb-0.5">
                    7. Anak &amp; Remaja Periode Dasar (Opsional — Multi-File)
                  </label>
                  <p className="text-[11px] text-gray-400 mb-2">
                    Pilih banyak berkas .xlsx dari folder Anak/Remaja periode dasar (untuk Fuzzy Matching Alamat &gt;90%)
                  </p>
                  <input
                    type="file"
                    multiple
                    accept=".xlsx,.xls"
                    onChange={(e) => {
                      setAnakBaseFiles(Array.from(e.target.files || []));
                      setValidationResult(null);
                    }}
                    className="block w-full text-[11px] text-gray-600 file:mr-2 file:py-1.5 file:px-3 file:rounded-md file:border-0 file:text-[11px] file:font-semibold file:bg-purple-100 file:text-primary"
                  />
                  {anakBaseFiles.length > 0 && (
                    <p className="mt-1.5 text-[11px] font-semibold text-emerald-700">
                      {anakBaseFiles.length} berkas terpilih
                    </p>
                  )}
                </div>
              </div>

              {/* Collapsible Advanced Date Window & Baseline Preset */}
              <div className="border border-gray-200 rounded-xl overflow-hidden">
                <button
                  type="button"
                  onClick={() => setShowAdvancedRawParams(!showAdvancedRawParams)}
                  className="w-full px-4 py-2.5 bg-gray-50 hover:bg-gray-100 text-left text-xs font-bold text-gray-700 flex items-center justify-between"
                >
                  <span>
                    Pengaturan Lanjutan (Opsional: Filter Tanggal Cutoff / Replikasi Baseline Skripsi)
                    {startPrevDate || cutoffTargetDate || weeksBase || weeksTarget ? ' — Kustom Aktif' : ' — Otomatis'}
                  </span>
                  {showAdvancedRawParams ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
                </button>
                {showAdvancedRawParams && (
                  <div className="p-4 bg-white space-y-4">
                    <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-gray-100">
                      <span className="text-[11px] text-gray-500">
                        Biarkan kosong untuk data periode baru (sistem menghitung seluruh tanggal &amp; minggu otomatis).
                      </span>
                      <div className="flex flex-wrap gap-2">
                        <button
                          type="button"
                          onClick={() => {
                            setStartPrevDate('2024-11-10');
                            setCutoffTargetDate('2026-07-19');
                            setWeeksBase('52');
                            setWeeksTarget('29');
                            setDropRatioPct(50);
                          }}
                          className="px-3 py-1.5 rounded-lg bg-purple-50 hover:bg-purple-100 text-primary border border-purple-200 text-[11px] font-bold"
                        >
                          Isi Batas Baseline Skripsi (10 Nov 2024 – 19 Jul 2026)
                        </button>
                        <button
                          type="button"
                          onClick={() => {
                            setStartPrevDate('');
                            setCutoffTargetDate('');
                            setWeeksBase('');
                            setWeeksTarget('');
                            setDropRatioPct(50);
                          }}
                          className="px-3 py-1.5 rounded-lg bg-gray-100 hover:bg-gray-200 text-gray-700 text-[11px] font-semibold"
                        >
                          Reset ke Otomatis
                        </button>
                      </div>
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
                      <div>
                        <label className="block text-[11px] font-bold text-gray-700 mb-1">Mulai Periode Awal</label>
                        <input
                          type="date"
                          value={startPrevDate}
                          onChange={(e) => setStartPrevDate(e.target.value)}
                          className="w-full px-2.5 py-1.5 text-xs border border-gray-300 rounded-lg bg-white"
                        />
                      </div>
                      <div>
                        <label className="block text-[11px] font-bold text-gray-700 mb-1">Cutoff Periode Target</label>
                        <input
                          type="date"
                          value={cutoffTargetDate}
                          onChange={(e) => setCutoffTargetDate(e.target.value)}
                          className="w-full px-2.5 py-1.5 text-xs border border-gray-300 rounded-lg bg-white"
                        />
                      </div>
                      <div>
                        <label className="block text-[11px] font-bold text-gray-700 mb-1">Minggu Dasar (Opsional)</label>
                        <input
                          type="number"
                          min={1}
                          max={53}
                          placeholder="Otomatis"
                          value={weeksBase}
                          onChange={(e) => setWeeksBase(e.target.value)}
                          className="w-full px-2.5 py-1.5 text-xs border border-gray-300 rounded-lg bg-white"
                        />
                      </div>
                      <div>
                        <label className="block text-[11px] font-bold text-gray-700 mb-1">Minggu Target (Opsional)</label>
                        <input
                          type="number"
                          min={1}
                          max={53}
                          placeholder="Otomatis"
                          value={weeksTarget}
                          onChange={(e) => setWeeksTarget(e.target.value)}
                          className="w-full px-2.5 py-1.5 text-xs border border-gray-300 rounded-lg bg-white"
                        />
                      </div>
                      <div>
                        <label className="block text-[11px] font-bold text-gray-700 mb-1">Ambang Turun (%)</label>
                        <input
                          type="number"
                          min={20}
                          max={80}
                          value={dropRatioPct}
                          onChange={(e) => setDropRatioPct(Number(e.target.value))}
                          className="w-full px-2.5 py-1.5 text-xs border border-gray-300 rounded-lg bg-white"
                        />
                      </div>
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Collapsible 11-Feature Guide */}
          <div className="border border-gray-200 rounded-xl overflow-hidden">
            <button
              type="button"
              onClick={() => setShowSchemaGuide(!showSchemaGuide)}
              className="w-full px-4 py-2.5 bg-gray-50 hover:bg-gray-100 text-left text-xs font-bold text-gray-700 flex items-center justify-between"
            >
              <span>Lihat Spesifikasi 11 Kolom Fitur Wajib &amp; Alias Lintas Tahun</span>
              {showSchemaGuide ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
            </button>
            {showSchemaGuide && (
              <div className="p-4 text-xs text-gray-600 grid grid-cols-1 md:grid-cols-2 gap-2 bg-white">
                <div><strong>1. Gender</strong> — Pria / Wanita / Unknown</div>
                <div><strong>2. Wilayah</strong> — Kode 1–12, LK, Unknown (dinamis)</div>
                <div><strong>3. Total_Hadir_2024</strong> (alias: <code>Total_Hadir_Periode_Awal</code>)</div>
                <div><strong>4. Total_Hadir_2025</strong> (alias: <code>Total_Hadir_Periode_Dasar</code>)</div>
                <div><strong>5. Active_Months_2025</strong> (alias: <code>Active_Months</code>, 0–12)</div>
                <div><strong>6. Variability_2025</strong> (alias: <code>Variability</code>, &ge; 0)</div>
                <div><strong>7. Trend_H2_H1_2025</strong> (alias: <code>Trend_H2_H1</code>)</div>
                <div><strong>8. Rasio_Hari_Raya</strong> (0.00–1.00)</div>
                <div><strong>9. Total_Hadir_Komisi_2025</strong> (alias: <code>Total_Hadir_Komisi</code>)</div>
                <div><strong>10. Jumlah_Anak_Aktif_2025</strong> (alias: <code>Jumlah_Anak_Aktif</code>)</div>
                <div><strong>11. Anak_Berhenti</strong> (biner 0 atau 1)</div>
                <div><strong>Target:</strong> <code>Risiko_Turun</code> (0/1) atau <code>Total_Hadir_2026</code></div>
              </div>
            )}
          </div>

          <div className="flex justify-end">
            <button
              type="submit"
              disabled={validating}
              className="inline-flex items-center gap-2 px-6 py-2.5 bg-primary hover:bg-purple-800 text-white font-bold text-sm rounded-xl shadow-sm transition-all disabled:opacity-60"
            >
              <CheckCircle size={16} />
              <span>{validating ? 'Memvalidasi Dataset...' : 'Validasi & Pratinjau Dataset'}</span>
            </button>
          </div>
        </form>
      </div>

      {/* Validation Result & Step 2 Retrain Trigger */}
      {validationResult && (
        <div className="bg-white border border-gray-200 rounded-2xl p-6 shadow-sm space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-gray-100">
            <div className="flex items-center gap-2.5">
              {validationResult.valid ? (
                <CheckCircle size={24} className="text-emerald-600 shrink-0" />
              ) : (
                <XCircle size={24} className="text-rose-600 shrink-0" />
              )}
              <div>
                <h3 className="text-lg font-bold text-gray-900">
                  {validationResult.valid
                    ? 'Validasi Lolos — Siap untuk Pelatihan Ulang Model'
                    : 'Validasi Gagal — Perbaiki Galat Dataset Terlebih Dahulu'}
                </h3>
                <p className="text-xs text-gray-500">
                  Berkas: <strong>{validationResult.source_filename || '-'}</strong>
                </p>
              </div>
            </div>
            {validationResult.summary?.leakage_check_passed && (
              <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold bg-emerald-50 text-emerald-800 border border-emerald-200">
                <CheckCircle size={13} /> Zero Leakage Check: PASS
              </span>
            )}
          </div>

          {/* 4 Validation Cards */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div className="p-3 rounded-xl bg-gray-50 border border-gray-200 text-center">
              <div className="text-[11px] font-bold text-gray-500 uppercase">Total Baris</div>
              <div className="text-xl font-extrabold text-gray-900">{validationResult.summary?.total_rows ?? 0}</div>
            </div>
            <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-center">
              <div className="text-[11px] font-bold text-emerald-700 uppercase">Data Valid</div>
              <div className="text-xl font-extrabold text-emerald-800">{validationResult.summary?.valid_rows ?? 0}</div>
            </div>
            <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-center">
              <div className="text-[11px] font-bold text-amber-700 uppercase">Peringatan</div>
              <div className="text-xl font-extrabold text-amber-800">{validationResult.warnings?.length ?? 0}</div>
            </div>
            <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-center">
              <div className="text-[11px] font-bold text-rose-700 uppercase">Galat (Error)</div>
              <div className="text-xl font-extrabold text-rose-800">{validationResult.errors?.length ?? 0}</div>
            </div>
          </div>

          {/* Class distribution strip */}
          {validationResult.valid && validationResult.summary?.class_distribution && (
            <div className="p-3.5 rounded-xl bg-purple-50/60 border border-purple-200 text-xs text-gray-700 flex flex-wrap items-center gap-x-6 gap-y-1">
              <span>
                <strong>Distribusi Target:</strong> Aman ={' '}
                <strong>{validationResult.summary.class_distribution['0']}</strong>, Berisiko ={' '}
                <strong>{validationResult.summary.class_distribution['1']}</strong> (
                {validationResult.summary.imbalance_ratio})
              </span>
              <span>
                <strong>Wilayah Terdeteksi:</strong> {validationResult.summary.wilayah_categories?.length || 0} kategori
              </span>
              <span>
                <strong>Tidak Aktif (Hadir=0):</strong> {validationResult.summary.inactive_count ?? 0} jemaat
              </span>
            </div>
          )}

          {/* Errors List */}
          {validationResult.errors?.length > 0 && (
            <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 space-y-1.5 text-xs text-rose-800">
              <div className="font-bold flex items-center gap-1.5">
                <XCircle size={15} /> Daftar Galat yang Memblokir Pelatihan:
              </div>
              <ul className="list-disc pl-5 space-y-1">
                {validationResult.errors.map((errMsg, idx) => (
                  <li key={idx}>{errMsg}</li>
                ))}
              </ul>
            </div>
          )}

          {/* Warnings List */}
          {validationResult.warnings?.length > 0 && (
            <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 space-y-1.5 text-xs text-amber-900">
              <div className="font-bold flex items-center gap-1.5">
                <AlertTriangle size={15} /> Catatan &amp; Peringatan Audit:
              </div>
              <ul className="list-disc pl-5 space-y-1">
                {validationResult.warnings.map((wMsg, idx) => (
                  <li key={idx}>{wMsg}</li>
                ))}
              </ul>
            </div>
          )}

          {/* Preview 10 Rows */}
          {validationResult.preview?.length > 0 && (
            <div>
              <h4 className="text-xs font-bold uppercase tracking-wider text-gray-500 mb-2">
                Pratinjau 10 Baris Pertama Dataset Tervalidasi
              </h4>
              <div className="overflow-x-auto border border-gray-200 rounded-xl">
                <table className="w-full text-left text-xs">
                  <thead className="bg-gray-50 text-gray-600 border-b border-gray-200">
                    <tr>
                      {Object.keys(validationResult.preview[0]).map((col) => (
                        <th key={col} className="px-3 py-2 font-bold whitespace-nowrap">
                          {col}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {validationResult.preview.map((row, rIdx) => (
                      <tr key={rIdx} className="hover:bg-gray-50">
                        {Object.keys(validationResult.preview[0]).map((col) => (
                          <td key={col} className="px-3 py-2 whitespace-nowrap text-gray-700">
                            {row[col] !== null && row[col] !== undefined ? String(row[col]) : '-'}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {retrainError && (
            <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-xs">
              {retrainError}
            </div>
          )}

          {/* Step 2 Action Button */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-4 border-t border-gray-100">
            <div className="text-xs text-gray-500">
              {retraining
                ? 'Sedang melatih ulang: Split 80:20 → 5-Fold CV GridSearch RF & XGB → Optimasi Threshold OOF → SHAP → Hot-Reload...'
                : 'Snapshot otomatis akan dibuat sebelum artefak model aktif diperbarui.'}
            </div>
            <button
              type="button"
              onClick={handleRetrain}
              disabled={!validationResult.valid || !canRetrain || retraining}
              className="inline-flex items-center justify-center gap-2 px-6 py-3 bg-gradient-to-r from-primary to-secondary text-white font-bold text-sm rounded-xl shadow-sm hover:opacity-95 transition-all disabled:opacity-45 disabled:cursor-not-allowed shrink-0"
            >
              <RefreshCw size={16} className={retraining ? 'animate-spin' : ''} />
              <span>{retraining ? 'Melatih Ulang Model...' : 'Langkah 2: Latih Ulang & Terapkan Model Baru'}</span>
            </button>
          </div>
        </div>
      )}

      {/* Before vs After Retraining Report */}
      {retrainReport && (
        <div className="bg-emerald-50/60 border border-emerald-300 rounded-2xl p-6 shadow-sm space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <Sparkles size={22} className="text-emerald-700" />
              <div>
                <h3 className="text-lg font-bold text-emerald-950">
                  Pembaruan Model Berhasil Diterapkan ({retrainReport.duration_seconds} detik)
                </h3>
                <p className="text-xs text-emerald-800">
                  Model terpilih baru:{' '}
                  <strong>
                    {retrainReport.selected_model === 'random_forest' ? 'Random Forest' : 'XGBoost'}
                  </strong>{' '}
                  &bull; Seluruh halaman dasbor telah di-<em>hot-reload</em> otomatis.
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <Link
                to="/overview"
                className="inline-flex items-center gap-1.5 px-4 py-2 bg-emerald-700 hover:bg-emerald-800 text-white font-bold text-xs rounded-xl"
              >
                Buka Ringkasan <ArrowRight size={14} />
              </Link>
              <Link
                to="/models"
                className="inline-flex items-center gap-1.5 px-4 py-2 bg-white border border-emerald-300 text-emerald-900 font-bold text-xs rounded-xl hover:bg-emerald-50"
              >
                Lihat Evaluasi Model
              </Link>
            </div>
          </div>

          <div className="overflow-x-auto bg-white rounded-xl border border-emerald-200">
            <table className="w-full text-left text-xs">
              <thead className="bg-gray-50 text-gray-600 border-b border-gray-200">
                <tr>
                  <th className="px-4 py-2.5">Kandidat Model</th>
                  <th className="px-4 py-2.5">F1-Score (Lama &rarr; Baru)</th>
                  <th className="px-4 py-2.5">Recall (Lama &rarr; Baru)</th>
                  <th className="px-4 py-2.5">Precision (Lama &rarr; Baru)</th>
                  <th className="px-4 py-2.5">ROC-AUC (Lama &rarr; Baru)</th>
                  <th className="px-4 py-2.5">Threshold</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {[
                  { key: 'random_forest', label: 'Random Forest' },
                  { key: 'xgboost', label: 'XGBoost' },
                ].map((m) => {
                  const bef = retrainReport.before?.models?.[m.key] || {};
                  const aft = retrainReport.after?.models?.[m.key] || {};
                  const isWin = retrainReport.selected_model === m.key;
                  return (
                    <tr key={m.key} className={isWin ? 'bg-purple-50/40 font-semibold' : ''}>
                      <td className="px-4 py-3 text-gray-900">
                        {m.label}{' '}
                        {isWin && (
                          <span className="ml-1 px-2 py-0.5 text-[10px] font-bold rounded-full bg-primary text-white">
                            Terpilih
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-3">
                        {formatPct(bef.f1_score)} &rarr; <strong className="text-primary">{formatPct(aft.f1_score)}</strong>
                      </td>
                      <td className="px-4 py-3">
                        {formatPct(bef.recall)} &rarr; <strong>{formatPct(aft.recall)}</strong>
                      </td>
                      <td className="px-4 py-3">
                        {formatPct(bef.precision)} &rarr; <strong>{formatPct(aft.precision)}</strong>
                      </td>
                      <td className="px-4 py-3">
                        {formatPct(bef.roc_auc)} &rarr; <strong>{formatPct(aft.roc_auc)}</strong>
                      </td>
                      <td className="px-4 py-3 font-mono">{aft.threshold ?? '-'}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* History Table */}
      <div className="bg-white border border-gray-200 rounded-2xl p-6 shadow-sm">
        <h3 className="text-base font-bold text-gray-900 flex items-center gap-2 mb-4">
          <History size={18} className="text-primary" />
          Riwayat Pembaruan &amp; Pemulihan Model
        </h3>
        {status?.history?.length > 0 ? (
          <div className="overflow-x-auto border border-gray-200 rounded-xl">
            <table className="w-full text-left text-xs">
              <thead className="bg-gray-50 text-gray-600 border-b border-gray-200">
                <tr>
                  <th className="px-4 py-2.5">Waktu</th>
                  <th className="px-4 py-2.5">Aksi</th>
                  <th className="px-4 py-2.5">Sumber / Backup</th>
                  <th className="px-4 py-2.5 text-center">Populasi</th>
                  <th className="px-4 py-2.5">Model Terpilih</th>
                  <th className="px-4 py-2.5 text-center">RF F1</th>
                  <th className="px-4 py-2.5 text-center">XGB F1</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {status.history.map((h, i) => (
                  <tr key={i} className="hover:bg-gray-50">
                    <td className="px-4 py-2.5 whitespace-nowrap">{formatDateTime(h.timestamp)}</td>
                    <td className="px-4 py-2.5">
                      <span
                        className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase ${
                          h.event === 'rollback'
                            ? 'bg-amber-100 text-amber-800'
                            : 'bg-purple-100 text-purple-800'
                        }`}
                      >
                        {h.event}
                      </span>
                    </td>
                    <td className="px-4 py-2.5 text-gray-600">{h.source_filename || h.backup_id || '-'}</td>
                    <td className="px-4 py-2.5 text-center font-semibold">{h.population}</td>
                    <td className="px-4 py-2.5 font-semibold text-primary">
                      {h.selected_model === 'random_forest' ? 'Random Forest' : 'XGBoost'}
                    </td>
                    <td className="px-4 py-2.5 text-center font-mono">{formatPct(h.rf_f1)}</td>
                    <td className="px-4 py-2.5 text-center font-mono">{formatPct(h.xgb_f1)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-xs text-gray-500 bg-gray-50 p-4 rounded-xl border border-gray-100">
            Belum ada riwayat pembaruan model. Sistem saat ini menjalankan model <strong>Baseline Skripsi Asli</strong>.
          </p>
        )}
      </div>

      {/* Rollback Confirmation Modal */}
      {rollbackConfirmOpen && (
        <div
          className="fixed inset-0 bg-black/50 backdrop-blur-xs z-50 flex items-center justify-center p-4"
          onClick={() => setRollbackConfirmOpen(false)}
        >
          <div
            className="bg-white rounded-2xl shadow-xl max-w-md w-full p-6 space-y-4"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-amber-100 text-amber-700">
                <RotateCcw size={22} />
              </div>
              <h3 className="text-lg font-bold text-gray-900">Pulihkan Model Baseline Skripsi?</h3>
            </div>
            <p className="text-xs text-gray-600 leading-relaxed">
              Tindakan ini akan mengembalikan seluruh artefak model, nilai SHAP, template TPW, dan dasbor ke snapshot
              asli skripsi (935 jemaat, Test Set 187, Random Forest F1 = 60.61% vs XGBoost F1 = 60.19%) secara instan.
            </p>
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setRollbackConfirmOpen(false)}
                className="px-4 py-2 rounded-lg bg-gray-100 hover:bg-gray-200 text-gray-700 text-xs font-semibold"
              >
                Batal
              </button>
              <button
                type="button"
                disabled={rollingBack}
                onClick={() => handleRollback('baseline_skripsi')}
                className="px-4 py-2 rounded-lg bg-amber-600 hover:bg-amber-700 text-white text-xs font-bold disabled:opacity-60"
              >
                {rollingBack ? 'Memulihkan...' : 'Ya, Pulihkan Baseline'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default AdminDataManagement;
