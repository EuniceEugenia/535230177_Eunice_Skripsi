import React, { useState, useEffect } from 'react';
import { createPortal } from 'react-dom';
import Plot from 'react-plotly.js';
import { getMembers, getModels, getStats } from '../services/api';
import KpiCard from '../components/KpiCard';
import { Users, AlertTriangle, CheckCircle, Network, X, ExternalLink, Info, XCircle, Database } from 'lucide-react';
import { Link, useNavigate } from 'react-router-dom';

const KpiTitleWithInfo = ({ title, tooltip }) => (
  <div className="flex items-center gap-1.5">
    <span>{title}</span>
    <div className="group relative flex items-center justify-center p-1 -m-1">
      <Info size={16} className="text-gray-400 hover:text-primary transition-colors cursor-help" />
      <div className="absolute left-1/2 -translate-x-1/2 bottom-full mb-2 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200 w-72 p-3 bg-gray-900 text-white text-xs rounded-xl shadow-xl z-50 normal-case font-normal text-left leading-relaxed pointer-events-none">
        {tooltip}
        <div className="absolute left-1/2 -translate-x-1/2 top-full -mt-1 w-2 h-2 bg-gray-900 rotate-45"></div>
      </div>
    </div>
  </div>
);

const TooltipIcon = ({ text }) => (
    <div className="group relative inline-block ml-1 align-middle">
        <Info className="w-4 h-4 text-gray-400 hover:text-primary cursor-help" />
        <div className="opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200 absolute z-50 w-56 sm:w-64 p-2.5 bg-gray-900 text-white text-xs rounded-md shadow-lg bottom-full left-1/2 -translate-x-8 mb-2">
            {text}
            <div className="absolute top-full left-8 -translate-x-1/2 border-4 border-transparent border-t-gray-900"></div>
        </div>
    </div>
);

const WilayahTable = ({ wilayahStats }) => {
  const [expandedAman, setExpandedAman] = React.useState({});
  const [expandedBerisiko, setExpandedBerisiko] = React.useState({});
  const [expandedTidakAktif, setExpandedTidakAktif] = React.useState({});

  const toggleAman = (w) => setExpandedAman(prev => ({...prev, [w]: !prev[w]}));
  const toggleBerisiko = (w) => setExpandedBerisiko(prev => ({...prev, [w]: !prev[w]}));
  const toggleTidakAktif = (w) => setExpandedTidakAktif(prev => ({...prev, [w]: !prev[w]}));

  return (
    <div className="overflow-x-auto border border-gray-200 rounded-xl">
      <table className="w-full text-left text-sm text-gray-700">
        <thead className="bg-gray-50 text-gray-600 font-semibold border-b border-gray-200">
          <tr>
            <th className="px-6 py-4">Wilayah</th>
            <th className="px-6 py-4 text-center">Total Jemaat</th>
            <th className="px-6 py-4">Jumlah Aman</th>
            <th className="px-6 py-4">Jumlah Berisiko</th>
            <th className="px-6 py-4">Jumlah Tidak Aktif</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-100">
          {wilayahStats.map(([w, stats]) => (
            <React.Fragment key={w}>
              <tr className="hover:bg-gray-50/50 align-top">
                <td className="px-6 py-4 font-bold text-gray-800 whitespace-nowrap">{w}</td>
                <td className="px-6 py-4 text-center font-semibold text-gray-900">{stats.total}</td>
                <td className="px-6 py-4">
                  <div className="flex items-center gap-3">
                    <span className="font-bold text-emerald-600 bg-emerald-50 px-2.5 py-1 rounded-md">{stats.aman}</span>
                    {stats.aman > 0 && (
                      <button onClick={() => toggleAman(w)} className="text-xs text-primary hover:text-secondary font-medium transition-colors">
                        {expandedAman[w] ? 'Tutup Detail' : 'Lihat ID'}
                      </button>
                    )}
                  </div>
                  {expandedAman[w] && (
                    <div className="mt-3 text-[11px] text-gray-600 bg-emerald-50/50 p-3 rounded-lg border border-emerald-100 leading-relaxed max-h-32 overflow-y-auto">
                      <span className="font-semibold text-emerald-800 block mb-1">ID Jemaat Aman:</span>
                      {stats.amanList.join(', ')}
                    </div>
                  )}
                </td>
                <td className="px-6 py-4">
                  <div className="flex items-center gap-3">
                    <span className="font-bold text-rose-600 bg-rose-50 px-2.5 py-1 rounded-md">{stats.berisiko}</span>
                    {stats.berisiko > 0 && (
                      <button onClick={() => toggleBerisiko(w)} className="text-xs text-primary hover:text-secondary font-medium transition-colors">
                        {expandedBerisiko[w] ? 'Tutup Detail' : 'Lihat ID'}
                      </button>
                    )}
                  </div>
                  {expandedBerisiko[w] && (
                    <div className="mt-3 text-[11px] text-gray-600 bg-rose-50/50 p-3 rounded-lg border border-rose-100 leading-relaxed max-h-32 overflow-y-auto">
                      <span className="font-semibold text-rose-800 block mb-1">ID Jemaat Berisiko:</span>
                      {stats.berisikoList.join(', ')}
                    </div>
                  )}
                </td>
                <td className="px-6 py-4">
                  <div className="flex items-center gap-3">
                    <span className="font-bold text-gray-600 bg-gray-100 px-2.5 py-1 rounded-md">{stats.tidakAktif}</span>
                    {stats.tidakAktif > 0 && (
                      <button onClick={() => toggleTidakAktif(w)} className="text-xs text-primary hover:text-secondary font-medium transition-colors">
                        {expandedTidakAktif[w] ? 'Tutup Detail' : 'Lihat ID'}
                      </button>
                    )}
                  </div>
                  {expandedTidakAktif[w] && (
                    <div className="mt-3 text-[11px] text-gray-600 bg-gray-50/50 p-3 rounded-lg border border-gray-200 leading-relaxed max-h-32 overflow-y-auto">
                      <span className="font-semibold text-gray-800 block mb-1">ID Jemaat Tidak Aktif:</span>
                      {stats.tidakAktifList.join(', ')}
                    </div>
                  )}
                </td>
              </tr>
            </React.Fragment>
          ))}
        </tbody>
      </table>
    </div>
  );
};

const Overview = () => {
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [modelsData, setModelsData] = useState(null);
  const [statsData, setStatsData] = useState(null);
  const [modelChoice, setModelChoice] = useState('Random Forest');
  const [loading, setLoading] = useState(true);
  const [fullscreenImage, setFullscreenImage] = useState(null);
  const [isAnakModalOpen, setIsAnakModalOpen] = useState(false);
  const [isKomisiModalOpen, setIsKomisiModalOpen] = useState(false);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [result, modelsResult, statsResult] = await Promise.all([
          getMembers(),
          getModels(),
          getStats()
        ]);
        setData(result);
        setModelsData(modelsResult);
        setStatsData(statsResult);

        // Restore scroll position after data is loaded
        setTimeout(() => {
          const savedScroll = sessionStorage.getItem('overviewScroll');
          if (savedScroll) {
            const main = document.getElementById('main-scroll-container');
            if (main) main.scrollTop = parseInt(savedScroll, 10);
          }
        }, 100);
      } catch (error) {
        console.error("Error fetching data:", error);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  useEffect(() => {
    const handleScroll = (e) => {
      sessionStorage.setItem('overviewScroll', e.target.scrollTop);
    };
    const main = document.getElementById('main-scroll-container');
    if (main) main.addEventListener('scroll', handleScroll);
    
    // Check if we need to reopen a modal
    const modalToOpen = sessionStorage.getItem('reopenModal');
    if (modalToOpen === 'anak') {
      setIsAnakModalOpen(true);
      sessionStorage.removeItem('reopenModal');
    } else if (modalToOpen === 'komisi') {
      setIsKomisiModalOpen(true);
      sessionStorage.removeItem('reopenModal');
    }

    return () => {
      if (main) main.removeEventListener('scroll', handleScroll);
    };
  }, []);

  if (loading) return <div className="text-gray-500">Loading data...</div>;
  if (!data || !modelsData || !statsData) return <div className="text-red-500">Failed to load data.</div>;

  const total = data.total;
  
  let amanCount = 0;
  let berisikoCount = 0;
  let tidakAktifCount = 0;

  data.members.forEach(m => {
    const rClass = modelChoice === 'Random Forest' ? m.rf_class : m.xgb_class;
    if (rClass === 'Aman') amanCount++;
    else if (rClass === 'Berisiko') berisikoCount++;
    else if (rClass === 'Tidak Aktif') tidakAktifCount++;
  });

  const riskPercentage = total > 0 ? ((berisikoCount / total) * 100).toFixed(0) : 0;
  const safePercentage = total > 0 ? ((amanCount / total) * 100).toFixed(0) : 0;
  const inactivePercentage = total > 0 ? ((tidakAktifCount / total) * 100).toFixed(0) : 0;

  const currentModelMetrics = modelChoice === 'Random Forest' ? modelsData.random_forest : modelsData.xgboost;

  const wilayahMap = {};
  data.members.forEach(m => {
    const rClass = modelChoice === 'Random Forest' ? m.rf_class : m.xgb_class;
    const w = m.wilayah || 'Unknown';
    if (!wilayahMap[w]) {
      wilayahMap[w] = { total: 0, aman: 0, berisiko: 0, tidakAktif: 0, amanList: [], berisikoList: [], tidakAktifList: [] };
    }
    wilayahMap[w].total++;
    if (rClass === 'Aman') {
      wilayahMap[w].aman++;
      wilayahMap[w].amanList.push(m.nomor);
    } else if (rClass === 'Berisiko') {
      wilayahMap[w].berisiko++;
      wilayahMap[w].berisikoList.push(m.nomor);
    } else if (rClass === 'Tidak Aktif') {
      wilayahMap[w].tidakAktif++;
      wilayahMap[w].tidakAktifList.push(m.nomor);
    }
  });

  const sortedWilayah = Object.entries(wilayahMap).map(([w, stats]) => {
    stats.amanList.sort((a, b) => parseInt(a) - parseInt(b));
    stats.berisikoList.sort((a, b) => parseInt(a) - parseInt(b));
    stats.tidakAktifList.sort((a, b) => parseInt(a) - parseInt(b));
    return [w, stats];
  }).sort((a, b) => b[1].total - a[1].total);

  return (
    <div className="max-w-6xl mx-auto font-sans">
      {/* Header & Model Selector Row */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-3">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 mb-1">Dashboard Overview</h1>
          <p className="text-gray-500 text-sm">System metrics and predictive analysis for congregational attendance patterns.</p>
        </div>

        {/* Fokus Model Analisis */}
        <div className="flex flex-col md:items-end gap-1.5 shrink-0">
          <span className="text-[11px] font-semibold text-gray-500 uppercase tracking-wider">Fokus Model Analisis</span>
          <div className="flex items-center bg-gray-100/80 p-1.5 rounded-xl border border-gray-200/60 shadow-inner">
            <button 
              className={`px-5 py-2 rounded-lg text-sm font-semibold transition-all duration-200 ${modelChoice === 'Random Forest' ? 'bg-white shadow-sm text-primary ring-1 ring-gray-200/50' : 'text-gray-500 hover:text-gray-700 hover:bg-gray-200/50'}`}
              onClick={() => setModelChoice('Random Forest')}
            >
              Random Forest
            </button>
            <button 
              className={`px-5 py-2 rounded-lg text-sm font-semibold transition-all duration-200 ${modelChoice === 'XGBoost' ? 'bg-white shadow-sm text-primary ring-1 ring-gray-200/50' : 'text-gray-500 hover:text-gray-700 hover:bg-gray-200/50'}`}
              onClick={() => setModelChoice('XGBoost')}
            >
              XGBoost
            </button>
          </div>
        </div>
      </div>

      {/* Dataset & Periode Tanggal Info Banner */}
      <div className="flex items-start gap-2.5 bg-gray-50 border border-gray-200/80 px-4 py-2.5 rounded-xl text-xs text-gray-600 mb-8 shadow-xs">
        <Database size={14} className="text-primary shrink-0 mt-[2px]" />
        <div className="leading-relaxed space-y-0.5">
          <div>
            <strong className="font-semibold text-gray-700">Informasi Dataset:</strong> Diekstrak dari aplikasi pihak ketiga (Gerejasoft).
          </div>
          <div>
            Model dilatih menggunakan riwayat kehadiran 2024 (mulai efektif 10 Nov - 31 Des) dan 2025 (1 Jan - 31 Des).
          </div>
          <div>
            Model diuji pada periode berjalan 2026 (1 Jan - 19 Jul).
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
        <KpiCard 
          title={<KpiTitleWithInfo title="Total Jemaat" tooltip="Total keseluruhan jemaat unik dewasa (Umum) yang terdaftar dan dievaluasi dalam dataset." />}
          value={total.toLocaleString()} 
          icon={<Users size={20} />} 
          badgeColor="default"
        />
        <KpiCard 
          title={<KpiTitleWithInfo title="Berisiko" tooltip="Jemaat yang diprediksi oleh sistem memiliki probabilitas tinggi untuk mengurangi intensitas kehadiran mereka di masa depan." />}
          value={berisikoCount.toLocaleString()} 
          icon={<AlertTriangle size={20} />} 
          badgeText={`${riskPercentage}%`}
          badgeColor="red"
        />
        <KpiCard 
          title={<KpiTitleWithInfo title="Aman" tooltip="Jemaat yang diprediksi stabil dan akan tetap mempertahankan rutinitas kehadiran mereka di gereja." />}
          value={amanCount.toLocaleString()} 
          icon={<CheckCircle size={20} />} 
          badgeText={`${safePercentage}%`}
          badgeColor="green"
        />
        <KpiCard 
          title={<KpiTitleWithInfo title="Tidak Aktif" tooltip="Jemaat yang sama sekali tidak pernah tercatat hadir (Kehadiran = 0) dalam Ibadah Umum sepanjang tahun 2025." />}
          value={tidakAktifCount.toLocaleString()} 
          icon={<XCircle size={20} />} 
          badgeText={`${inactivePercentage}%`}
          badgeColor="default"
        />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
        <KpiCard 
          title={<KpiTitleWithInfo title="Jemaat Pernah Ikut Komisi" tooltip="Jumlah jemaat dewasa yang tercatat pernah hadir beribadah dalam komisi (PW atau Usindah) setidaknya 1 kali." />}
          value={statsData.jemaat_aktif_komisi.toLocaleString()} 
          icon={<Users size={20} />} 
          badgeText="PW & Usindah"
          badgeColor="default"
          onClick={() => setIsKomisiModalOpen(true)}
        />
        <KpiCard 
          title={
            <KpiTitleWithInfo 
              title="Anak/Remaja Tertaut (via Alamat)" 
              tooltip={
                <>
                  Jumlah anak/remaja yang berhasil ditautkan ke jemaat dewasa berdasarkan kecocokan alamat rumah.
                  <div className="mt-2 text-gray-300">
                    <strong>Catatan:</strong> Anak tanpa data alamat atau alamat tidak lengkap (≤ 10 karakter) tidak termasuk dalam hitungan ini.
                  </div>
                </>
              }
            />
          }  
          value={statsData.anak_tertaut_2025.toLocaleString()} 
          icon={<Users size={20} />} 
          badgeText={`${statsData.anak_berhenti} Berhenti`}
          badgeColor="red"
          onClick={() => setIsAnakModalOpen(true)}
        />
      </div>

      <div className="flex flex-col lg:flex-row gap-6">
        <div className="flex-1 bg-white rounded-2xl shadow-sm border border-gray-200 flex flex-col overflow-hidden">
          <div className="bg-gradient-to-r from-primary to-secondary px-8 py-5">
            <h2 className="text-xl font-bold text-white mb-1">Distribution of Risk Classifications</h2>
            <p className="text-purple-200 text-sm">Proporsi jemaat berdasarkan probabilitas {modelChoice}</p>
          </div>
          <div className="p-8 flex justify-center items-center h-[360px] w-full flex-1">
            <Plot
              data={[
                {
                  values: [berisikoCount, amanCount, tidakAktifCount],
                  labels: [`Berisiko`, `Aman`, `Tidak Aktif`],
                  type: 'pie',
                  hole: 0.6,
                  sort: false,
                  textinfo: 'percent',
                  insidetextorientation: 'horizontal',
                  textfont: { color: '#ffffff', size: 14, family: 'Inter, sans-serif', weight: 'bold' },
                  hovertemplate: "<b>%{label}</b><br>Jumlah: %{value} Jemaat<extra></extra>",
                  hoverlabel: {
                    bgcolor: '#ffffff',
                    font: { color: '#1f2937', family: 'Inter, sans-serif', size: 15 },
                    bordercolor: '#e5e7eb',
                    padding: { t: 12, b: 12, l: 16, r: 16 }
                  },
                  marker: {
                    colors: ['#D32F2F', '#10B981', '#9CA3AF'],
                    line: {
                      color: '#ffffff',
                      width: 5
                    }
                  }
                }
              ]}
              layout={{ 
                autosize: true,
                height: 380,
                margin: { t: 10, b: 60, l: 10, r: 10 },
                showlegend: true,
                legend: {
                  orientation: 'h',
                  x: 0.5,
                  y: -0.1,
                  xanchor: 'center',
                  font: { size: 14, color: '#4B5563', family: 'Inter, sans-serif' },
                  itemclick: false,
                  itemdoubleclick: false
                },
                annotations: [
                  {
                    font: { size: 30, color: '#111827', family: 'Inter, sans-serif' },
                    showarrow: false,
                    text: `<b>${total.toLocaleString()}</b>`,
                    x: 0.5,
                    y: 0.54,
                    xanchor: 'center',
                    yanchor: 'middle'
                  },
                  {
                    font: { size: 14, color: '#6B7280', family: 'Inter, sans-serif' },
                    showarrow: false,
                    text: 'Total Records',
                    x: 0.5,
                    y: 0.44,
                    xanchor: 'center',
                    yanchor: 'middle'
                  }
                ]
              }}
              useResizeHandler={true}
              style={{ width: "100%", height: "100%" }}
              config={{ displayModeBar: false, responsive: true }}
            />
          </div>
        </div>

        <div className="w-full lg:w-[420px] bg-white rounded-2xl shadow-sm border border-gray-200 flex flex-col overflow-hidden">
          <div className="bg-gradient-to-r from-primary to-secondary px-8 py-5">
            <h2 className="text-xl font-bold text-white">Model Summary</h2>
          </div>
          <div className="p-8 flex flex-col flex-1">
            <div className="bg-purple-50/50 rounded-xl p-5 border border-purple-100 mb-8">
              <p className="text-xs text-purple-600 font-bold uppercase tracking-wider mb-3">Selected Algorithm</p>
              <div className="flex items-center space-x-4">
                <div className="p-3 bg-white shadow-sm border border-purple-100 text-primary rounded-xl">
                  <Network size={24} />
                </div>
                <span className="font-bold text-gray-900 text-lg">{modelChoice} Classifier</span>
              </div>
            </div>

          <p className="text-xs text-gray-500 font-bold uppercase tracking-wider mb-4">Evaluation Metrics</p>
          <div className="space-y-4 mb-8 flex-1">
            <div className="flex justify-between items-center text-[15px] border-b border-gray-100 pb-3">
              <span className="text-gray-600 flex items-center">Accuracy <TooltipIcon text="Total tebakan benar dari keseluruhan total jemaat (%)." /></span>
              <span className="font-bold text-gray-900">{(currentModelMetrics.accuracy * 100).toFixed(2)}%</span>
            </div>
            <div className="flex justify-between items-center text-[15px] border-b border-gray-100 pb-3">
              <span className="text-gray-600 flex items-center">Precision <span className="text-xs text-gray-400 font-normal ml-1">(Berisiko)</span> <TooltipIcon text="Dari semua yang 'ditebak berisiko', berapa % yang aslinya memang berisiko." /></span>
              <span className="font-bold text-gray-900">{(currentModelMetrics.precision * 100).toFixed(2)}%</span>
            </div>
            <div className="flex justify-between items-center text-[15px] border-b border-gray-100 pb-3">
              <span className="text-gray-600 flex items-center">Recall <span className="text-xs text-gray-400 font-normal ml-1">(Berisiko)</span> <TooltipIcon text="Dari semua yang 'aslinya berisiko', berapa % yang berhasil tertangkap (ditebak) oleh model." /></span>
              <span className="font-bold text-primary">{(currentModelMetrics.recall * 100).toFixed(2)}%</span>
            </div>
            <div className="flex justify-between items-center text-[15px] border-b border-gray-100 pb-3">
              <span className="text-gray-600 flex items-center">F1-Score <TooltipIcon text="Keseimbangan nilai antara Precision dan Recall (%)." /></span>
              <span className="font-bold text-primary">{(currentModelMetrics.f1_score * 100).toFixed(2)}%</span>
            </div>
            <div className="flex justify-between items-center text-[15px] pb-3">
              <span className="text-gray-600 flex items-center">ROC AUC <TooltipIcon text="Kinerja keseluruhan model membedakan aman vs berisiko. Mendekati 100% sangat baik." /></span>
              <span className="font-bold text-gray-900">{(currentModelMetrics.roc_auc * 100).toFixed(2)}%</span>
            </div>
          </div>

          <Link to="/models" className="w-full py-3 px-4 bg-[#CD2179] text-white rounded-xl text-sm font-bold hover:bg-[#B01A66] hover:shadow-md transition-all text-center shadow-sm">
            View Detailed Evaluation
          </Link>
        </div>
      </div>
      </div>

      {/* Wilayah Section */}
      <div className="mt-8 bg-white rounded-2xl shadow-sm border border-gray-200 flex flex-col overflow-hidden">
        <div className="bg-gradient-to-r from-primary to-secondary px-8 py-5 border-b border-transparent">
          <h2 className="text-xl font-bold text-white mb-1">Persebaran Wilayah & Sektor Jemaat</h2>
          <p className="text-purple-200 text-sm">Peta pembagian sektor dan rincian prediksi risiko per wilayah</p>
        </div>
        <div className="p-8">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-10">
             <div className="border border-gray-200 rounded-xl overflow-hidden shadow-sm flex flex-col bg-gray-50/50">
                <div className="bg-gradient-to-r from-[#F59E0B] to-[#F5D230] border-b border-transparent px-5 py-3 flex justify-between items-center">
                  <h3 className="font-bold text-white drop-shadow-md">Peta Wilayah</h3>
                  <span className="text-xs text-white bg-white/20 font-semibold px-2.5 py-1 rounded-md shadow-sm backdrop-blur-sm border border-white/30">
                    <span className="drop-shadow-md">Klik untuk perbesar</span>
                  </span>
                </div>
                <div 
                  className="p-4 flex-1 flex items-center justify-center cursor-pointer hover:bg-gray-100 transition-colors"
                  onClick={() => setFullscreenImage("/images/peta_wilayah.jpeg")}
                >
                  <img src="/images/peta_wilayah.jpeg" alt="Peta Wilayah" className="w-full h-auto max-h-[350px] object-contain rounded-lg shadow-sm" />
                </div>
             </div>
             <div className="border border-gray-200 rounded-xl overflow-hidden shadow-sm flex flex-col bg-gray-50/50">
                <div className="bg-gradient-to-r from-[#F59E0B] to-[#F5D230] border-b border-transparent px-5 py-3 flex justify-between items-center">
                  <h3 className="font-bold text-white drop-shadow-md">Pembagian Sektor</h3>
                  <span className="text-xs text-white bg-white/20 font-semibold px-2.5 py-1 rounded-md shadow-sm backdrop-blur-sm border border-white/30">
                    <span className="drop-shadow-md">Klik untuk perbesar</span>
                  </span>
                </div>
                <div 
                  className="p-4 flex-1 flex items-center justify-center cursor-pointer hover:bg-gray-100 transition-colors"
                  onClick={() => setFullscreenImage("/images/pembagian_sektor.jpeg")}
                >
                  <img src="/images/pembagian_sektor.jpeg" alt="Pembagian Sektor" className="w-full h-auto max-h-[350px] object-contain rounded-lg shadow-sm" />
                </div>
             </div>
          </div>
          
          <div className="mb-4">
            <h3 className="text-lg font-bold text-gray-800 mb-2">Detail Jemaat per Wilayah</h3>
            <p className="text-sm text-gray-600 mb-4">Klik 'Lihat ID' untuk menampilkan nomor identifikasi jemaat pada masing-masing kategori risiko di wilayah terkait.</p>
            <WilayahTable wilayahStats={sortedWilayah} />
          </div>
        </div>
      </div>
      {/* Fullscreen Image Modal */}
      {fullscreenImage && (
        <div 
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4 sm:p-8"
          onClick={() => setFullscreenImage(null)}
        >
          <div className="relative max-w-6xl w-full h-full flex flex-col items-center justify-center">
            <button 
              className="absolute top-4 right-4 sm:-top-2 sm:-right-2 text-white bg-black/60 hover:bg-black p-2 rounded-full transition-colors z-10"
              onClick={() => setFullscreenImage(null)}
              title="Tutup (Esc)"
            >
              <X size={24} />
            </button>
            <img 
              src={fullscreenImage} 
              alt="Fullscreen View" 
              className="max-w-full max-h-full object-contain rounded-lg shadow-2xl cursor-default"
              onClick={(e) => e.stopPropagation()}
            />
          </div>
        </div>
      )}

      {/* Anak Detail Modal */}
      <AnakDetailModal 
        isOpen={isAnakModalOpen} 
        onClose={() => setIsAnakModalOpen(false)} 
        anakDetails={statsData.anak_details}
        navigate={navigate}
      />

      {/* Komisi Detail Modal */}
      <KomisiDetailModal 
        isOpen={isKomisiModalOpen} 
        onClose={() => setIsKomisiModalOpen(false)} 
        komisiDetails={statsData.komisi_details}
        navigate={navigate}
      />
    </div>
  );
};

const KomisiDetailModal = ({ isOpen, onClose, komisiDetails, navigate }) => {
  useEffect(() => {
    if (isOpen) {
      setTimeout(() => {
        const savedScroll = sessionStorage.getItem('komisiModalScroll');
        const scrollContainer = document.getElementById('komisi-modal-scroll');
        if (savedScroll && scrollContainer) {
          scrollContainer.scrollTop = parseInt(savedScroll, 10);
        }
      }, 50);
    }
  }, [isOpen]);

  if (!isOpen) return null;

  const handleNavigate = (id) => {
    const scrollContainer = document.getElementById('komisi-modal-scroll');
    if (scrollContainer) {
      sessionStorage.setItem('komisiModalScroll', scrollContainer.scrollTop);
    }
    sessionStorage.setItem('reopenModal', 'komisi');
    navigate(`/member?id=${id}`);
    onClose();
  };

  return createPortal(
    <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4" onClick={onClose}>
      <div className="bg-white rounded-2xl shadow-xl w-full max-w-3xl flex flex-col max-h-[85vh] overflow-hidden" onClick={e => e.stopPropagation()}>
        <div className="p-6 border-b border-gray-100 flex justify-between items-center bg-gradient-to-r from-gray-50 to-white">
          <div>
            <h3 className="text-xl font-bold text-gray-900">Daftar Jemaat Pernah Ikut Komisi</h3>
            <p className="text-sm text-gray-500 mt-1">Jemaat yang terdata aktif di Persekutuan Wanita (PW) atau Usia Indah (Lansia) selama tahun 2025.</p>
          </div>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600 hover:bg-gray-100 p-2 rounded-full transition-colors">
            <X size={24} />
          </button>
        </div>
        
        <div id="komisi-modal-scroll" className="flex-1 overflow-y-auto p-6 bg-gray-50/30">
          <div className="overflow-x-auto rounded-xl border border-gray-200 bg-white shadow-sm">
            <table className="w-full text-left text-sm text-gray-700">
              <thead className="bg-gray-50 text-gray-600 font-semibold border-b border-gray-200">
                <tr>
                  <th className="px-5 py-4 w-1/4">Nomor Jemaat</th>
                  <th className="px-5 py-4 w-1/4 text-center">Gender</th>
                  <th className="px-5 py-4 w-1/4 text-center">Wilayah</th>
                  <th className="px-5 py-4 w-1/4 text-center">Status Keaktifan</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {komisiDetails?.map((jemaat, i) => (
                  <tr key={i} className="hover:bg-blue-50/30 transition-colors">
                    <td className="px-5 py-3 font-semibold">
                      <button 
                        onClick={() => handleNavigate(jemaat.nomor_jemaat)}
                        className="font-bold text-primary hover:text-blue-700 hover:underline transition-all"
                        title="Lihat Detail Jemaat"
                      >
                        {jemaat.nomor_jemaat}
                      </button>
                    </td>
                    <td className="px-5 py-3 text-center">{jemaat.gender}</td>
                    <td className="px-5 py-3 text-center">{jemaat.wilayah}</td>
                    <td className="px-5 py-3 text-center">
                      <span className="bg-blue-100 text-blue-700 text-xs font-bold px-3 py-1.5 rounded-md inline-block min-w-[120px]">
                        Hadir Komisi
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
        
        <div className="p-5 border-t border-gray-100 bg-white flex justify-end">
          <button onClick={onClose} className="px-6 py-2 bg-primary text-white rounded-xl font-bold hover:bg-opacity-90 transition-all shadow-sm">
            Tutup
          </button>
        </div>
      </div>
    </div>,
    document.body
  );
};

const AnakDetailModal = ({ isOpen, onClose, anakDetails, navigate }) => {
  useEffect(() => {
    if (isOpen) {
      setTimeout(() => {
        const savedScroll = sessionStorage.getItem('anakModalScroll');
        const scrollContainer = document.getElementById('anak-modal-scroll');
        if (savedScroll && scrollContainer) {
          scrollContainer.scrollTop = parseInt(savedScroll, 10);
        }
      }, 50);
    }
  }, [isOpen]);

  if (!isOpen) return null;

  const handleNavigate = (id) => {
    const scrollContainer = document.getElementById('anak-modal-scroll');
    if (scrollContainer) {
      sessionStorage.setItem('anakModalScroll', scrollContainer.scrollTop);
    }
    sessionStorage.setItem('reopenModal', 'anak');
    navigate(`/member?id=${id}`);
    onClose();
  };

  return createPortal(
    <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4" onClick={onClose}>
      <div className="bg-white rounded-2xl shadow-xl w-full max-w-3xl flex flex-col max-h-[85vh] overflow-hidden" onClick={e => e.stopPropagation()}>
        <div className="p-6 border-b border-gray-100 flex justify-between items-center bg-gradient-to-r from-gray-50 to-white">
          <div>
            <h3 className="text-xl font-bold text-gray-900">Daftar Anak Tertaut (Pseudo-ID)</h3>
            <p className="text-sm text-gray-500 mt-1">Identitas direpresentasikan dalam bentuk relasional ke ID Orang Tua.</p>
          </div>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600 hover:bg-gray-100 p-2 rounded-full transition-colors">
            <X size={24} />
          </button>
        </div>
        
        <div id="anak-modal-scroll" className="flex-1 overflow-y-auto p-6 bg-gray-50/30">
          <div className="overflow-x-auto rounded-xl border border-gray-200 bg-white shadow-sm">
            <table className="w-full text-left text-sm text-gray-700">
              <thead className="bg-gray-50 text-gray-600 font-semibold border-b border-gray-200">
                <tr>
                  <th className="px-5 py-4 w-1/4">Pseudo-ID Anak</th>
                  <th className="px-5 py-4 w-1/4 text-center">ID Ortu</th>
                  <th className="px-5 py-4 w-1/4 text-center">Wilayah</th>
                  <th className="px-5 py-4 w-1/4 text-center">Status Keaktifan</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {anakDetails.flatMap((ortu) => {
                  const rows = [];
                  
                  // Render Active Children
                  if (ortu.jumlah_anak > 0) {
                    for (let i = 0; i < ortu.jumlah_anak; i++) {
                      rows.push(
                        <tr key={`${ortu.nomor_ortu}-aktif-${i}`} className="hover:bg-purple-50/30 transition-colors">
                          <td className="px-5 py-3 font-mono font-bold text-primary">
                            ANAK-{ortu.nomor_ortu}-{(i + 1).toString().padStart(2, '0')}
                          </td>
                          <td className="px-5 py-3 font-semibold text-center">
                            <button 
                              onClick={() => handleNavigate(ortu.nomor_ortu)}
                              className="font-bold text-primary hover:text-blue-700 hover:underline transition-all"
                              title="Lihat Detail Ortu"
                            >
                              {ortu.nomor_ortu}
                            </button>
                          </td>
                          <td className="px-5 py-3 text-center">{ortu.wilayah}</td>
                          <td className="px-5 py-3 text-center">
                            <span className="bg-emerald-100 text-emerald-700 text-xs font-bold px-3 py-1.5 rounded-md inline-block min-w-[120px]">
                              Aktif 2025
                            </span>
                          </td>
                        </tr>
                      );
                    }
                  }

                  // Render Inactive (Berhenti) Children
                  if (ortu.anak_berhenti > 0) {
                    rows.push(
                      <tr key={`${ortu.nomor_ortu}-berhenti`} className="hover:bg-rose-50/30 transition-colors opacity-80">
                        <td className="px-5 py-3 font-mono font-bold text-gray-500">
                          ANAK-{ortu.nomor_ortu}-INAKTIF
                        </td>
                        <td className="px-5 py-3 font-semibold text-center">
                          <button 
                            onClick={() => handleNavigate(ortu.nomor_ortu)}
                            className="font-bold text-primary hover:text-blue-700 hover:underline transition-all"
                            title="Lihat Detail Ortu"
                          >
                            {ortu.nomor_ortu}
                          </button>
                        </td>
                        <td className="px-5 py-3 text-center text-gray-500">{ortu.wilayah}</td>
                        <td className="px-5 py-3 text-center">
                          <span className="bg-rose-100 text-rose-700 text-xs font-bold px-3 py-1.5 rounded-md inline-block min-w-[120px]">
                            Berhenti (2025)
                          </span>
                        </td>
                      </tr>
                    );
                  }
                  
                  return rows;
                })}
              </tbody>
            </table>
          </div>
        </div>
        
        <div className="p-5 border-t border-gray-100 bg-white flex justify-end">
          <button onClick={onClose} className="px-6 py-2 bg-primary text-white rounded-xl font-bold hover:bg-opacity-90 transition-all shadow-sm">
            Tutup
          </button>
        </div>
      </div>
    </div>,
    document.body
  );
};

export default Overview;
