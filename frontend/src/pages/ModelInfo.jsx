import React, { useState, useEffect } from 'react';
import { getModels } from '../services/api';
import { Grid, TrendingUp } from 'lucide-react';
import CustomSelect from '../components/CustomSelect';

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
        <div className="bg-white p-8 rounded-xl shadow-sm border border-gray-200 mb-10">
            <h3 className="text-xl font-bold text-gray-800 mb-6">Visual Diagnostic Analysis</h3>
            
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
                    
                    <div className="flex flex-col items-center justify-center py-4 relative">
                        <svg viewBox="-5 -5 110 110" className="w-full max-w-[280px] h-auto overflow-visible">
                            <line x1="0" y1="0" x2="0" y2="100" stroke="#CBD5E1" strokeWidth="2" />
                            <line x1="0" y1="100" x2="100" y2="100" stroke="#CBD5E1" strokeWidth="2" />
                            
                            <line x1="0" y1="100" x2="100" y2="0" stroke="#CBD5E1" strokeWidth="1" strokeDasharray="4" />
                            
                            <path d={generateSvgPath(rfROC)} fill="none" stroke="#94A3B8" strokeWidth="3" />
                            <path d={generateSvgPath(xgbROC)} fill="none" stroke="#7E22CE" strokeWidth="4" />
                        </svg>
                        
                        <div className="flex items-center justify-center gap-6 mt-6">
                            <div className="flex items-center gap-2">
                                <div className="w-3 h-3 bg-purple-700 rounded-sm"></div>
                                <span className="text-xs text-gray-600 font-medium">XGBoost (AUC: {models.xgboost.roc_auc.toFixed(3)})</span>
                            </div>
                            <div className="flex items-center gap-2">
                                <div className="w-3 h-3 bg-slate-400 rounded-sm"></div>
                                <span className="text-xs text-gray-600 font-medium">Random Forest (AUC: {models.random_forest.roc_auc.toFixed(3)})</span>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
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
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-primary mb-2">Informasi Kandidat Model</h1>
        <p className="text-gray-500">Penelitian ini menggunakan dua kandidat model yang dievaluasi secara setara. Keputusan klasifikasi didasarkan pada threshold optimal yang diseleksi dari validasi Out-Of-Fold (OOF).</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-8 mb-10">
        <ModelCard title="Random Forest" data={models.random_forest} />
        <ModelCard title="XGBoost" data={models.xgboost} />
      </div>

      <VisualDiagnostic models={models} />

      <div className="bg-white p-8 rounded-xl shadow-sm border border-gray-200">
        <h3 className="text-xl font-bold text-gray-800 mb-4">Fitur Terkunci (Locked Predictors)</h3>
        <p className="text-gray-600 mb-4">Tujuh (7) fitur yang digunakan dalam modeling berdasarkan audit pipeline final:</p>
        <ol className="list-decimal list-inside space-y-2 text-gray-700 font-medium">
          <li>Gender</li>
          <li>Wilayah</li>
          <li>Total_Hadir_2024</li>
          <li>Total_Hadir_2025</li>
          <li>Active_Months_2025</li>
          <li>Variability_2025</li>
          <li>Trend_H2_H1_2025</li>
        </ol>
      </div>
    </div>
  );
};

const ModelCard = ({ title, data }) => (
  <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
    <div className="bg-primary px-6 py-4 border-b border-gray-200">
      <h2 className="text-xl font-bold text-white">{title}</h2>
    </div>
    <div className="p-6">
      <table className="w-full text-left">
        <tbody className="divide-y divide-gray-100">
          <tr>
            <th className="py-3 font-medium text-gray-500 w-1/2">Status</th>
            <td className="py-3 font-semibold text-gray-800">Kandidat Model</td>
          </tr>
          <tr>
            <th className="py-3 font-medium text-gray-500">Threshold OOF</th>
            <td className="py-3 font-bold text-primary">{data.threshold}</td>
          </tr>
          <tr>
            <th className="py-3 font-medium text-gray-500">Accuracy</th>
            <td className="py-3 text-gray-800">{(data.accuracy * 100).toFixed(2)}%</td>
          </tr>
          <tr>
            <th className="py-3 font-medium text-gray-500">Precision Risk</th>
            <td className="py-3 text-gray-800">{(data.precision * 100).toFixed(2)}%</td>
          </tr>
          <tr>
            <th className="py-3 font-medium text-gray-500">Recall Risk</th>
            <td className="py-3 text-gray-800">{(data.recall * 100).toFixed(2)}%</td>
          </tr>
          <tr>
            <th className="py-3 font-medium text-gray-500">F1 Score Risk</th>
            <td className="py-3 text-gray-800">{(data.f1_score * 100).toFixed(2)}%</td>
          </tr>
          <tr>
            <th className="py-3 font-medium text-gray-500">Specificity</th>
            <td className="py-3 text-gray-800">{(data.specificity * 100).toFixed(2)}%</td>
          </tr>
          <tr>
            <th className="py-3 font-medium text-gray-500">ROC-AUC</th>
            <td className="py-3 text-gray-800">{(data.roc_auc * 100).toFixed(2)}%</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
);

export default ModelInfo;
