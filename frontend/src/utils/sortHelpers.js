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

