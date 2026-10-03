import React, { useState, useEffect } from 'react';
import Plot from 'react-plotly.js';
import { getMembers, getModels } from '../services/api';
import KpiCard from '../components/KpiCard';
import { Users, AlertTriangle, CheckCircle, Network } from 'lucide-react';
import { Link } from 'react-router-dom';

const Overview = () => {
  const [data, setData] = useState(null);
  const [modelsData, setModelsData] = useState(null);
  const [modelChoice, setModelChoice] = useState('Random Forest');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [result, modelsResult] = await Promise.all([
          getMembers(),
          getModels()
        ]);
        setData(result);
        setModelsData(modelsResult);
      } catch (error) {
        console.error("Error fetching data:", error);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  if (loading) return <div className="text-gray-500">Loading data...</div>;
  if (!data || !modelsData) return <div className="text-red-500">Failed to load data.</div>;

  const total = data.total;
  
  let amanCount = 0;
  let berisikoCount = 0;

  data.members.forEach(m => {
    const rClass = modelChoice === 'Random Forest' ? m.rf_class : m.xgb_class;
    if (rClass === 'Aman') amanCount++;
    if (rClass === 'Berisiko') berisikoCount++;
  });

  const riskPercentage = total > 0 ? ((berisikoCount / total) * 100).toFixed(0) : 0;
  const safePercentage = total > 0 ? ((amanCount / total) * 100).toFixed(0) : 0;

  const currentModelMetrics = modelChoice === 'Random Forest' ? modelsData.random_forest : modelsData.xgboost;

  return (
    <div className="max-w-6xl mx-auto font-sans">
      <div className="flex justify-between items-end mb-8">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Dashboard Overview</h1>
          <p className="text-gray-500 text-sm">System metrics and predictive analysis for congregational attendance patterns.</p>
        </div>
        <div className="flex flex-col items-end space-y-2">
          <div className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-1">Fokus Model Analisis</div>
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

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        <KpiCard 
          title="Total Members Analyzed" 
          value={total.toLocaleString()} 
          icon={<Users size={20} />} 
          badgeColor="default"
        />
        <KpiCard 
          title="Berisiko (At Risk)" 
          value={berisikoCount.toLocaleString()} 
          icon={<AlertTriangle size={20} />} 
          badgeText={`${riskPercentage}%`}
          badgeColor="red"
        />
        <KpiCard 
          title="Tidak Berisiko (Stable)" 
          value={amanCount.toLocaleString()} 
          icon={<CheckCircle size={20} />} 
          badgeText={`${safePercentage}%`}
          badgeColor="green"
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
                  values: [berisikoCount, amanCount],
                  labels: [`Berisiko`, `Tidak Berisiko`],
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
                    colors: ['#D32F2F', '#10B981'],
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
              <span className="text-gray-600">Accuracy</span>
              <span className="font-bold text-gray-900">{currentModelMetrics.accuracy.toFixed(3)}</span>
            </div>
            <div className="flex justify-between items-center text-[15px] border-b border-gray-100 pb-3">
              <span className="text-gray-600">Precision <span className="text-xs text-gray-400 font-normal ml-1">(Berisiko)</span></span>
              <span className="font-bold text-gray-900">{currentModelMetrics.precision.toFixed(3)}</span>
            </div>
            <div className="flex justify-between items-center text-[15px] border-b border-gray-100 pb-3">
              <span className="text-gray-600">Recall <span className="text-xs text-gray-400 font-normal ml-1">(Berisiko)</span></span>
              <span className="font-bold text-primary">{currentModelMetrics.recall.toFixed(3)}</span>
            </div>
            <div className="flex justify-between items-center text-[15px] border-b border-gray-100 pb-3">
              <span className="text-gray-600">F1-Score</span>
              <span className="font-bold text-primary">{currentModelMetrics.f1_score.toFixed(3)}</span>
            </div>
            <div className="flex justify-between items-center text-[15px] pb-3">
              <span className="text-gray-600">ROC AUC</span>
              <span className="font-bold text-gray-900">{currentModelMetrics.roc_auc.toFixed(3)}</span>
            </div>
          </div>

          <Link to="/models" className="w-full py-3 px-4 bg-[#CD2179] text-white rounded-xl text-sm font-bold hover:bg-[#B01A66] hover:shadow-md transition-all text-center shadow-sm">
            View Detailed Evaluation
          </Link>
        </div>
      </div>
    </div>
    </div>
  );
};

export default Overview;
