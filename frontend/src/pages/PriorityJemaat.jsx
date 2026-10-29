import React, { useState, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { getMembers, getModels } from '../services/api';
import RiskBadge from '../components/RiskBadge';
import { ArrowRight } from 'lucide-react';
import CustomSelect from '../components/CustomSelect';
import { PriorityJemaatSkeleton } from '../components/skeleton';
import ExportButtons from '../components/ExportButtons';
import { exportPriorityCSV, exportPriorityXLSX } from '../utils/exportHelpers';

const PriorityJemaat = () => {
  const [data, setData] = useState(null);
  const [modelMetrics, setModelMetrics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [expandedRow, setExpandedRow] = useState(null);
  
  const [searchParams, setSearchParams] = useSearchParams();
  const navigate = useNavigate();

  const search = searchParams.get('search') || '';
  const wilayah = searchParams.get('wilayah') || '';
  const riskClass = searchParams.get('riskClass') || '';
  const modelChoice = searchParams.get('modelChoice') || 'Random Forest';
  const currentPage = parseInt(searchParams.get('page')) || 1;
  const activeTab = searchParams.get('tab') || 'target';
  const itemsPerPage = 10;

  const updateFilters = (key, value) => {
    const newParams = new URLSearchParams(searchParams);
    if (value) {
      newParams.set(key, value);
    } else {
      newParams.delete(key);
    }
    // Reset to page 1 on filter change
    if (key !== 'page') {
      newParams.set('page', 1);
    }
    setSearchParams(newParams);
  };

  const handleTabChange = (tab) => {
    const newParams = new URLSearchParams(searchParams);
    newParams.set('tab', tab);
    newParams.delete('riskClass');
    newParams.set('page', 1);
    setSearchParams(newParams);
  };

  useEffect(() => {
    const fetchData = async () => {
      setLoading(true);
      try {
        const [membersResult, modelsResult] = await Promise.all([
          getMembers(),
          getModels().catch(() => null)
        ]);
        setData(membersResult);
        if (modelsResult) {
          setModelMetrics(modelsResult);
        }

        // Restore scroll position after data is loaded
        setTimeout(() => {
          const savedScroll = sessionStorage.getItem('priorityScroll');
          if (savedScroll) {
            const main = document.getElementById('main-scroll-container');
            if (main) main.scrollTop = parseInt(savedScroll, 10);
          }
        }, 100);
      } catch (error) {
        console.error(error);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  useEffect(() => {
    const handleScroll = (e) => {
      sessionStorage.setItem('priorityScroll', e.target.scrollTop);
    };
    const main = document.getElementById('main-scroll-container');
    if (main) main.addEventListener('scroll', handleScroll);
    return () => {
      if (main) main.removeEventListener('scroll', handleScroll);
    };
  }, []);

  if (loading) return <PriorityJemaatSkeleton />;
  if (!data) return <div className="text-red-500">Failed to load data.</div>;

  // Calculate global sorted data to assign absolute rank
  const activeMembers = data.members.filter(m => {
    const cls = modelChoice === 'Random Forest' ? m.rf_class : m.xgb_class;
    return cls !== 'Tidak Aktif';
  });
  
  const inactiveMembers = data.members.filter(m => {
    const cls = modelChoice === 'Random Forest' ? m.rf_class : m.xgb_class;
    return cls === 'Tidak Aktif';
  });

  const baseMembers = activeTab === 'target' ? activeMembers : inactiveMembers;

  const globalSorted = [...baseMembers].sort((a, b) => {
    if (activeTab === 'target') {
      const aProb = modelChoice === 'Random Forest' ? a.rf_probability : a.xgb_probability;
      const bProb = modelChoice === 'Random Forest' ? b.rf_probability : b.xgb_probability;
      return bProb - aProb;
    } else {
      return parseInt(a.nomor) - parseInt(b.nomor);
    }
  });
  
  // Assign rank to a map for O(1) lookup
  const rankMap = new Map();
  globalSorted.forEach((m, idx) => {
    rankMap.set(m.nomor, idx + 1);
  });

  let filtered = [...globalSorted]; // use the sorted array as base

  if (search) {
    filtered = filtered.filter(m => m.nomor.includes(search));
  }
  if (wilayah) {
    filtered = filtered.filter(m => m.wilayah === wilayah);
  }
  if (riskClass) {
    filtered = filtered.filter(m => {
      return modelChoice === 'Random Forest' ? m.rf_class === riskClass : m.xgb_class === riskClass;
    });
  }

  const uniqueWilayahs = Array.from(new Set(data.members.map(m => m.wilayah))).sort((a, b) => {
    const numA = parseInt(a);
    const numB = parseInt(b);
    const isNumA = !isNaN(numA);
    const isNumB = !isNaN(numB);

    if (isNumA && isNumB) return numA - numB;
    if (a === 'Unknown') return 1;
    if (b === 'Unknown') return -1;
    if (isNumA && !isNumB) return -1;
    if (!isNumA && isNumB) return 1;
    return a.localeCompare(b);
  });

  // Pagination calculations
  const totalItems = filtered.length;
  const totalPages = Math.ceil(totalItems / itemsPerPage) || 1;
  const startIndex = (currentPage - 1) * itemsPerPage;
  const currentData = filtered.slice(startIndex, startIndex + itemsPerPage);

  const renderPagination = () => {
    if (totalPages <= 1) return null;

    const pages = [];
    const maxVisible = 3;
    let startPage = Math.max(1, currentPage - 1);
    let endPage = Math.min(totalPages, startPage + maxVisible - 1);
    
    if (endPage - startPage < maxVisible - 1) {
      startPage = Math.max(1, endPage - maxVisible + 1);
    }

    for (let i = startPage; i <= endPage; i++) {
      pages.push(i);
    }

    return (
      <div className="flex items-center justify-end space-x-2 p-4 border-t border-gray-100 bg-gray-50/50">
        <button 
          disabled={currentPage === 1}
          onClick={() => updateFilters('page', Math.max(1, currentPage - 1))}
          className="px-3 py-1.5 border border-gray-200 text-sm font-medium rounded-md text-gray-500 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed bg-white"
        >
          Previous
        </button>
        
        {startPage > 1 && (
          <>
            <button onClick={() => updateFilters('page', 1)} className="w-8 h-8 flex items-center justify-center border border-gray-200 text-sm font-medium rounded-md text-gray-600 hover:bg-gray-50 bg-white">1</button>
            {startPage > 2 && <span className="text-gray-400 px-1">...</span>}
          </>
        )}

        {pages.map(p => (
          <button 
            key={p} 
            onClick={() => updateFilters('page', p)}
            className={`w-8 h-8 flex items-center justify-center border text-sm font-medium rounded-md transition-colors ${currentPage === p ? 'bg-primary border-primary text-white' : 'border-gray-200 text-gray-600 hover:bg-gray-50 bg-white'}`}
          >
            {p}
          </button>
        ))}

        {endPage < totalPages && (
          <>
            {endPage < totalPages - 1 && <span className="text-gray-400 px-1">...</span>}
            <button onClick={() => updateFilters('page', totalPages)} className="w-8 h-8 flex items-center justify-center border border-gray-200 text-sm font-medium rounded-md text-gray-600 hover:bg-gray-50 bg-white">{totalPages}</button>
          </>
        )}

        <button 
          disabled={currentPage === totalPages}
          onClick={() => updateFilters('page', Math.min(totalPages, currentPage + 1))}
          className="px-3 py-1.5 border border-gray-200 text-sm font-medium rounded-md text-gray-700 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed bg-white"
        >
          Next
        </button>
      </div>
    );
  };



  const wilayahOptions = [
    { value: '', label: 'Semua Wilayah' },
    ...uniqueWilayahs.map(w => ({ value: w, label: w }))
  ];

  const riskOptions = [
    { value: '', label: 'Semua Status' },
    { value: 'Aman', label: 'Aman' },
    { value: 'Berisiko', label: 'Berisiko' }
  ];

  const modelOptions = [
    { value: 'Random Forest', label: 'Random Forest' },
    { value: 'XGBoost', label: 'XGBoost' }
  ];

  const handleExportCSV = () => {
    exportPriorityCSV({
      activeTab,
      modelChoice,
      filtered,
      rankMap
    });
  };

  const handleExportXLSX = () => {
    exportPriorityXLSX({
      activeTab,
      modelChoice,
      filtered,
      rankMap,
      filters: { wilayah, riskClass, search },
      modelMetrics
    });
  };

  return (
    <div className="max-w-6xl mx-auto">
      <div className="bg-gradient-to-r from-primary to-secondary px-8 py-6 rounded-xl shadow-sm mb-6">
        <h1 className="text-3xl font-bold text-white mb-2">Priority Jemaat</h1>
        <p className="text-purple-200 text-lg">Daftar jemaat diurutkan berdasarkan probabilitas risiko dari tinggi ke rendah.</p>
      </div>

      <div className="flex space-x-2 border-b border-gray-200 mb-6 overflow-x-auto no-scrollbar">
        <button
          onClick={() => handleTabChange('target')}
          className={`py-3 sm:py-4 px-4 sm:px-8 text-sm sm:text-base font-semibold border-b-2 transition-colors whitespace-nowrap ${activeTab === 'target' ? 'border-primary text-primary' : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'}`}
        >
          🔥 Target Follow-Up (Berisiko & Aman)
        </button>
        <button
          onClick={() => handleTabChange('arsip')}
          className={`py-3 sm:py-4 px-4 sm:px-8 text-sm sm:text-base font-semibold border-b-2 transition-colors whitespace-nowrap ${activeTab === 'arsip' ? 'border-primary text-primary' : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'}`}
        >
          🗃️ Arsip Jemaat (Tidak Aktif)
        </button>
      </div>

      <div className="bg-white p-4 sm:p-6 rounded-xl shadow-sm border border-gray-200 mb-6 flex flex-wrap gap-4 items-end">
        <div className="flex-1 md:max-w-[480px] min-w-[200px] w-full">
          <label className="block text-sm font-medium text-gray-700 mb-1">Search Nomor</label>
          <CustomSelect 
            options={baseMembers.map(m => m.nomor).sort((a, b) => parseInt(a) - parseInt(b)).map(nomor => ({ value: nomor, label: nomor }))}
            value={search ? { value: search, label: search } : null}
            onChange={(selectedOption) => updateFilters('search', selectedOption ? selectedOption.value : '')}
            isClearable={true}
            blurInputOnSelect={true}
            placeholder="Ketik Nomor Jemaat..."
          />
        </div>
        <div className="w-full sm:w-48 z-30">
          <label className="block text-sm font-medium text-gray-700 mb-1">Filter Wilayah</label>
          <CustomSelect
            options={wilayahOptions}
            value={wilayahOptions.find(o => o.value === wilayah) || wilayahOptions[0]}
            onChange={(selected) => updateFilters('wilayah', selected.value)}
            isSearchable={false}
          />
        </div>
        {activeTab === 'target' && (
          <div className="w-full sm:w-48 z-20">
            <label className="block text-sm font-medium text-gray-700 mb-1">Filter Risiko</label>
            <CustomSelect
              options={riskOptions}
              value={riskOptions.find(o => o.value === riskClass) || riskOptions[0]}
              onChange={(selected) => updateFilters('riskClass', selected.value)}
              isSearchable={false}
            />
          </div>
        )}
        <div className="w-full sm:w-48 z-10">
          <label className="block text-sm font-medium text-gray-700 mb-1">Berdasarkan Model</label>
          <CustomSelect
            options={modelOptions}
            value={modelOptions.find(o => o.value === modelChoice) || modelOptions[0]}
            onChange={(selected) => updateFilters('modelChoice', selected.value)}
            isSearchable={false}
          />
        </div>
      </div>

      {/* Toolbar Status Hasil Filter & Tombol Ekspor */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center mb-4 gap-3 px-1">
        <div className="text-sm text-gray-600 font-medium">
          Menampilkan <span className="text-gray-900 font-bold">{filtered.length}</span> jemaat sesuai filter aktif
        </div>
        <ExportButtons
          onExportCSV={handleExportCSV}
          onExportXLSX={handleExportXLSX}
          disabled={filtered.length === 0}
          showCSV={true}
          showXLSX={true}
          csvTitle="Ekspor seluruh hasil filter saat ini ke CSV"
          xlsxTitle="Ekspor seluruh hasil filter saat ini ke Excel (XLSX) beserta sheet informasi metadata"
        />
      </div>

      <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead className="bg-gradient-to-r from-primary to-secondary text-white">
              <tr>
                <th className="px-6 py-4 font-semibold text-sm">Urutan</th>
                <th className="px-6 py-4 font-semibold text-sm">Nomor</th>
                <th className="px-6 py-4 font-semibold text-sm">Wilayah</th>
                {activeTab === 'target' && <th className="px-6 py-4 font-semibold text-sm">Probability Berisiko</th>}
                <th className="px-6 py-4 font-semibold text-sm">{activeTab === 'target' ? 'Prediksi Risiko' : 'Status'}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {currentData.map((m) => {
                const urutan = rankMap.get(m.nomor);
                const prob = modelChoice === 'Random Forest' ? m.rf_probability : m.xgb_probability;
                const status = modelChoice === 'Random Forest' ? m.rf_class : m.xgb_class;
                const isExpanded = expandedRow === m.nomor;

                return (
                  <React.Fragment key={m.nomor}>
                    <tr 
                      onClick={() => setExpandedRow(isExpanded ? null : m.nomor)}
                      className={`transition-colors cursor-pointer ${isExpanded ? 'bg-purple-50' : 'hover:bg-gray-50'}`}
                    >
                      <td className="px-6 py-4 text-sm font-medium text-gray-500">{urutan}</td>
                      <td className="px-6 py-4 text-sm font-medium text-gray-900">{m.nomor}</td>
                      <td className="px-6 py-4 text-sm text-gray-500">{m.wilayah}</td>
                      {activeTab === 'target' && (
                        <td className="px-6 py-4 text-sm font-bold text-gray-700">
                          {status === 'Tidak Aktif' ? <span className="text-gray-400 font-normal">N/A</span> : `${(prob * 100).toFixed(2)}%`}
                        </td>
                      )}
                      <td className="px-6 py-4 text-sm"><RiskBadge status={status} /></td>
                    </tr>
                    {isExpanded && (
                      <tr className="bg-gray-50 border-b border-gray-100">
                        <td colSpan={activeTab === 'target' ? "5" : "4"} className="px-6 py-4">
                          <div className="flex items-center justify-between bg-white p-4 rounded-lg border border-gray-200 shadow-sm">
                            <div className="text-sm text-gray-600">
                              Buka profil detail untuk melihat faktor penentu klasifikasi dan historis kehadiran jemaat <strong>{m.nomor}</strong>.
                            </div>
                            <button 
                              onClick={() => navigate(`/member?id=${m.nomor}&modelChoice=${encodeURIComponent(modelChoice)}`)}
                              className="inline-flex items-center space-x-2 px-4 py-2 bg-gradient-to-r from-primary to-secondary text-white hover:opacity-90 rounded-lg font-semibold shadow-sm transition-opacity text-sm"
                            >
                              <span>Lihat Detail Jemaat</span>
                              <ArrowRight size={16} />
                            </button>
                          </div>
                        </td>
                      </tr>
                    )}
                  </React.Fragment>
                );
              })}
              {currentData.length === 0 && (
                <tr>
                  <td colSpan={activeTab === 'target' ? 5 : 4} className="px-6 py-8 text-center text-gray-500">
                    Tidak ada data jemaat yang sesuai filter.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
        {renderPagination()}
      </div>
    </div>
  );
};

export default PriorityJemaat;
