export const compareWilayah = (a, b) => {
  const numA = parseInt(a, 10);
  const numB = parseInt(b, 10);
  const isNumA = !isNaN(numA);
  const isNumB = !isNaN(numB);

  if (isNumA && isNumB) return numA - numB;
  if (a === 'Unknown' || a === 'Tidak Diketahui') return 1;
  if (b === 'Unknown' || b === 'Tidak Diketahui') return -1;
  if (isNumA && !isNumB) return -1;
  if (!isNumA && isNumB) return 1;
  return String(a).localeCompare(String(b));
};

export const getSortedWilayahOptions = (members = []) => {
  const uniqueWilayahs = Array.from(new Set(members.map(m => m.wilayah || 'Unknown'))).sort(compareWilayah);
  return [
    { value: '', label: 'Semua Wilayah' },
    ...uniqueWilayahs.map(w => ({ value: w, label: w === 'Unknown' ? 'Tidak Diketahui' : w }))
  ];
};

/**
 * Membandingkan dua jemaat berdasarkan field dan arah sorting dengan tie-breaker deterministik.
 *
 * @param {Object} params
 * @param {Object} params.a - Objek jemaat A
 * @param {Object} params.b - Objek jemaat B
 * @param {string} params.field - Kolom yang disortir ('urutan' | 'nomor' | 'wilayah' | 'probability' | 'status' | 'kunjungan')
 * @param {string} params.direction - Arah sorting ('asc' | 'desc')
 * @param {Map} params.rankMap - Peta peringkat global jemaat (nomor -> rank 1..935)
 * @param {Object} params.visitsMap - Peta status kunjungan (nomor -> { visited: boolean, ... })
 * @returns {number}
 */
export const compareMembers = ({
  a,
  b,
  field,
  direction = 'asc',
  rankMap,
  visitsMap,
  selectedModel = 'random_forest'
}) => {
  const dirFactor = direction === 'desc' ? -1 : 1;
  const clsKey = selectedModel === 'xgboost' ? 'xgb_class' : 'rf_class';
  const probKey = selectedModel === 'xgboost' ? 'xgb_probability' : 'rf_probability';

  // Tie-breaker sekunder deterministik: urutkan berdasarkan Peringkat Prioritas, lalu Nomor
  const tieBreak = () => {
    const rankA = a.ranking ?? rankMap?.get(a.nomor) ?? 99999;
    const rankB = b.ranking ?? rankMap?.get(b.nomor) ?? 99999;
    if (rankA !== rankB) return rankA - rankB;
    return parseInt(a.nomor, 10) - parseInt(b.nomor, 10);
  };

  switch (field) {
    case 'urutan': {
      const rA = a.ranking ?? rankMap?.get(a.nomor) ?? 99999;
      const rB = b.ranking ?? rankMap?.get(b.nomor) ?? 99999;
      if (rA !== rB) return (rA - rB) * dirFactor;
      return tieBreak();
    }

    case 'nomor': {
      const nA = parseInt(a.nomor, 10) || 0;
      const nB = parseInt(b.nomor, 10) || 0;
      if (nA !== nB) return (nA - nB) * dirFactor;
      return tieBreak();
    }

    case 'wilayah': {
      const cmp = compareWilayah(a.wilayah, b.wilayah);
      if (cmp !== 0) return cmp * dirFactor;
      return tieBreak();
    }

    case 'probability': {
      // Jemaat 'Tidak Aktif' tidak memiliki probabilitas (N/A) -> diletakkan di akhir secara deterministik
      const isInactiveA = a[clsKey] === 'Tidak Aktif';
      const isInactiveB = b[clsKey] === 'Tidak Aktif';
      if (isInactiveA && !isInactiveB) return 1;
      if (!isInactiveA && isInactiveB) return -1;
      if (isInactiveA && isInactiveB) return tieBreak();

      const pA = a[probKey] ?? -1;
      const pB = b[probKey] ?? -1;
      if (Math.abs(pA - pB) > 1e-6) {
        return (pA - pB) * dirFactor;
      }
      return tieBreak();
    }

    case 'status': {
      // Bobot kelas:
      // 'asc': Berisiko (1) di atas, Aman (2) di bawah, Tidak Aktif (3)
      // 'desc': Aman (1) di atas, Berisiko (2) di bawah, Tidak Aktif (3)
      const getStatusWeight = (cls, dir) => {
        if (dir === 'desc') {
          if (cls === 'Aman') return 1;
          if (cls === 'Berisiko') return 2;
          return 3;
        } else {
          if (cls === 'Berisiko') return 1;
          if (cls === 'Aman') return 2;
          return 3;
        }
      };

      const wA = getStatusWeight(a[clsKey], direction);
      const wB = getStatusWeight(b[clsKey], direction);
      if (wA !== wB) return wA - wB;
      return tieBreak();
    }

    case 'kunjungan': {
      // Status kunjungan TPW:
      // 'asc': Belum Dikunjungi (1) di atas, Sudah Dikunjungi (2) di bawah
      // 'desc': Sudah Dikunjungi (1) di atas, Belum Dikunjungi (2) di bawah
      const isVisitedA = visitsMap?.[a.nomor]?.visited ? 1 : 0;
      const isVisitedB = visitsMap?.[b.nomor]?.visited ? 1 : 0;

      const getVisitWeight = (isVisited, dir) => {
        if (dir === 'desc') {
          return isVisited ? 1 : 2;
        } else {
          return isVisited ? 2 : 1;
        }
      };

      const vA = getVisitWeight(isVisitedA, direction);
      const vB = getVisitWeight(isVisitedB, direction);
      if (vA !== vB) return vA - vB;
      return tieBreak();
    }

    default:
      return tieBreak();
  }
};
