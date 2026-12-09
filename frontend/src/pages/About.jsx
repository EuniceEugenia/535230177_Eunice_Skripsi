import React, { useState, useEffect } from 'react';
import { useOutletContext } from 'react-router-dom';
import { getModels, getMetadata } from '../services/api';
import { 
  GraduationCap, User, BookOpen, Building2, ShieldCheck, 
  Cpu, Sparkles, CheckCircle2, 
  Code2, Database, Layers, Eye, Download
} from 'lucide-react';

const About = () => {
  const { openPdfModal } = useOutletContext() || {};
  const [models, setModels] = useState(null);
  const [metadata, setMetadata] = useState(null);

  useEffect(() => {
    Promise.all([getModels().catch(() => null), getMetadata().catch(() => null)]).then(
      ([mData, metaData]) => {
        setModels(mData);
        setMetadata(metaData);
      }
    );
  }, []);

  const selectedKey = metadata?.selected_model || 'random_forest';
  const selectedLabel = selectedKey === 'xgboost' ? 'XGBoost' : 'Random Forest';
  const selectedF1 = models?.[selectedKey]?.f1_score;
  const periods = metadata?.periods || {};
  return (
    <div className="max-w-6xl mx-auto pb-12 font-sans space-y-8">
      {/* Header Banner */}
      <div className="bg-gradient-to-r from-primary via-purple-700 to-secondary px-8 py-8 rounded-2xl shadow-sm text-white">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div>
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-semibold bg-white/20 backdrop-blur-sm border border-white/20 mb-3">
              <GraduationCap size={15} />
              <span>Skripsi Tugas Akhir &bull; Teknik Informatika 2026/2027</span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight leading-snug">
              Prediksi Risiko Penurunan Keaktifan Jemaat Menggunakan Random Forest dan XGBoost pada Gereja Kristus Bogor
            </h1>
            <p className="text-purple-100 text-sm sm:text-base mt-2 max-w-2xl leading-relaxed">
              Perancangan sistem informasi dan dasbor prediktif berbasis algoritma Random Forest, XGBoost, dan Explainable AI (SHAP) untuk mendukung pelayanan pastoral jemaat.
            </p>
          </div>

          <div className="bg-white/10 backdrop-blur-md p-4 rounded-xl border border-white/20 text-center shrink-0 self-start md:self-auto">
            <span className="text-xs text-purple-200 block uppercase tracking-wider font-semibold">Tahun Akademik</span>
            <span className="text-2xl font-black text-white">2026/2027</span>
            <span className="text-[11px] text-purple-200 block mt-0.5">Universitas Tarumanagara</span>
          </div>
        </div>
      </div>

      {/* Grid: Profil Mahasiswa & Dosen Pembimbing */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Mahasiswa Pengembang */}
        <div className="bg-white rounded-2xl p-6 sm:p-7 border border-gray-200 shadow-sm flex flex-col justify-between relative overflow-hidden group hover:border-primary/40 transition-all">
          <div className="absolute top-0 right-0 w-32 h-32 bg-purple-100 rounded-bl-full opacity-40 pointer-events-none"></div>

          <div>
            <div className="flex items-center gap-4 mb-5">
              <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-primary to-secondary text-white font-extrabold text-2xl flex items-center justify-center shadow-md shadow-purple-500/20 shrink-0">
                EK
              </div>
              <div>
                <span className="text-[11px] font-bold uppercase tracking-wider text-purple-700 bg-purple-50 border border-purple-200 px-2.5 py-0.5 rounded-full inline-block mb-1">
                  Mahasiswa Pengembang
                </span>
                <h2 className="text-xl sm:text-2xl font-bold text-gray-900 leading-tight">
                  Eunice Eugenia Karta
                </h2>
                <p className="text-sm font-semibold text-primary">NPM: 535230177</p>
              </div>
            </div>

            <div className="space-y-2.5 text-sm text-gray-600 border-t border-gray-100 pt-4">
              <div className="flex justify-between py-1 border-b border-gray-50">
                <span className="text-gray-500">Program Studi:</span>
                <span className="font-semibold text-gray-800 text-right">Teknik Informatika</span>
              </div>
              <div className="flex justify-between py-1 border-b border-gray-50">
                <span className="text-gray-500">Fakultas:</span>
                <span className="font-semibold text-gray-800 text-right">Teknologi Informasi</span>
              </div>
              <div className="flex justify-between py-1">
                <span className="text-gray-500">Universitas:</span>
                <span className="font-semibold text-gray-800 text-right">Universitas Tarumanagara, Jakarta</span>
              </div>
            </div>
          </div>

          <div className="mt-6 pt-4 border-t border-gray-100 bg-purple-50/50 -mx-6 sm:-mx-7 -mb-6 sm:-mb-7 p-4 sm:px-7 rounded-b-2xl">
            <span className="text-xs font-semibold text-purple-900 flex items-center gap-1.5">
              <Sparkles size={14} className="text-primary" />
              Fokus Kajian: Data Science, Predictive Churn Modeling, & Web Development
            </span>
          </div>
        </div>

        {/* Dosen Pembimbing */}
        <div className="bg-white rounded-2xl p-6 sm:p-7 border border-gray-200 shadow-sm flex flex-col justify-between relative overflow-hidden group hover:border-emerald-500/40 transition-all">
          <div className="absolute top-0 right-0 w-32 h-32 bg-emerald-100 rounded-bl-full opacity-40 pointer-events-none"></div>

          <div>
            <div className="flex items-center gap-4 mb-5">
              <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-emerald-600 to-teal-700 text-white font-extrabold text-2xl flex items-center justify-center shadow-md shadow-emerald-500/20 shrink-0">
                LH
              </div>
              <div>
                <span className="text-[11px] font-bold uppercase tracking-wider text-emerald-800 bg-emerald-50 border border-emerald-200 px-2.5 py-0.5 rounded-full inline-block mb-1">
                  Dosen Pembimbing
                </span>
                <h2 className="text-xl sm:text-2xl font-bold text-gray-900 leading-tight">
                  Lely Hiryanto, ST., M.Sc., PhD.
                </h2>
                <p className="text-sm font-semibold text-emerald-700">Dosen Pembimbing Skripsi</p>
              </div>
            </div>

            <div className="space-y-2.5 text-sm text-gray-600 border-t border-gray-100 pt-4">
              <div className="flex justify-between py-1 border-b border-gray-50">
                <span className="text-gray-500">Program Studi:</span>
                <span className="font-semibold text-gray-800 text-right">Teknik Informatika</span>
              </div>
              <div className="flex justify-between py-1 border-b border-gray-50">
                <span className="text-gray-500">Institusi:</span>
                <span className="font-semibold text-gray-800 text-right">Fakultas Teknologi Informasi, UNTAR</span>
              </div>
              <div className="flex justify-between py-1">
                <span className="text-gray-500">Bimbingan:</span>
                <span className="font-semibold text-gray-800 text-right">Metodologi & Implementasi Perancangan</span>
              </div>
            </div>
          </div>

          <div className="mt-6 pt-4 border-t border-gray-100 bg-emerald-50/50 -mx-6 sm:-mx-7 -mb-6 sm:-mb-7 p-4 sm:px-7 rounded-b-2xl">
            <span className="text-xs font-semibold text-emerald-900 flex items-center gap-1.5">
              <CheckCircle2 size={14} className="text-emerald-700" />
              Membimbing perancangan arsitektur pemodelan prediktif dan pengujian sistem.
            </span>
          </div>
        </div>
      </div>

      {/* Mitra Organisasi & Legalisasi Surat Izin */}
      <div className="bg-white rounded-2xl p-6 sm:p-8 border border-gray-200 shadow-sm">
        <div className="flex items-center gap-3 mb-4">
          <div className="p-2.5 bg-blue-50 text-blue-700 rounded-xl border border-blue-100">
            <Building2 size={24} />
          </div>
          <div>
            <h3 className="text-xl font-bold text-gray-900">Mitra Organisasi & Legalisasi Penggunaan Data</h3>
            <p className="text-xs text-gray-500 mt-0.5">Perancangan sistem ini dilaksanakan atas izin resmi Majelis Jemaat.</p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 my-6">
          <div className="bg-gray-50 p-4 rounded-xl border border-gray-100">
            <span className="text-[11px] font-bold text-gray-500 uppercase block mb-1">Nama Organisasi Mitra</span>
            <h4 className="text-base font-bold text-gray-900">Gereja Kristus Bogor (GKB)</h4>
            <p className="text-xs text-gray-500 mt-1">Jalan Siliwangi No. 51, Bogor 16142</p>
          </div>

          <div className="bg-gray-50 p-4 rounded-xl border border-gray-100">
            <span className="text-[11px] font-bold text-gray-500 uppercase block mb-1">Pimpinan Majelis Jemaat</span>
            <div className="text-xs text-gray-800 space-y-1 font-medium mt-1">
              <div>&bull; <strong>Pdt. Andreas Pilipus</strong> (Ketua Umum)</div>
              <div>&bull; <strong>Pnt. Shirley Mihardja</strong> (Sekretaris Umum)</div>
            </div>
          </div>

          <div className="bg-gray-50 p-4 rounded-xl border border-gray-100">
            <span className="text-[11px] font-bold text-gray-500 uppercase block mb-1">Surat Persetujuan Izin</span>
            <div className="font-mono text-xs font-bold text-purple-800 bg-purple-50 px-2 py-1 rounded inline-block mt-1">
              No. 526/MGKB-09/2026
            </div>
            <p className="text-[11px] text-gray-500 mt-1">Tertanggal 22 September 2026</p>
          </div>
        </div>

        <div className="bg-purple-50/50 rounded-xl p-4 border border-purple-100 flex items-start gap-3 text-xs text-gray-600">
          <ShieldCheck size={18} className="text-primary shrink-0 mt-0.5" />
          <p className="leading-relaxed">
            <strong>Kepatuhan Etika & Privasi:</strong> Seluruh dataset jemaat yang digunakan telah dianonimkan (hanya menggunakan ID nomor tanpa menyertakan nama jemaat), data geospasial direpresentasikan dalam kategori kode wilayah, dan tidak ada informasi sensitif yang disebarluaskan di luar kebutuhan akademik perancangan ini.
          </p>
        </div>
      </div>

      {/* Profil Perancangan Sistem & Arsitektur Teknologi */}
      <div className="bg-white rounded-2xl p-6 sm:p-8 border border-gray-200 shadow-sm">
        <div className="flex items-center gap-3 mb-6">
          <div className="p-2.5 bg-purple-50 text-primary rounded-xl border border-purple-100">
            <Cpu size={24} />
          </div>
          <div>
            <h3 className="text-xl font-bold text-gray-900">Arsitektur Teknologi & Landasan Metodologi</h3>
            <p className="text-xs text-gray-500 mt-0.5">Teknologi modern yang menggerakkan sistem dasbor prediktif.</p>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="border border-gray-200 rounded-xl p-4 hover:border-primary/40 transition-colors">
            <div className="flex items-center gap-2 mb-2 text-primary font-bold text-sm">
              <Code2 size={18} />
              <span>Algoritma Prediktif</span>
            </div>
            <p className="text-xs text-gray-600 leading-relaxed">
              Python 3.10+, Scikit-Learn (Random Forest Classifier), XGBoost Classifier, dan TheFuzz (Fuzzy String Matching Levenshtein).
            </p>
          </div>

          <div className="border border-gray-200 rounded-xl p-4 hover:border-primary/40 transition-colors">
            <div className="flex items-center gap-2 mb-2 text-primary font-bold text-sm">
              <Sparkles size={18} />
              <span>Explainable AI (XAI)</span>
            </div>
            <p className="text-xs text-gray-600 leading-relaxed">
              SHAP (SHapley Additive exPlanations) TreeExplainer untuk interpretasi kontribusi fitur secara global dan lokal per individu jemaat.
            </p>
          </div>

          <div className="border border-gray-200 rounded-xl p-4 hover:border-primary/40 transition-colors">
            <div className="flex items-center gap-2 mb-2 text-primary font-bold text-sm">
              <Layers size={18} />
              <span>Backend & API</span>
            </div>
            <p className="text-xs text-gray-600 leading-relaxed">
              FastAPI berkinerja tinggi, Uvicorn ASGI server, Pydantic, Vercel Serverless Function, dan sistem cache data golden.
            </p>
          </div>

          <div className="border border-gray-200 rounded-xl p-4 hover:border-primary/40 transition-colors">
            <div className="flex items-center gap-2 mb-2 text-primary font-bold text-sm">
              <Database size={18} />
              <span>Frontend & Visualisasi</span>
            </div>
            <p className="text-xs text-gray-600 leading-relaxed">
              React 18, Vite, Tailwind CSS, Plotly.js, Lucide Icons, dan Vercel CDN deployment.
            </p>
          </div>
        </div>

        <div className="mt-6 pt-5 border-t border-gray-100 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 text-xs text-gray-500">
          <div>
            <strong>Pencegahan Data Leakage:</strong> Fitur prediktif ({periods.feature_period_label || '2024–2025'}) dipisahkan secara temporal dari target evaluasi ({periods.target_period_label || '2026'}).
          </div>
          <div className="text-purple-700 font-semibold bg-purple-50 px-3 py-1 rounded-md border border-purple-100">
            F1-Score Terpilih: {selectedF1 != null ? selectedF1.toFixed(4) : '-'} ({selectedLabel})
          </div>
        </div>
      </div>

      {/* Buku Panduan Pengguna (User Manual Book) */}
      <div className="bg-gradient-to-br from-purple-50 via-white to-pink-50 rounded-2xl p-6 sm:p-8 border border-purple-200 shadow-sm relative overflow-hidden">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="flex items-start gap-4">
            <div className="p-3 bg-primary text-white rounded-2xl shadow-md shadow-purple-500/20 shrink-0">
              <BookOpen size={28} />
            </div>
            <div>
              <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold bg-purple-100 text-purple-800 border border-purple-200 mb-2">
                <span>Dokumentasi Resmi Sistem &bull; Format A4</span>
              </div>
              <h3 className="text-xl sm:text-2xl font-bold text-gray-900 leading-tight">
                Buku Panduan Pengguna (User Manual Book)
              </h3>
              <p className="text-xs sm:text-sm text-gray-600 mt-1 max-w-2xl leading-relaxed">
                Panduan komprehensif 26 halaman berformat cetak A4 yang menguraikan alur masuk sistem, operasional setiap modul (termasuk simulasi prediksi 11 input dan pembaruan data/model), interpretasi Explainable AI (SHAP), dan tata kelola sinkronisasi Google Sheets TPW Pastoral Care.
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3 shrink-0">
            <button
              onClick={() => openPdfModal && openPdfModal()}
              className="inline-flex items-center gap-2 px-5 py-2.5 bg-primary hover:bg-purple-800 text-white rounded-xl text-xs sm:text-sm font-semibold transition-all shadow-md shadow-purple-600/20 active:scale-95"
            >
              <Eye size={16} />
              <span>Lihat Panduan (PDF)</span>
            </button>

            <a
              href="/docs/User_Manual_GKB_Attendance_Risk_Dashboard.pdf"
              download="User_Manual_GKB_Attendance_Risk_Dashboard.pdf"
              className="inline-flex items-center gap-2 px-5 py-2.5 bg-white hover:bg-gray-50 text-gray-800 border border-gray-300 rounded-xl text-xs sm:text-sm font-semibold transition-all shadow-sm active:scale-95"
            >
              <Download size={16} />
              <span>Unduh Panduan (.pdf)</span>
            </a>
          </div>
        </div>
      </div>
    </div>
  );
};

export default About;
