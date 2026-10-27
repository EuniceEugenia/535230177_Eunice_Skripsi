import React, { useState, useEffect } from 'react';
import { createPortal } from 'react-dom';
import { useLocation } from 'react-router-dom';
import { getMembers, getMemberDetail, getMemberShap } from '../services/api';
import RiskBadge from '../components/RiskBadge';
import Plot from 'react-plotly.js';
import CustomSelect from '../components/CustomSelect';
import { MemberDetailSkeleton } from '../components/skeleton';
import { Info } from 'lucide-react';

const HOLIDAYS_2025 = {
  "Rabu Abu": "5 Mar 2025",
  "Minggu Palma": "13 Apr 2025",
  "Kamis Putih": "17 Apr 2025",
  "Jumat Agung": "18 Apr 2025",
  "Paskah": "20 Apr 2025",
  "Kenaikan Yesus Kristus": "29 Mei 2025",
  "Pentakosta": "8 Jun 2025",
  "Natal": "25 Des 2025",
  "Malam Tahun Baru": "31 Des 2025"
};

const MemberDetail = () => {
  const [membersList, setMembersList] = useState([]);
  const [selectedNomor, setSelectedNomor] = useState('');
  
  const [member, setMember] = useState(null);
  const [shapData, setShapData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [holidayModalOpen, setHolidayModalOpen] = useState(false);
  
  const [modelChoice, setModelChoice] = useState('Random Forest');

  const location = useLocation();

  useEffect(() => {
    const fetchList = async () => {
      try {
        const result = await getMembers();
        const sortedMembers = result.members.map(m => m.nomor).sort((a, b) => parseInt(a) - parseInt(b));
        setMembersList(sortedMembers);
        if (sortedMembers.length > 0) {
          const queryParams = new URLSearchParams(location.search);
          const initialId = queryParams.get('id');
          const initialModel = queryParams.get('modelChoice');
          if (initialModel && (initialModel === 'Random Forest' || initialModel === 'XGBoost')) {
            setModelChoice(initialModel);
          }
          if (initialId && result.members.find(m => m.nomor === initialId)) {
            setSelectedNomor(initialId);
          } else {
            setSelectedNomor(result.members[0].nomor);
          }
        }
      } catch (err) {
        console.error(err);
      }
    };
    fetchList();
  }, [location.search]);

  useEffect(() => {
    if (!selectedNomor) return;

    const fetchDetail = async () => {
      setLoading(true);
      setError('');
      try {
        const detail = await getMemberDetail(selectedNomor);
        const shap = await getMemberShap(selectedNomor);
        setMember(detail);
        setShapData(shap);
      } catch (err) {
        setError('Data jemaat tidak ditemukan atau terjadi kesalahan server.');
      } finally {
        setLoading(false);
      }
    };
    
    fetchDetail();
  }, [selectedNomor]);

  if (!membersList.length) return <div className="text-gray-500">Loading directory...</div>;

  return (
    <div className="max-w-6xl mx-auto pb-10">
      <div className="mb-6 flex flex-col items-start">
          <button 
            onClick={() => window.history.length > 1 ? window.history.back() : window.location.href = '/priority'}
            className="mb-6 inline-flex items-center space-x-2 px-4 py-2 bg-white border border-gray-300 text-gray-700 font-semibold rounded-lg shadow-sm hover:bg-gray-50 hover:text-primary transition-colors focus:outline-none focus:ring-2 focus:ring-primary focus:ring-offset-2"
          >
            <span className="text-lg leading-none">&larr;</span>
            <span>Kembali</span>
          </button>
          <h1 className="text-3xl font-bold bg-gradient-to-r from-primary to-secondary bg-clip-text text-transparent mb-2">Detail Jemaat & Penjelasan Prediksi</h1>
      </div>

      <div className="flex space-x-4 mb-8 bg-white p-4 rounded-xl border border-gray-200 shadow-sm items-center">
        <label className="font-medium text-gray-700 whitespace-nowrap">Pilih Nomor Jemaat:</label>
        <div className="w-[250px]">
          <CustomSelect 
            options={membersList.map(nomor => ({ value: nomor, label: nomor }))}
            value={selectedNomor ? { value: selectedNomor, label: selectedNomor } : null}
            onChange={(selectedOption) => setSelectedNomor(selectedOption ? selectedOption.value : '')}
            isClearable={true}
            blurInputOnSelect={true}
            placeholder="Ketik atau pilih Nomor..."
          />
        </div>
      </div>

      {loading && <MemberDetailSkeleton />}
      {error && <div className="text-red-500">{error}</div>}

      {!loading && !error && member && (
        <div className="space-y-6">
          {/* Header */}
          <div className="bg-gradient-to-r from-primary to-secondary p-6 rounded-xl shadow-sm">
            <h2 className="text-2xl font-bold text-white mb-2">Profil Jemaat ID: {member.nomor}</h2>
            <div className="text-purple-200 flex items-center space-x-4">
              <span><strong>Gender:</strong> {member.gender}</span>
              <span className="text-purple-400">|</span>
              <span><strong>Kategori Wilayah:</strong> {member.wilayah}</span>
              <span className="text-purple-400">|</span>
              <span><strong>Alamat:</strong> {member.alamat || 'Tidak Diketahui'}</span>
            </div>
          </div>

          {/* Features */}
          <div>
            <h3 className="text-lg font-bold text-gray-800 mb-3 border-b pb-2">Historis Kehadiran (Hingga 31 Des 2025)</h3>
            <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-4">
              <FeatureCard 
                title="Minggu Reguler '24" 
                value={member.features.Total_Hadir_2024 != null ? `${member.features.Total_Hadir_2024} dari 8` : null} 
                tooltip="Ibadah Minggu Reguler yang dihadiri di tahun 2024 (terhitung efektif sejak 10 Nov - 31 Des 2024)."
              />
              <FeatureCard 
                title="Minggu Reguler '25" 
                value={member.features.Total_Hadir_2025 != null ? `${member.features.Total_Hadir_2025} dari 52` : null} 
                tooltip="Ibadah Minggu Reguler yang dihadiri selama setahun penuh (Januari - Desember 2025)."
              />
              <FeatureCard 
                title="Active Mos '25" 
                value={member.features.Active_Months_2025} 
                tooltip="Jumlah bulan aktif di tahun 2025 (berapa banyak bulan berbeda di mana jemaat hadir minimal 1 kali)."
              />
              <FeatureCard 
                title="Variability '25" 
                value={member.features.Variability_2025?.toFixed(2)} 
                tooltip="Tingkat ketidakkonsistenan kehadiran di 2025. Dihitung dari standar deviasi kehadiran bulanan (makin tinggi nilainya, makin tidak menentu pola kehadirannya)."
              />
              <FeatureCard 
                title="Trend H2-H1" 
                value={member.features.Trend_H2_H1_2025} 
                tooltip="Tren perubahan kehadiran di 2025. Dihitung dari total hadir Semester 2 (Jul-Des) dikurangi Semester 1 (Jan-Jun). Nilai negatif = tren menurun."
              />
              <FeatureCard 
                title="Hari Raya %" 
                value={member.features.Rasio_Hari_Raya?.toFixed(2)} 
                tooltip="Tingkat kehadiran jemaat khusus pada kebaktian Hari Raya (Paskah, Natal, dsb) dari total keseluruhan Hari Raya di tahun tersebut. Nilai yang tinggi menandakan jemaat aktif mengikuti perayaan besar gereja. Klik untuk detail."
                onClick={() => setHolidayModalOpen(true)}
              />
              <FeatureCard 
                title="Kehadiran Komisi" 
                value={`${member.features.Total_Hadir_Komisi_2025} kali`} 
                tooltip="Berapa kali jemaat hadir dalam kegiatan Komisi (PW/Usindah) pada tahun 2025."
              />
              <FeatureCard 
                title="Anak/Remaja" 
                value={member.features.Jumlah_Anak_Aktif_2025} 
                tooltip="Jumlah anak (Sekolah Minggu/Remaja) yang tertaut dengan jemaat ini pada tahun 2025."
              />
              <FeatureCard 
                title="Anak Berhenti" 
                value={member.features.Anak_Berhenti === 1 ? 'Ya' : 'Tidak'} 
                tooltip="Apakah ada anak dari keluarga jemaat ini yang aktif di 2024 namun tidak hadir sama sekali di 2025."
              />
            </div>
          </div>
          
          {/* Holiday Modal */}
          {holidayModalOpen && createPortal(
            <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4" onClick={() => setHolidayModalOpen(false)}>
              <div className="bg-white rounded-xl shadow-lg max-w-sm w-full p-6" onClick={e => e.stopPropagation()}>
                <div className="flex justify-between items-center mb-4">
                  <h3 className="text-lg font-bold text-gray-900 flex items-center gap-2">
                    Rincian Hari Raya 2025
                    <div className="group relative flex items-center justify-center p-1 -m-1">
                      <Info size={16} className="text-gray-400 hover:text-primary transition-colors cursor-help" />
                      <div className="absolute left-0 top-full mt-2 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200 w-72 p-4 bg-gray-900 text-white text-xs rounded-xl shadow-xl z-50 normal-case font-normal text-left pointer-events-none">
                        <div className="font-semibold mb-2 border-b border-gray-700 pb-2 text-gray-200">Daftar 9 Hari Raya (2025):</div>
                        <ul className="space-y-1.5">
                          {Object.entries(HOLIDAYS_2025).map(([name, date]) => (
                            <li key={name} className="flex justify-between items-center">
                              <span>{name}</span>
                              <span className="text-gray-400 text-[10px]">{date}</span>
                            </li>
                          ))}
                        </ul>
                        {/* Tooltip Arrow */}
                        <div className="absolute left-3 -top-1 w-2 h-2 bg-gray-900 rotate-45"></div>
                      </div>
                    </div>
                  </h3>
                  <button onClick={() => setHolidayModalOpen(false)} className="text-gray-400 hover:text-gray-600">
                    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M6 18L18 6M6 6l12 12"></path></svg>
                  </button>
                </div>
                <div className="text-gray-700">
                  <p className="mb-2 text-sm text-gray-500 flex items-center flex-wrap gap-2">
                    Perayaan yang dihadiri:
                    {member.features.Detail_Hari_Raya && member.features.Detail_Hari_Raya.toLowerCase() !== 'nan' ? (
                      <span className="px-2 py-0.5 bg-purple-50 text-purple-700 rounded-full font-semibold text-xs border border-purple-100">
                        {member.features.Detail_Hari_Raya.split(',').length} dari 9
                      </span>
                    ) : null}
                  </p>
                  {member.features.Detail_Hari_Raya && member.features.Detail_Hari_Raya.toLowerCase() !== 'nan' ? (
                    <ul className="space-y-1.5 mt-3 bg-gray-50 p-3 rounded-lg border border-gray-100">
                      {member.features.Detail_Hari_Raya.split(',').map((holiday, idx) => (
                        <li key={idx} className="flex justify-between items-center text-sm font-medium text-gray-800">
                          <span className="flex items-center">
                            <span className="text-green-500 mr-2">✅</span> 
                            {holiday.trim()}
                          </span>
                          <span className="text-[11px] text-gray-500 bg-white px-2 py-0.5 rounded border border-gray-200">
                            {HOLIDAYS_2025[holiday.trim()] || ''}
                          </span>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <div className="text-sm italic text-gray-500 bg-gray-50 p-3 rounded-lg border border-gray-100 mt-3">
                      Tidak ada kehadiran yang tercatat pada momen Hari Raya di tahun 2025.
                    </div>
                  )}
                </div>
                <button onClick={() => setHolidayModalOpen(false)} className="mt-6 w-full py-2.5 bg-primary text-white rounded-lg font-medium hover:bg-opacity-90 transition-colors">Tutup</button>
              </div>
            </div>,
            document.body
          )}

          {/* Predictions */}
          <div>
            <h3 className="text-lg font-bold text-gray-800 mb-3 border-b pb-2">Hasil Klasifikasi Prediktif</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <PredictionCard 
                title="Random Forest" 
                pred={member.predictions.random_forest} 
              />
              <PredictionCard 
                title="XGBoost" 
                pred={member.predictions.xgboost} 
              />
            </div>
          </div>

          {/* SHAP */}
          {shapData && (
            <div className="bg-white p-8 rounded-xl border border-gray-200 shadow-sm mt-8">
              <div className="flex flex-col md:flex-row justify-between items-start md:items-center mb-6">
                <div className="max-w-2xl mb-4 md:mb-0">
                  <h2 className="text-2xl font-bold text-gray-900 mb-2">Interpretasi SHAP</h2>
                  <p className="text-sm text-gray-600 leading-relaxed">
                    Nilai SHAP menunjukkan seberapa besar kontribusi masing-masing fitur terhadap hasil prediksi model ini. Nilai ini tidak boleh diinterpretasikan sebagai hubungan sebab-akibat. Fitur yang mendorong prediksi lebih tinggi (<strong>meningkatkan risiko absen/tidak aktif</strong>) ditampilkan dalam warna magenta, sedangkan fitur yang menahan jemaat tetap aktif (<strong>menurunkan risiko</strong>) ditampilkan dalam warna abu-abu.
                  </p>
                </div>
                
                <div className="flex flex-col items-end gap-3">
                  <div className="w-[180px]">
                    <CustomSelect 
                      value={{ value: modelChoice, label: modelChoice }}
                      onChange={(selected) => setModelChoice(selected.value)}
                      options={[{value: 'Random Forest', label: 'Random Forest'}, {value: 'XGBoost', label: 'XGBoost'}]}
                    />
                  </div>
                  
                  <div className="flex gap-4">
                    <div className="flex items-center gap-2">
                      <div className="w-4 h-4 rounded-sm bg-[#E0E0E0]"></div>
                      <span className="text-xs font-medium text-gray-600">Aman<br/>(Tetap Aktif)</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <div className="w-4 h-4 rounded-sm bg-[#D81B60]"></div>
                      <span className="text-xs font-medium text-gray-600">Berisiko<br/>(Mulai Absen)</span>
                    </div>
                  </div>
                </div>
              </div>

              <ShapChart shapData={shapData} modelChoice={modelChoice} />
            </div>
          )}
        </div>
      )}
    </div>
  );
};

const FeatureCard = ({ title, value, tooltip, onClick }) => (
  <div 
    className={`bg-white border border-gray-200 rounded-lg p-4 shadow-sm text-center relative group ${onClick ? 'cursor-pointer hover:border-primary hover:shadow-md transition-all' : ''}`} 
    title={tooltip}
    onClick={onClick}
  >
    <div className={`text-gray-500 text-[11px] font-bold uppercase tracking-wider mb-1 border-b border-dashed border-gray-300 inline-block pb-0.5 ${onClick ? 'cursor-pointer' : 'cursor-help'}`}>{title}</div>
    <div className="text-gray-900 text-xl font-bold mt-1">{value !== null && value !== undefined ? value : '?'}</div>
  </div>
);

const PredictionCard = ({ title, pred }) => (
  <div className="bg-white border border-gray-200 rounded-xl p-6 shadow-sm flex flex-col justify-between">
    <div>
      <h3 className="text-xl font-bold text-gray-800 mb-4">{title}</h3>
      <div className="text-4xl font-bold text-primary mb-1">
        {pred.class === 'Tidak Aktif' ? <span className="text-gray-400 text-3xl font-medium">N/A</span> : `${(pred.probability * 100).toFixed(2)}%`}
      </div>
      <div className="text-gray-500 text-sm mb-6">Probability Risiko (Threshold = {pred.threshold})</div>
    </div>
    <div>
      <RiskBadge status={pred.class} />
    </div>
  </div>
);

const ShapChart = ({ shapData, modelChoice }) => {
  const contributions = modelChoice === 'Random Forest' ? shapData.random_forest_shap : shapData.xgboost_shap;
  
  const mapped = shapData.features.map((feat, idx) => ({
    feature: feat,
    value: contributions[idx]
  }));

  // Sort by absolute magnitude descending
  mapped.sort((a, b) => Math.abs(b.value) - Math.abs(a.value));
  const maxAbsValue = Math.max(...mapped.map(d => Math.abs(d.value)), 0.01);

  const formatFeatureName = (name) => {
    return name.replace(/^(numerical|categorical)__/, '').replace(/_/g, ' ');
  };

  return (
    <div className="bg-[#FAFAFA] rounded-xl p-6 border border-gray-100 mt-6">
      {/* Table Header */}
      <div className="flex items-end border-b border-gray-200 pb-3 mb-6 text-[11px] font-bold text-gray-500 uppercase tracking-widest relative">
        <div className="w-1/3 pr-4">FITUR</div>
        <div className="w-1/3 text-center pr-4">AMAN (TETAP AKTIF)</div>
        <div className="w-1/3 text-center pl-4">BERISIKO (MULAI ABSEN)</div>
        {/* Base Value positioned exactly at the border */}
        <div className="absolute left-2/3 -translate-x-1/2 bottom-3 whitespace-nowrap text-[#9CA3AF]">NILAI DASAR (0)</div>
      </div>

      {/* Rows */}
      <div className="space-y-2 mt-4">
        {mapped.map((item, idx) => {
          const isPositive = item.value > 0;
          const barWidth = (Math.abs(item.value) / maxAbsValue) * 85; // max 85% width of its half
          const formattedVal = (item.value > 0 ? '+' : '') + item.value.toFixed(3);
          
          return (
            <div key={idx} className="flex items-center">
              <div className="w-1/3 text-xs font-medium text-gray-700 truncate pr-4" title={formatFeatureName(item.feature)}>
                {formatFeatureName(item.feature)}
              </div>
              
              {/* Lower Risk Area */}
              <div className="w-1/3 flex justify-end items-center h-5 pr-px border-r border-[#E5E7EB]">
                {!isPositive && (
                  <>
                    <span className="text-[10px] font-medium text-gray-500 mr-2">{formattedVal}</span>
                    <div 
                      className="h-full bg-[#E0E0E0] rounded-l-sm" 
                      style={{ width: `${barWidth}%` }}
                    ></div>
                  </>
                )}
              </div>
              
              {/* Higher Risk Area */}
              <div className="w-1/3 flex justify-start items-center h-5 pl-px">
                {isPositive && (
                  <>
                    <div 
                      className="h-full bg-[#D81B60] rounded-r-sm" 
                      style={{ width: `${barWidth}%` }}
                    ></div>
                    <span className="text-[10px] font-medium text-gray-800 ml-2">{formattedVal}</span>
                  </>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

export default MemberDetail;
