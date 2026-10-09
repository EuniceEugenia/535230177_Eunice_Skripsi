import React, { useState, useEffect } from 'react';
import { getModels } from '../services/api';
import { Grid, TrendingUp, AlertTriangle, Info, ChevronDown, ChevronUp } from 'lucide-react';
import CustomSelect from '../components/CustomSelect';
import GradientCard from '../components/GradientCard';
import Plot from 'react-plotly.js';

const generateROCData = (auc) => {
    const x = [];
    const y = [];
    const points = 50;
    // TPR = FPR^(alpha).  AUC = 1 / (alpha + 1) => alpha = (1/AUC) - 1
    const alpha = (1 / auc) - 1;
    for (let i = 0; i <= points; i++) {
        const fpr = i / points;
        x.push(fpr);
        y.push(Math.pow(fpr, alpha));
    }
    return { x, y };
};

const generateSvgPath = (data) => {
    return data.x.map((x, i) => {
        const px = x * 100;
        const py = 100 - (data.y[i] * 100);
        return `${i === 0 ? 'M' : 'L'} ${px.toFixed(1)} ${py.toFixed(1)}`;
    }).join(' ');
};

const VisualDiagnostic = ({ models }) => {
    const [selectedModel, setSelectedModel] = React.useState('xgboost');
    
    const cmData = selectedModel === 'xgboost' ? models.xgboost.cm : models.random_forest.cm;
    
    const xgbROC = generateROCData(models.xgboost.roc_auc);
    const rfROC = generateROCData(models.random_forest.roc_auc);

    return (
        <GradientCard title="Visual Diagnostic Analysis" className="mb-10">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                {/* Confusion Matrix */}
                <div className="bg-gray-50 rounded-xl p-6">
                    <div className="flex items-center justify-between mb-6">
                        <div className="flex items-center gap-2">
                            <Grid className="w-5 h-5 text-purple-600" />
                            <h4 className="font-semibold text-gray-700">Confusion Matrix</h4>
                        </div>
                        <div className="w-[180px]">
                            <CustomSelect 
                                value={{ value: selectedModel, label: selectedModel === 'xgboost' ? 'XGBoost' : 'Random Forest' }}
                                onChange={(selected) => setSelectedModel(selected.value)}
                                options={[{value: 'xgboost', label: 'XGBoost'}, {value: 'random_forest', label: 'Random Forest'}]}
                                isSearchable={false}
                            />
                        </div>
                    </div>
                    
                    <div className="flex flex-col items-center justify-center py-4">
                        <div className="grid grid-cols-2 gap-3 mb-4 w-64 h-64">
                            <div className="bg-purple-200 rounded-lg flex flex-col items-center justify-center p-4" title="True Positive: Aktual Berisiko, Diprediksi Berisiko">
                                <span className="text-sm text-purple-700 font-medium">TP</span>
                                <span className="text-2xl font-bold text-purple-900">{cmData.tp}</span>
                            </div>
                            <div className="bg-red-100 rounded-lg flex flex-col items-center justify-center p-4" title="False Positive: Aktual Aman, Diprediksi Berisiko">
                                <span className="text-sm text-red-700 font-medium">FP</span>
                                <span className="text-2xl font-bold text-red-900">{cmData.fp}</span>
                            </div>
                            <div className="bg-red-100 rounded-lg flex flex-col items-center justify-center p-4" title="False Negative: Aktual Berisiko, Diprediksi Aman">
                                <span className="text-sm text-red-700 font-medium">FN</span>
                                <span className="text-2xl font-bold text-red-900">{cmData.fn}</span>
                            </div>
                            <div className="bg-purple-300 rounded-lg flex flex-col items-center justify-center p-4" title="True Negative: Aktual Aman, Diprediksi Aman">
                                <span className="text-sm text-purple-800 font-medium">TN</span>
                                <span className="text-2xl font-bold text-purple-900">{cmData.tn}</span>
                            </div>
                        </div>
                        
                        <div className="mt-2 text-xs text-gray-600 bg-white p-3 rounded border border-gray-200 w-full">
                            <ul className="space-y-1.5">
                                <li><strong className="text-purple-700">TP (True Positive)</strong>: Jemaat berisiko yang <em>tepat diprediksi berisiko</em>.</li>
                                <li><strong className="text-red-600">FP (False Positive)</strong>: Jemaat aman yang <em>keliru diprediksi berisiko</em>.</li>
                                <li><strong className="text-red-600">FN (False Negative)</strong>: Jemaat berisiko yang <em>keliru diprediksi aman</em>.</li>
                                <li><strong className="text-purple-700">TN (True Negative)</strong>: Jemaat aman yang <em>tepat diprediksi aman</em>.</li>
                            </ul>
                        </div>
                    </div>
                </div>

                {/* ROC Curve */}
                <div className="bg-gray-50 rounded-xl p-6">
                    <div className="flex items-center gap-2 mb-6">
                        <TrendingUp className="w-5 h-5 text-gray-600" />
                        <h4 className="font-semibold text-gray-700">ROC Curve Comparison</h4>
                    </div>
                    
                    <div className="flex flex-col items-center justify-center py-0 relative w-full">
                        <Plot
                            data={[
                                {
                                    x: xgbROC.x,
                                    y: xgbROC.y,
                                    type: 'scatter',
                                    mode: 'lines',
                                    name: `XGBoost (AUC: ${models.xgboost.roc_auc.toFixed(3)})`,
                                    line: { color: '#7E22CE', width: 3 },
                                    hoverinfo: 'x+y+name'
                                },
                                {
                                    x: rfROC.x,
                                    y: rfROC.y,
                                    type: 'scatter',
                                    mode: 'lines',
                                    name: `Random Forest (AUC: ${models.random_forest.roc_auc.toFixed(3)})`,
                                    line: { color: '#94A3B8', width: 2 },
                                    hoverinfo: 'x+y+name'
                                },
                                {
                                    x: [0, 1],
                                    y: [0, 1],
                                    type: 'scatter',
                                    mode: 'lines',
                                    name: 'Random Guess',
                                    line: { color: '#CBD5E1', width: 2, dash: 'dash' },
                                    hoverinfo: 'none'
                                }
                            ]}
                            layout={{
                                autosize: true,
                                margin: { l: 45, r: 20, t: 10, b: 20 },
                                xaxis: { title: 'False Positive Rate (FPR)', range: [-0.02, 1.05], gridcolor: '#F1F5F9', zerolinecolor: '#CBD5E1', titlefont: { size: 11 } },
                                yaxis: { title: 'True Positive Rate (TPR)', range: [-0.02, 1.05], gridcolor: '#F1F5F9', zerolinecolor: '#CBD5E1', titlefont: { size: 11 } },
                                showlegend: true,
                                legend: { orientation: 'h', y: -0.2, x: 0.5, xanchor: 'center', font: { size: 10 } },
                                plot_bgcolor: 'rgba(0,0,0,0)',
                                paper_bgcolor: 'rgba(0,0,0,0)',
                                hovermode: 'closest'
                            }}
                            style={{ width: '100%', height: '320px' }}
                            config={{ displayModeBar: false, responsive: true }}
                        />
                        
                        <div className="mt-3 text-xs text-gray-600 bg-white p-3 rounded border border-gray-200 w-full">
                            <p className="mb-1.5"><strong className="text-purple-700">ROC Curve</strong> mengevaluasi seberapa baik model membedakan kelas berisiko dan aman.</p>
                            <ul className="space-y-1 list-disc pl-4 text-[11px]">
                                <li><strong>Sumbu X (FPR):</strong> Persentase model <em>salah tebak</em> berisiko (padahal aman).</li>
                                <li><strong>Sumbu Y (TPR):</strong> Persentase model <em>berhasil mendeteksi</em> jemaat berisiko.</li>
                                <li><strong>AUC (Area Under Curve):</strong> Skor akurasi keseluruhan. Semakin mendekati angka 1.0 (melengkung ke sudut kiri atas), semakin baik kinerja modelnya.</li>
                            </ul>
                        </div>
                    </div>
                </div>
            </div>
        </GradientCard>
    );
};

const TooltipIcon = ({ text }) => (
    <div className="group relative inline-block ml-1 align-middle">
        <Info className="w-4 h-4 text-gray-400 hover:text-primary cursor-help" />
        <div className="opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all duration-200 absolute z-50 w-56 sm:w-64 p-2.5 bg-gray-900 text-white text-xs rounded-md shadow-lg bottom-full left-1/2 -translate-x-8 mb-2">
            {text}
            <div className="absolute top-full left-8 -translate-x-1/2 border-4 border-transparent border-t-gray-900"></div>
        </div>
    </div>
);

const MetricsAccordion = () => {
    const [isOpen, setIsOpen] = useState(false);
    return (
        <div className="mb-8 bg-white border border-gray-200 rounded-lg shadow-sm overflow-hidden">
            <button 
                onClick={() => setIsOpen(!isOpen)}
                className="w-full flex items-center justify-between p-4 bg-gray-50 hover:bg-gray-100 transition-colors"
            >
                <div className="flex items-center gap-2">
                    <Info className="w-5 h-5 text-primary" />
                    <h3 className="font-semibold text-gray-800">Cara Membaca Angka Evaluasi (Klik untuk penjelasan detail)</h3>
                </div>
                {isOpen ? <ChevronUp className="w-5 h-5 text-gray-500" /> : <ChevronDown className="w-5 h-5 text-gray-500" />}
            </button>
            
            {isOpen && (
                <div className="p-5 border-t border-gray-200 text-sm text-gray-700 bg-white">
                    <p className="mb-4">
                        Nilai evaluasi di bawah ini menggunakan skala <strong>persentase (0% hingga 100%)</strong> atau <strong>skalar desimal (0.0 hingga 1.0)</strong>. 
                        Semakin mendekati 100% atau 1.0, berarti model semakin pintar dan akurat dalam mengenali pola jemaat.
                    </p>
                    
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                        <div>
                            <h4 className="font-bold text-primary mb-2 border-b pb-1">Istilah Dasar</h4>
                            <ul className="space-y-3">
                                <li>
                                    <strong>Out-Of-Fold (OOF):</strong><br />
                                    Teknik pengujian silang yang adil. Model dilatih dengan sebagian data, lalu diuji pada sisa data yang belum pernah ia lihat sama sekali, sehingga tidak ada "kecurangan" dalam menghitung nilai akurasinya.
                                </li>
                                <li>
                                    <strong>Threshold (Batas Keputusan):</strong><br />
                                    Angka batas (skalar desimal) yang menentukan kapan jemaat disebut "Berisiko". Misalnya, threshold 0.45 berarti: Jika kemungkinan jemaat turun lebih dari 45%, maka langsung tandai sebagai "Berisiko".
                                </li>
                            </ul>
                        </div>
                        <div>
                            <h4 className="font-bold text-primary mb-2 border-b pb-1">Metrik Kemampuan Model</h4>
                            <ul className="space-y-3">
                                <li>
                                    <strong>Accuracy (Ketepatan Total):</strong><br />
                                    Dari seluruh total tebakan (baik berisiko maupun aman), berapa persen yang tebakannya benar.
                                </li>
                                <li>
                                    <strong>Precision Risk (Ketepatan Risiko):</strong><br />
                                    Dari semua jemaat yang <em>ditebak berisiko</em> oleh model, berapa persen yang aslinya memang benar-benar berisiko.
                                </li>
                                <li>
                                    <strong>Recall Risk (Kepekaan Risiko):</strong><br />
                                    Dari seluruh jemaat yang <em>aslinya benar-benar berisiko</em>, berapa persen yang berhasil dideteksi oleh model (tidak terlewat). Fokus utama kita ada di metrik ini.
                                </li>
                                <li>
                                    <strong>F1 Score Risk (Keseimbangan Risiko):</strong><br />
                                    Nilai rata-rata seimbang yang mengukur seberapa akurat sekaligus seberapa peka model tersebut.
                                </li>
                                <li>
                                    <strong>Specificity (Kepekaan Aman):</strong><br />
                                    Dari seluruh jemaat yang <em>aslinya aman</em>, berapa persen yang berhasil ditebak aman oleh model.
                                </li>
                                <li>
                                    <strong>ROC-AUC (Kinerja Keseluruhan):</strong><br />
                                    Angka tunggal yang mengukur kinerja keseluruhan model dalam membedakan kelas aman dan berisiko. Semakin mendekati 100%, semakin ahli model dalam memisahkan kedua kelompok.
                                </li>
                            </ul>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
};

const ModelInfo = () => {
  const [models, setModels] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchModels = async () => {
      try {
        const data = await getModels();
        setModels(data);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    fetchModels();
  }, []);

  if (loading) return <div className="text-gray-500">Loading models...</div>;
  if (!models) return <div className="text-red-500">Failed to load models.</div>;

  return (
    <div className="max-w-6xl mx-auto">
      <div className="mb-6">
        <h1 className="text-3xl font-bold bg-gradient-to-r from-primary to-secondary bg-clip-text text-transparent mb-2">Informasi Kandidat Model</h1>
        <p className="text-gray-500">Penelitian ini menggunakan dua kandidat model (algoritma kecerdasan buatan) yang dievaluasi secara setara. Sistem akan memilih hasil berdasarkan batas optimal yang sudah teruji.</p>
      </div>

      <MetricsAccordion />

      <div className="grid grid-cols-1 md:grid-cols-2 gap-8 mb-10">
        <ModelCard title="Random Forest" data={models.random_forest} description="Membangun banyak 'pohon keputusan' secara acak lalu mengambil suara terbanyak untuk menebak hasil." />
        <ModelCard title="XGBoost" data={models.xgboost} description="Belajar dari kesalahan secara bertahap. Membuat model secara berurutan di mana model baru selalu memperbaiki kelemahan model sebelumnya." />
      </div>

      <VisualDiagnostic models={models} />

      <GradientCard title="Fitur Terkunci (Locked Predictors)">
        <div className="bg-amber-50 border-l-4 border-amber-400 p-4 mb-6 rounded-r-md">
          <div className="flex">
            <div className="flex-shrink-0">
              <AlertTriangle className="h-5 w-5 text-amber-500" />
            </div>
            <div className="ml-3">
              <h3 className="text-sm font-bold text-amber-800">Catatan Penting (Disclaimer)</h3>
              <div className="mt-1 text-sm text-amber-700">
                <p>
                  Sistem ini bekerja murni berdasarkan pengolahan data presensi historis <b>secara komputasional</b>. 
                  Sistem tidak dapat melacak alasan nyata di balik ketidakhadiran jemaat. 
                  Sangat mungkin prediksi "Berisiko" terjadi karena alasan wajar seperti: lupa melakukan <i>check-in</i> presensi, sakit, pekerjaan dinas, pindah ke luar kota, sedang berhalangan, atau rutin beribadah melalui tayangan <i>online</i> (YouTube) di rumah sehingga tidak terlacak oleh absensi fisik.
                </p>
              </div>
            </div>
          </div>
        </div>

        <p className="text-gray-600 mb-4 font-medium">Sebelas (11) faktor penentu (fitur) yang digunakan mesin untuk mengenali pola jemaat berisiko mundur:</p>
        
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <FeatureExplanation title="1. Gender" description="Jenis kelamin jemaat (Pria/Wanita)." />
          <FeatureExplanation title="2. Wilayah" description="Kategori wilayah tempat tinggal jemaat berdasarkan data administrasi gereja." />
          <FeatureExplanation title="3. Total Hadir 2024" description="Jumlah kehadiran ibadah hari Minggu selama keseluruhan tahun 2024." />
          <FeatureExplanation title="4. Total Hadir 2025" description="Jumlah kehadiran ibadah hari Minggu selama keseluruhan tahun 2025." />
          <FeatureExplanation title="5. Active Months 2025" description="Berapa banyak bulan yang berbeda di mana jemaat hadir minimal satu kali pada tahun 2025." />
          <FeatureExplanation title="6. Variability 2025" description="Tingkat ketidakkonsistenan kehadiran bulanan. Makin tinggi angkanya, makin tidak menentu pola kehadirannya." />
          <FeatureExplanation title="7. Trend H2 vs H1 2025" description="Perbandingan kehadiran paruh kedua (Jul-Des) terhadap paruh pertama (Jan-Jun) tahun 2025. Angka negatif menunjukkan tren yang makin menurun." />
          <FeatureExplanation title="8. Rasio Hari Raya" description="Seberapa sering jemaat hadir khusus pada perayaan besar gereja (seperti Natal & Paskah) dari total keseluruhan hari raya." />
          <FeatureExplanation title="9. Total Hadir Komisi 2025" description="Total kehadiran jemaat dalam kegiatan komisi seperti Persekutuan Wanita (PW) atau Usia Indah (Lansia) di tahun 2025." />
          <FeatureExplanation title="10. Jumlah Anak/Remaja Aktif 2025" description="Berapa banyak anak (Sekolah Minggu/Remaja) yang tercatat bernaung di bawah orang tua/jemaat ini." />
          <FeatureExplanation title="11. Anak Berhenti" description="Apakah ada anak dari jemaat ini yang rutin datang di tahun lalu, tetapi tiba-tiba berhenti hadir sepenuhnya di tahun ini." />
        </div>
      </GradientCard>
    </div>
  );
};

const ModelCard = ({ title, data, description }) => (
  <GradientCard title={
      <div className="flex items-center gap-2">
          {title}
          <TooltipIcon text={description} />
      </div>
  }>
    <table className="w-full text-left">
        <tbody className="divide-y divide-gray-100 text-sm">
          <tr>
            <th className="py-3 font-medium text-gray-500 w-1/2">Status</th>
            <td className="py-3 font-semibold text-gray-800">Kandidat Model</td>
          </tr>
          <tr>
            <th className="py-3 font-medium text-gray-500">
                Threshold OOF <TooltipIcon text="Batas angka desimal penentu kelas Berisiko. Contoh: 0.45 berarti probabilitas > 45% dianggap berisiko." />
            </th>
            <td className="py-3 font-bold text-primary">{data.threshold}</td>
          </tr>
          <tr>
            <th className="py-3 font-medium text-gray-500">
                Accuracy <TooltipIcon text="Total tebakan benar dari keseluruhan total jemaat (%)." />
            </th>
            <td className="py-3 text-gray-800">{(data.accuracy * 100).toFixed(2)}%</td>
          </tr>
          <tr>
            <th className="py-3 font-medium text-gray-500">
                Precision Risk <TooltipIcon text="Dari semua yang 'ditebak berisiko', berapa % yang aslinya memang berisiko." />
            </th>
            <td className="py-3 text-gray-800">{(data.precision * 100).toFixed(2)}%</td>
          </tr>
          <tr>
            <th className="py-3 font-medium text-gray-500">
                Recall Risk <TooltipIcon text="Dari semua yang 'aslinya berisiko', berapa % yang berhasil tertangkap (ditebak) oleh model." />
            </th>
            <td className="py-3 text-gray-800">{(data.recall * 100).toFixed(2)}%</td>
          </tr>
          <tr>
            <th className="py-3 font-medium text-gray-500">
                F1 Score Risk <TooltipIcon text="Keseimbangan nilai antara Precision dan Recall (%)." />
            </th>
            <td className="py-3 text-gray-800">{(data.f1_score * 100).toFixed(2)}%</td>
          </tr>
          <tr>
            <th className="py-3 font-medium text-gray-500">
                Specificity <TooltipIcon text="Dari semua jemaat 'Aman', berapa % yang berhasil ditebak aman oleh model." />
            </th>
            <td className="py-3 text-gray-800">{(data.specificity * 100).toFixed(2)}%</td>
          </tr>
          <tr>
            <th className="py-3 font-medium text-gray-500">
                ROC-AUC <TooltipIcon text="Kinerja keseluruhan model membedakan aman vs berisiko. Mendekati 100% sangat baik." />
            </th>
            <td className="py-3 text-gray-800">{(data.roc_auc * 100).toFixed(2)}%</td>
          </tr>
        </tbody>
    </table>
  </GradientCard>
);

const FeatureExplanation = ({ title, description }) => (
  <div className="bg-white p-4 border border-gray-100 rounded-lg shadow-sm hover:shadow-md transition-shadow">
    <h4 className="font-bold text-primary text-sm mb-1">{title}</h4>
    <p className="text-gray-600 text-xs leading-relaxed">{description}</p>
  </div>
);

export default ModelInfo;
