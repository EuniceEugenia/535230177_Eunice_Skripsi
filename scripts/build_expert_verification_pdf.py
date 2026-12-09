"""
build_expert_verification_pdf.py
--------------------------------
Generates a formal 1-page A4 monochrome (black-and-white) confirmation sheet:
    outputs/audit/Lembar_Konfirmasi_Kriteria_Label_GKB.pdf

Includes two clearly separated sections:
  A. Summary of the 11 historical input indicators (2024-2025) grouped into 4 non-technical themes
  B. Proposed operational criteria for the 3 status categories (Berisiko, Aman, Tidak Aktif)
plus a polite confirmation block and formal signature block for Gereja Kristus Bogor
(Pdt. Andreas Pilipus, M.Th.), directly suitable for inclusion as a Word Thesis Appendix.
"""

from __future__ import annotations

import base64
import os
import subprocess
import sys
import tempfile

import pymupdf

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
AUDIT_DIR = os.path.join(BASE_DIR, "outputs", "audit")
PDF_OUT_PATH = os.path.join(AUDIT_DIR, "Lembar_Konfirmasi_Kriteria_Label_GKB.pdf")
LOGO_PATH = os.path.join(
    BASE_DIR, "frontend", "public", "manual_assets", "branding", "gkb_logo_transparent.png"
)


def _to_base64(filepath: str) -> str:
    if not os.path.exists(filepath):
        return ""
    ext = os.path.splitext(filepath)[1].lower().replace(".", "")
    if ext == "jpg":
        ext = "jpeg"
    with open(filepath, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("utf-8")
    return f"data:image/{ext};base64,{b64}"


def _build_html(logo_b64: str) -> str:
    logo_img = (
        f'<img src="{logo_b64}" alt="Logo GKB" '
        'style="height:11.5mm; width:auto; object-fit:contain; filter:grayscale(100%) contrast(1.3);" />'
        if logo_b64
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8" />
<title>Lembar Konfirmasi Usulan Indikator &amp; Kriteria Status Keaktifan Jemaat — Gereja Kristus Bogor</title>
<style>
@page {{
  size: 210mm 297mm;
  margin: 0;
}}
* {{
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}}
body {{
  font-family: "Times New Roman", Georgia, serif;
  color: #000000;
  background: #ffffff;
  font-size: 8.6pt;
  line-height: 1.32;
  -webkit-print-color-adjust: exact;
  print-color-adjust: exact;
}}
.page {{
  width: 210mm;
  height: 297mm;
  padding: 10.5mm 14.5mm 9mm 14.5mm;
  position: relative;
  overflow: hidden;
  background: #ffffff;
}}

/* Kop Resmi Hitam-Putih */
.kop {{
  display: flex;
  align-items: center;
  gap: 4.5mm;
  padding-bottom: 1.8mm;
  border-bottom: 1.8pt solid #000000;
  margin-bottom: 0.6mm;
}}
.kop-rule {{
  border-top: 0.6pt solid #000000;
  margin-bottom: 2.6mm;
}}
.kop-text {{
  flex: 1;
  text-align: center;
}}
.kop-title {{
  font-size: 10.7pt;
  font-weight: 700;
  letter-spacing: 0.02em;
  line-height: 1.22;
  text-transform: uppercase;
}}
.kop-sub {{
  font-size: 8.3pt;
  font-style: italic;
  color: #222222;
  margin-top: 0.45mm;
}}

/* Metadata Ringkas 2 Kolom */
table.meta {{
  width: 100%;
  border-collapse: collapse;
  margin-bottom: 2.4mm;
  font-size: 8.35pt;
  line-height: 1.26;
}}
table.meta td {{
  padding: 0.42mm 0;
  vertical-align: top;
}}
table.meta td.lbl {{
  width: 28mm;
  font-weight: 700;
}}
table.meta td.lbl2 {{
  width: 24mm;
  font-weight: 700;
  padding-left: 4mm;
}}
table.meta td.sep {{
  width: 3mm;
  text-align: center;
}}

/* Paragraf Pengantar */
.intro {{
  text-align: justify;
  font-size: 8.45pt;
  line-height: 1.3;
  margin-bottom: 2.5mm;
}}

/* Judul Bagian A / B */
.sec-heading {{
  font-size: 8.45pt;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.015em;
  border-bottom: 0.75pt solid #000000;
  padding-bottom: 0.6mm;
  margin-bottom: 1.7mm;
}}

/* Bagian A: Grid 2x2 Ringkasan 11 Faktor */
.factors-grid {{
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1.8mm;
  margin-bottom: 1.2mm;
}}
.factor-card {{
  border: 0.65pt solid #000000;
  padding: 1.45mm 2.15mm;
  font-size: 7.95pt;
  line-height: 1.27;
  text-align: justify;
}}
.factor-card-title {{
  font-weight: 700;
  font-size: 8.15pt;
  margin-bottom: 0.4mm;
  text-align: left;
}}
.factor-note {{
  font-size: 7.65pt;
  font-style: italic;
  color: #222222;
  margin-bottom: 2.6mm;
}}

/* Bagian B: Tabel Kriteria Formal Hitam-Putih */
table.criteria {{
  width: 100%;
  border-collapse: collapse;
  margin-bottom: 2.8mm;
  font-size: 7.95pt;
  line-height: 1.27;
}}
table.criteria th {{
  background: #f2f2f2;
  color: #000000;
  font-weight: 700;
  border: 0.8pt solid #000000;
  padding: 1.35mm 1.9mm;
  text-align: center;
  vertical-align: middle;
}}
table.criteria td {{
  border: 0.65pt solid #000000;
  padding: 1.4mm 1.9mm;
  vertical-align: top;
  text-align: justify;
}}
table.criteria td.cat {{
  text-align: left;
  font-weight: 700;
}}
.cat-sub {{
  font-weight: 400;
  font-size: 7.45pt;
  font-style: italic;
  color: #333333;
  display: block;
  margin-top: 0.3mm;
}}

/* Kotak Konfirmasi */
.confirm-box {{
  border: 0.8pt solid #000000;
  padding: 2mm 3.1mm 2.2mm 3.1mm;
  margin-bottom: 3.2mm;
}}
.confirm-title {{
  font-size: 8.45pt;
  font-weight: 700;
  text-transform: uppercase;
  margin-bottom: 1mm;
}}
.confirm-intro {{
  font-size: 8.2pt;
  text-align: justify;
  margin-bottom: 1.3mm;
}}
.opt-list {{
  display: flex;
  flex-direction: column;
  gap: 1.1mm;
  font-size: 8.2pt;
  line-height: 1.26;
  margin-bottom: 1.7mm;
}}
.opt-item {{
  display: flex;
  align-items: flex-start;
  gap: 1.85mm;
}}
.chk-box {{
  display: inline-block;
  width: 3.05mm;
  height: 3.05mm;
  border: 0.9pt solid #000000;
  flex-shrink: 0;
  margin-top: 0.45mm;
  background: #ffffff;
}}
.notes-label {{
  font-size: 8.05pt;
  font-weight: 700;
  margin-bottom: 0.3mm;
}}
.write-line {{
  border-bottom: 0.65pt dotted #000000;
  height: 4.8mm;
}}

/* Blok Tanda Tangan Dua Pihak */
.sig-grid {{
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14mm;
  margin-top: 1.2mm;
}}
.sig-col {{
  text-align: center;
  font-size: 8.55pt;
}}
.sig-date {{
  margin-bottom: 0.7mm;
}}
.sig-role-top {{
  line-height: 1.26;
}}
.sig-space {{
  height: 15mm;
}}
.sig-name {{
  font-weight: 700;
  text-decoration: underline;
}}
.sig-sub {{
  font-size: 7.95pt;
  color: #222222;
  margin-top: 0.35mm;
}}

/* Footer Halus */
.footer {{
  position: absolute;
  bottom: 6mm;
  left: 14.5mm;
  right: 14.5mm;
  border-top: 0.55pt solid #555555;
  padding-top: 1.2mm;
  font-size: 7.25pt;
  font-style: italic;
  color: #333333;
  text-align: center;
}}
</style>
</head>
<body>
<div class="page">

  <div class="kop">
    {logo_img}
    <div class="kop-text">
      <div class="kop-title">Lembar Konfirmasi Usulan Indikator &amp; Kriteria<br/>Penetapan Status Keaktifan Jemaat</div>
      <div class="kop-sub">Perancangan Sistem Prediksi Risiko Penurunan Keaktifan Jemaat — Gereja Kristus Bogor</div>
    </div>
  </div>
  <div class="kop-rule"></div>

  <table class="meta">
    <tr>
      <td class="lbl">Perancang / NPM</td>
      <td class="sep">:</td>
      <td>Eunice Eugenia Karta / 535230177</td>
      <td class="lbl2">Institusi</td>
      <td class="sep">:</td>
      <td>Teknik Informatika, FTI — Univ. Tarumanagara</td>
    </tr>
    <tr>
      <td class="lbl">Topik Skripsi</td>
      <td class="sep">:</td>
      <td colspan="4">Prediksi Risiko Penurunan Keaktifan Jemaat Menggunakan Random Forest dan XGBoost pada Gereja Kristus Bogor</td>
    </tr>
    <tr>
      <td class="lbl">Dasar Data</td>
      <td class="sep">:</td>
      <td colspan="4">Hasil wawancara pastoral &amp; rekap presensi anonim Gerejasoft GKB periode 2024–2026 (935 jemaat dewasa unik)</td>
    </tr>
  </table>

  <p class="intro">
    Karena data presensi asli Gerejasoft belum memuat kolom label status risiko secara eksplisit, sebagai tindak lanjut
    hasil diskusi dan wawancara sebelumnya bersama pihak Gereja Kristus Bogor, berikut disampaikan <strong>usulan
    indikator masukan serta rumusan kriteria operasional</strong> kategori keaktifan jemaat untuk dimohonkan konfirmasi
    kewajarannya sebagai <strong>alat bantu pendukung awal pelayanan pastoral</strong> (bukan penilaian kerajinan maupun keputusan mutlak):
  </p>

  <!-- BAGIAN A: 11 INDIKATOR MASUKAN -->
  <div class="sec-heading">A. Ringkasan 11 Indikator Historis yang Dianalisis Sistem (Data Periode 2024–2025)</div>
  <div class="factors-grid">
    <div class="factor-card">
      <div class="factor-card-title">1. Demografi &amp; Wilayah Pelayanan (2 Indikator)</div>
      Jenis kelamin (Pria/Wanita) dan rayon domisili (Wilayah 1–12 serta Luar Kota) untuk memetakan sebaran kebutuhan
      pendampingan per wilayah TPW.
    </div>
    <div class="factor-card">
      <div class="factor-card-title">2. Pola Kehadiran Ibadah Umum (5 Indikator)</div>
      Total hadir akhir 2024 (10 Nov–31 Des), total hadir 2025 (52 Minggu), jumlah bulan aktif (0–12), kestabilan
      bulanan, serta tren semester 2 vs semester 1 tahun 2025.
    </div>
    <div class="factor-card">
      <div class="factor-card-title">3. Ibadah Hari Raya &amp; Komisi (2 Indikator)</div>
      Rasio hadir pada 9 Hari Raya (Rabu Abu, Palma, Kamis Putih, Jumat Agung, Paskah, Kenaikan, Pentakosta, Natal,
      Malam Tahun Baru) dan frekuensi hadir Komisi (PW/Usindah) 2025.
    </div>
    <div class="factor-card">
      <div class="factor-card-title">4. Konteks Keluarga — Anak &amp; Remaja (2 Indikator)</div>
      Jumlah anak/remaja aktif pada Sekolah Minggu/Remaja 2025 (ditautkan berdasarkan kemiripan alamat) serta indikator
      apabila anak/remaja berhenti hadir dibanding 2024.
    </div>
  </div>
  <div class="factor-note">
    * Catatan: Data sesi ibadah / jam check-in tidak digunakan sebagai indikator karena bergantung pada preferensi jadwal jemaat.
  </div>

  <!-- BAGIAN B: 3 KRITERIA PENETAPAN KATEGORI STATUS -->
  <div class="sec-heading">B. Usulan Kriteria Penetapan Kategori Status Keaktifan (Periode Evaluasi 2026)</div>
  <table class="criteria">
    <thead>
      <tr>
        <th style="width:18%;">Kategori Status</th>
        <th style="width:37%;">Usulan Kriteria Operasional</th>
        <th style="width:45%;">Pertimbangan Pastoral &amp; Kesesuaian Data GKB</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td class="cat">
          Berisiko (Label = 1)
          <span class="cat-sub">Prioritas Perhatian TPW</span>
        </td>
        <td>
          Jemaat aktif pada tahun dasar (<em>Hadir 2025 &gt; 0</em>) yang rata-rata kehadiran mingguannya pada 2026
          menurun <strong>&gt; 50%</strong> dibanding 2025 (<em>Rata_2026 &lt; 0,5 &times; Rata_2025</em>),
          <strong>dan</strong> tidak tercatat hadir pada Komisi (PW/Usindah) 2026.
        </td>
        <td>
          Mengindikasikan penurunan keaktifan signifikan tanpa kompensasi persekutuan komisi sehingga perlu perhatian
          dini. Pada data GKB 2026, <strong>97,8%</strong> (178/182) jemaat kategori ini tercatat absen &ge; 8 minggu
          beruntun (~2 bulan), sejalan dengan acuan 2–3 bulan hasil diskusi pastoral.
        </td>
      </tr>
      <tr>
        <td class="cat">
          Aman (Label = 0)
          <span class="cat-sub">Keaktifan Terjaga</span>
        </td>
        <td>
          Rata-rata kehadiran mingguan 2026 terjaga (<strong>&ge; 50%</strong> dari rata-rata 2025), <strong>atau</strong>
          tetap tercatat aktif pada Komisi (PW/Usindah) 2026 meskipun kehadiran Ibadah Umum menurun.
        </td>
        <td>
          Pola kehadiran masih berada dalam fluktuasi wajar, atau jemaat (misalnya lansia/komisi wanita) tetap terhubung
          aktif dalam kehidupan bergereja melalui pelayanan komisi (<em>safety net</em>).
        </td>
      </tr>
      <tr>
        <td class="cat">
          Tidak Aktif
          <span class="cat-sub">Arsip &amp; Jemaat Baru</span>
        </td>
        <td>
          Tidak tercatat hadir pada Ibadah Umum sepanjang tahun dasar penuh (<em>Total Hadir 2025 = 0</em>).
        </td>
        <td>
          Dipisahkan dari prioritas deteksi dini agar arsip jemaat tidak aktif (&ge; 1 tahun) maupun jemaat baru yang
          belum memiliki riwayat tahun dasar tidak keliru dihitung mengalami penurunan &gt; 50%.
        </td>
      </tr>
    </tbody>
  </table>

  <!-- KOTAK KONFIRMASI -->
  <div class="confirm-box">
    <div class="confirm-title">Konfirmasi Pihak Gereja Kristus Bogor</div>
    <p class="confirm-intro">
      Berdasarkan tinjauan terhadap usulan indikator (Bagian A) dan rumusan kriteria penetapan kategori (Bagian B)
      di atas, dapat dikonfirmasi bahwa (mohon beri tanda centang &check; pada salah satu pilihan):
    </p>
    <div class="opt-list">
      <div class="opt-item">
        <span class="chk-box"></span>
        <span>Usulan indikator dan kriteria di atas dinilai <strong>masuk akal dan relevan</strong> dengan kondisi
        pelayanan Gereja Kristus Bogor, serta layak dijadikan acuan penentuan kategori pendukung dalam perancangan sistem ini.</span>
      </div>
      <div class="opt-item">
        <span class="chk-box"></span>
        <span>Usulan indikator dan kriteria dinilai <strong>relevan dengan catatan penyesuaian</strong> sebagaimana dituliskan di bawah ini.</span>
      </div>
      <div class="opt-item">
        <span class="chk-box"></span>
        <span>Usulan indikator dan kriteria <strong>memerlukan pembahasan kembali</strong> sebelum digunakan.</span>
      </div>
    </div>
    <div class="notes-label">Catatan / Masukan Tambahan (Opsional):</div>
    <div class="write-line"></div>
    <div class="write-line"></div>
  </div>

  <!-- BLOK TANDA TANGAN -->
  <div class="sig-grid">
    <div class="sig-col">
      <div class="sig-date">&nbsp;</div>
      <div class="sig-role-top">Diajukan oleh,<br/>Mahasiswa Perancang</div>
      <div class="sig-space"></div>
      <div class="sig-name">Eunice Eugenia Karta</div>
      <div class="sig-sub">NPM: 535230177 — Universitas Tarumanagara</div>
    </div>

    <div class="sig-col">
      <div class="sig-date">Bogor, ...................................... 2026</div>
      <div class="sig-role-top">Dikonfirmasi oleh,<br/>Ketua Umum Majelis Jemaat Gereja Kristus Bogor</div>
      <div class="sig-space"></div>
      <div class="sig-name">Pdt. Andreas Pilipus, M.Th.</div>
      <div class="sig-sub">Gereja Kristus Bogor</div>
    </div>
  </div>

  <div class="footer">
    Catatan Privasi &amp; Etika: Seluruh data dalam perancangan ini menggunakan ID anonim (tanpa nama lengkap jemaat) dan semata-mata berfungsi sebagai informasi pendukung pelayanan pastoral.
  </div>

</div>
</body>
</html>
"""


def main() -> None:
    os.makedirs(AUDIT_DIR, exist_ok=True)
    logo_b64 = _to_base64(LOGO_PATH)
    html_content = _build_html(logo_b64)

    puppeteer_entry = os.path.join(
        BASE_DIR, "frontend", "node_modules", "puppeteer", "lib", "puppeteer", "puppeteer.js"
    )
    if not os.path.exists(puppeteer_entry):
        raise FileNotFoundError(
            f"Puppeteer tidak ditemukan di {puppeteer_entry}. Pastikan 'npm install' sudah dijalankan di frontend/."
        )

    chrome_candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    chrome_exe = next((c for c in chrome_candidates if os.path.exists(c)), None)
    if chrome_exe is None:
        raise FileNotFoundError("Google Chrome tidak ditemukan pada jalur standar Windows.")

    with tempfile.TemporaryDirectory() as tmpdir:
        html_path = os.path.join(tmpdir, "gkb_confirmation.html")
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html_content)

        html_url = "file:///" + html_path.replace("\\", "/")
        pdf_dest = PDF_OUT_PATH.replace("\\", "/")
        pup_url = "file:///" + puppeteer_entry.replace("\\", "/")
        chrome_js = chrome_exe.replace("\\", "\\\\")

        js_path = os.path.join(tmpdir, "compile_pdf.mjs")
        js_code = f"""
import puppeteer from '{pup_url}';

async function generate() {{
  const browser = await puppeteer.launch({{
    executablePath: '{chrome_js}',
    headless: 'new',
    protocolTimeout: 60000,
    args: ['--no-sandbox', '--disable-setuid-sandbox']
  }});
  const page = await browser.newPage();
  await page.goto('{html_url}', {{ waitUntil: 'load', timeout: 60000 }});
  await page.pdf({{
    path: '{pdf_dest}',
    format: 'A4',
    printBackground: true,
    margin: {{ top: 0, bottom: 0, left: 0, right: 0 }}
  }});
  await browser.close();
}}
generate().catch((err) => {{
  console.error(err);
  process.exit(1);
}});
"""
        with open(js_path, "w", encoding="utf-8") as f:
            f.write(js_code)

        res = subprocess.run(["node", js_path], capture_output=True, text=True)
        if res.returncode != 0:
            print("Node/Puppeteer Error:\n", res.stderr, file=sys.stderr)
            sys.exit(res.returncode)

    doc = pymupdf.open(PDF_OUT_PATH)
    page_count = len(doc)
    doc.close()

    size_kb = os.path.getsize(PDF_OUT_PATH) / 1024.0
    print(f"[OK] Generated 1-page monochrome confirmation PDF: {PDF_OUT_PATH}")
    print(f"     Pages: {page_count} | Size: {size_kb:.1f} KB")
    if page_count != 1:
        raise RuntimeError(f"Expected exactly 1 A4 page, got {page_count} — adjust vertical spacing!")


if __name__ == "__main__":
    main()
