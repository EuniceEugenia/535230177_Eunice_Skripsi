import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { getModels, getGlobalShap } from '../services/api';
import { 
  Grid, TrendingUp, AlertTriangle, Info, ChevronDown, ChevronUp, 
  CheckCircle, Sparkles, BookOpen, BarChart3, Scale, Layers
} from 'lucide-react';
import CustomSelect from '../components/CustomSelect';
import GradientCard from '../components/GradientCard';
import TooltipIcon from '../components/TooltipIcon';
import GlobalShapChart from '../components/GlobalShapChart';
import { ModelInfoSkeleton } from '../components/skeleton';
import Plot from 'react-plotly.js';
import { FEATURE_LABELS_ID } from '../constants/labels';

const generateROCData = (auc) => {
  const x = [];
  const y = [];
  const points = 50;
  const alpha = (1 / auc) - 1;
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
        const [modelsData, shapData] = await Promise.all([
          getModels(),
          getGlobalShap()
        ]);
        setModels(modelsData);
        setShapGlobal(shapData);
      } catch (err) {
        console.error('Error fetching models:', err);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  if (loading) return <ModelInfoSkeleton />;
  if (!models) return <div className="text-red-500">Gagal memuat data model. Silakan muat ulang halaman.</div>;

  const rfMetrics = models.random_forest || {};
  const xgbMetrics = models.xgboost || {};

  const tabs = [
    { id: 'ringkasan', label: 'Ringkasan Model', icon: <CheckCircle size={16} /> },
    { id: 'faktor', label: 'Faktor Penentu (SHAP)', icon: <BarChart3 size={16} /> },
    { id: 'perbandingan', label: 'Perbandingan Model', icon: <Scale size={16} /> },
    { id: 'metodologi', label: 'Metodologi & Istilah', icon: <BookOpen size={16} /> },
  ];

  return (
    <div className="max-w-6xl mx-auto pb-12 font-sans">
      {/* Page Header */}
      <div className="mb-6">
        <h1 className="text-3xl font-bold bg-gradient-to-r from-primary to-secondary bg-clip-text text-transparent mb-2">
          Informasi Model & Asal-usul Perhitungan
        </h1>
        <p className="text-gray-500 text-sm leading-relaxed">
          Sistem menerapkan model prediktif terpilih (<strong>Random Forest</strong>) sebagai alat bantu peringatan dini penurunan presensi jemaat. Halaman ini menyajikan transparansi cara kerja, faktor penentu, serta perbandingan ilmiah dengan kandidat model lainnya.
        </p>
      </div>

      {/* Responsive Navigation Tabs (Never Cut-Off) */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-2.5 mb-8">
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

      {/* Tab 1: Ringkasan Model (Awam & Ramah Pengguna) */}
      {currentTab === 'ringkasan' && (
        <div className="space-y-8">
          {/* Banner Model Terpilih */}
          <div className="bg-gradient-to-r from-purple-50 to-pink-50 border border-purple-200 rounded-2xl p-6 sm:p-8 shadow-sm">
            <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
              <div>
                <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold bg-primary text-white mb-2">
                  <Sparkles size={12} /> Model Terpilih Diterapkan
                </span>
                <h2 className="text-2xl font-bold text-gray-900">Random Forest Classifier</h2>
                <p className="text-sm text-gray-600 mt-1 max-w-2xl leading-relaxed">
                  Algoritma kecerdasan buatan berbasis ensembel pohon keputusan yang dilatih mengenali pola ketidakhadiran jemaat. Model ini dipilih karena menghasilkan keseimbangan akurasi dan stabilitas terbaik dalam pengujian empiris.
                </p>
              </div>
              <div className="bg-white px-5 py-3 rounded-xl border border-purple-100 shadow-sm text-center shrink-0">
                <span className="text-xs text-gray-500 font-semibold block uppercase">Ambang Batas (Threshold)</span>
                <span className="text-2xl font-bold text-primary">{rfMetrics.threshold}</span>
                <span className="text-[11px] text-gray-400 block">Probabilitas &ge; 45% = Berisiko</span>
              </div>
            </div>
          </div>

          {/* 3 Kartu Kemampuan Bahasa Awam */}
          <div>
            <h3 className="text-lg font-bold text-gray-800 mb-4">Kemampuan Utama Sistem dalam Bahasa Awam</h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <div className="bg-white p-6 rounded-2xl border border-gray-200 shadow-sm flex flex-col justify-between">
                <div>
                  <span className="text-xs font-bold text-purple-700 uppercase tracking-wider block mb-1">Daya Tangkap Jemaat (Recall)</span>
                  <div className="text-3xl font-extrabold text-primary mb-2">{(rfMetrics.recall * 100).toFixed(1)}%</div>
                  <p className="text-xs text-gray-600 leading-relaxed">
                    Dari setiap 100 jemaat yang <strong>aslinya mengalami penurunan keaktifan drastis</strong>, sistem berhasil menangkap sekitar <strong>83 orang</strong>. Hanya sedikit yang terlewat.
                  </p>
                </div>
                <div className="mt-4 pt-3 border-t border-gray-100 text-[11px] text-gray-500 font-medium">
                  Fokus utama pelayanan agar jemaat tidak luput diperhatikan.
                </div>
              </div>

              <div className="bg-white p-6 rounded-2xl border border-gray-200 shadow-sm flex flex-col justify-between">
                <div>
                  <span className="text-xs font-bold text-purple-700 uppercase tracking-wider block mb-1">Ketepatan Peringatan (Presisi)</span>
                  <div className="text-3xl font-extrabold text-primary mb-2">{(rfMetrics.precision * 100).toFixed(1)}%</div>
                  <p className="text-xs text-gray-600 leading-relaxed">
                    Dari setiap 100 jemaat yang <strong>ditandai berisiko</strong> oleh sistem, sekitar <strong>48 orang terbukti benar-benar mengalami krisis presensi</strong>. Sisanya adalah alarm awal positif yang tetap bermanfaat untuk disapa.
                  </p>
                </div>
                <div className="mt-4 pt-3 border-t border-gray-100 text-[11px] text-gray-500 font-medium">
                  Sangat wajar pada data jemaat di mana mayoritas tetap aktif (19:81).
                </div>
              </div>

              <div className="bg-white p-6 rounded-2xl border border-gray-200 shadow-sm flex flex-col justify-between">
                <div>
                  <span className="text-xs font-bold text-purple-700 uppercase tracking-wider block mb-1">Akurasi Keseluruhan</span>
                  <div className="text-3xl font-extrabold text-primary mb-2">{(rfMetrics.accuracy * 100).toFixed(1)}%</div>
                  <p className="text-xs text-gray-600 leading-relaxed">
                    Tingkat ketepatan tebakan sistem secara menyeluruh untuk membedakan jemaat <strong>Aman</strong> dan <strong>Berisiko</strong> pada data uji 187 jemaat yang belum pernah dilihat model saat pelatihan.
                  </p>
                </div>
                <div className="mt-4 pt-3 border-t border-gray-100 text-[11px] text-gray-500 font-medium">
                  Nilai F1-Score: {(rfMetrics.f1_score * 100).toFixed(1)}% · AUC-ROC: {(rfMetrics.roc_auc * 100).toFixed(1)}%
                </div>
              </div>
            </div>
          </div>

          {/* Panduan Makna 3 Label Prediksi */}
          <div className="bg-white rounded-2xl border border-gray-200 p-6 sm:p-8 shadow-sm">
            <h3 className="text-lg font-bold text-gray-800 mb-4">Arti 3 Kategori Status di Seluruh Sistem</h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <div className="p-4 rounded-xl border border-emerald-200 bg-emerald-50/50">
                <div className="flex items-center gap-2 mb-2">
                  <span className="w-3 h-3 rounded-full bg-emerald-600"></span>
                  <h4 className="font-bold text-emerald-800">Aman</h4>
                </div>
                <p className="text-xs text-emerald-900 leading-relaxed">
                  Jemaat yang diprediksi stabil mempertahankan pola kehadirannya. Kemungkinan penurunan di bawah ambang batas (probabilitas &lt; 45%).
                </p>
              </div>

              <div className="p-4 rounded-xl border border-pink-200 bg-pink-50/50">
                <div className="flex items-center gap-2 mb-2">
                  <span className="w-3 h-3 rounded-full bg-risk"></span>
                  <h4 className="font-bold text-pink-800">Berisiko</h4>
                </div>
                <p className="text-xs text-pink-900 leading-relaxed">
                  Jemaat yang memiliki indikasi pola penurunan kehadiran di atas 50% dan tidak aktif dalam komisi. Disarankan menjadi <strong>prioritas kunjungan / sapaan Tim Pelayanan Wilayah (TPW)</strong>.
                </p>
              </div>

              <div className="p-4 rounded-xl border border-gray-200 bg-gray-50">
                <div className="flex items-center gap-2 mb-2">
                  <span className="w-3 h-3 rounded-full bg-gray-400"></span>
                  <h4 className="font-bold text-gray-800">Tidak Aktif</h4>
                </div>
                <p className="text-xs text-gray-600 leading-relaxed">
                  Jemaat yang tercatat <strong>0 kehadiran (sama sekali tidak pernah hadir)</strong> pada ibadah umum sepanjang tahun 2025. Diklasifikasikan secara langsung (aturan deterministik) karena tidak memiliki data kehadiran untuk dianalisis model.
                </p>
              </div>
            </div>
          </div>

          {/* Catatan Penting / Disclaimer Pastoral */}
          <div className="bg-amber-50 border-l-4 border-amber-400 p-5 rounded-r-xl shadow-xs">
            <div className="flex items-start gap-3">
              <AlertTriangle className="h-5 w-5 text-amber-600 shrink-0 mt-0.5" />
              <div className="text-xs text-amber-800 leading-relaxed">
                <h4 className="font-bold text-amber-900 mb-1">Catatan Penting Pelayanan Pastoral:</h4>
                <p>
                  Sistem ini bekerja murni secara <strong>komputasional matematis</strong> berdasarkan data presensi digital yang tercatat. Sistem tidak dapat mengetahui alasan personal di balik ketidakhadiran jemaat (misalnya: sakit, dinas luar kota, pindah domisili, berhalangan waktu ibadah, lupa scan presensi, atau rutin mengikuti siaran ibadah daring di rumah). Oleh karena itu, hasil prediksi ini harus diposisikan sebagai <strong>informasi pendukung pelayanan pastoral</strong> dan bukan vonis mutlak.
                </p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tab 2: Faktor Penentu (11 Fitur) */}
      {currentTab === 'faktor' && (
        <div className="space-y-8">
          <GradientCard title="Sebelas (11) Faktor Penentu Presensi (Locked Predictors)">
            <p className="text-gray-600 text-sm mb-6 leading-relaxed">
              Model machine learning dilatih menggunakan 11 variabel data presensi historis jemaat dewasa yang telah diaudit bebas dari kebocoran data (*zero data leakage*):
            </p>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <FeatureExplanation 
                title="1. Jenis Kelamin (Gender)" 
                description="Kategori pria atau wanita jemaat berdasarkan pencatatan administrasi." 
              />
              <FeatureExplanation 
                title="2. Wilayah Domisili" 
                description="Wilayah administratif gereja tempat jemaat bernaung (Wilayah 1 s.d. 12, Luar Kota, atau Belum Tercatat)." 
              />
              <FeatureExplanation 
                title="3. Total Hadir 2024" 
                description="Jumlah kehadiran ibadah hari Minggu selama tahun 2024 (terhitung efektif sejak 10 Nov s.d. 31 Des 2024)." 
              />
              <FeatureExplanation 
                title="4. Total Hadir 2025" 
                description="Jumlah kehadiran ibadah hari Minggu selama setahun penuh 2025 (1 Jan s.d. 31 Des 2025, total 52 Minggu)." 
              />
              <FeatureExplanation 
                title="5. Bulan Aktif 2025 (Active Months)" 
                description="Berapa banyak bulan dalam tahun 2025 di mana jemaat hadir minimal 1 kali di ibadah Minggu." 
              />
              <FeatureExplanation 
                title="6. Variabilitas Presensi 2025" 
                description="Tingkat ketidakkonsistenan presensi bulanan (dihitung dari standar deviasi). Semakin tinggi, pola kehadiran semakin fluktuatif." 
              />
              <FeatureExplanation 
                title="7. Tren Semester 2 vs Semester 1 (2025)" 
                description="Selisih kehadiran paruh kedua (Jul-Des) dikurangi paruh pertama (Jan-Jun) tahun 2025. Angka minus menunjukkan tren kehadiran yang menurun." 
              />
              <FeatureExplanation 
                title="8. Rasio Kehadiran Hari Raya" 
                description="Frekuensi kehadiran pada 9 momen kebaktian hari raya gerejawi (Natal, Paskah, Jumat Agung, dll) dibandingkan total hari raya." 
              />
              <FeatureExplanation 
                title="9. Kehadiran Komisi 2025" 
                description="Total kehadiran dalam kebaktian kategorial gereja (Persekutuan Wanita atau Usia Indah/Lansia) di tahun 2025." 
              />
              <FeatureExplanation 
                title="10. Jumlah Anak Aktif 2025" 
                description="Banyaknya anak/remaja (Sekolah Minggu) yang tertaut dengan jemaat dewasa ini melalui pencocokan alamat rumah (fuzzy matching)." 
              />
              <FeatureExplanation 
                title="11. Anak Berhenti Hadir" 
                description="Indikator apakah ada anak dalam keluarga jemaat yang aktif hadir pada 2024 namun berhenti hadir sepenuhnya di 2025." 
              />
            </div>
          </GradientCard>

          {/* Visualisasi Global SHAP */}
          <GlobalShapChart data={shapGlobal} />
        </div>
      )}

      {/* Tab 3: Asal-Usul & Perbandingan Kandidat Model */}
      {currentTab === 'perbandingan' && (
        <div className="space-y-8">
          <div className="bg-purple-50/70 border border-purple-200 rounded-2xl p-6 shadow-sm">
            <h3 className="text-lg font-bold text-gray-900 mb-2">Asal-Usul Pemilihan Model Terbaik</h3>
            <p className="text-sm text-gray-700 leading-relaxed mb-3">
              Perancangan skripsi ini menguji dua kandidat algoritma machine learning secara setara: <strong>Random Forest Classifier</strong> dan <strong>XGBoost Classifier</strong>. Sesuai kriteria evaluasi Bab 4 skripsi, model dipilih berdasarkan:
            </p>
            <ol className="list-decimal pl-5 text-xs text-gray-700 space-y-1.5 leading-relaxed">
              <li><strong>F1-Score Kelas Berisiko Tertinggi pada Data Uji</strong>: Sebagai metrik utama keseimbangan antara Recall (daya tangkap) dan Presisi (ketepatan alarm).</li>
              <li><strong>ROC-AUC dan Stabilitas Uji Multi-Seed</strong>: Memastikan model kokoh dan tidak sensitif terhadap variasi pembagian data acak.</li>
              <li><strong>Hasil Evaluasi Empiris</strong>: Random Forest unggul di 6 dari 7 metrik data uji (F1: 60.61% vs 60.19%; Akurasi: 79.14% vs 78.07%; ROC-AUC: 87.56% vs 87.17%) serta mencatat standar deviasi F1 yang lebih stabil pada evaluasi multi-seed (0.5489 ± 0.0051). Selisih Recall XGBoost yang sedikit lebih tinggi hanya merepresentasikan keunggulan 1 jemaat pada sampel uji.</li>
            </ol>
          </div>

          {/* Tabel Perbandingan Dua Kandidat */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
            <ModelCard 
              title="Random Forest (Model Terpilih)" 
              data={rfMetrics} 
              isSelected={true}
              description="Algoritma bagging yang membangun ratusan pohon keputusan independen secara acak lalu mengambil suara terbanyak." 
            />
            <ModelCard 
              title="XGBoost (Kandidat Pembanding)" 
              data={xgbMetrics} 
              isSelected={false}
              description="Algoritma gradient boosting yang membangun pohon keputusan secara bertahap untuk mengoreksi kesalahan pohon sebelumnya." 
            />
          </div>

          {/* Visual Diagnostic: Confusion Matrix & ROC Curve */}
          <VisualDiagnostic models={models} />
        </div>
      )}

      {/* Tab 4: Metodologi & Istilah Teknis */}
      {currentTab === 'metodologi' && (
        <div className="space-y-6">
          <div className="bg-white border border-gray-200 rounded-2xl p-6 sm:p-8 shadow-sm">
            <h3 className="text-xl font-bold text-gray-900 mb-4 flex items-center gap-2">
              <BookOpen className="w-5 h-5 text-primary" />
              Penjelasan Metodologi & Rumus Evaluasi
            </h3>
            <p className="text-sm text-gray-600 mb-6 leading-relaxed">
              Rangkuman aspek ilmiah dan metodologis yang diterapkan pada sistem untuk penguji, pembimbing, maupun pengembang teknis:
            </p>

            <div className="space-y-6 text-sm text-gray-700">
              <div className="p-4 bg-gray-50 rounded-xl border border-gray-200">
                <h4 className="font-bold text-primary mb-1">1. Validasi Silang Out-Of-Fold (OOF)</h4>
                <p className="text-xs leading-relaxed text-gray-600">
                  Model diuji menggunakan 5-Fold Stratified Cross-Validation pada data latih. Prediksi probabilitas dihasilkan saat suatu sampel berada di fold uji yang belum pernah dilihat oleh model, menjamin penentuan ambang batas bebas dari kebocoran data (*zero data leakage*).
                </p>
              </div>

              <div className="p-4 bg-gray-50 rounded-xl border border-gray-200">
                <h4 className="font-bold text-primary mb-1">2. Penentuan Ambang Batas Optimal (Threshold Tuning)</h4>
                <p className="text-xs leading-relaxed text-gray-600">
                  Alih-alih memakai nilai default 0.50 yang kurang efektif untuk data timpang, ambang batas dioptimasi mencari nilai &tau; yang memaksimalkan F1-Score kelas Berisiko. Ditemukan nilai optimal: <strong>&tau; = 0.45 untuk Random Forest</strong> dan <strong>&tau; = 0.55 untuk XGBoost</strong>.
                </p>
              </div>

              <div className="p-4 bg-gray-50 rounded-xl border border-gray-200">
                <h4 className="font-bold text-primary mb-1">3. Pembobotan Kelas (Class Weighting 19:81)</h4>
                <p className="text-xs leading-relaxed text-gray-600">
                  Karena kelas Berisiko hanya berjumlah ~19% dari populasi, model diberi bobot penalti lebih besar pada kelas minoritas (<code className="bg-white px-1 py-0.5 rounded border border-gray-200 text-purple-700">class_weight='balanced'</code> pada RF dan <code className="bg-white px-1 py-0.5 rounded border border-gray-200 text-purple-700">scale_pos_weight</code> pada XGBoost) agar model peka dan tidak condong menebak kelas mayoritas (Aman).
                </p>
              </div>

              <div className="p-4 bg-gray-50 rounded-xl border border-gray-200">
                <h4 className="font-bold text-primary mb-1">4. Rumus Matematis Metrik Evaluasi</h4>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs text-gray-600 mt-2">
                  <div className="bg-white p-3 rounded-lg border border-gray-200">
                    <strong>Akurasi (Accuracy)</strong>: <br />
                    <code>(TP + TN) / (TP + TN + FP + FN)</code>
                  </div>
                  <div className="bg-white p-3 rounded-lg border border-gray-200">
                    <strong>Presisi (Precision)</strong>: <br />
                    <code>TP / (TP + FP)</code>
                  </div>
                  <div className="bg-white p-3 rounded-lg border border-gray-200">
                    <strong>Daya Deteksi (Recall)</strong>: <br />
                    <code>TP / (TP + FN)</code>
                  </div>
                  <div className="bg-white p-3 rounded-lg border border-gray-200">
                    <strong>Skor F1 (Harmonic Mean)</strong>: <br />
                    <code>2 &times; (Presisi &times; Recall) / (Presisi + Recall)</code>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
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
      </tbody>
    </table>
  </GradientCard>
);

const VisualDiagnostic = ({ models }) => {
  const [selectedModel, setSelectedModel] = useState('random_forest');

  const cmData = selectedModel === 'random_forest' ? models.random_forest.cm : models.xgboost.cm;

  const xgbROC = models.xgboost?.roc_curve?.fpr && models.xgboost?.roc_curve?.tpr
    ? { x: models.xgboost.roc_curve.fpr, y: models.xgboost.roc_curve.tpr }
    : generateROCData(models.xgboost.roc_auc);
  const rfROC = models.random_forest?.roc_curve?.fpr && models.random_forest?.roc_curve?.tpr
    ? { x: models.random_forest.roc_curve.fpr, y: models.random_forest.roc_curve.tpr }
    : generateROCData(models.random_forest.roc_auc);

  return (
    <GradientCard title="Diagnostik Visual: Matriks Kebingungan & Kurva ROC" className="mb-10">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
        {/* Confusion Matrix */}
        <div className="bg-gray-50 rounded-xl p-6">
          <div className="flex items-center justify-between mb-6">
            <div className="flex items-center gap-2">
              <Grid className="w-5 h-5 text-purple-600" />
              <h4 className="font-semibold text-gray-800">Matriks Kebingungan (Confusion Matrix)</h4>
            </div>
            <div className="w-[180px]">
              <CustomSelect 
                value={{ value: selectedModel, label: selectedModel === 'random_forest' ? 'Random Forest' : 'XGBoost' }}
                onChange={(selected) => setSelectedModel(selected.value)}
                options={[
                  { value: 'random_forest', label: 'Random Forest' },
                  { value: 'xgboost', label: 'XGBoost' }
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
              <p>Total data uji evaluasi: <strong>{cmData.tp + cmData.fp + cmData.fn + cmData.tn} jemaat</strong> (36 Berisiko, 151 Aman).</p>
            </div>
          </div>
        </div>

        {/* ROC Curve */}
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
                  hoverinfo: 'x+y+name'
                },
                {
                  x: xgbROC.x,
                  y: xgbROC.y,
                  type: 'scatter',
                  mode: 'lines',
                  name: `XGBoost (AUC: ${models.xgboost.roc_auc.toFixed(3)})`,
                  line: { color: '#EC4899', width: 2, dash: 'dot' },
                  hoverinfo: 'x+y+name'
                },
                {
                  x: [0, 1],
                  y: [0, 1],
                  type: 'scatter',
                  mode: 'lines',
                  name: 'Tebakan Acak',
                  line: { color: '#CBD5E1', width: 2, dash: 'dash' },
                  hoverinfo: 'none'
                }
              ]}
              layout={{
                autosize: true,
                margin: { l: 45, r: 20, t: 10, b: 20 },
                xaxis: { title: 'Laju Salah Alarm (FPR)', range: [-0.02, 1.05], gridcolor: '#F1F5F9', zerolinecolor: '#CBD5E1', titlefont: { size: 11 } },
                yaxis: { title: 'Laju Deteksi Berisiko (TPR)', range: [-0.02, 1.05], gridcolor: '#F1F5F9', zerolinecolor: '#CBD5E1', titlefont: { size: 11 } },
                showlegend: true,
                legend: { orientation: 'h', y: -0.2, x: 0.5, xanchor: 'center', font: { size: 10 } },
                plot_bgcolor: 'rgba(0,0,0,0)',
                paper_bgcolor: 'rgba(0,0,0,0)',
                hovermode: 'closest'
              }}
              style={{ width: '100%', height: '320px' }}
              config={{ displayModeBar: false, responsive: true }}
            />
            
            <div className="mt-3 text-xs text-gray-600 bg-white p-3 rounded-lg border border-gray-200 w-full">
              <p>Kurva yang melengkung tajam ke sudut kiri atas menunjukkan kemampuan pemisahan yang sangat baik antara jemaat berisiko dan aman.</p>
            </div>
          </div>
        </div>
      </div>
    </GradientCard>
  );
};

const FeatureExplanation = ({ title, description }) => (
  <div className="bg-white p-4 border border-gray-100 rounded-lg shadow-sm hover:shadow-md transition-shadow">
    <h4 className="font-bold text-primary text-sm mb-1">{title}</h4>
    <p className="text-gray-600 text-xs leading-relaxed">{description}</p>
  </div>
);

export default ModelInfo;
