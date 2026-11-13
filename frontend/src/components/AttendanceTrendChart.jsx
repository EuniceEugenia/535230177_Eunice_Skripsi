import React from 'react';
import Plot from 'react-plotly.js';
import { Calendar, TrendingDown, TrendingUp, AlertTriangle, CheckCircle, Info } from 'lucide-react';

const SUNDAYS_PER_MONTH = {
  '2024-11': 3, // 10, 17, 24 Nov (terhitung efektif sejak 10 Nov)
  '2024-12': 5, // 1, 8, 15, 22, 29 Des
  '2025-01': 4,
  '2025-02': 4,
  '2025-03': 5,
  '2025-04': 4,
  '2025-05': 4,
  '2025-06': 5,
  '2025-07': 4,
  '2025-08': 5,
  '2025-09': 4,
  '2025-10': 4,
  '2025-11': 5,
  '2025-12': 4,
  '2026-01': 4,
  '2026-02': 4,
  '2026-03': 5,
  '2026-04': 4,
  '2026-05': 5,
  '2026-06': 4,
  '2026-07': 3  // Cutoff 19 Juli 2026 = 3 Minggu (5, 12, 19 Jul)
};

const AttendanceTrendChart = ({ monthlyData, totalHadir2024, totalHadir2025 }) => {
  if (!monthlyData || !monthlyData.timeline || monthlyData.timeline.length === 0) {
    return (
      <div className="bg-white p-6 rounded-xl border border-gray-200 shadow-sm text-center text-gray-500">
        Data riwayat kehadiran bulanan tidak tersedia untuk jemaat ini.
      </div>
    );
  }

  const timeline = monthlyData.timeline;
  const xLabels = timeline.map(item => item.label);
  const yValues = timeline.map(item => item.count);
  const colors = timeline.map(item => item.period === 'fitur' ? '#7E22CE' : '#0284C7');

  const customHoverText = timeline.map(item => {
    const maxSundays = SUNDAYS_PER_MONTH[item.key] || 4;
    const periodLabel = item.period === 'fitur' ? 'Fitur Prediksi Model' : 'Observasi Riil (2026)';
    return `<b>${item.label}</b><br>` +
           `Kehadiran: <b>${item.count}</b> dari ${maxSundays} Minggu<br>` +
           `Periode: <i>${periodLabel}</i>`;
  });

  // Perhitungan evaluasi rata-rata mingguan
  const total2024 = totalHadir2024 != null ? totalHadir2024 : 0;
  const total2025 = totalHadir2025 != null ? totalHadir2025 : 0;
  const total2026 = monthlyData.total_observasi_2026 || 0;

  const avg2025 = total2025 / 52;
  const avg2026 = total2026 / 29;

  let dropRatio = null;
  let isSevereDrop = false;
  if (total2025 > 0) {
    dropRatio = (avg2026 / avg2025) * 100;
    isSevereDrop = avg2026 < 0.5 * avg2025;
  }

  return (
    <div className="bg-white p-6 rounded-xl border border-gray-200 shadow-sm">
      {/* Title & Description */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-gray-100 mb-6">
        <div>
          <h3 className="text-lg font-bold text-gray-900 flex items-center gap-2">
            <Calendar className="w-5 h-5 text-primary" />
            Tren Kehadiran Ibadah Minggu (Nov 2024 – Jul 2026)
          </h3>
          <p className="text-xs text-gray-500 mt-1">
            Visualisasi longitudinal 21 bulan yang memperlihatkan dinamika kehadiran jemaat pada periode fitur (2024–2025) dan periode observasi ground truth (2026).
          </p>
        </div>

        {/* Legend Pills */}
        <div className="flex items-center gap-3 self-start md:self-auto">
          <div className="flex items-center gap-1.5 text-xs font-medium text-gray-700 bg-purple-50 border border-purple-200 px-2.5 py-1 rounded-md">
            <span className="w-3 h-3 rounded-sm bg-[#7E22CE] inline-block"></span>
            <span>Fitur Prediksi (14 Bln)</span>
          </div>
          <div className="flex items-center gap-1.5 text-xs font-medium text-gray-700 bg-sky-50 border border-sky-200 px-2.5 py-1 rounded-md">
            <span className="w-3 h-3 rounded-sm bg-[#0284C7] inline-block"></span>
            <span>Observasi 2026 (7 Bln)</span>
          </div>
        </div>
      </div>

      {/* Summary KPI Badges */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-6">
        <div className="bg-gray-50 border border-gray-100 rounded-lg p-3 text-center">
          <div className="text-[10px] font-bold text-gray-500 uppercase tracking-wider">Hadir 2024</div>
          <div className="text-lg font-bold text-gray-800 mt-0.5">{total2024} <span className="text-xs font-normal text-gray-500">/ 8 Mgg</span></div>
          <div className="text-[10px] text-gray-400 mt-0.5">10 Nov – 31 Des</div>
        </div>

        <div className="bg-purple-50/50 border border-purple-100 rounded-lg p-3 text-center">
          <div className="text-[10px] font-bold text-purple-700 uppercase tracking-wider">Hadir 2025</div>
          <div className="text-lg font-bold text-purple-900 mt-0.5">{total2025} <span className="text-xs font-normal text-gray-500">/ 52 Mgg</span></div>
          <div className="text-[10px] text-purple-600 mt-0.5">Rata-rata: {avg2025.toFixed(2)}/mgg</div>
        </div>

        <div className="bg-sky-50/50 border border-sky-100 rounded-lg p-3 text-center">
          <div className="text-[10px] font-bold text-sky-700 uppercase tracking-wider">Hadir 2026</div>
          <div className="text-lg font-bold text-sky-900 mt-0.5">{total2026} <span className="text-xs font-normal text-gray-500">/ 29 Mgg</span></div>
          <div className="text-[10px] text-sky-600 mt-0.5">Rata-rata: {avg2026.toFixed(2)}/mgg</div>
        </div>

        <div className={`border rounded-lg p-3 text-center ${
          total2025 === 0 
            ? 'bg-gray-50 border-gray-200' 
            : isSevereDrop 
              ? 'bg-rose-50 border-rose-200' 
              : 'bg-emerald-50 border-emerald-200'
        }`}>
          <div className="text-[10px] font-bold uppercase tracking-wider text-gray-600">Perubahan Rata-rata</div>
          <div className={`text-lg font-bold mt-0.5 flex items-center justify-center gap-1 ${
            total2025 === 0 
              ? 'text-gray-500' 
              : isSevereDrop 
                ? 'text-rose-700' 
                : 'text-emerald-700'
          }`}>
            {total2025 === 0 ? (
              <span className="text-xs">Tidak Aktif di '25</span>
            ) : (
              <>
                {isSevereDrop ? <TrendingDown className="w-4 h-4" /> : <TrendingUp className="w-4 h-4" />}
                {dropRatio.toFixed(0)}%
              </>
            )}
          </div>
          <div className="text-[10px] mt-0.5 truncate">
            {total2025 === 0 ? (
              <span className="text-gray-400">Baseline 0</span>
            ) : isSevereDrop ? (
              <span className="text-rose-600 font-medium">Turun &gt;50% (Ground Truth)</span>
            ) : (
              <span className="text-emerald-600 font-medium">Stabil / Bertahan</span>
            )}
          </div>
        </div>
      </div>

      {/* Plotly Chart */}
      <div className="w-full">
        <Plot
          data={[
            {
              x: xLabels,
              y: yValues,
              type: 'bar',
              marker: {
                color: colors,
                opacity: 0.9,
                line: {
                  color: colors,
                  width: 1
                }
              },
              hoverinfo: 'text',
              hovertext: customHoverText,
              textposition: 'none',
            }
          ]}
          layout={{
            autosize: true,
            height: 330,
            margin: { l: 40, r: 20, t: 45, b: 65 },
            xaxis: {
              tickangle: -45,
              tickfont: { size: 10, color: '#4B5563' },
              showgrid: false,
            },
            yaxis: {
              title: {
                text: 'Kehadiran (Minggu)',
                font: { size: 11, color: '#4B5563' }
              },
              dtick: 1,
              range: [0, 5.8],
              gridcolor: '#F3F4F6'
            },
            shapes: [
              // Dashed divider between Des 2025 (idx 13) and Jan 2026 (idx 14)
              {
                type: 'line',
                x0: 13.5,
                x1: 13.5,
                y0: 0,
                y1: 5.2,
                line: {
                  color: '#9333EA',
                  width: 2,
                  dash: 'dash'
                }
              }
            ],
            annotations: [
              {
                x: 6.5,
                y: 5.5,
                xref: 'x',
                yref: 'y',
                text: '<b>Periode Fitur Prediksi (2024–2025)</b>',
                showarrow: false,
                font: { size: 11, color: '#6B21A8' }
              },
              {
                x: 17,
                y: 5.5,
                xref: 'x',
                yref: 'y',
                text: '<b>Observasi Riil (2026)</b>',
                showarrow: false,
                font: { size: 11, color: '#0369A1' }
              }
            ],
            paper_bgcolor: 'transparent',
            plot_bgcolor: 'transparent'
          }}
          config={{
            responsive: true,
            displayModeBar: false
          }}
          style={{ width: '100%' }}
        />
      </div>

      {/* Explanatory Footer */}
      <div className="mt-3 bg-purple-50/40 rounded-lg p-3 border border-purple-100 flex items-start gap-2.5 text-xs text-gray-600">
        <Info className="w-4 h-4 text-purple-700 flex-shrink-0 mt-0.5" />
        <div>
          <span className="font-semibold text-gray-800">Catatan Metodologi:</span> Model prediktif (Random Forest) hanya mengamati data pada sisi kiri garis putus-putus (hingga 31 Desember 2025). Data 7 bulan di sisi kanan (2026 hingga 19 Juli 2026) digunakan semata-mata sebagai pembuktian observasi (<em>ground truth</em>) untuk menguji apakah jemaat benar-benar mengalami penurunan keaktifan lebih dari 50%.
        </div>
      </div>
    </div>
  );
};

export default AttendanceTrendChart;

