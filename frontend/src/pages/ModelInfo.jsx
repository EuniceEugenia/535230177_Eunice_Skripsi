import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { getModels, getGlobalShap, getMetadata } from '../services/api';
import {
  Grid,
  TrendingUp,
  AlertTriangle,
  CheckCircle,
  Sparkles,
  BookOpen,
  BarChart3,
  Scale,
  Sliders,
  ShieldCheck,
} from 'lucide-react';
import CustomSelect from '../components/CustomSelect';
import GradientCard from '../components/GradientCard';
import TooltipIcon from '../components/TooltipIcon';
import GlobalShapChart from '../components/GlobalShapChart';
import SinglePredictionSimulator from '../components/SinglePredictionSimulator';
import { ModelInfoSkeleton } from '../components/skeleton';
import Plot from 'react-plotly.js';

const generateROCData = (auc) => {
  const x = [];
  const y = [];
  const points = 50;
  const alpha = 1 / Math.max(auc || 0.5, 0.51) - 1;
  for (let i = 0; i <= points; i++) {
    const fpr = i / points;
    x.push(fpr);
    y.push(Math.pow(fpr, alpha));
  }
  return { x, y };
};

const ModelInfo = () => {
  const [models, setModels] = useState(null);
  const [shapGlobal, setShapGlobal] = useState(null);
  const [metadata, setMetadata] = useState(null);
  const [loading, setLoading] = useState(true);

  const [searchParams, setSearchParams] = useSearchParams();
  const currentTab = searchParams.get('tab') || 'ringkasan';

  const handleTabChange = (tabId) => {
    const newParams = new URLSearchParams(searchParams);
    if (tabId && tabId !== 'ringkasan') {
      newParams.set('tab', tabId);
    } else {
      newParams.delete('tab');
    }
    setSearchParams(newParams);
  };

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [modelsData, shapData, metaData] = await Promise.all([
          getModels(),
          getGlobalShap(),
          getMetadata().catch(() => null),
        ]);
        setModels(modelsData);
        setShapGlobal(shapData);
        setMetadata(metaData);
      } catch (err) {
        console.error('Error fetching models:', err);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  if (loading) return <ModelInfoSkeleton />;
  if (!models) {
    return (
      <div className="text-red-500">
        Gagal memuat data model. Silakan muat ulang halaman.
      </div>
    );
  }

  const rfMetrics = models.random_forest || {};
  const xgbMetrics = models.xgboost || {};
  const selectedKey = metadata?.selected_model || 'random_forest';
  const selectedLabel = selectedKey === 'xgboost' ? 'XGBoost' : 'Random Forest';
  const activeMetrics = selectedKey === 'xgboost' ? xgbMetrics : rfMetrics;

  const ds = metadata?.dataset_summary || {};
  const rationale = metadata?.selection_rationale || {};
  const audit = metadata?.audit_summary || null;
  const featureSchema = metadata?.feature_schema || [];
  const nonInputSchema = metadata?.non_input_schema || [];

  const testSize =
    metadata?.test_set_size ||
    ds.test_size ||
    ((activeMetrics.cm?.tp || 0) +
      (activeMetrics.cm?.fp || 0) +
      (activeMetrics.cm?.fn || 0) +
      (activeMetrics.cm?.tn || 0));

  const recallPer100 = Math.round((activeMetrics.recall || 0) * 100);
  const precisionPer100 = Math.round((activeMetrics.precision || 0) * 100);
  const threshPct = Math.round((activeMetrics.threshold || 0.45) * 100);
  const riskRatioPct = ds.imbalance_ratio_risk_pct != null ? Math.round(ds.imbalance_ratio_risk_pct) : 19;
  const amanRatioPct = ds.imbalance_ratio_aman_pct != null ? Math.round(ds.imbalance_ratio_aman_pct) : 81;

  const tabs = [
    { id: 'ringkasan', label: 'Ringkasan Model', icon: <CheckCircle size={16} /> },
    { id: 'faktor', label: '11 Input & SHAP', icon: <BarChart3 size={16} /> },
    { id: 'perbandingan', label: 'Perbandingan Model', icon: <Scale size={16} /> },
    { id: 'metodologi', label: 'Metodologi & Audit', icon: <BookOpen size={16} /> },
    { id: 'simulasi', label: 'Simulasi Prediksi', icon: <Sliders size={16} /> },
  ];

  return (
    <div className="max-w-6xl mx-auto pb-12 font-sans">
      {/* Page Header */}
      <div className="mb-6">
        <h1 className="text-3xl font-bold bg-gradient-to-r from-primary to-secondary bg-clip-text text-transparent mb-2">
          Informasi Model &amp; Asal-usul Perhitungan
        </h1>
        <p className="text-gray-500 text-sm leading-relaxed">
          Sistem menerapkan model prediktif terpilih secara empiris (<strong>{selectedLabel}</strong>) sebagai alat bantu peringatan dini penurunan presensi jemaat. Halaman ini menyajikan transparansi 11 variabel input, perbandingan kedua kandidat model, bukti audit label &amp; <em>class imbalance</em>, serta simulasi prediksi langsung.
        </p>
      </div>

      {/* 5 Responsive Navigation Tabs */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-2.5 mb-8">
        {tabs.map((tab) => {
          const isActive = currentTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => handleTabChange(tab.id)}
              className={`py-3 px-3 text-xs sm:text-sm font-semibold rounded-xl transition-all inline-flex items-center justify-center gap-2 border text-center ${
                isActive
                  ? 'bg-primary text-white border-primary shadow-sm font-bold'
                  : 'bg-white text-gray-600 border-gray-200 hover:bg-gray-50 hover:text-primary hover:border-gray-300'
              }`}
            >
              {tab.icon}
              <span className="truncate">{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* Tab 1: Ringkasan Model */}
      {currentTab === 'ringkasan' && (
        <div className="space-y-8">
          <div className="bg-gradient-to-r from-purple-50 to-pink-50 border border-purple-200 rounded-2xl p-6 sm:p-8 shadow-sm">
            <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
              <div>
                <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold bg-primary text-white mb-2">
                  <Sparkles size={12} /> Model Terpilih Diterapkan
                </span>
                <h2 className="text-2xl font-bold text-gray-900">{selectedLabel} Classifier</h2>
                <p className="text-sm text-gray-600 mt-1 max-w-2xl leading-relaxed">
                  {rationale.conclusion_id ||
                    'Algoritma kecerdasan buatan berbasis ensembel pohon keputusan yang ditetapkan secara empiris berdasarkan F1-Score kelas Berisiko tertinggi pada data uji.'}
                </p>
              </div>
              <div className="bg-white px-5 py-3 rounded-xl border border-purple-100 shadow-sm text-center shrink-0">
                <span className="text-xs text-gray-500 font-semibold block uppercase">Ambang Batas (Threshold)</span>
                <span className="text-2xl font-bold text-primary">{activeMetrics.threshold}</span>
                <span className="text-[11px] text-gray-400 block">
                  Probabilitas &ge; {threshPct}% = Berisiko
                </span>
              </div>
            </div>
          </div>

          <div>
            <h3 className="text-lg font-bold text-gray-800 mb-4">Kemampuan Utama Sistem dalam Bahasa Awam</h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <div className="bg-white p-6 rounded-2xl border border-gray-200 shadow-sm flex flex-col justify-between">
                <div>
                  <span className="text-xs font-bold text-purple-700 uppercase tracking-wider block mb-1">
                    Daya Tangkap Jemaat (Recall)
                  </span>
                  <div className="text-3xl font-extrabold text-primary mb-2">
                    {((activeMetrics.recall || 0) * 100).toFixed(1)}%
                  </div>
                  <p className="text-xs text-gray-600 leading-relaxed">
                    Dari setiap 100 jemaat yang <strong>aslinya mengalami penurunan keaktifan drastis</strong>, sistem berhasil menangkap sekitar{' '}
                    <strong>{recallPer100} orang</strong>. Hanya sedikit yang terlewat.
                  </p>
                </div>
                <div className="mt-4 pt-3 border-t border-gray-100 text-[11px] text-gray-500 font-medium">
                  Fokus utama pelayanan agar jemaat tidak luput diperhatikan.
                </div>
              </div>

              <div className="bg-white p-6 rounded-2xl border border-gray-200 shadow-sm flex flex-col justify-between">
                <div>
                  <span className="text-xs font-bold text-purple-700 uppercase tracking-wider block mb-1">
                    Ketepatan Peringatan (Presisi)
                  </span>
                  <div className="text-3xl font-extrabold text-primary mb-2">
                    {((activeMetrics.precision || 0) * 100).toFixed(1)}%
                  </div>
                  <p className="text-xs text-gray-600 leading-relaxed">
                    Dari setiap 100 jemaat yang <strong>ditandai berisiko</strong> oleh sistem, sekitar{' '}
                    <strong>{precisionPer100} orang terbukti benar-benar mengalami penurunan presensi</strong>. Sisanya merupakan alarm awal positif untuk disapa.
                  </p>
                </div>
                <div className="mt-4 pt-3 border-t border-gray-100 text-[11px] text-gray-500 font-medium">
                  Wajar pada distribusi data timpang ({riskRatioPct}:{amanRatioPct} Berisiko vs Aman).
                </div>
              </div>

              <div className="bg-white p-6 rounded-2xl border border-gray-200 shadow-sm flex flex-col justify-between">
                <div>
                  <span className="text-xs font-bold text-purple-700 uppercase tracking-wider block mb-1">
                    Akurasi Keseluruhan
                  </span>
                  <div className="text-3xl font-extrabold text-primary mb-2">
                    {((activeMetrics.accuracy || 0) * 100).toFixed(1)}%
                  </div>
                  <p className="text-xs text-gray-600 leading-relaxed">
                    Tingkat ketepatan tebakan sistem secara menyeluruh untuk membedakan jemaat <strong>Aman</strong> dan{' '}
                    <strong>Berisiko</strong> pada data uji <strong>{testSize} jemaat</strong> yang dibekukan saat pelatihan.
                  </p>
                </div>
                <div className="mt-4 pt-3 border-t border-gray-100 text-[11px] text-gray-500 font-medium">
                  F1-Score: {((activeMetrics.f1_score || 0) * 100).toFixed(1)}% &bull; AUC-ROC:{' '}
                  {((activeMetrics.roc_auc || 0) * 100).toFixed(1)}%
                </div>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-2xl border border-gray-200 p-6 sm:p-8 shadow-sm">
            <h3 className="text-lg font-bold text-gray-800 mb-4">Arti 3 Kategori Status di Seluruh Sistem</h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <div className="p-4 rounded-xl border border-emerald-200 bg-emerald-50/50">
                <div className="flex items-center gap-2 mb-2">
                  <span className="w-3 h-3 rounded-full bg-emerald-600"></span>
                  <h4 className="font-bold text-emerald-800">Aman</h4>
                </div>
                <p className="text-xs text-emerald-900 leading-relaxed">
                  Jemaat yang diprediksi stabil mempertahankan pola kehadirannya atau tetap aktif di Komisi. Kemungkinan penurunan di bawah ambang batas (probabilitas &lt; {threshPct}%).
                </p>
              </div>

              <div className="p-4 rounded-xl border border-pink-200 bg-pink-50/50">
                <div className="flex items-center gap-2 mb-2">
                  <span className="w-3 h-3 rounded-full bg-risk"></span>
                  <h4 className="font-bold text-pink-800">Berisiko</h4>
                </div>
                <p className="text-xs text-pink-900 leading-relaxed">
                  Jemaat yang memiliki indikasi penurunan kehadiran &gt;50% dan tidak aktif di Komisi (probabilitas &ge; {threshPct}%). Disarankan menjadi <strong>prioritas kunjungan Tim Pelayanan Wilayah (TPW)</strong>.
                </p>
              </div>

              <div className="p-4 rounded-xl border border-gray-200 bg-gray-50">
                <div className="flex items-center gap-2 mb-2">
                  <span className="w-3 h-3 rounded-full bg-gray-400"></span>
                  <h4 className="font-bold text-gray-800">Tidak Aktif</h4>
                </div>
                <p className="text-xs text-gray-600 leading-relaxed">
                  Jemaat yang tercatat <strong>0 kehadiran (sama sekali tidak pernah hadir)</strong> pada Ibadah Umum periode dasar. Diklasifikasikan langsung melalui aturan deterministik sebagai kelompok arsip.
                </p>
              </div>
            </div>
          </div>

          <div className="bg-amber-50 border-l-4 border-amber-400 p-5 rounded-r-xl shadow-xs">
            <div className="flex items-start gap-3">
              <AlertTriangle className="h-5 w-5 text-amber-600 shrink-0 mt-0.5" />
              <div className="text-xs text-amber-800 leading-relaxed">
                <h4 className="font-bold text-amber-900 mb-1">Catatan Penting Pelayanan Pastoral:</h4>
                <p>
                  Sistem ini bekerja murni secara <strong>komputasional matematis</strong> berdasarkan data presensi digital yang tercatat. Sistem tidak dapat mengetahui alasan personal di balik ketidakhadiran jemaat (misalnya: sakit, dinas luar kota, pindah domisili, lupa scan presensi, atau mengikuti ibadah daring). Oleh karena itu, hasil prediksi diposisikan sebagai <strong>informasi pendukung pelayanan pastoral</strong> dan bukan keputusan mutlak.
                </p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tab 2: 11 Input Model & SHAP Global */}
      {currentTab === 'faktor' && (
        <div className="space-y-8">
          <GradientCard title="Spesifikasi Formal 11 Variabel Input Model (Locked Predictors)">
            <p className="text-gray-600 text-sm mb-4 leading-relaxed">
              Untuk memprediksi apakah seorang jemaat masuk kelas <strong>Aman</strong> atau <strong>Berisiko</strong>, sistem membutuhkan tepat{' '}
              <strong>11 atribut input terkunci</strong> (2 demografi kategorikal + 9 fitur numerik historis/komisi/keluarga) yang diproses melalui{' '}
              <code>OneHotEncoder</code> menjadi <strong>{ds.encoded_feature_count || 25} kolom matriks fitur</strong> bebas dari kebocoran data (<em>zero data leakage</em>). Atribut <em>Sesi Ibadah</em> dan <em>Jam Check-in</em> dilarang keras digunakan.
            </p>

            {/* Formal Specification Table */}
            <div className="overflow-x-auto border border-gray-200 rounded-xl mb-5">
              <table className="w-full text-left text-xs">
                <thead className="bg-gray-50 text-gray-600 border-b border-gray-200">
                  <tr>
                    <th className="px-3.5 py-2.5 w-8 text-center">#</th>
                    <th className="px-3.5 py-2.5">Nama Kolom</th>
                    <th className="px-3.5 py-2.5">Kelompok</th>
                    <th className="px-3.5 py-2.5">Tipe &amp; Rentang Valid</th>
                    <th className="px-3.5 py-2.5">Keterangan &amp; Sumber Data</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {featureSchema.map((f, idx) => (
                    <tr key={f.key} className="hover:bg-purple-50/30">
                      <td className="px-3.5 py-2.5 text-center font-bold text-primary">{idx + 1}</td>
                      <td className="px-3.5 py-2.5">
                        <code className="font-bold text-purple-800 bg-purple-50 px-1.5 py-0.5 rounded">{f.key}</code>
                        <div className="text-[11px] text-gray-500 mt-0.5">{f.label_id}</div>
                      </td>
                      <td className="px-3.5 py-2.5 whitespace-nowrap">
                        <span className="px-2 py-0.5 rounded-full bg-gray-100 text-gray-700 font-semibold text-[10px]">
                          {f.group}
                        </span>
                      </td>
                      <td className="px-3.5 py-2.5 text-gray-700">
                        <span className="font-semibold capitalize">{f.dtype}</span>
                        <div className="text-[11px] text-gray-500">{f.valid_range}</div>
                      </td>
                      <td className="px-3.5 py-2.5 text-gray-600 leading-relaxed">
                        {f.description}
                        <span className="block text-[10px] text-gray-400 mt-0.5">Sumber: {f.source}</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Non-Input / Locked Out Columns */}
            {nonInputSchema.length > 0 && (
              <div className="bg-slate-50 border border-slate-200 rounded-xl p-4">
                <h4 className="text-xs font-bold uppercase tracking-wider text-slate-700 mb-2">
                  Kolom Non-Input (Dikunci Keluar dari Matriks Fitur — Anti Data Leakage)
                </h4>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5 text-xs">
                  {nonInputSchema.map((item) => (
                    <div key={item.key} className="bg-white p-3 rounded-lg border border-slate-200">
                      <div className="flex items-center justify-between mb-1">
                        <code className="font-bold text-rose-700">{item.key}</code>
                        <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-rose-50 text-rose-700 border border-rose-200">
                          {item.role}
                        </span>
                      </div>
                      <p className="text-[11px] text-gray-600">{item.reason}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </GradientCard>

          <GlobalShapChart
            data={shapGlobal}
            totalPopulation={ds.total_members}
            cacheBuster={metadata?.generated_at || ''}
          />
        </div>
      )}

      {/* Tab 3: Perbandingan Kandidat Model */}
      {currentTab === 'perbandingan' && (
        <div className="space-y-8">
          <div className="bg-purple-50/70 border border-purple-200 rounded-2xl p-6 shadow-sm">
            <h3 className="text-lg font-bold text-gray-900 mb-2">Asal-Usul Pemilihan Model Terbaik (Evaluasi Setara)</h3>
            <p className="text-sm text-gray-700 leading-relaxed mb-3">
              Perancangan ini mengevaluasi dua kandidat algoritma secara setara: <strong>Random Forest Classifier</strong> dan{' '}
              <strong>XGBoost Classifier</strong>. Penetapan model operasional didasarkan sepenuhnya pada bukti empiris data uji:
            </p>
            <ol className="list-decimal pl-5 text-xs text-gray-700 space-y-1.5 leading-relaxed">
              <li>
                <strong>Metrik Utama (F1-Score Kelas Berisiko):</strong> {rationale.primary_metric || '-'}
              </li>
              <li>
                <strong>Keunggulan Lintas Metrik:</strong> {rationale.metrics_won || '-'}
              </li>
              <li>
                <strong>Stabilitas Validasi:</strong> {rationale.stability || '-'}
              </li>
              <li>
                <strong>Komparasi Daya Tangkap (Recall):</strong> {rationale.recall_comparison || '-'}
              </li>
            </ol>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
            <ModelCard
              title={`Random Forest${selectedKey === 'random_forest' ? ' (Model Terpilih)' : ' (Kandidat Evaluasi)'}`}
              data={rfMetrics}
              isSelected={selectedKey === 'random_forest'}
              description="Algoritma bagging yang membangun 200 pohon keputusan independen secara acak lalu mengambil suara terbanyak."
            />
            <ModelCard
              title={`XGBoost${selectedKey === 'xgboost' ? ' (Model Terpilih)' : ' (Kandidat Evaluasi)'}`}
              data={xgbMetrics}
              isSelected={selectedKey === 'xgboost'}
              description="Algoritma gradient boosting yang membangun 200 pohon keputusan secara bertahap untuk mengoreksi kesalahan residu."
            />
          </div>

          <VisualDiagnostic models={models} defaultModel={selectedKey} />
        </div>
      )}

      {/* Tab 4: Metodologi & Bukti Audit Ilmiah */}
      {currentTab === 'metodologi' && (
        <div className="space-y-6">
          {/* Core Methodology */}
          <div className="bg-white border border-gray-200 rounded-2xl p-6 sm:p-8 shadow-sm">
            <h3 className="text-xl font-bold text-gray-900 mb-4 flex items-center gap-2">
              <BookOpen className="w-5 h-5 text-primary" />
              Metodologi Pemodelan &amp; Rumus Evaluasi
            </h3>
            <div className="space-y-4 text-sm text-gray-700">
              <div className="p-4 bg-gray-50 rounded-xl border border-gray-200">
                <h4 className="font-bold text-primary mb-1">1. Validasi Silang Out-Of-Fold (OOF) &amp; Temporal Split</h4>
                <p className="text-xs leading-relaxed text-gray-600">
                  Data dipisahkan secara temporal (Fitur: <strong>{metadata?.periods?.feature_period_label || '2024–2025'}</strong> &rarr; Target:{' '}
                  <strong>{metadata?.periods?.target_period_label || '2026'}</strong>) dengan Stratified Split 80:20 dan 5-Fold Stratified Cross-Validation pada data latih untuk menjamin penentuan ambang batas bebas dari kebocoran data (<em>zero data leakage</em>).
                </p>
              </div>

              <div className="p-4 bg-gray-50 rounded-xl border border-gray-200">
                <h4 className="font-bold text-primary mb-1">2. Penentuan Ambang Batas Optimal (Threshold Tuning)</h4>
                <p className="text-xs leading-relaxed text-gray-600">
                  Ambang keputusan dioptimasi pada probabilitas OOF (&tau; &isin; [0.20, 0.80], step 0.05) untuk memaksimalkan F1-Score kelas Berisiko. Nilai optimal aktif: <strong>&tau; = {rfMetrics.threshold} untuk Random Forest</strong> dan <strong>&tau; = {xgbMetrics.threshold} untuk XGBoost</strong>.
                </p>
              </div>

              <div className="p-4 bg-gray-50 rounded-xl border border-gray-200">
                <h4 className="font-bold text-primary mb-1">
                  3. Penanganan Class Imbalance ({amanRatioPct}% Aman : {riskRatioPct}% Berisiko)
                </h4>
                <p className="text-xs leading-relaxed text-gray-600">
                  Perancangan ini menerapkan <em>Cost-Sensitive Class Weighting</em> (<code>class_weight=&apos;balanced&apos;</code> pada RF dan <code>scale_pos_weight</code> pada XGBoost) daripada <em>resampling</em> sintetis agar distribusi data jemaat asli dan kolom kategorikal <em>One-Hot Encoding</em> tidak terdistorsi.
                </p>
              </div>

              <div className="p-4 bg-gray-50 rounded-xl border border-gray-200">
                <h4 className="font-bold text-primary mb-1">4. Rumus Matematis Metrik Evaluasi</h4>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs text-gray-600 mt-2">
                  <div className="bg-white p-3 rounded-lg border border-gray-200">
                    <strong>Akurasi (Accuracy):</strong><br />
                    <code>(TP + TN) / (TP + TN + FP + FN)</code>
                  </div>
                  <div className="bg-white p-3 rounded-lg border border-gray-200">
                    <strong>Presisi (Precision):</strong><br />
                    <code>TP / (TP + FP)</code>
                  </div>
                  <div className="bg-white p-3 rounded-lg border border-gray-200">
                    <strong>Daya Deteksi (Recall):</strong><br />
                    <code>TP / (TP + FN)</code>
                  </div>
                  <div className="bg-white p-3 rounded-lg border border-gray-200">
                    <strong>Skor F1 (Harmonic Mean):</strong><br />
                    <code>2 &times; (Presisi &times; Recall) / (Presisi + Recall)</code>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Empirical Label Verification & Sensitivity Audit Panel */}
          {audit?.label_alignment && (
            <div className="bg-white border border-gray-200 rounded-2xl p-6 sm:p-8 shadow-sm space-y-5">
              <div className="flex items-start justify-between flex-wrap gap-2">
                <div>
                  <h3 className="text-lg font-bold text-gray-900 flex items-center gap-2">
                    <ShieldCheck className="w-5 h-5 text-primary" />
                    Justifikasi &amp; Verifikasi Standar Label Aman vs Berisiko
                  </h3>
                  <p className="text-xs text-gray-500 mt-1">
                    Pembuktian kuantitatif keselarasan rumus proxy label (&gt;50% penurunan &amp; Komisi = 0) terhadap kriteria wawancara GKB (absen 2–3 bulan = prioritas <em>follow-up</em>).
                  </p>
                </div>
                {audit.expert_verification?.status === 'verified' ? (
                  <span className="px-3 py-1 rounded-full text-xs font-bold bg-emerald-100 text-emerald-800 border border-emerald-200">
                    Dikonfirmasi Resmi GKB ({audit.expert_verification?.confirmed_date_label || '9 Des 2026'})
                  </span>
                ) : (
                  <span className="px-3 py-1 rounded-full text-xs font-semibold bg-amber-50 text-amber-800 border border-amber-200">
                    Lembar Konfirmasi Kriteria GKB Siap (1 Hal. A4)
                  </span>
                )}
              </div>

              {/* Alignment KPI cards */}
              <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
                <div className="p-3.5 rounded-xl bg-purple-50/60 border border-purple-200">
                  <div className="text-[11px] font-bold text-purple-800">Absen &ge; 8 Mgg Beruntun</div>
                  <div className="text-2xl font-extrabold text-primary mt-0.5">
                    {audit.label_alignment.berisiko_metrics.absent_ge_8_consec_weeks_pct}%
                  </div>
                  <div className="text-[11px] text-gray-600">
                    {audit.label_alignment.berisiko_metrics.absent_ge_8_consec_weeks} / {audit.label_alignment.berisiko_count} jemaat Berisiko
                  </div>
                </div>
                <div className="p-3.5 rounded-xl bg-purple-50/60 border border-purple-200">
                  <div className="text-[11px] font-bold text-purple-800">Absen &ge; 3 Bulan Penuh</div>
                  <div className="text-2xl font-extrabold text-primary mt-0.5">
                    {audit.label_alignment.berisiko_metrics.absent_ge_3_consec_months_pct}%
                  </div>
                  <div className="text-[11px] text-gray-600">
                    vs hanya {audit.label_alignment.aman_active_metrics.absent_ge_3_consec_months_pct}% di kelas Aman
                  </div>
                </div>
                <div className="p-3.5 rounded-xl bg-purple-50/60 border border-purple-200">
                  <div className="text-[11px] font-bold text-purple-800">0 Kehadiran di 2026</div>
                  <div className="text-2xl font-extrabold text-primary mt-0.5">
                    {audit.label_alignment.berisiko_metrics.zero_attendance_2026_pct}%
                  </div>
                  <div className="text-[11px] text-gray-600">
                    {audit.label_alignment.berisiko_metrics.zero_attendance_2026} jemaat berhenti total di 2026
                  </div>
                </div>
                <div className="p-3.5 rounded-xl bg-emerald-50/70 border border-emerald-200">
                  <div className="text-[11px] font-bold text-emerald-800">Safety Net Komisi 2026</div>
                  <div className="text-2xl font-extrabold text-emerald-700 mt-0.5">
                    {audit.label_alignment.saved_by_komisi_safety_net} Jemaat
                  </div>
                  <div className="text-[11px] text-gray-600">
                    Diselamatkan dari label Berisiko (tetap aktif PW/Usindah)
                  </div>
                </div>
              </div>

              {/* Threshold Sensitivity Table */}
              {audit.threshold_sensitivity?.length > 0 && (
                <div>
                  <h4 className="text-xs font-bold uppercase tracking-wider text-gray-600 mb-2">
                    Analisis Sensitivitas Ambang Penurunan Label (30% s.d. 70%)
                  </h4>
                  <div className="overflow-x-auto border border-gray-200 rounded-xl">
                    <table className="w-full text-left text-xs">
                      <thead className="bg-gray-50 text-gray-600 border-b border-gray-200">
                        <tr>
                          <th className="px-3.5 py-2.5">Aturan Penurunan</th>
                          <th className="px-3.5 py-2.5 text-center">Jumlah Berisiko</th>
                          <th className="px-3.5 py-2.5 text-center">Proporsi (%)</th>
                          <th className="px-3.5 py-2.5 text-center">Irisan Absen &ge; 8 Mgg</th>
                          <th className="px-3.5 py-2.5 text-center">RF 5-Fold CV AUC</th>
                          <th className="px-3.5 py-2.5 text-center">XGB 5-Fold CV AUC</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-gray-100">
                        {audit.threshold_sensitivity.map((row) => (
                          <tr key={row.drop_threshold_pct} className={row.is_selected ? 'bg-purple-50 font-bold text-purple-950' : ''}>
                            <td className="px-3.5 py-2.5">
                              {row.label_rule}
                              {row.is_selected && (
                                <span className="ml-2 px-2 py-0.5 text-[10px] rounded-full bg-primary text-white">Terpilih</span>
                              )}
                            </td>
                            <td className="px-3.5 py-2.5 text-center">{row.berisiko_count}</td>
                            <td className="px-3.5 py-2.5 text-center">{row.berisiko_pct}%</td>
                            <td className="px-3.5 py-2.5 text-center">{row.align_ge_8wk_absent_pct}%</td>
                            <td className="px-3.5 py-2.5 text-center font-mono">{row.rf_cv_auc.toFixed(4)}</td>
                            <td className="px-3.5 py-2.5 text-center font-mono">{row.xgb_cv_auc.toFixed(4)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              {/* Cohort Audit N=935 vs N=808 */}
              {audit.cohort_audit?.results?.length > 0 && (
                <div>
                  <h4 className="text-xs font-bold uppercase tracking-wider text-gray-600 mb-2">
                    Audit Kohort Populasi: Populasi Penuh (N=935) vs Kohort Aktif 2025 (N=808)
                  </h4>
                  <div className="overflow-x-auto border border-gray-200 rounded-xl">
                    <table className="w-full text-left text-xs">
                      <thead className="bg-gray-50 text-gray-600 border-b border-gray-200">
                        <tr>
                          <th className="px-3.5 py-2.5">Kohort Evaluasi</th>
                          <th className="px-3.5 py-2.5">Model</th>
                          <th className="px-3.5 py-2.5 text-center">Recall</th>
                          <th className="px-3.5 py-2.5 text-center">Precision</th>
                          <th className="px-3.5 py-2.5 text-center">F1-Score</th>
                          <th className="px-3.5 py-2.5 text-center">ROC-AUC</th>
                          <th className="px-3.5 py-2.5 text-center">PR-AUC</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-gray-100">
                        {audit.cohort_audit.results.map((r, i) => (
                          <tr key={i} className="hover:bg-gray-50">
                            <td className="px-3.5 py-2.5 font-medium text-gray-800">{r.cohort}</td>
                            <td className="px-3.5 py-2.5 font-semibold text-primary">{r.model}</td>
                            <td className="px-3.5 py-2.5 text-center font-mono">{(r.recall * 100).toFixed(2)}%</td>
                            <td className="px-3.5 py-2.5 text-center font-mono">{(r.precision * 100).toFixed(2)}%</td>
                            <td className="px-3.5 py-2.5 text-center font-mono font-bold">{(r.f1_score * 100).toFixed(2)}%</td>
                            <td className="px-3.5 py-2.5 text-center font-mono">{r.roc_auc.toFixed(4)}</td>
                            <td className="px-3.5 py-2.5 text-center font-mono font-bold text-emerald-700">{r.pr_auc.toFixed(4)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Class Imbalance Ablation Study Panel */}
          {audit?.imbalance_ablation?.length > 0 && (
            <div className="bg-white border border-gray-200 rounded-2xl p-6 sm:p-8 shadow-sm space-y-4">
              <div>
                <h3 className="text-lg font-bold text-gray-900">
                  Bukti Empiris Studi Ablasi Penanganan Class Imbalance (Test Set N=187)
                </h3>
                <p className="text-xs text-gray-500 mt-1">
                  Perbandingan langsung 5 strategi penanganan ketimpangan kelas (Tanpa Penanganan, Cost-Sensitive Weighting, Random Oversampling, Random Undersampling, dan SMOTE k-NN) pada Random Forest &amp; XGBoost.
                </p>
              </div>
              <div className="overflow-x-auto border border-gray-200 rounded-xl">
                <table className="w-full text-left text-xs">
                  <thead className="bg-gray-50 text-gray-600 border-b border-gray-200">
                    <tr>
                      <th className="px-3.5 py-2.5">Model</th>
                      <th className="px-3.5 py-2.5">Strategi Imbalance</th>
                      <th className="px-3.5 py-2.5 text-center">&tau;</th>
                      <th className="px-3.5 py-2.5 text-center">Recall</th>
                      <th className="px-3.5 py-2.5 text-center">Precision</th>
                      <th className="px-3.5 py-2.5 text-center">F1-Score</th>
                      <th className="px-3.5 py-2.5 text-center">ROC-AUC</th>
                      <th className="px-3.5 py-2.5 text-center">Terlewat (FN)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {audit.imbalance_ablation.map((row, idx) => (
                      <tr
                        key={idx}
                        className={
                          row.is_selected
                            ? 'bg-purple-50 font-semibold text-purple-950'
                            : row.strategy_key === 'no_weight'
                            ? 'bg-rose-50/40'
                            : ''
                        }
                      >
                        <td className="px-3.5 py-2.5 font-bold">{row.model}</td>
                        <td className="px-3.5 py-2.5">{row.strategy}</td>
                        <td className="px-3.5 py-2.5 text-center font-mono">{row.threshold.toFixed(2)}</td>
                        <td className="px-3.5 py-2.5 text-center font-mono font-bold">{(row.recall * 100).toFixed(2)}%</td>
                        <td className="px-3.5 py-2.5 text-center font-mono">{(row.precision * 100).toFixed(2)}%</td>
                        <td className="px-3.5 py-2.5 text-center font-mono font-bold text-primary">
                          {(row.f1_score * 100).toFixed(2)}%
                        </td>
                        <td className="px-3.5 py-2.5 text-center font-mono">{row.roc_auc.toFixed(4)}</td>
                        <td className="px-3.5 py-2.5 text-center font-mono">{row.fn}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Tab 5: Simulasi Prediksi 11 Input Live */}
      {currentTab === 'simulasi' && (
        <SinglePredictionSimulator wilayahCategories={ds.wilayah_categories} />
      )}
    </div>
  );
};

const ModelCard = ({ title, data = {}, isSelected = false, description }) => (
  <GradientCard
    title={
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span>{title}</span>
          <TooltipIcon text={description} />
        </div>
        {isSelected && (
          <span className="text-[11px] font-bold px-2.5 py-0.5 rounded-full bg-emerald-100 text-emerald-800">
            Terpilih
          </span>
        )}
      </div>
    }
  >
    <table className="w-full text-left">
      <tbody className="divide-y divide-gray-100 text-sm">
        <tr>
          <th className="py-2.5 font-medium text-gray-500 w-1/2">Status Penggunaan</th>
          <td className="py-2.5 font-semibold text-gray-900">
            {isSelected ? (
              <span className="text-primary font-bold">Model Terpilih (Dasbor)</span>
            ) : (
              <span className="text-gray-500">Kandidat Evaluasi</span>
            )}
          </td>
        </tr>
        <tr>
          <th className="py-2.5 font-medium text-gray-500">
            Ambang Batas (Threshold) <TooltipIcon text="Batas angka probabilitas penentu kelas Berisiko hasil optimasi OOF." />
          </th>
          <td className="py-2.5 font-bold text-primary">{data.threshold}</td>
        </tr>
        <tr>
          <th className="py-2.5 font-medium text-gray-500">Akurasi Total</th>
          <td className="py-2.5 text-gray-900 font-semibold">{((data.accuracy || 0) * 100).toFixed(2)}%</td>
        </tr>
        <tr>
          <th className="py-2.5 font-medium text-gray-500">Presisi Risiko (Precision)</th>
          <td className="py-2.5 text-gray-900 font-semibold">{((data.precision || 0) * 100).toFixed(2)}%</td>
        </tr>
        <tr>
          <th className="py-2.5 font-medium text-gray-500">Daya Deteksi (Recall)</th>
          <td className="py-2.5 text-primary font-bold">{((data.recall || 0) * 100).toFixed(2)}%</td>
        </tr>
        <tr>
          <th className="py-2.5 font-medium text-gray-500">Keseimbangan (F1-Score)</th>
          <td className="py-2.5 text-primary font-bold">{((data.f1_score || 0) * 100).toFixed(2)}%</td>
        </tr>
        <tr>
          <th className="py-2.5 font-medium text-gray-500">Spesifisitas (Aman Benar)</th>
          <td className="py-2.5 text-gray-900">{((data.specificity || 0) * 100).toFixed(2)}%</td>
        </tr>
        <tr>
          <th className="py-2.5 font-medium text-gray-500">AUC-ROC</th>
          <td className="py-2.5 text-gray-900 font-semibold">{((data.roc_auc || 0) * 100).toFixed(2)}%</td>
        </tr>
        {data.pr_auc != null && (
          <tr>
            <th className="py-2.5 font-medium text-gray-500">PR-AUC (Average Precision)</th>
            <td className="py-2.5 text-gray-900 font-semibold">{((data.pr_auc || 0) * 100).toFixed(2)}%</td>
          </tr>
        )}
      </tbody>
    </table>
  </GradientCard>
);

const VisualDiagnostic = ({ models, defaultModel = 'random_forest' }) => {
  const [selectedModel, setSelectedModel] = useState(defaultModel);
  const cmData = selectedModel === 'random_forest' ? models.random_forest.cm : models.xgboost.cm;
  const totalTest = cmData.tp + cmData.fp + cmData.fn + cmData.tn;
  const actualRisk = cmData.tp + cmData.fn;
  const actualAman = cmData.tn + cmData.fp;

  const xgbROC =
    models.xgboost?.roc_curve?.fpr && models.xgboost?.roc_curve?.tpr
      ? { x: models.xgboost.roc_curve.fpr, y: models.xgboost.roc_curve.tpr }
      : generateROCData(models.xgboost.roc_auc);
  const rfROC =
    models.random_forest?.roc_curve?.fpr && models.random_forest?.roc_curve?.tpr
      ? { x: models.random_forest.roc_curve.fpr, y: models.random_forest.roc_curve.tpr }
      : generateROCData(models.random_forest.roc_auc);

  return (
    <GradientCard title="Diagnostik Visual: Matriks Kebingungan & Kurva ROC" className="mb-10">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
        <div className="bg-gray-50 rounded-xl p-6">
          <div className="flex items-center justify-between mb-6">
            <div className="flex items-center gap-2">
              <Grid className="w-5 h-5 text-purple-600" />
              <h4 className="font-semibold text-gray-800">Matriks Kebingungan (Confusion Matrix)</h4>
            </div>
            <div className="w-[180px]">
              <CustomSelect
                value={{
                  value: selectedModel,
                  label: selectedModel === 'random_forest' ? 'Random Forest' : 'XGBoost',
                }}
                onChange={(selected) => setSelectedModel(selected.value)}
                options={[
                  { value: 'random_forest', label: 'Random Forest' },
                  { value: 'xgboost', label: 'XGBoost' },
                ]}
                isSearchable={false}
              />
            </div>
          </div>

          <div className="flex flex-col items-center justify-center py-4">
            <div className="grid grid-cols-2 gap-3 mb-4 w-64 h-64">
              <div className="bg-purple-200 rounded-lg flex flex-col items-center justify-center p-4 text-center" title="True Positive: Aktual Berisiko, Diprediksi Berisiko">
                <span className="text-xs text-purple-800 font-bold">TP (Terdeteksi Benar)</span>
                <span className="text-3xl font-extrabold text-purple-900 mt-1">{cmData.tp}</span>
              </div>
              <div className="bg-red-100 rounded-lg flex flex-col items-center justify-center p-4 text-center" title="False Positive: Aktual Aman, Diprediksi Berisiko">
                <span className="text-xs text-red-700 font-bold">FP (Salah Alarm)</span>
                <span className="text-3xl font-extrabold text-red-900 mt-1">{cmData.fp}</span>
              </div>
              <div className="bg-red-100 rounded-lg flex flex-col items-center justify-center p-4 text-center" title="False Negative: Aktual Berisiko, Diprediksi Aman">
                <span className="text-xs text-red-700 font-bold">FN (Terlewat)</span>
                <span className="text-3xl font-extrabold text-red-900 mt-1">{cmData.fn}</span>
              </div>
              <div className="bg-purple-300 rounded-lg flex flex-col items-center justify-center p-4 text-center" title="True Negative: Aktual Aman, Diprediksi Aman">
                <span className="text-xs text-purple-900 font-bold">TN (Aman Benar)</span>
                <span className="text-3xl font-extrabold text-purple-900 mt-1">{cmData.tn}</span>
              </div>
            </div>

            <div className="mt-2 text-xs text-gray-600 bg-white p-3 rounded-lg border border-gray-200 w-full space-y-1">
              <p>
                Total data uji evaluasi: <strong>{totalTest} jemaat</strong> ({actualRisk} Berisiko, {actualAman} Aman).
              </p>
            </div>
          </div>
        </div>

        <div className="bg-gray-50 rounded-xl p-6">
          <div className="flex items-center gap-2 mb-6">
            <TrendingUp className="w-5 h-5 text-gray-600" />
            <h4 className="font-semibold text-gray-800">Perbandingan Kurva ROC (Data Uji)</h4>
          </div>

          <div className="flex flex-col items-center justify-center py-0 relative w-full">
            <Plot
              data={[
                {
                  x: rfROC.x,
                  y: rfROC.y,
                  type: 'scatter',
                  mode: 'lines',
                  name: `Random Forest (AUC: ${models.random_forest.roc_auc.toFixed(3)})`,
                  line: { color: '#7E22CE', width: 3 },
                  hoverinfo: 'x+y+name',
                },
                {
                  x: xgbROC.x,
                  y: xgbROC.y,
                  type: 'scatter',
                  mode: 'lines',
                  name: `XGBoost (AUC: ${models.xgboost.roc_auc.toFixed(3)})`,
                  line: { color: '#EC4899', width: 2, dash: 'dot' },
                  hoverinfo: 'x+y+name',
                },
                {
                  x: [0, 1],
                  y: [0, 1],
                  type: 'scatter',
                  mode: 'lines',
                  name: 'Tebakan Acak',
                  line: { color: '#CBD5E1', width: 2, dash: 'dash' },
                  hoverinfo: 'none',
                },
              ]}
              layout={{
                autosize: true,
                margin: { l: 45, r: 20, t: 10, b: 20 },
                xaxis: {
                  title: 'Laju Salah Alarm (FPR)',
                  range: [-0.02, 1.05],
                  gridcolor: '#F1F5F9',
                  zerolinecolor: '#CBD5E1',
                  titlefont: { size: 11 },
                },
                yaxis: {
                  title: 'Laju Deteksi Berisiko (TPR)',
                  range: [-0.02, 1.05],
                  gridcolor: '#F1F5F9',
                  zerolinecolor: '#CBD5E1',
                  titlefont: { size: 11 },
                },
                showlegend: true,
                legend: { orientation: 'h', y: -0.2, x: 0.5, xanchor: 'center', font: { size: 10 } },
                plot_bgcolor: 'rgba(0,0,0,0)',
                paper_bgcolor: 'rgba(0,0,0,0)',
                hovermode: 'closest',
              }}
              style={{ width: '100%', height: '320px' }}
              config={{ displayModeBar: false, responsive: true }}
            />

            <div className="mt-3 text-xs text-gray-600 bg-white p-3 rounded-lg border border-gray-200 w-full">
              <p>
                Kurva yang melengkung tajam ke sudut kiri atas menunjukkan kemampuan pemisahan yang baik antara jemaat berisiko dan aman.
              </p>
            </div>
          </div>
        </div>
      </div>
    </GradientCard>
  );
};

export default ModelInfo;
