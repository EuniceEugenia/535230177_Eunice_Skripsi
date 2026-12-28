/**
 * sheetSync.js
 * ------------
 * Modul utilitas sinkronisasi Google Sheets TPW di sisi peramban (client-side).
 * Menggunakan Google Visualization API (gviz/tq) yang mendukung CORS publik,
 * sehingga peramban dapat langsung mengambil dan mengurai CSV secara instan (200 ms)
 * tanpa terhalang isolasi lingkungan server/sandbox.
 */

/**
 * Mengekstrak Spreadsheet ID dan GID dari berbagai format URL Google Sheets.
 */
export const extractSheetParams = (rawUrl) => {
  if (!rawUrl || typeof rawUrl !== 'string') return null;
  const trimmed = rawUrl.trim();
  const match = trimmed.match(/\/spreadsheets\/d\/([a-zA-Z0-9-_]+)/);
  if (!match) return null;

  const sheetId = match[1];
  const gidMatch = trimmed.match(/[#&?]gid=([0-9]+)/);
  const gid = gidMatch ? gidMatch[1] : '0';

  return { sheetId, gid };
};

/**
 * Mengambil teks CSV Google Sheets langsung dari peramban menggunakan Google Visualization API.
 */
export const fetchGoogleSheetsDirect = async (rawUrl) => {
  const params = extractSheetParams(rawUrl);
  if (!params) {
    return { success: false, error: 'Format URL Google Sheets tidak valid.' };
  }

  const { sheetId, gid } = params;
  const gvizUrl = `https://docs.google.com/spreadsheets/d/${sheetId}/gviz/tq?tqx=out:csv&gid=${gid}&_t=${Date.now()}`;

  try {
    const response = await fetch(gvizUrl, {
      method: 'GET',
      headers: {
        'Accept': 'text/csv,text/plain,*/*'
      },
      cache: 'no-store'
    });

    if (!response.ok) {
      if (response.status === 401 || response.status === 403) {
        return {
          success: false,
          error: 'Akses Google Sheets dibatasi. Pastikan hak akses di Google Drive disetel: "Siapa saja yang memiliki link dapat melihat/mengedit".'
        };
      }
      return {
        success: false,
        error: `Gagal mengunduh data Google Sheets (HTTP ${response.status}).`
      };
    }

    const text = await response.text();

    // Deteksi jika Google mengembalikan halaman login HTML
    if (!text || text.trim().startsWith('<!DOCTYPE') || text.trim().startsWith('<html')) {
      return {
        success: false,
        error: 'Tautan Google Sheets masih memerlukan login akun. Di Google Drive, klik Bagikan (Share) lalu ubah ke "Siapa saja yang memiliki link".'
      };
    }

    return { success: true, csvText: text };
  } catch (err) {
    console.warn('Client-side Google Sheets direct fetch warning:', err);
    return {
      success: false,
      error: 'Tidak dapat menghubungi Google Sheets dari peramban. Periksa koneksi internet Anda.'
    };
  }
};

/**
 * Pengurai baris CSV yang andal (menangani koma di dalam tanda petik ganda).
 */
const parseCsvRow = (rowStr) => {
  const result = [];
  let cur = '';
  let inQuote = false;

  for (let i = 0; i < rowStr.length; i++) {
    const c = rowStr[i];
    if (c === '"') {
      if (inQuote && rowStr[i + 1] === '"') {
        cur += '"';
        i++;
      } else {
        inQuote = !inQuote;
      }
    } else if (c === ',' && !inQuote) {
      result.push(cur.trim());
      cur = '';
    } else {
      cur += c;
    }
  }
  result.push(cur.trim());
  return result;
};

/**
 * Mengurai teks CSV kunjungan TPW menjadi peta objek jemaat (visits map).
 */
export const parseVisitsCsv = (csvText) => {
  if (!csvText || typeof csvText !== 'string') {
    return { success: false, visits: {}, total_recorded: 0, total_visited: 0 };
  }

  const lines = csvText.split(/\r?\n/).filter((l) => l.trim().length > 0);
  if (lines.length < 2) {
    return { success: false, visits: {}, total_recorded: 0, total_visited: 0 };
  }

  // Bersihkan baris header dari tanda petik, spasi, dan newline
  const rawHeaders = parseCsvRow(lines[0]);
  const headers = rawHeaders.map((h) =>
    h
      .toLowerCase()
      .replace(/[\r\n]+/g, '')
      .replace(/[^a-z0-9]/g, '_')
  );

  // Cari indeks kolom secara fleksibel dan pintar
  const nomorIdx = headers.findIndex(
    (h) => h === 'nomor' || h.endsWith('_nomor') || h === 'id' || h === 'nomor_jemaat'
  );

  const statusIdx = headers.findIndex(
    (h) => (h.includes('status') && !h.includes('prioritas')) || h.includes('kunjungan')
  );

  const tglIdx = headers.findIndex(
    (h) => h.includes('tanggal') || h.includes('tgl') || h.includes('date')
  );

  const petugasIdx = headers.findIndex(
    (h) => h.includes('petugas') || h.includes('tpw') || h.includes('oleh')
  );

  const catatanIdx = headers.findIndex(
    (h) => h.includes('catatan') || h.includes('note') || h.includes('pastoral')
  );

  const alamatIdx = headers.findIndex(
    (h) => h.includes('alamat') || h.includes('domisili') || h.includes('address')
  );

  if (nomorIdx === -1) {
    return {
      success: false,
      error: 'Kolom "Nomor" jemaat tidak ditemukan pada lembar spreadsheet.',
      visits: {},
      total_recorded: 0,
      total_visited: 0
    };
  }

  const visits = {};
  let totalVisited = 0;

  for (let i = 1; i < lines.length; i++) {
    const cols = parseCsvRow(lines[i]);
    if (cols.length <= nomorIdx) continue;

    let nomor = cols[nomorIdx];
    if (!nomor || nomor.toLowerCase() === 'nan') continue;
    if (nomor.endsWith('.0')) nomor = nomor.slice(0, -2);

    // Evaluasi status kunjungan
    const statusRaw = statusIdx !== -1 && cols[statusIdx] ? cols[statusIdx].toLowerCase() : '';
    const isVisited =
      statusRaw.includes('sudah') ||
      statusRaw === 'ya' ||
      statusRaw === 'yes' ||
      statusRaw === 'done' ||
      statusRaw === 'selesai' ||
      statusRaw === '1' ||
      statusRaw === 'true';

    const tgl =
      tglIdx !== -1 && cols[tglIdx] && cols[tglIdx].toLowerCase() !== 'nan'
        ? cols[tglIdx]
        : null;

    const petugas =
      petugasIdx !== -1 && cols[petugasIdx] && cols[petugasIdx].toLowerCase() !== 'nan'
        ? cols[petugasIdx]
        : null;

    const catatan =
      catatanIdx !== -1 && cols[catatanIdx] && cols[catatanIdx].toLowerCase() !== 'nan'
        ? cols[catatanIdx]
        : null;

    const alamat =
      alamatIdx !== -1 && cols[alamatIdx] && cols[alamatIdx].toLowerCase() !== 'nan'
        ? cols[alamatIdx]
        : null;

    if (isVisited) {
      totalVisited++;
    }

    visits[nomor] = {
      visited: isVisited,
      status_label: isVisited ? 'Sudah Dikunjungi' : 'Belum Dikunjungi',
      tanggal: tgl,
      petugas: petugas,
      catatan: catatan,
      alamat: alamat
    };
  }

  return {
    success: true,
    visits,
    total_recorded: Object.keys(visits).length,
    total_visited: totalVisited
  };
};

