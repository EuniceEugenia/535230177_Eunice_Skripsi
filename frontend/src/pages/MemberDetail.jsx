import React, { useState, useEffect } from 'react';
import { createPortal } from 'react-dom';
import { useLocation, useNavigate } from 'react-router-dom';
import { getMembers, getMemberDetail, getMemberShap, getModels, getMetadata } from '../services/api';
import RiskBadge from '../components/RiskBadge';
import CustomSelect from '../components/CustomSelect';
import { MemberDetailSkeleton } from '../components/skeleton';
import AttendanceTrendChart from '../components/AttendanceTrendChart';
import { Info, ArrowLeft, CheckCircle, Clock, ExternalLink, ChevronDown, Sparkles } from 'lucide-react';
import { FEATURE_LABELS_ID } from '../constants/labels';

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
  const [modelsData, setModelsData] = useState(null);
  const [metadata, setMetadata] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [holidayModalOpen, setHolidayModalOpen] = useState(false);
  const [isTechnicalOpen, setIsTechnicalOpen] = useState(false);

  const location = useLocation();
  const navigate = useNavigate();

  useEffect(() => {
    const fetchList = async () => {
      try {
        const [result, mData, metaRes] = await Promise.all([
          getMembers(),
          getModels().catch(() => null),
          getMetadata().catch(() => null),
        ]);
        setModelsData(mData);
        setMetadata(metaRes);
        const sortedMembers = result.members.map(m => m.nomor).sort((a, b) => parseInt(a) - parseInt(b));
        setMembersList(sortedMembers);
        if (sortedMembers.length > 0) {
          const queryParams = new URLSearchParams(location.search);
          const initialId = queryParams.get('id');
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
        const sheetUrl = localStorage.getItem('gkb_kunjungan_sheet_url');
        const detail = await getMemberDetail(selectedNomor, sheetUrl);

        // Periksa apakah ada data kunjungan terkini di client cache (Google Sheets Realtime)
        try {
          const cachedVisitsRaw = localStorage.getItem('gkb_kunjungan_cache');
          if (cachedVisitsRaw) {
            const cachedData = JSON.parse(cachedVisitsRaw);
            if (cachedData?.visits && cachedData.visits[selectedNomor]) {
              const syncedVisit = cachedData.visits[selectedNomor];
              detail.kunjungan = syncedVisit;
              if (
                typeof syncedVisit.alamat === 'string' &&
                syncedVisit.alamat.trim() &&
                syncedVisit.alamat.trim() !== 'Dirahasiakan (Privasi Jemaat)'
              ) {
                detail.alamat = syncedVisit.alamat.trim();
              }
            }
          }
        } catch (cacheErr) {
          console.warn('Gagal membaca cache kunjungan lokal:', cacheErr);
        }

        setMember(detail);
        
        try {
          const shap = await getMemberShap(selectedNomor);
          setShapData(shap);
        } catch (shapErr) {
          console.error("Gagal mengambil data SHAP:", shapErr);
        }
      } catch (err) {
        setError('Gagal memuat rincian jemaat');
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    
    fetchDetail();
  }, [selectedNomor]);

  if (!membersList.length) return <div className="text-gray-500 p-8 text-center">Memuat daftar jemaat...</div>;

  const activeModelKey = member?.selected_model || metadata?.selected_model || 'random_forest';
  const runnerModelKey = activeModelKey === 'xgboost' ? 'random_forest' : 'xgboost';
  const activeModelLabel = activeModelKey === 'xgboost' ? 'XGBoost' : 'Random Forest';
  const runnerModelLabel = runnerModelKey === 'xgboost' ? 'XGBoost' : 'Random Forest';
  const activePred = member?.predictions?.[activeModelKey];
  const runnerPred = member?.predictions?.[runnerModelKey];
  const activeF1 = modelsData?.[activeModelKey]?.f1_score;

  return (
    <div className="max-w-6xl mx-auto pb-10">
      {/* Navigation Header */}
      <div className="mb-6 flex flex-col items-start">
        <button 
          onClick={() => navigate(-1)}
          className="mb-4 inline-flex items-center space-x-2 px-4 py-2 bg-white border border-gray-300 text-gray-700 font-semibold rounded-lg shadow-sm hover:bg-gray-50 hover:text-primary transition-colors focus:outline-none focus:ring-2 focus:ring-primary focus:ring-offset-2"
        >
          <ArrowLeft className="w-4 h-4 mr-1" />
          <span>Kembali</span>
        </button>
        <h1 className="text-3xl font-bold bg-gradient-to-r from-primary to-secondary bg-clip-text text-transparent mb-1">
          Detail Jemaat & Penjelasan Prediksi
        </h1>
        <p className="text-sm text-gray-500">
          Analisis profil keaktifan individu, tren kehadiran 21 bulan, klasifikasi model terpilih, serta faktor kontribusi SHAP.
        </p>
      </div>

      {/* Member Selector Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center space-y-2 sm:space-y-0 sm:space-x-4 mb-6 bg-white p-4 rounded-xl border border-gray-200 shadow-sm">
        <label className="font-semibold text-gray-700 whitespace-nowrap text-sm">Pilih Nomor Jemaat:</label>
        <div className="w-full sm:w-[280px]">
          <CustomSelect 
            options={membersList.map(nomor => ({ value: nomor, label: `Jemaat ID: ${nomor}` }))}
            value={selectedNomor ? { value: selectedNomor, label: `Jemaat ID: ${selectedNomor}` } : null}
            onChange={(selectedOption) => setSelectedNomor(selectedOption ? selectedOption.value : '')}
            isClearable={false}
            blurInputOnSelect={true}
            placeholder="Ketik atau pilih Nomor Jemaat..."
          />
        </div>
      </div>

      {loading && <MemberDetailSkeleton />}
      {error && <div className="p-4 bg-rose-50 text-rose-700 rounded-lg border border-rose-200">{error}</div>}

      {!loading && !error && member && (
        <div className="space-y-6">
          {/* Member Profile Banner */}
          <div className="bg-gradient-to-r from-primary to-secondary p-6 rounded-xl shadow-sm text-white">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div>
                <h2 className="text-2xl font-bold mb-1">Profil Jemaat ID: {member.nomor}</h2>
                <div className="text-purple-200 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm">
                  <span><strong>Jenis Kelamin:</strong> {member.gender}</span>
                  <span className="text-purple-300">|</span>
                  <span><strong>Kategori Wilayah:</strong> {member.wilayah}</span>
                  <span className="text-purple-300">|</span>
                  <span><strong>Alamat:</strong> {member.alamat || 'Tidak Diketahui'}</span>
                </div>
              </div>

              {/* Status Badge from Selected Model */}
              <div className="flex items-center gap-2 self-start md:self-auto bg-white/10 backdrop-blur-sm px-4 py-2 rounded-lg border border-white/20">
                <span className="text-xs text-purple-100 font-medium">Status Risiko:</span>
                <RiskBadge status={activePred.class} />
              </div>
            </div>

            {/* TPW Visit Follow-up info */}
            <div className="mt-4 pt-4 border-t border-purple-400/30 flex flex-wrap items-center justify-between gap-3 text-sm">
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-purple-200 font-medium">Tindak Lanjut TPW:</span>
                {member.kunjungan?.visited ? (
                  <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-500/20 text-emerald-200 border border-emerald-400/40">
                    <CheckCircle className="w-3.5 h-3.5" /> Sudah Dikunjungi
                    {member.kunjungan.tanggal && ` (${member.kunjungan.tanggal})`}
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-500/20 text-amber-200 border border-amber-400/40">
                    <Clock className="w-3.5 h-3.5" /> Belum Dikunjungi
                  </span>
                )}
                {member.kunjungan?.petugas && (
                  <span className="text-xs text-purple-200">
                    oleh <strong>{member.kunjungan.petugas}</strong>
                  </span>
                )}
              </div>
              {member.kunjungan?.catatan && (
                <div className="w-full text-xs text-purple-100 italic bg-purple-950/40 px-3 py-1.5 rounded border border-purple-400/20">
                  Catatan TPW: &ldquo;{member.kunjungan.catatan}&rdquo;
                </div>
              )}
            </div>
          </div>

          {/* Longitudinal Attendance Trend Chart (Nov 2024 - Jul 2026) */}
          <AttendanceTrendChart 
            monthlyData={member.monthly_attendance} 
            totalHadir2024={member.features.Total_Hadir_2024} 
            totalHadir2025={member.features.Total_Hadir_2025} 
          />

          {/* Predictive Classification Result (Dynamic Selected Model) */}
          <div className="bg-white border border-gray-200 rounded-xl p-6 shadow-sm">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-4 border-b border-gray-100 gap-2">
              <div>
                <h3 className="text-lg font-bold text-gray-900">Hasil Prediksi Risiko Keaktifan</h3>
                <p className="text-xs text-gray-500 mt-0.5">
                  Estimasi probabilitas jemaat mengalami penurunan keaktifan ibadah lebih dari 50% pada periode target.
                </p>
              </div>
              <div className="flex items-center gap-2 self-start sm:self-auto">
                <span className="text-[11px] font-semibold text-purple-700 bg-purple-50 border border-purple-200 px-2.5 py-1 rounded-md">
                  Model Acuan: {activeModelLabel}
                </span>
                <span className="text-xs text-gray-400">
                  Ambang Batas: <strong>{activePred.threshold}</strong>
                </span>
              </div>
            </div>

            <div className="py-5 flex flex-col md:flex-row md:items-center justify-between gap-6">
              <div className="flex items-baseline gap-4">
                <div className="text-4xl sm:text-5xl font-extrabold text-primary">
                  {activePred.class === 'Tidak Aktif' ? (
                    <span className="text-gray-400 font-medium">N/A</span>
                  ) : (
                    `${(activePred.probability * 100).toFixed(1)}%`
                  )}
                </div>
                <div>
                  <div className="text-sm font-semibold text-gray-800">
                    {activePred.class === 'Tidak Aktif'
                      ? 'Status: Tidak Aktif (Arsip)'
                      : 'Probabilitas Risiko Penurunan Keaktifan'}
                  </div>
                  <div className="text-xs text-gray-500 mt-0.5">
                    {activePred.class === 'Berisiko' &&
                      'Terindikasi memiliki probabilitas tinggi mengalami penurunan kehadiran ibadah lebih dari 50%.'}
                    {activePred.class === 'Aman' &&
                      'Pola presensi stabil dan konsisten. Risiko penurunan keaktifan tergolong rendah.'}
                    {activePred.class === 'Tidak Aktif' &&
                      'Tidak memiliki catatan kehadiran pada periode dasar (arsip tidak aktif atau jemaat baru / cold-start), sehingga tidak masuk prioritas penurunan keaktifan.'}
                  </div>
                </div>
              </div>

              <div className="flex items-center gap-3 bg-gray-50 px-4 py-3 rounded-lg border border-gray-200 self-start md:self-auto">
                <span className="text-xs font-medium text-gray-600">Status Prediksi:</span>
                <RiskBadge status={activePred.class} />
              </div>
            </div>

            <div className="pt-3 border-t border-gray-100 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs text-gray-500">
              <span>
                Model terpilih secara empiris berdasarkan F1-Score tertinggi
                {activeF1 != null ? ` (${activeF1.toFixed(4)})` : ''} dan evaluasi data uji.
              </span>
              <span className="text-[11px] text-gray-400">
                Kandidat {runnerModelLabel}: {runnerPred.class === 'Tidak Aktif' ? 'N/A' : `${(runnerPred.probability * 100).toFixed(1)}%`} ({runnerPred.class}) &bull; Rincian komparasi ada di menu Informasi Model
              </span>
            </div>
          </div>

          {/* Progressive Disclosure: Ingin Tahu Perhitungannya? */}
          <div className="bg-gradient-to-r from-purple-50 via-pink-50/30 to-white border border-purple-200 rounded-xl p-5 shadow-sm transition-all hover:border-primary/50">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div className="flex items-center gap-3.5">
                <div className="w-11 h-11 rounded-xl bg-primary text-white flex items-center justify-center shrink-0 shadow-sm">
                  <Sparkles size={22} />
                </div>
                <div>
                  <h4 className="text-base font-bold text-gray-900">
                    Penasaran Bagaimana Hasil Prediksi Ini Dihitung?
                  </h4>
                  <p className="text-xs text-gray-600 mt-0.5">
                    {isTechnicalOpen
                      ? 'Menampilkan lengkap 11 variabel input model (2 demografi + 9 historis/komisi/keluarga) dan transparansi faktor penentu SHAP.'
                      : 'Klik tombol di samping untuk membuka rincian 11 variabel input model dan kontribusi fitur prediksi.'}
                  </p>
                </div>
              </div>

              <button
                onClick={() => setIsTechnicalOpen(!isTechnicalOpen)}
                className="inline-flex items-center justify-center gap-2 px-5 py-2.5 bg-primary hover:bg-opacity-90 text-white font-semibold text-xs sm:text-sm rounded-lg shadow-sm hover:shadow transition-all shrink-0 self-start sm:self-auto"
              >
                <span>{isTechnicalOpen ? 'Tutup Rincian Teknis' : 'Mau Tahu Perhitungannya?'}</span>
                <ChevronDown
                  size={18}
                  className={`transition-transform duration-300 ${isTechnicalOpen ? 'rotate-180' : ''}`}
                />
              </button>
            </div>
          </div>

          {/* Collapsible Technical Section: 11 Input Features + SHAP Local */}
          {isTechnicalOpen && (
            <div className="space-y-6 pt-1">
              {/* All 11 Locked Model Input Variables */}
              <div className="bg-white p-6 rounded-xl border border-gray-200 shadow-sm">
                <div className="mb-4 pb-3 border-b border-gray-100 flex flex-col sm:flex-row sm:items-center justify-between gap-1">
                  <div>
                    <h3 className="text-lg font-bold text-gray-800">
                      11 Variabel Input Model (2 Demografi + 9 Kehadiran &amp; Keluarga)
                    </h3>
                    <p className="text-xs text-gray-500 mt-0.5">
                      Seluruh 11 atribut masukan terkunci yang diproses model prediktif ({metadata?.periods?.feature_period_label || '2024–2025'}).
                    </p>
                  </div>
                  <span className="text-[11px] text-gray-400 italic">
                    Arahkan kursor pada kartu untuk melihat penjelasan metrik
                  </span>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
                  <FeatureCard
                    title="1. Jenis Kelamin"
                    value={member.gender}
                    tooltip="Atribut demografi kategorikal (Gender: Pria / Wanita / Unknown) yang di-encode ke dalam model."
                  />
                  <FeatureCard
                    title="2. Wilayah Domisili"
                    value={member.wilayah === 'Unknown' ? 'Tidak Diketahui' : member.wilayah}
                    tooltip="Atribut demografi kategorikal (Wilayah Pelayanan 1–12, Luar Kota, atau Unknown)."
                  />
                  <FeatureCard
                    title="3. Hadir 2024"
                    value={member.features.Total_Hadir_2024 != null ? `${member.features.Total_Hadir_2024} dari 8` : null}
                    tooltip="Ibadah Minggu Reguler yang dihadiri pada periode awal (efektif 10 Nov - 31 Des 2024)."
                  />
                  <FeatureCard
                    title="4. Hadir 2025"
                    value={member.features.Total_Hadir_2025 != null ? `${member.features.Total_Hadir_2025} dari 52` : null}
                    tooltip="Ibadah Minggu Reguler yang dihadiri selama setahun penuh periode dasar (52 Minggu)."
                  />
                  <FeatureCard
                    title="5. Bulan Aktif '25"
                    value={member.features.Active_Months_2025}
                    tooltip="Jumlah bulan aktif di periode dasar (berapa banyak bulan berbeda di mana jemaat hadir minimal 1 kali)."
                  />
                  <FeatureCard
                    title="6. Variabilitas '25"
                    value={member.features.Variability_2025?.toFixed(2)}
                    tooltip="Tingkat ketidakkonsistenan kehadiran (standar deviasi kehadiran bulanan)."
                  />
                  <FeatureCard
                    title="7. Tren H2 vs H1"
                    value={member.features.Trend_H2_H1_2025}
                    tooltip="Selisih kehadiran Semester 2 (Jul-Des) dikurangi Semester 1 (Jan-Jun). Nilai negatif = tren menurun."
                  />
                  <FeatureCard
                    title="8. Rasio Hari Raya"
                    value={member.features.Rasio_Hari_Raya != null ? `${(member.features.Rasio_Hari_Raya * 100).toFixed(0)}%` : null}
                    tooltip="Proporsi kehadiran pada 9 momen kebaktian Hari Raya gerejawi. Klik untuk rincian."
                    onClick={() => setHolidayModalOpen(true)}
                  />
                  <FeatureCard
                    title="9. Hadir Komisi"
                    value={`${member.features.Total_Hadir_Komisi_2025 || 0} kali`}
                    tooltip="Total frekuensi kehadiran jemaat dalam kegiatan Komisi PW/Usindah (Total_Hadir_Komisi_2025)."
                  />
                  <FeatureCard
                    title="10. Anak Aktif '25"
                    value={member.features.Jumlah_Anak_Aktif_2025}
                    tooltip="Jumlah anak/remaja Sekolah Minggu tertaut via Fuzzy Matching Alamat (>90%)."
                  />
                  <FeatureCard
                    title="11. Anak Berhenti"
                    value={member.features.Anak_Berhenti === 1 ? 'Ya' : 'Tidak'}
                    tooltip="Indikator biner apakah anak yang aktif pada periode awal berhenti hadir pada periode dasar."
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
                        <ul className="space-y-1.5 mt-3 bg-gray-50 p-3 rounded-lg border border-gray-100 max-h-56 overflow-y-auto">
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

              {/* Local SHAP Feature Contribution Chart */}
              {shapData && (
                <div className="bg-white p-6 sm:p-8 rounded-xl border border-gray-200 shadow-sm">
                  <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center mb-6 gap-4">
                    <div className="max-w-2xl">
                      <h2 className="text-xl sm:text-2xl font-bold text-gray-900 mb-1">
                        Penjelasan Faktor Keputusan (SHAP)
                      </h2>
                      <p className="text-xs sm:text-sm text-gray-600 leading-relaxed">
                        Kontribusi masing-masing variabel terhadap probabilitas risiko jemaat ini. Fitur berwarna <strong className="text-[#D81B60]">magenta</strong> mendorong kenaikan risiko absen, sedangkan fitur berwarna <strong className="text-slate-600">abu-abu</strong> menahan jemaat tetap aktif.
                      </p>
                    </div>
                    
                    <div className="flex flex-wrap items-center gap-4 bg-gray-50 px-3.5 py-2 rounded-lg border border-gray-200 self-start sm:self-auto">
                      <div className="flex items-center gap-2">
                        <div className="w-3.5 h-3.5 rounded-sm bg-[#CBD5E1]"></div>
                        <span className="text-xs font-medium text-gray-700">Menahan Risiko (Aman)</span>
                      </div>
                      <div className="flex items-center gap-2">
                        <div className="w-3.5 h-3.5 rounded-sm bg-[#D81B60]"></div>
                        <span className="text-xs font-medium text-gray-700">Mendorong Risiko (Absen)</span>
                      </div>
                    </div>
                  </div>

                  <ShapChart shapData={shapData} activeModelKey={activeModelKey} />
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

const FeatureCard = ({ title, value, tooltip, onClick }) => (
  <div 
    className={`bg-white border border-gray-200 rounded-lg p-3.5 shadow-sm text-center relative group ${onClick ? 'cursor-pointer hover:border-primary hover:shadow-md transition-all' : ''}`} 
    title={tooltip}
    onClick={onClick}
  >
    <div className={`text-gray-500 text-[11px] font-bold uppercase tracking-wider mb-1 border-b border-dashed border-gray-300 inline-block pb-0.5 ${onClick ? 'cursor-pointer' : 'cursor-help'}`}>{title}</div>
    <div className="text-gray-900 text-lg font-bold mt-0.5">{value !== null && value !== undefined ? value : '?'}</div>
  </div>
);

const ShapChart = ({ shapData, activeModelKey = 'random_forest' }) => {
  const contributions =
    activeModelKey === 'xgboost' ? shapData.xgboost_shap : shapData.random_forest_shap;
  
  const mapped = shapData.features.map((feat, idx) => ({
    feature: feat,
    value: contributions[idx]
  }));

  // Sort by absolute magnitude descending
  mapped.sort((a, b) => Math.abs(b.value) - Math.abs(a.value));
  const maxAbsValue = Math.max(...mapped.map(d => Math.abs(d.value)), 0.01);

  const formatFeatureName = (name) => {
    let clean = name.replace(/^(numerical|categorical)__/, '');
    if (FEATURE_LABELS_ID[clean]) return FEATURE_LABELS_ID[clean];
    if (clean.startsWith('Gender_')) return `Jenis Kelamin: ${clean.split('_')[1]}`;
    if (clean.startsWith('Wilayah_')) {
      const w = clean.split('_')[1];
      return `Wilayah: ${w === 'LK' ? 'Luar Kota' : (w === 'Unknown' ? 'Tidak Diketahui' : w)}`;
    }
    return clean.replace(/_/g, ' ');
  };

  return (
    <div className="bg-[#FAFAFA] rounded-xl p-5 border border-gray-200 mt-2">
      {/* Table Header: Collision-free 2-zone layout */}
      <div className="flex items-center border-b border-gray-200 pb-3 mb-4 text-[11px] font-bold text-gray-500 uppercase tracking-wider">
        <div className="w-2/5 pr-4 text-gray-700">Variabel / Indikator</div>
        <div className="w-3/5 flex items-center justify-between">
          <div className="w-1/2 text-right pr-3 text-slate-600">
            ← Menahan Tetap Aktif
          </div>
          <div className="px-2 py-0.5 bg-gray-200 text-gray-700 rounded text-[10px] font-mono font-bold flex-shrink-0">
            0
          </div>
          <div className="w-1/2 text-left pl-3 text-[#D81B60]">
            Mendorong Risiko Absen →
          </div>
        </div>
      </div>

      {/* Rows */}
      <div className="space-y-2.5">
        {mapped.map((item, idx) => {
          const isPositive = item.value > 0;
          const barWidth = (Math.abs(item.value) / maxAbsValue) * 85;
          const formattedVal = (item.value > 0 ? '+' : '') + item.value.toFixed(3);
          const displayName = formatFeatureName(item.feature);
          
          return (
            <div key={idx} className="flex items-center text-xs">
              {/* Feature Name Column (40%) */}
              <div className="w-2/5 font-semibold text-gray-800 truncate pr-4" title={displayName}>
                {displayName}
              </div>
              
              {/* Chart Column (60%): 2 sub-halves split at center 0 */}
              <div className="w-3/5 flex items-center">
                {/* Lower Risk Area (Left half) */}
                <div className="w-1/2 flex justify-end items-center h-5 pr-2 border-r-2 border-gray-300">
                  {!isPositive && (
                    <>
                      <span className="text-[10px] font-mono font-medium text-slate-600 mr-2">{formattedVal}</span>
                      <div 
                        className="h-full bg-[#CBD5E1] rounded-l-sm" 
                        style={{ width: `${barWidth}%` }}
                      ></div>
                    </>
                  )}
                </div>
                
                {/* Higher Risk Area (Right half) */}
                <div className="w-1/2 flex justify-start items-center h-5 pl-2">
                  {isPositive && (
                    <>
                      <div 
                        className="h-full bg-[#D81B60] rounded-r-sm" 
                        style={{ width: `${barWidth}%` }}
                      ></div>
                      <span className="text-[10px] font-mono font-bold text-[#D81B60] ml-2">{formattedVal}</span>
                    </>
                  )}
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

export default MemberDetail;
