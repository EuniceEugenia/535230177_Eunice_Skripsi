import React, { useState } from 'react';
import { BarChart3, Sparkles, Eye, Info, ChevronDown, ChevronUp } from 'lucide-react';
import CustomSelect from './CustomSelect';
import GradientCard from './GradientCard';
import TooltipIcon from './TooltipIcon';
import ZoomableImageCard from './ZoomableImageCard';
import { FEATURE_LABELS_ID } from '../constants/labels';

const getCleanFeatureLabel = (featureKey, fallbackName) => {
  let cleanKey = featureKey;
  if (cleanKey.startsWith('numerical__')) cleanKey = cleanKey.slice('numerical__'.length);
  if (cleanKey.startsWith('categorical__')) cleanKey = cleanKey.slice('categorical__'.length);

  if (FEATURE_LABELS_ID[cleanKey]) return FEATURE_LABELS_ID[cleanKey];
  if (cleanKey.startsWith('Gender_')) return `Jenis Kelamin: ${cleanKey.split('_')[1]}`;
  if (cleanKey.startsWith('Wilayah_')) {
    const w = cleanKey.split('_')[1];
    return `Wilayah: ${w === 'LK' ? 'Luar Kota' : (w === 'Unknown' ? 'Tidak Diketahui' : w)}`;
  }
  return fallbackName || cleanKey.replace(/_/g, ' ');
};

const getFeatureCategoryLabel = (featureKey) => {
  if (featureKey.startsWith('categorical__')) return 'Variabel Kategori / Demografi';
  if (featureKey.includes('Komisi')) return 'Kegiatan Komisi';
  if (featureKey.includes('Anak')) return 'Keluarga & Sekolah Minggu';
  if (featureKey.includes('Hari_Raya')) return 'Presensi Hari Raya';
  return 'Frekuensi Presensi Minggu';
};

const GlobalShapChart = ({ data, totalPopulation = null, cacheBuster = '' }) => {
  const [selectedModel, setSelectedModel] = useState('random_forest');
  const [viewMode, setViewMode] = useState('bars'); // 'bars' | 'beeswarm'
  const [showAll, setShowAll] = useState(false);

  if (!data) return null;

  const currentList = selectedModel === 'random_forest' 
    ? (data.random_forest || []) 
    : (data.xgboost || []);

  const maxVal = currentList.length > 0 ? currentList[0].mean_abs_shap : 1;
  const displayedItems = showAll ? currentList : currentList.slice(0, 10);

  const modelOptions = [
    { value: 'random_forest', label: 'Random Forest' },
    { value: 'xgboost', label: 'XGBoost' }
  ];

  const vQuery = cacheBuster ? `?v=${encodeURIComponent(cacheBuster)}` : '';
  const beeswarmImageSrc = selectedModel === 'random_forest'
    ? `/figures/shap_rf_beeswarm.png${vQuery}`
    : `/figures/shap_xgb_beeswarm.png${vQuery}`;

  const beeswarmTitle = selectedModel === 'random_forest'
    ? 'Distribusi Efek Fitur SHAP (Beeswarm) - Random Forest'
    : 'Distribusi Efek Fitur SHAP (Beeswarm) - XGBoost';

  return (
    <GradientCard title="Tingkat Kepentingan Fitur Global (SHAP Global)" className="mb-10">
      {/* Header Controls */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6 pb-4 border-b border-gray-100">
        <div>
          <h3 className="text-base font-semibold text-gray-800 flex items-center gap-2">
            <BarChart3 className="w-5 h-5 text-purple-700" />
            Interpretasi Fitur Model Secara Agregat
            <TooltipIcon text="Menunjukkan seberapa besar kontribusi rata-rata tiap fitur terhadap keputusan model di seluruh populasi jemaat." />
          </h3>
          <p className="text-xs text-gray-500 mt-1">
            Evaluasi global untuk melihat variabel apa yang paling dominan mempengaruhi prediksi risiko keaktifan.
          </p>
        </div>

        <div className="flex items-center gap-3">
          {/* View Mode Toggle Buttons */}
          <div className="bg-gray-100 p-1 rounded-lg flex text-xs font-medium">
            <button
              onClick={() => setViewMode('bars')}
              className={`px-3 py-1.5 rounded-md transition-all flex items-center gap-1.5 ${
                viewMode === 'bars'
                  ? 'bg-white text-purple-700 shadow-sm font-semibold'
                  : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              <BarChart3 className="w-3.5 h-3.5" />
              Bar Ranking
            </button>
            <button
              onClick={() => setViewMode('beeswarm')}
              className={`px-3 py-1.5 rounded-md transition-all flex items-center gap-1.5 ${
                viewMode === 'beeswarm'
                  ? 'bg-white text-purple-700 shadow-sm font-semibold'
                  : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              <Eye className="w-3.5 h-3.5" />
              Beeswarm Plot
            </button>
          </div>

          {/* Model Switcher */}
          <div className="w-[170px]">
            <CustomSelect
              value={modelOptions.find(o => o.value === selectedModel)}
              onChange={(opt) => setSelectedModel(opt.value)}
              options={modelOptions}
              isSearchable={false}
            />
          </div>
        </div>
      </div>

      {/* Content based on viewMode */}
      {viewMode === 'bars' ? (
        <div>
          {/* Table Header */}
          <div className="flex items-center text-xs font-bold text-gray-500 uppercase tracking-wider pb-2 border-b border-gray-200">
            <div className="w-12 text-center">Rank</div>
            <div className="w-48 sm:w-64">Nama Variabel / Fitur</div>
            <div className="flex-1 px-4">Tingkat Pengaruh Relatif</div>
            <div className="w-24 text-right">Mean |SHAP|</div>
          </div>

          {/* List of Bars */}
          <div className="divide-y divide-gray-50">
            {displayedItems.map((item, idx) => {
              const pct = maxVal > 0 ? Math.min(100, (item.mean_abs_shap / maxVal) * 100) : 0;
              const isTop3 = idx < 3;

              return (
                <div 
                  key={item.feature} 
                  className="flex items-center py-2.5 hover:bg-purple-50/40 rounded-lg px-1 transition-colors group"
                >
                  {/* Rank Badge */}
                  <div className="w-12 text-center">
                    <span 
                      className={`inline-flex items-center justify-center w-6 h-6 rounded-full text-xs font-bold ${
                        isTop3 
                          ? 'bg-purple-100 text-purple-800 ring-2 ring-purple-300' 
                          : 'bg-gray-100 text-gray-600'
                      }`}
                    >
                      {idx + 1}
                    </span>
                  </div>

                  {/* Feature Label */}
                  <div className="w-48 sm:w-64 pr-2">
                    <p className="text-sm font-semibold text-gray-800 truncate" title={getCleanFeatureLabel(item.feature, item.name)}>
                      {getCleanFeatureLabel(item.feature, item.name)}
                    </p>
                    <p className="text-[10px] text-gray-400 truncate" title={getFeatureCategoryLabel(item.feature)}>
                      {getFeatureCategoryLabel(item.feature)}
                    </p>
                  </div>

                  {/* Horizontal Bar */}
                  <div className="flex-1 px-4">
                    <div className="w-full bg-gray-100 h-3 rounded-full overflow-hidden relative">
                      <div
                        className={`h-full rounded-full transition-all duration-500 ${
                          isTop3 
                            ? 'bg-gradient-to-r from-purple-600 to-indigo-600' 
                            : 'bg-gradient-to-r from-purple-400 to-purple-500'
                        }`}
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </div>

                  {/* Value */}
                  <div className="w-24 text-right font-mono text-xs font-semibold text-gray-700">
                    {item.mean_abs_shap.toFixed(4)}
                  </div>
                </div>
              );
            })}
          </div>

          {/* Show More / Show Less Button */}
          {currentList.length > 10 && (
            <div className="mt-4 pt-3 border-t border-gray-100 flex justify-center">
              <button
                onClick={() => setShowAll(!showAll)}
                className="flex items-center gap-1.5 text-xs font-semibold text-purple-700 hover:text-purple-900 bg-purple-50 hover:bg-purple-100 px-4 py-2 rounded-lg transition-colors"
              >
                {showAll ? (
                  <>
                    <ChevronUp className="w-4 h-4" />
                    Tampilkan 10 Teratas Saja
                  </>
                ) : (
                  <>
                    <ChevronDown className="w-4 h-4" />
                    Tampilkan Semua ({currentList.length} Fitur)
                  </>
                )}
              </button>
            </div>
          )}
        </div>
      ) : (
        /* Beeswarm Plot View - Unified using ZoomableImageCard */
        <div className="w-full">
          <ZoomableImageCard
            title={beeswarmTitle}
            src={beeswarmImageSrc}
            alt={beeswarmTitle}
            maxHeight="max-h-[500px]"
          >
            <div className="mt-4 p-3 bg-purple-50/70 border border-purple-100 rounded-lg text-xs text-gray-700">
              <h5 className="font-bold text-purple-900 mb-1 flex items-center gap-1.5">
                <Sparkles className="w-3.5 h-3.5 text-purple-700" />
                Cara Membaca Beeswarm Plot:
              </h5>
              <ul className="space-y-1 list-disc pl-4 text-[11px] text-gray-600">
                <li><strong>Satu Titik = Satu Jemaat:</strong> Setiap titik mewakili satu responden jemaat dari keseluruhan populasi{totalPopulation ? ` (${totalPopulation.toLocaleString('id-ID')} jemaat)` : ''}.</li>
                <li><strong>Warna Titik (Nilai Asli):</strong> Titik berwarna <em>merah muda/magenta</em> menunjukkan nilai fitur yang tinggi, sedangkan <em>biru</em> menunjukkan nilai fitur yang rendah.</li>
                <li><strong>Posisi Horizontal (Efek Prediksi):</strong> Titik di sebelah kanan sumbu 0 (positif) mendorong model memprediksi <strong>Berisiko</strong>, sedangkan di kiri (negatif) menahan model memprediksi <strong>Aman</strong>.</li>
              </ul>
            </div>
          </ZoomableImageCard>
        </div>
      )}

      {/* Explanatory Footer Callout */}
      <div className="mt-6 bg-slate-50 border border-slate-200 rounded-lg p-4 flex items-start gap-3">
        <Info className="w-5 h-5 text-purple-700 flex-shrink-0 mt-0.5" />
        <div className="text-xs text-gray-600 leading-relaxed">
          <p className="font-semibold text-gray-800 mb-1">
            Prinsip Perhitungan Mean Absolute SHAP:
          </p>
          <p>
            Nilai di atas dihitung dengan merata-ratakan nilai mutlak dampak lokal setiap jemaat: 
            <span className="font-mono bg-white px-1.5 py-0.5 rounded border border-gray-200 mx-1 text-purple-900 font-bold">
              Mean(|SHAP|) = (1/N) &Sigma; |&phi;<sub>i</sub>|
            </span>. 
            Hal ini memastikan bahwa variabel dengan fluktuasi pengaruh besar tetap terdeteksi sebagai variabel kunci, 
            tanpa saling meniadakan antara efek positif dan negatif.
          </p>
        </div>
      </div>
    </GradientCard>
  );
};

export default GlobalShapChart;
