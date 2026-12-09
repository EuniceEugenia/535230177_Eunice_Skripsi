import React, { useState } from 'react';
import {
  Sparkles,
  Play,
  RotateCcw,
  AlertTriangle,
  CheckCircle,
  Info,
  Sliders,
} from 'lucide-react';
import { predictSingleMember } from '../services/api';
import RiskBadge from './RiskBadge';

const PRESETS = [
  {
    id: 'SIM-01',
    name: 'Penurunan Drastis',
    desc: 'Early drop-off Semester 2 tanpa komisi (RF 61,38%)',
    values: {
      Gender: 'Pria',
      Wilayah: '3',
      Total_Hadir_2024: 6,
      Total_Hadir_2025: 14,
      Active_Months_2025: 5,
      Variability_2025: 1.45,
      Trend_H2_H1_2025: -10,
      Rasio_Hari_Raya: 0.22,
      Total_Hadir_Komisi_2025: 0,
      Jumlah_Anak_Aktif_2025: 0,
      Anak_Berhenti: 0,
    },
  },
  {
    id: 'SIM-02',
    name: 'Anak Berhenti SM',
    desc: 'Hadir sporadis & anak berhenti Sekolah Minggu (RF 71,56%)',
    values: {
      Gender: 'Wanita',
      Wilayah: '6',
      Total_Hadir_2024: 4,
      Total_Hadir_2025: 8,
      Active_Months_2025: 4,
      Variability_2025: 0.9,
      Trend_H2_H1_2025: -4,
      Rasio_Hari_Raya: 0.11,
      Total_Hadir_Komisi_2025: 0,
      Jumlah_Anak_Aktif_2025: 0,
      Anak_Berhenti: 1,
    },
  },
  {
    id: 'SIM-03',
    name: 'Borderline (Tengah)',
    desc: 'Kehadiran menengah, fluktuasi Semester 2 (RF 48,14%)',
    values: {
      Gender: 'Pria',
      Wilayah: '1',
      Total_Hadir_2024: 3,
      Total_Hadir_2025: 22,
      Active_Months_2025: 9,
      Variability_2025: 1.25,
      Trend_H2_H1_2025: -4,
      Rasio_Hari_Raya: 0.44,
      Total_Hadir_Komisi_2025: 0,
      Jumlah_Anak_Aktif_2025: 1,
      Anak_Berhenti: 0,
    },
  },
  {
    id: 'SIM-04',
    name: 'Aktif Komisi',
    desc: 'Ibadah umum moderat namun aktif di PW/Usindah (RF 15,20%)',
    values: {
      Gender: 'Wanita',
      Wilayah: '2',
      Total_Hadir_2024: 5,
      Total_Hadir_2025: 28,
      Active_Months_2025: 11,
      Variability_2025: 0.85,
      Trend_H2_H1_2025: 0,
      Rasio_Hari_Raya: 0.67,
      Total_Hadir_Komisi_2025: 12,
      Jumlah_Anak_Aktif_2025: 2,
      Anak_Berhenti: 0,
    },
  },
  {
    id: 'SIM-05',
    name: 'Konsisten Aktif',
    desc: 'Hadir rutin sepanjang tahun + komisi & anak (RF 9,26%)',
    values: {
      Gender: 'Pria',
      Wilayah: '5',
      Total_Hadir_2024: 7,
      Total_Hadir_2025: 46,
      Active_Months_2025: 12,
      Variability_2025: 0.6,
      Trend_H2_H1_2025: 2,
      Rasio_Hari_Raya: 0.89,
      Total_Hadir_Komisi_2025: 8,
      Jumlah_Anak_Aktif_2025: 1,
      Anak_Berhenti: 0,
    },
  },
  {
    id: 'SIM-06',
    name: 'Tidak Aktif (0 Hadir)',
    desc: 'Aturan deterministik arsip tanpa hadir tahun dasar',
    values: {
      Gender: 'Wanita',
      Wilayah: '4',
      Total_Hadir_2024: 2,
      Total_Hadir_2025: 0,
      Active_Months_2025: 0,
      Variability_2025: 0,
      Trend_H2_H1_2025: 0,
      Rasio_Hari_Raya: 0,
      Total_Hadir_Komisi_2025: 0,
      Jumlah_Anak_Aktif_2025: 0,
      Anak_Berhenti: 0,
    },
  },
];

const DEFAULT_WILAYAH = [
  '1', '2', '3', '4', '5', '6', '7', '8', '9', '10', '11', '12', 'LK', 'Unknown',
];

const SinglePredictionSimulator = ({ wilayahCategories = null }) => {
  const [form, setForm] = useState(PRESETS[0].values);
  const [activePreset, setActivePreset] = useState('SIM-01');
  const [result, setResult] = useState(null);
  const [shapModel, setShapModel] = useState('active');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const wilayahList =
    Array.isArray(wilayahCategories) && wilayahCategories.length > 0
      ? wilayahCategories.map((w) => (w === 'Luar Kota' ? 'LK' : w))
      : DEFAULT_WILAYAH;

  const updateField = (key, value) => {
    setActivePreset(null);
    setForm((prev) => ({ ...prev, [key]: value }));
  };

  const applyPreset = (preset) => {
    setActivePreset(preset.id);
    setForm({ ...preset.values });
    setError('');
    setNotice('');
  };

  const handlePredict = async (e) => {
    if (e) e.preventDefault();
    setLoading(true);
    setError('');
    setNotice('');
    try {
      const payload = {
        Gender: form.Gender,
        Wilayah: form.Wilayah,
        Total_Hadir_2024: Number(form.Total_Hadir_2024),
        Total_Hadir_2025: Number(form.Total_Hadir_2025),
        Active_Months_2025: Number(form.Active_Months_2025),
        Variability_2025: Number(form.Variability_2025),
        Trend_H2_H1_2025: Number(form.Trend_H2_H1_2025),
        Rasio_Hari_Raya: Number(form.Rasio_Hari_Raya),
        Total_Hadir_Komisi_2025: Number(form.Total_Hadir_Komisi_2025),
        Jumlah_Anak_Aktif_2025: Number(form.Jumlah_Anak_Aktif_2025),
        Anak_Berhenti: Number(form.Anak_Berhenti),
      };
      const res = await predictSingleMember(payload);
      setResult(res);
    } catch (err) {
      const detail = err?.response?.data?.detail;
      if (err?.response?.status === 501) {
        setNotice(
          detail ||
            'Pada mode pratinjau Vercel (read-only), 6 preset skenario uji (SIM-01 s.d. SIM-06) dapat langsung dijalankan. Untuk angka kustom bebas, jalankan backend FastAPI lokal.'
        );
      } else {
        setError(
          typeof detail === 'string'
            ? detail
            : 'Gagal menjalankan prediksi. Pastikan seluruh 11 nilai input berada dalam rentang valid.'
        );
      }
    } finally {
      setLoading(false);
    }
  };

  const displayShapKey =
    shapModel === 'active' ? result?.selected_model || 'random_forest' : shapModel;
  const shapItems = result?.shap_local?.[displayShapKey] || [];
  const maxAbsShap = Math.max(...shapItems.map((i) => Math.abs(i.shap_value)), 0.01);

  return (
    <div className="space-y-6">
      {/* Intro Banner */}
      <div className="bg-gradient-to-r from-purple-50 via-white to-pink-50 border border-purple-200 rounded-2xl p-6 shadow-sm">
        <div className="flex items-start gap-3">
          <div className="p-2.5 rounded-xl bg-primary text-white shrink-0">
            <Sliders size={22} />
          </div>
          <div>
            <h3 className="text-xl font-bold text-gray-900">
              Simulasi Prediksi Individu — Eksplisit 11 Variabel Input Model
            </h3>
            <p className="text-xs sm:text-sm text-gray-600 mt-1 leading-relaxed">
              Formulir ini memperlihatkan secara transparan <strong>tepat 11 atribut masukan</strong> yang dibutuhkan oleh
              Random Forest dan XGBoost untuk mengklasifikasikan seorang jemaat ke kelas{' '}
              <strong>Aman</strong>, <strong>Berisiko</strong>, atau <strong>Tidak Aktif</strong> (tanpa atribut terlarang seperti Sesi Ibadah atau Jam Check-in).
            </p>
          </div>
        </div>
      </div>

      {/* 6 Quick Presets (Tabel 4.5 Bab 4) */}
      <div className="bg-white border border-gray-200 rounded-2xl p-5 shadow-sm">
        <div className="flex items-center justify-between flex-wrap gap-2 mb-3">
          <span className="text-xs font-bold uppercase tracking-wider text-gray-500">
            Preset Skenario Uji Cepat (SIM-01 s.d. SIM-06)
          </span>
          <button
            type="button"
            onClick={() => applyPreset(PRESETS[0])}
            className="inline-flex items-center gap-1 text-xs font-semibold text-gray-500 hover:text-primary"
          >
            <RotateCcw size={13} /> Reset Default
          </button>
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5">
          {PRESETS.map((p) => (
            <button
              key={p.id}
              type="button"
              onClick={() => applyPreset(p)}
              className={`p-2.5 rounded-xl border text-left transition-all ${
                activePreset === p.id
                  ? 'border-primary bg-purple-50 shadow-xs'
                  : 'border-gray-200 bg-gray-50/50 hover:bg-gray-50 hover:border-gray-300'
              }`}
            >
              <div className="text-[11px] font-extrabold text-primary">{p.id}</div>
              <div className="text-xs font-bold text-gray-800 leading-tight mt-0.5">{p.name}</div>
              <div className="text-[10px] text-gray-500 mt-0.5 line-clamp-2">{p.desc}</div>
            </button>
          ))}
        </div>
      </div>

      {/* 11-Feature Input Form */}
      <form onSubmit={handlePredict} className="bg-white border border-gray-200 rounded-2xl p-6 shadow-sm space-y-6">
        {/* Group 1: Demografi (2) */}
        <div>
          <h4 className="text-xs font-bold uppercase tracking-wider text-primary mb-3 pb-1.5 border-b border-purple-100">
            Kelompok 1 — Demografi (2 Fitur Kategorikal)
          </h4>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-bold text-gray-700 mb-1">
                1. Jenis Kelamin (<code className="text-purple-700">Gender</code>)
              </label>
              <select
                value={form.Gender}
                onChange={(e) => updateField('Gender', e.target.value)}
                className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg bg-white focus:ring-2 focus:ring-primary/30 focus:border-primary"
              >
                <option value="Pria">Pria</option>
                <option value="Wanita">Wanita</option>
                <option value="Unknown">Unknown (Tidak Diketahui)</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-bold text-gray-700 mb-1">
                2. Wilayah Pelayanan (<code className="text-purple-700">Wilayah</code>)
              </label>
              <select
                value={form.Wilayah}
                onChange={(e) => updateField('Wilayah', e.target.value)}
                className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg bg-white focus:ring-2 focus:ring-primary/30 focus:border-primary"
              >
                {wilayahList.map((w) => (
                  <option key={w} value={w}>
                    {w === 'LK' ? 'LK (Luar Kota)' : w === 'Unknown' ? 'Unknown (Tidak Diketahui)' : `Wilayah ${w}`}
                  </option>
                ))}
              </select>
            </div>
          </div>
        </div>

        {/* Group 2: Riwayat Kehadiran Ibadah Umum (6) */}
        <div>
          <h4 className="text-xs font-bold uppercase tracking-wider text-primary mb-3 pb-1.5 border-b border-purple-100">
            Kelompok 2 — Riwayat Kehadiran Ibadah Umum (6 Fitur Numerik)
          </h4>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-bold text-gray-700 mb-1">
                3. Total Hadir 2024 (<code className="text-purple-700">0–8</code>)
              </label>
              <input
                type="number"
                min={0}
                max={53}
                step={1}
                value={form.Total_Hadir_2024}
                onChange={(e) => updateField('Total_Hadir_2024', e.target.value)}
                className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-bold text-gray-700 mb-1">
                4. Total Hadir 2025 (<code className="text-purple-700">0–52</code>)
              </label>
              <input
                type="number"
                min={0}
                max={53}
                step={1}
                value={form.Total_Hadir_2025}
                onChange={(e) => updateField('Total_Hadir_2025', e.target.value)}
                className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-bold text-gray-700 mb-1">
                5. Bulan Aktif 2025 (<code className="text-purple-700">0–12</code>)
              </label>
              <input
                type="number"
                min={0}
                max={12}
                step={1}
                value={form.Active_Months_2025}
                onChange={(e) => updateField('Active_Months_2025', e.target.value)}
                className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-bold text-gray-700 mb-1">
                6. Variabilitas Bulanan (<code className="text-purple-700">&ge; 0.0</code>)
              </label>
              <input
                type="number"
                min={0}
                max={15}
                step="0.01"
                value={form.Variability_2025}
                onChange={(e) => updateField('Variability_2025', e.target.value)}
                className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-bold text-gray-700 mb-1">
                7. Tren Semester 2 vs 1 (<code className="text-purple-700">-26 s.d. +26</code>)
              </label>
              <input
                type="number"
                min={-52}
                max={52}
                step={1}
                value={form.Trend_H2_H1_2025}
                onChange={(e) => updateField('Trend_H2_H1_2025', e.target.value)}
                className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-bold text-gray-700 mb-1">
                8. Rasio Hari Raya (<code className="text-purple-700">0.00–1.00</code>)
              </label>
              <input
                type="number"
                min={0}
                max={1}
                step="0.01"
                value={form.Rasio_Hari_Raya}
                onChange={(e) => updateField('Rasio_Hari_Raya', e.target.value)}
                className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg"
                required
              />
            </div>
          </div>
        </div>

        {/* Group 3: Komisi & Keluarga (3) */}
        <div>
          <h4 className="text-xs font-bold uppercase tracking-wider text-primary mb-3 pb-1.5 border-b border-purple-100">
            Kelompok 3 — Keterlibatan Komisi & Keluarga (3 Fitur Numerik/Biner)
          </h4>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-bold text-gray-700 mb-1">
                9. Hadir Komisi PW/Usindah (<code className="text-purple-700">&ge; 0</code>)
              </label>
              <input
                type="number"
                min={0}
                max={150}
                step={1}
                value={form.Total_Hadir_Komisi_2025}
                onChange={(e) => updateField('Total_Hadir_Komisi_2025', e.target.value)}
                className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-bold text-gray-700 mb-1">
                10. Jumlah Anak Aktif SM (<code className="text-purple-700">&ge; 0</code>)
              </label>
              <input
                type="number"
                min={0}
                max={20}
                step={1}
                value={form.Jumlah_Anak_Aktif_2025}
                onChange={(e) => updateField('Jumlah_Anak_Aktif_2025', e.target.value)}
                className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-bold text-gray-700 mb-1">
                11. Anak Berhenti SM (<code className="text-purple-700">0 / 1</code>)
              </label>
              <select
                value={form.Anak_Berhenti}
                onChange={(e) => updateField('Anak_Berhenti', Number(e.target.value))}
                className="w-full px-3 py-2 text-sm border border-gray-300 rounded-lg bg-white"
              >
                <option value={0}>0 — Tidak</option>
                <option value={1}>1 — Ya (Berhenti di 2025)</option>
              </select>
            </div>
          </div>
        </div>

        {notice && (
          <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-200 text-amber-900 text-xs flex items-start gap-2">
            <Info size={16} className="shrink-0 mt-0.5 text-amber-600" />
            <span>{notice}</span>
          </div>
        )}

        {error && (
          <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-xs flex items-start gap-2">
            <AlertTriangle size={16} className="shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        <div className="flex items-center justify-between flex-wrap gap-3 pt-2 border-t border-gray-100">
          <span className="text-xs text-gray-500 flex items-center gap-1.5">
            <Info size={14} className="text-primary" />
            Ke-11 nilai di atas akan diproses langsung melalui <code className="bg-gray-100 px-1 rounded">preprocessor.pkl</code> + model aktif &amp; TreeSHAP.
          </span>
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-2 px-6 py-2.5 bg-gradient-to-r from-primary to-secondary text-white font-bold text-sm rounded-xl shadow-sm hover:opacity-95 transition-opacity disabled:opacity-60"
          >
            <Play size={16} />
            <span>{loading ? 'Menghitung Prediksi...' : 'Prediksi Risiko Sekarang'}</span>
          </button>
        </div>
      </form>

      {/* Prediction Result Panel */}
      {result && (
        <div className="space-y-6">
          <div className="bg-white border border-purple-200 rounded-2xl p-6 shadow-sm">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-gray-100">
              <div>
                <span className="text-xs font-bold uppercase tracking-wider text-purple-700">
                  Hasil Klasifikasi Operasional ({result.selected_model_label})
                </span>
                <div className="flex items-center gap-3 mt-1 flex-wrap">
                  <RiskBadge status={result.operational_status} />
                  {result.is_inactive_override && (
                    <span className="text-xs text-gray-500 font-medium">
                      (Aturan Deterministik: Hadir Periode Dasar = 0)
                    </span>
                  )}
                  {result.is_precomputed_serverless && (
                    <span className="inline-flex items-center gap-1 text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-blue-50 text-blue-700 border border-blue-200">
                      <Info size={12} /> Mode Pratinjau Vercel ({result.preset_id} &bull; Pre-Computed Model Lokal)
                    </span>
                  )}
                </div>
              </div>
              <div className="text-xs text-gray-600 max-w-md bg-gray-50 p-3 rounded-xl border border-gray-200">
                {result.operational_note}
              </div>
            </div>

            {/* Side-by-side RF vs XGB Comparison */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-5">
              {[
                { key: 'random_forest', title: 'Random Forest Classifier' },
                { key: 'xgboost', title: 'XGBoost Classifier' },
              ].map((m) => {
                const pred = result.predictions[m.key];
                const isSelected = result.selected_model === m.key;
                return (
                  <div
                    key={m.key}
                    className={`p-4 rounded-xl border ${
                      isSelected ? 'border-primary bg-purple-50/40' : 'border-gray-200 bg-gray-50/50'
                    }`}
                  >
                    <div className="flex items-center justify-between mb-2">
                      <span className="font-bold text-sm text-gray-900">{m.title}</span>
                      {isSelected && (
                        <span className="inline-flex items-center gap-1 text-[10px] font-bold px-2 py-0.5 rounded-full bg-primary text-white">
                          <CheckCircle size={11} /> Model Aktif
                        </span>
                      )}
                    </div>
                    <div className="flex items-baseline justify-between mt-2">
                      <div className="text-3xl font-extrabold text-primary">
                        {pred.probability === null ? 'N/A' : `${(pred.probability * 100).toFixed(2)}%`}
                      </div>
                      <RiskBadge status={pred.class} />
                    </div>
                    <div className="text-[11px] text-gray-500 mt-2">
                      Ambang Keputusan (&tau;): <strong>{pred.threshold}</strong>
                      {result.is_inactive_override && (
                        <span> &bull; Skor mentah model: {(pred.raw_probability * 100).toFixed(1)}%</span>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Local SHAP Breakdown for Simulated Input */}
          <div className="bg-white border border-gray-200 rounded-2xl p-6 shadow-sm">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4 pb-3 border-b border-gray-100">
              <div>
                <h4 className="text-base font-bold text-gray-900 flex items-center gap-2">
                  <Sparkles size={18} className="text-primary" />
                  Faktor Kontribusi SHAP Lokal (Top 10 Pendorong Keputusan)
                </h4>
                <p className="text-xs text-gray-500 mt-0.5">
                  Menjelaskan variabel mana dari 11 input yang paling mendorong risiko (magenta) atau menahan tetap aman (abu-abu).
                </p>
              </div>
              <div className="flex bg-gray-100 p-1 rounded-lg text-xs font-semibold">
                <button
                  type="button"
                  onClick={() => setShapModel('random_forest')}
                  className={`px-3 py-1 rounded-md ${
                    displayShapKey === 'random_forest' ? 'bg-white text-primary shadow-xs' : 'text-gray-600'
                  }`}
                >
                  Random Forest
                </button>
                <button
                  type="button"
                  onClick={() => setShapModel('xgboost')}
                  className={`px-3 py-1 rounded-md ${
                    displayShapKey === 'xgboost' ? 'bg-white text-primary shadow-xs' : 'text-gray-600'
                  }`}
                >
                  XGBoost
                </button>
              </div>
            </div>

            <div className="space-y-2.5 bg-[#FAFAFA] p-4 rounded-xl border border-gray-200">
              {shapItems.map((item) => {
                const isPos = item.shap_value > 0;
                const widthPct = (Math.abs(item.shap_value) / maxAbsShap) * 85;
                const valStr = (isPos ? '+' : '') + item.shap_value.toFixed(4);
                return (
                  <div key={item.feature} className="flex items-center text-xs">
                    <div className="w-2/5 pr-3 font-semibold text-gray-800 truncate" title={item.label}>
                      {item.label}
                    </div>
                    <div className="w-3/5 flex items-center">
                      <div className="w-1/2 flex justify-end items-center h-5 pr-2 border-r-2 border-gray-300">
                        {!isPos && (
                          <>
                            <span className="text-[10px] font-mono text-slate-600 mr-2">{valStr}</span>
                            <div className="h-full bg-[#CBD5E1] rounded-l-sm" style={{ width: `${widthPct}%` }} />
                          </>
                        )}
                      </div>
                      <div className="w-1/2 flex justify-start items-center h-5 pl-2">
                        {isPos && (
                          <>
                            <div className="h-full bg-[#D81B60] rounded-r-sm" style={{ width: `${widthPct}%` }} />
                            <span className="text-[10px] font-mono font-bold text-[#D81B60] ml-2">{valStr}</span>
                          </>
                        )}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default SinglePredictionSimulator;
