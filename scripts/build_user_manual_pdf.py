import base64
import os
import subprocess
import pymupdf

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DOCS_DIR = os.path.join(BASE_DIR, "src", "docs")
OUT_PDF_DIR = os.path.join(BASE_DIR, "frontend", "public", "docs")
os.makedirs(DOCS_DIR, exist_ok=True)
os.makedirs(OUT_PDF_DIR, exist_ok=True)

BRANDING_DIR = os.path.join(BASE_DIR, "frontend", "public", "manual_assets", "branding")
SCREENSHOTS_DIR = os.path.join(BASE_DIR, "frontend", "public", "manual_assets", "screenshots")

def to_base64(filepath):
    if not os.path.exists(filepath):
        print(f"Warning: File not found {filepath}")
        return ""
    ext = os.path.splitext(filepath)[1].lower().replace(".", "")
    if ext == "jpg":
        ext = "jpeg"
    with open(filepath, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("utf-8")
    return f"data:image/{ext};base64,{b64}"

print("Encoding assets to Base64...")
img_church = to_base64(os.path.join(BRANDING_DIR, "church_building.png"))
img_logo_transparent = to_base64(os.path.join(BRANDING_DIR, "gkb_logo_transparent.png"))
img_gradient = to_base64(os.path.join(BRANDING_DIR, "gradient_bg.png"))

# Screenshots
ss_01_login = to_base64(os.path.join(SCREENSHOTS_DIR, "01_login.png"))
ss_01_modal = to_base64(os.path.join(SCREENSHOTS_DIR, "01_login_modal.png"))
ss_02_overview = to_base64(os.path.join(SCREENSHOTS_DIR, "02_overview_top.png"))
ss_03_wilayah = to_base64(os.path.join(SCREENSHOTS_DIR, "03_overview_wilayah.png"))

# Two TPW States:
ss_tpw_initial = to_base64(os.path.join(SCREENSHOTS_DIR, "tpw_initial_state.jpg"))
ss_tpw_synced = to_base64(os.path.join(SCREENSHOTS_DIR, "tpw_synced_state.jpg"))

ss_04_row = to_base64(os.path.join(SCREENSHOTS_DIR, "04_priority_expanded_row.png"))
ss_05_metrics = to_base64(os.path.join(SCREENSHOTS_DIR, "05_member_detail_metrics.png"))
ss_06_shap = to_base64(os.path.join(SCREENSHOTS_DIR, "06_member_detail_shap.png"))
ss_07_ringkasan = to_base64(os.path.join(SCREENSHOTS_DIR, "07_model_ringkasan.png"))
ss_08_faktor = to_base64(os.path.join(SCREENSHOTS_DIR, "08_model_faktor_shap.png"))
ss_09_metrics = to_base64(os.path.join(SCREENSHOTS_DIR, "09_model_perbandingan_metrics.png"))
ss_09b_roc = to_base64(os.path.join(SCREENSHOTS_DIR, "09b_model_confusion_roc.png"))
ss_10_metodologi = to_base64(os.path.join(SCREENSHOTS_DIR, "10_model_metodologi_fitur.png"))
ss_10b_simulasi = to_base64(os.path.join(SCREENSHOTS_DIR, "10b_model_simulasi_prediksi.png"))
ss_11_about_top = to_base64(os.path.join(SCREENSHOTS_DIR, "11_about_page_top.png"))
ss_12_about_bot = to_base64(os.path.join(SCREENSHOTS_DIR, "12_about_page_bottom.png"))
ss_13_admin = to_base64(os.path.join(SCREENSHOTS_DIR, "13_admin_upload_retrain.png"))

print("Generating perfected HTML template...")

html_content = f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8">
<title>User Manual Book - GKB Attendance Risk Dashboard</title>
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&display=swap');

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
  font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  color: #1e293b;
  background: #ffffff;
  -webkit-font-smoothing: antialiased;
  -webkit-print-color-adjust: exact;
  print-color-adjust: exact;
}}

.page {{
  width: 210mm;
  height: 297mm;
  position: relative;
  page-break-after: always;
  break-after: page;
  overflow: hidden;
  background: #ffffff;
}}

/* Gradient Full-bleed Pages */
.page-gradient {{
  background: url('{img_gradient}') no-repeat center center;
  background-size: cover;
  color: #ffffff !important;
}}

.page-gradient h1, 
.page-gradient h2, 
.page-gradient h3, 
.page-gradient p, 
.page-gradient span, 
.page-gradient div, 
.page-gradient em, 
.page-gradient strong {{
  color: #ffffff !important;
}}

/* Header & Footer */
.page-header {{
  position: absolute;
  top: 15mm;
  left: 20mm;
  right: 20mm;
  display: flex;
  justify-content: space-between;
  align-items: center;
}}

.page-title {{
  font-size: 23pt;
  font-weight: 800;
  color: #0f172a;
  letter-spacing: -0.025em;
}}

.page-footer {{
  position: absolute;
  bottom: 12mm;
  left: 20mm;
  right: 20mm;
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 9.5pt;
  color: #94a3b8;
  font-weight: 600;
}}

.page-gradient .page-footer {{
  color: rgba(255, 255, 255, 0.75) !important;
}}

.page-number {{
  font-size: 13pt;
  font-weight: 700;
  color: #0f172a;
}}

.page-gradient .page-number {{
  color: #ffffff !important;
}}

.page-body {{
  position: absolute;
  top: 28mm;
  bottom: 22mm;
  left: 20mm;
  right: 20mm;
  display: flex;
  flex-direction: column;
}}

/* Typography */
p, li {{
  font-size: 10pt;
  line-height: 1.6;
  color: #334155;
}}

h3 {{
  font-size: 11.5pt;
  font-weight: 700;
  color: #0f172a;
  margin-bottom: 2mm;
}}

/* Callout Box */
.callout-box {{
  border-radius: 10px;
  padding: 3.5mm 4.5mm;
  margin-top: 3mm;
  font-size: 9.5pt;
  line-height: 1.5;
}}

.callout-warning {{
  background: #fffbeb;
  border: 1px solid #fef3c7;
  border-left: 4px solid #f59e0b;
  color: #92400e;
}}

.callout-purple {{
  background: #faf5ff;
  border: 1px solid #f3e8ff;
  border-left: 4px solid #9333ea;
  color: #581c87;
}}

.screenshot-frame {{
  border-radius: 10px;
  overflow: hidden;
  border: 1px solid #e2e8f0;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
  background: #ffffff;
}}

.screenshot-img {{
  width: 100%;
  height: auto;
  display: block;
}}

/* Purple-Magenta Gradient Number Badge (Perfect Circle) */
.badge-num {{
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  min-width: 22px;
  min-height: 22px;
  border-radius: 50%;
  background: linear-gradient(135deg, #6b21a8 0%, #9333ea 50%, #c026d3 100%);
  color: #ffffff;
  font-size: 9.5pt;
  font-weight: 800;
  box-shadow: 0 2px 6px rgba(107, 33, 168, 0.35);
  flex-shrink: 0;
  margin-top: 1px;
}}
</style>
</head>
<body>

<!-- HALAMAN 1: COVER -->
<div class="page" style="background: #fafaf9;">
  <div style="padding: 16mm 20mm 0 20mm; display: flex; justify-content: space-between; align-items: center;">
    <div>
      <div style="font-size: 40pt; font-weight: 300; color: #94a3b8; line-height: 1;">2026</div>
    </div>
    <div>
      <img src="{img_logo_transparent}" style="height: 16mm; width: auto; object-fit: contain;" alt="GKB Logo" />
    </div>
  </div>

  <div style="padding: 10mm 20mm 0 20mm;">
    <div style="border-left: 3.5mm solid #a855f7; padding-left: 6mm;">
      <h1 style="font-size: 44pt; font-weight: 800; color: #0f172a; line-height: 1.1; margin-bottom: 5mm;">
        User Manual<br>Book
      </h1>
      <p style="font-size: 15pt; font-weight: 600; color: #334155; line-height: 1.35; max-width: 145mm;">
        Sistem Peringatan Dini Penurunan Keaktifan Presensi Jemaat
      </p>
    </div>
  </div>

  <div style="position: absolute; bottom: 0; left: 0; right: 0; height: 142mm; overflow: hidden;">
    <img src="{img_church}" style="width: 100%; height: 100%; object-fit: cover; object-position: center 30%;" />
    <div style="position: absolute; bottom: 0; left: 0; right: 0; background: linear-gradient(to top, rgba(15, 23, 42, 0.92) 0%, rgba(15, 23, 42, 0.45) 60%, transparent 100%); padding: 14mm 20mm 12mm 20mm; text-align: center;">
      <div style="font-size: 15pt; font-weight: 800; color: #ffffff; letter-spacing: 0.02em;">Eunice Eugenia Karta</div>
      <div style="font-size: 11pt; font-weight: 600; color: #f1f5f9; margin-top: 1mm;">NPM: 535230177</div>
      <div style="font-size: 9.5pt; font-weight: 400; color: #cbd5e1; margin-top: 2.5mm;">Teknik Informatika &bull; Fakultas Teknologi Informasi &bull; Universitas Tarumanagara Jakarta</div>
    </div>
  </div>
</div>

<!-- HALAMAN 2: KATA PENGANTAR -->
<div class="page page-gradient">
  <div style="padding: 26mm 22mm 0 22mm; text-align: center;">
    <h2 style="font-size: 32pt; font-weight: 800; color: #ffffff !important; margin-bottom: 9mm; letter-spacing: -0.01em;">Kata Pengantar</h2>
    
    <div style="font-size: 10.5pt; line-height: 1.75; color: #ffffff !important; text-align: justify;">
      <p style="margin-bottom: 4mm; color: #ffffff !important;">
        Puji dan syukur penulis panjatkan kepada Tuhan Yesus Kristus atas berkat dan penyertaan-Nya sehingga Buku Panduan Pengguna (<em>User Manual Book</em>) GKB Attendance Risk Dashboard ini dapat diselesaikan dengan baik.
      </p>
      <p style="margin-bottom: 4mm; color: #ffffff !important;">
        Perancangan sistem ini hadir untuk membantu Majelis Jemaat, Badan Pengurus Komisi, dan Tim Pelayanan Wilayah Gereja Kristus Bogor (GKB) dalam memantau pola kehadiran serta mengidentifikasi risiko penurunan keaktifan jemaat melalui penerapan data science prediktif. Diharapkan sistem ini dapat mendukung proses tindak lanjut pastoral yang lebih terarah, objektif, dan proaktif dengan tetap mengedepankan kasih dan kepedulian terhadap jemaat.
      </p>
      <p style="margin-bottom: 4mm; color: #ffffff !important;">
        Penulis mengucapkan terima kasih yang sebesar-besarnya kepada seluruh pimpinan dan jemaat Gereja Kristus Bogor atas kepercayaan, izin penelitian resmi, serta data dan bantuan yang diberikan selama proses perancangan sistem. Terima kasih dan penghargaan yang tulus juga disampaikan kepada <strong>Ibu Lely Hiryanto, S.T., M.Sc., Ph.D.</strong>, selaku dosen pembimbing, yang telah dengan sabar memberikan arahan, koreksi, dan wawasan metodologi yang sangat berharga. Ucapan terima kasih juga ditujukan kepada keluarga, sahabat, dan rekan-rekan yang senantiasa mendoakan dan memberikan dukungan moral.
      </p>
      <p style="margin-bottom: 4mm; color: #ffffff !important;">
        Penulis menyadari bahwa buku panduan ini masih memiliki keterbatasan. Oleh karena itu, kritik dan saran yang membangun sangat diharapkan untuk penyempurnaan di masa mendatang. Akhir kata, kiranya sistem ini dapat memberikan manfaat nyata bagi pelayanan Gereja Kristus Bogor dan menjadi sarana yang membawa kebaikan bagi sesama.
      </p>
    </div>

    <div style="text-align: right; margin-top: 10mm; color: #ffffff !important; font-size: 10.5pt;">
      <div>Bogor, Desember 2026</div>
      <div style="font-weight: 800; margin-top: 2mm; font-size: 11.5pt; color: #ffffff !important;">Eunice Eugenia Karta</div>
    </div>
  </div>

  <div class="page-footer">
    <span>User Manual Book</span>
    <span class="page-number">2</span>
  </div>
</div>

<!-- HALAMAN 3: DAFTAR ISI DOKUMEN -->
<div class="page">
  <div class="page-header">
    <div style="font-size: 26pt; font-weight: 800; color: #0f172a; letter-spacing: -0.02em;">Daftar Isi Dokumen</div>
  </div>

  <div class="page-body" style="top: 36mm;">
    <div style="display: flex; flex-direction: column; gap: 7mm;">
      
      <div style="display: flex; align-items: baseline; border-bottom: 1px dashed #cbd5e1; padding-bottom: 3.5mm;">
        <span style="font-size: 32pt; font-weight: 300; color: #9333ea; width: 22mm;">01</span>
        <span style="font-size: 14pt; font-weight: 700; color: #0f172a; flex: 1;">Pendahuluan</span>
        <span style="font-size: 12pt; font-weight: 600; color: #64748b;">4</span>
      </div>

      <div style="display: flex; align-items: baseline; border-bottom: 1px dashed #cbd5e1; padding-bottom: 3.5mm;">
        <span style="font-size: 32pt; font-weight: 300; color: #9333ea; width: 22mm;">02</span>
        <span style="font-size: 14pt; font-weight: 700; color: #0f172a; flex: 1;">Panduan Masuk Sistem</span>
        <span style="font-size: 12pt; font-weight: 600; color: #64748b;">6</span>
      </div>

      <div style="display: flex; align-items: baseline; border-bottom: 1px dashed #cbd5e1; padding-bottom: 3.5mm;">
        <span style="font-size: 32pt; font-weight: 300; color: #9333ea; width: 22mm;">03</span>
        <span style="font-size: 14pt; font-weight: 700; color: #0f172a; flex: 1;">Panduan Operasional Per Halaman</span>
        <span style="font-size: 12pt; font-weight: 600; color: #64748b;">8</span>
      </div>

      <div style="display: flex; align-items: baseline; border-bottom: 1px dashed #cbd5e1; padding-bottom: 3.5mm;">
        <span style="font-size: 32pt; font-weight: 300; color: #9333ea; width: 22mm;">04</span>
        <span style="font-size: 14pt; font-weight: 700; color: #0f172a; flex: 1;">Informasi, Evaluasi, & Simulasi Model</span>
        <span style="font-size: 12pt; font-weight: 600; color: #64748b;">18</span>
      </div>

      <div style="display: flex; align-items: baseline; border-bottom: 1px dashed #cbd5e1; padding-bottom: 3.5mm;">
        <span style="font-size: 32pt; font-weight: 300; color: #9333ea; width: 22mm;">05</span>
        <span style="font-size: 14pt; font-weight: 700; color: #0f172a; flex: 1;">Pertanyaan Umum & Bantuan (FAQ)</span>
        <span style="font-size: 12pt; font-weight: 600; color: #64748b;">24</span>
      </div>

    </div>
  </div>

  <div class="page-footer">
    <span>User Manual Book</span>
    <span class="page-number">3</span>
  </div>
</div>

<!-- HALAMAN 4: DIVIDER 01 -->
<div class="page page-gradient" style="display: flex; flex-direction: column; justify-content: center; padding-left: 24mm;">
  <div style="font-size: 54pt; font-weight: 300; color: #cbd5e1; margin-bottom: 3mm;">01</div>
  <div style="font-size: 26pt; font-weight: 700; color: #ffffff; letter-spacing: 0.15em;">P e n d a h u l u a n</div>
  <div class="page-footer">
    <span>User Manual Book</span>
    <span class="page-number">4</span>
  </div>
</div>

<!-- HALAMAN 5: KONTEN 01 PENDAHULUAN -->
<div class="page">
  <div class="page-header">
    <div class="page-title">Pendahuluan</div>
  </div>

  <div class="page-body">
    <p style="margin-bottom: 3.5mm;">
      <strong>GKB Attendance Risk Dashboard</strong> adalah platform web analitik prediktif mutakhir yang dirancang khusus untuk mendukung pelayanan pastoral pada Gereja Kristus Bogor (GKB). Dalam dinamika persekutuan gerejawi modern, penurunan keterlibatan presensi jemaat sering kali baru disadari setelah jemaat tersebut tidak hadir dalam kurun waktu berbulan-bulan. Perancangan sistem ini hadir untuk mentransformasi pendekatan reaktif menjadi pendekatan pastoral yang proaktif melalui pemanfaatan algoritma pembelajaran mesin (<em>Machine Learning</em>).
    </p>

    <p style="margin-bottom: 3.5mm;">
      Model prediktif pada sistem ini mengamati <strong>11 variabel longitudinal</strong> berbasis presensi fisik peribadahan tahun 2024 dan 2025 untuk mendeteksi anomali keteraturan sebelum keterputusan persekutuan terjadi pada tahun evaluasi 2026. Analisis difokuskan pada populasi <strong>935 jemaat unik dewasa</strong>.
    </p>

    <h3 style="margin-top: 1mm;">Tujuan Spesifik Sistem:</h3>
    <ul style="padding-left: 5mm; margin-bottom: 3.5mm; space-y: 2mm;">
      <li><strong>Deteksi Dini:</strong> Mengidentifikasi indikator awal penurunan kehadiran mingguan jemaat sebelum jemaat sepenuhnya pasif.</li>
      <li><strong>Penetapan Prioritas Pastoral:</strong> Membantu koordinator wilayah dan komisi menyusun urutan kunjungan pastoral berbasis risiko objektif yang terukur.</li>
      <li><strong>Transparansi Berbasis SHAP:</strong> Menjelaskan variabel spesifik pemicu risiko sehingga pendekatan pastoral dapat dirancang tepat sasaran dan empatik.</li>
    </ul>

    <div class="callout-box callout-warning">
      <div style="font-weight: 800; margin-bottom: 2mm; display: flex; align-items: center; gap: 2mm;">
        <span>⚠ PRINSIP INTEGRITAS DATA & ETIKA PASTORAL</span>
      </div>
      <ol style="padding-left: 5mm; space-y: 2mm; font-size: 9pt;">
        <li><strong>Status "Berisiko"</strong> sama sekali bukan tolok ukur kerohanian jemaat, melainkan murni indikasi fluktuasi statistik presensi fisik.</li>
        <li>Informasi prediksi merupakan <strong>instrumen pendukung keputusan (<em>decision support tool</em>)</strong>, bukan pengganti hikmat penggembalaan doa dan dialog pastoral tatap muka.</li>
        <li>Untuk melindungi hak privasi jemaat, seluruh identitas nama lengkap <strong>dianonimkan menjadi kode Nomor ID Jemaat</strong> pada seluruh antarmuka dasbor dan dokumen laporan.</li>
      </ol>
    </div>
  </div>

  <div class="page-footer">
    <span>User Manual Book</span>
    <span class="page-number">5</span>
  </div>
</div>

<!-- HALAMAN 6: DIVIDER 02 -->
<div class="page page-gradient" style="display: flex; flex-direction: column; justify-content: center; padding-left: 24mm;">
  <div style="font-size: 54pt; font-weight: 300; color: #cbd5e1; margin-bottom: 3mm;">02</div>
  <div style="font-size: 24pt; font-weight: 700; color: #ffffff; letter-spacing: 0.1em;">Panduan Masuk Sistem</div>
  <div class="page-footer">
    <span>User Manual Book</span>
    <span class="page-number">6</span>
  </div>
</div>

<!-- HALAMAN 7: KONTEN 02 PANDUAN MASUK SISTEM (CLEAN, NO INTRANET WORD) -->
<div class="page">
  <div class="page-header">
    <div class="page-title">Panduan Masuk Sistem</div>
  </div>

  <div class="page-body">
    <!-- Clean Large Screenshots -->
    <div style="display: flex; gap: 4mm; margin-bottom: 4mm;">
      <div style="flex: 1.1;" class="screenshot-frame">
        <div style="background: #f8fafc; padding: 2mm 3mm; border-bottom: 1px solid #e2e8f0; font-size: 8.5pt; font-weight: 700; color: #475569;">
          Tampilan Form Masuk Resmi
        </div>
        <img src="{ss_01_login}" class="screenshot-img" alt="Halaman Login" />
      </div>
      <div style="flex: 0.9;" class="screenshot-frame">
        <div style="background: #f8fafc; padding: 2mm 3mm; border-bottom: 1px solid #e2e8f0; font-size: 8.5pt; font-weight: 700; color: #475569;">
          Dialog Bantuan Kata Sandi
        </div>
        <img src="{ss_01_modal}" class="screenshot-img" alt="Modal Atur Ulang Kata Sandi" />
      </div>
    </div>

    <!-- Clean Modern Grid for Specs -->
    <div style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 2.5mm; margin-bottom: 4mm;">
      <div style="background: #faf5ff; border: 1px solid #f3e8ff; border-radius: 8px; padding: 2.5mm 3mm;">
        <span style="font-size: 7.5pt; font-weight: 700; color: #9333ea; text-transform: uppercase; display: block; margin-bottom: 1mm;">Perangkat</span>
        <strong style="font-size: 8.5pt; color: #0f172a;">PC / Laptop / Tablet / HP</strong>
        <span style="font-size: 7.5pt; color: #64748b; display: block;">RAM Min. 2 GB</span>
      </div>

      <div style="background: #faf5ff; border: 1px solid #f3e8ff; border-radius: 8px; padding: 2.5mm 3mm;">
        <span style="font-size: 7.5pt; font-weight: 700; color: #9333ea; text-transform: uppercase; display: block; margin-bottom: 1mm;">Sistem Operasi</span>
        <strong style="font-size: 8.5pt; color: #0f172a;">Multi-Platform</strong>
        <span style="font-size: 7.5pt; color: #64748b; display: block;">Win / Mac / Linux / iOS</span>
      </div>

      <div style="background: #faf5ff; border: 1px solid #f3e8ff; border-radius: 8px; padding: 2.5mm 3mm;">
        <span style="font-size: 7.5pt; font-weight: 700; color: #9333ea; text-transform: uppercase; display: block; margin-bottom: 1mm;">Peramban Web</span>
        <strong style="font-size: 8.5pt; color: #0f172a;">Browser Modern</strong>
        <span style="font-size: 7.5pt; color: #64748b; display: block;">Chrome / Edge / Firefox</span>
      </div>

      <div style="background: #faf5ff; border: 1px solid #f3e8ff; border-radius: 8px; padding: 2.5mm 3mm;">
        <span style="font-size: 7.5pt; font-weight: 700; color: #9333ea; text-transform: uppercase; display: block; margin-bottom: 1mm;">Jaringan</span>
        <strong style="font-size: 8.5pt; color: #0f172a;">Koneksi Internet</strong>
        <span style="font-size: 7.5pt; color: #64748b; display: block;">Akses stabil & aman</span>
      </div>
    </div>

    <h3 style="margin-bottom: 2mm;">Langkah-Langkah Masuk ke Sistem:</h3>
    <ol style="padding-left: 5mm; space-y: 2mm;">
      <li><strong>Langkah 1:</strong> Buka peramban web dan akses alamat resmi: <br><code style="background: #f1f5f9; padding: 2px 6px; border-radius: 4px; color: #6d28d9; font-size: 9pt;">https://535230177-eunice-skripsi-six.vercel.app/</code></li>
      <li><strong>Langkah 2:</strong> Masukkan kredensial akun administrator (Email atau Nama Pengguna) dan Kata Sandi resmi yang telah diberikan oleh pihak gereja.</li>
      <li><strong>Langkah 3:</strong> Klik tombol <strong>Masuk</strong> untuk membuka antarmuka dasbor. Jika mengalami kendala sandi, klik tautan <em>Lupa Kata Sandi?</em> untuk melihat dialog bantuan pengaturan ulang manual oleh Administrator IT Gereja.</li>
    </ol>
  </div>

  <div class="page-footer">
    <span>User Manual Book</span>
    <span class="page-number">7</span>
  </div>
</div>

<!-- HALAMAN 8: DIVIDER 03 -->
<div class="page page-gradient" style="display: flex; flex-direction: column; justify-content: center; padding-left: 24mm;">
  <div style="font-size: 54pt; font-weight: 300; color: #cbd5e1; margin-bottom: 3mm;">03</div>
  <div style="font-size: 22pt; font-weight: 700; color: #ffffff; letter-spacing: 0.08em;">Panduan Operasional Per Halaman</div>
  <div class="page-footer">
    <span>User Manual Book</span>
    <span class="page-number">8</span>
  </div>
</div>

<!-- HALAMAN 9: TATA LETAK & NAVIGASI -->
<div class="page">
  <div class="page-header">
    <div class="page-title">Tata Letak Antarmuka & Navigasi</div>
  </div>

  <div class="page-body">
    <div class="screenshot-frame" style="margin-bottom: 4mm;">
      <img src="{ss_02_overview}" class="screenshot-img" alt="Overview Navigasi" />
    </div>

    <div style="display: flex; flex-direction: column; gap: 3mm;">
      <div style="display: flex; gap: 3.5mm; align-items: flex-start;">
        <span class="badge-num">1</span>
        <div>
          <strong style="color: #0f172a; font-size: 10pt;">Sidebar Navigasi (Sisi Kiri):</strong>
          <p>Menampilkan logo resmi GKB dan menyediakan 6 menu utama: <strong>Ringkasan</strong>, <strong>Prioritas Jemaat</strong>, <strong>Detail Jemaat</strong>, <strong>Informasi Model</strong>, <strong>Kelola Data &amp; Model</strong>, dan <strong>Tentang</strong>. Pada bagian bawah tersedia tombol akses cepat <strong>Buku Panduan</strong> dan tombol <strong>Keluar</strong>.</p>
        </div>
      </div>

      <div style="display: flex; gap: 3.5mm; align-items: flex-start;">
        <span class="badge-num">2</span>
        <div>
          <strong style="color: #0f172a; font-size: 10pt;">Topbar Navigasi (Sisi Atas):</strong>
          <p>Dilengkapi tombol ikon menu (<em>hamburger icon</em>) untuk melipat atau memperluas area sidebar secara dinamis demi kenyamanan ruang kerja.</p>
        </div>
      </div>

      <div style="display: flex; gap: 3.5mm; align-items: flex-start;">
        <span class="badge-num">3</span>
        <div>
          <strong style="color: #0f172a; font-size: 10pt;">Area Konten Kerja Utama & Catatan Etika (Sisi Kanan):</strong>
          <p>Menampilkan data interaktif modul aktif. Pada bagian paling bawah selalu disertakan catatan etika resmi yang menegaskan bahwa nilai prediksi adalah instrumen pendukung pastoral, bukan keputusan mutlak.</p>
        </div>
      </div>
    </div>
  </div>

  <div class="page-footer">
    <span>User Manual Book</span>
    <span class="page-number">9</span>
  </div>
</div>

<!-- HALAMAN 10: RINGKASAN DASBOR - RANDOM FOREST TERBAIK -->
<div class="page">
  <div class="page-header">
    <div class="page-title">Ringkasan Dasbor</div>
  </div>

  <div class="page-body">
    <div class="screenshot-frame" style="margin-bottom: 4mm;">
      <img src="{ss_02_overview}" class="screenshot-img" alt="Ringkasan KPI" />
    </div>

    <h3 style="margin-bottom: 2mm;">Indikator Kinerja Utama (Key Performance Indicators):</h3>
    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 3mm; margin-bottom: 3.5mm;">
      <div style="background: #f8fafc; padding: 3mm 4mm; border-radius: 8px; border: 1px solid #e2e8f0;">
        <strong style="color: #6b21a8; font-size: 9.5pt;">1. Total Jemaat (935 Jiwa)</strong>
        <p style="font-size: 9pt; margin-top: 1mm;">Total populasi jemaat dewasa unik terdaftar yang dianalisis dalam perancangan ini.</p>
      </div>

      <div style="background: #fef2f2; padding: 3mm 4mm; border-radius: 8px; border: 1px solid #fee2e2;">
        <strong style="color: #b91c1c; font-size: 9.5pt;">2. Jemaat Berisiko (328 Jiwa / 35%)</strong>
        <p style="font-size: 9pt; margin-top: 1mm;">Jumlah jemaat yang diidentifikasi mengalami penurunan keaktifan signifikan dan menjadi target prioritas pendampingan pastoral.</p>
      </div>

      <div style="background: #ecfdf5; padding: 3mm 4mm; border-radius: 8px; border: 1px solid #d1fae5;">
        <strong style="color: #047857; font-size: 9.5pt;">3. Jemaat Aman (480 Jiwa / 51%)</strong>
        <p style="font-size: 9pt; margin-top: 1mm;">Jemaat aktif yang memiliki pola kehadiran ibadah konsisten dan tidak menunjukkan gejala penurunan keaktifan.</p>
      </div>

      <div style="background: #f8fafc; padding: 3mm 4mm; border-radius: 8px; border: 1px solid #e2e8f0;">
        <strong style="color: #475569; font-size: 9.5pt;">4. Jemaat Tidak Aktif (127 Jiwa / 14%)</strong>
        <p style="font-size: 9pt; margin-top: 1mm;">Jemaat yang tercatat sama sekali tidak hadir sepanjang tahun dasar 2025 (<code>Total_Hadir_2025 = 0</code>).</p>
      </div>
    </div>

    <div class="callout-box callout-purple">
      <strong>Penerapan Model Terpilih (Random Forest Classifier):</strong> Dasbor menerapkan algoritma Random Forest sebagai model terbaik dengan ambang batas optimal 0.45. Model ini menghasilkan F1-Score tertinggi (60.61%) dan daya tangkap (Recall) 83.33% dalam mengenali jemaat yang mengalami penurunan presensi.
    </div>
  </div>

  <div class="page-footer">
    <span>User Manual Book</span>
    <span class="page-number">10</span>
  </div>
</div>

<!-- HALAMAN 11: RINGKASAN DASBOR - WILAYAH & PROPORSI -->
<div class="page">
  <div class="page-header">
    <div class="page-title">Ringkasan Dasbor</div>
  </div>

  <div class="page-body">
    <div class="screenshot-frame" style="margin-bottom: 4mm;">
      <img src="{ss_03_wilayah}" class="screenshot-img" alt="Sebaran Wilayah" />
    </div>

    <h3 style="margin-bottom: 2mm;">Analisis Sebaran Wilayah & Proporsi Risiko:</h3>
    <ol style="padding-left: 5mm; space-y: 2.5mm;">
      <li>
        <strong>Tabel Sebaran Jemaat per Wilayah:</strong>
        Menampilkan distribusi jemaat berdasarkan rayon domisili (Wilayah 1–12, Luar Kota, dan Unknown). Tombol <strong>Lihat Detail</strong> pada setiap baris dapat diklik untuk membuka daftar nomor ID jemaat (Aman, Berisiko, Tidak Aktif) secara langsung tanpa berpindah halaman.
      </li>
      <li>
        <strong>Grafik Donat Proporsi Risiko (Donut Chart):</strong>
        Memvisualisasikan proporsi jemaat dalam tiga kategori (Aman 51.3%, Berisiko 35.1%, Tidak Aktif 13.6%). Arahkan kursor (<em>hover</em>) pada diagram untuk melihat angka jiwa dan persentase detail.
      </li>
      <li>
        <strong>Ringkasan Model Terpilih (Model Summary):</strong>
        Menampilkan kartu performa model terpilih dan tombol pintas <em>Lihat Evaluasi Lengkap</em> yang mengarahkan pengguna ke modul Informasi Model.
      </li>
    </ol>
  </div>

  <div class="page-footer">
    <span>User Manual Book</span>
    <span class="page-number">11</span>
  </div>
</div>

<!-- HALAMAN 12: PRIORITAS JEMAAT - DUA STATE SINKRONISASI TPW -->
<div class="page">
  <div class="page-header">
    <div class="page-title">Prioritas Pelayanan Jemaat</div>
  </div>

  <div class="page-body">
    <h3 style="margin-bottom: 1.5mm;">Dua Tahap Integrasi Pemantauan TPW Pastoral Care:</h3>
    <p style="font-size: 9pt; margin-bottom: 3mm; color: #475569;">
      Sistem menyediakan alur terintegrasi satu tautan Google Sheets untuk memantau status perkunjungan jemaat berisiko secara langsung:
    </p>

    <!-- State 1: Pertama Kali / Belum Terhubung -->
    <div style="margin-bottom: 3.5mm;">
      <div style="display: flex; align-items: center; gap: 2mm; margin-bottom: 1.5mm;">
        <span style="font-size: 8pt; font-weight: 800; color: #0284c7; background: #e0f2fe; padding: 1px 6px; border-radius: 4px;">KONDISI 1</span>
        <strong style="font-size: 9.5pt; color: #0f172a;">Tampilan Awal / Menghubungkan Google Sheets</strong>
      </div>
      <div class="screenshot-frame" style="max-height: 52mm; overflow: hidden;">
        <img src="{ss_tpw_initial}" class="screenshot-img" style="max-height: 52mm; object-fit: cover; object-position: top;" alt="State Awal TPW" />
      </div>
      <p style="font-size: 8.5pt; color: #64748b; margin-top: 1mm;">
        Saat pertama kali dihubungkan, klik tombol hijau <strong>Hubungkan Google Sheets</strong> untuk memasukkan URL spreadsheet resmi TPW. Gunakan tombol <strong>Unduh Template (.xlsx)</strong> untuk memperoleh format tabel standar yang siap diunggah ke Google Drive gereja.
      </p>
    </div>

    <!-- State 2: Berhasil Terhubung & Realtime -->
    <div>
      <div style="display: flex; align-items: center; gap: 2mm; margin-bottom: 1.5mm;">
        <span style="font-size: 8pt; font-weight: 800; color: #16a34a; background: #dcfce7; padding: 1px 6px; border-radius: 4px;">KONDISI 2</span>
        <strong style="font-size: 9.5pt; color: #0f172a;">Tampilan Berhasil Terhubung & Real-Time Aktif</strong>
      </div>
      <div class="screenshot-frame" style="max-height: 52mm; overflow: hidden;">
        <img src="{ss_tpw_synced}" class="screenshot-img" style="max-height: 52mm; object-fit: cover; object-position: top;" alt="State Terhubung TPW" />
      </div>
      <p style="font-size: 8.5pt; color: #64748b; margin-top: 1mm;">
        Setelah terhubung, badge <strong>Google Sheets Realtime</strong> aktif dengan stempel waktu <strong>Terakhir Sinkron</strong>. Klik <strong>Buka Google Sheets TPW</strong> untuk membuka lembar kerja, dan klik <strong>Sinkronkan</strong> kapan pun pengurus selesai mencatat kunjungan.
      </p>
    </div>
  </div>

  <div class="page-footer">
    <span>User Manual Book</span>
    <span class="page-number">12</span>
  </div>
</div>

<!-- HALAMAN 13: PRIORITAS JEMAAT - SMART SORTING & RANKING -->
<div class="page">
  <div class="page-header">
    <div class="page-title">Prioritas Pelayanan Jemaat</div>
  </div>

  <div class="page-body">
    <div class="screenshot-frame" style="margin-bottom: 4mm;">
      <img src="{ss_04_row}" class="screenshot-img" alt="Smart Sorting Priority" />
    </div>

    <h3 style="margin-bottom: 2mm;">Peringkat Otoritatif & Interaksi Tabel Prioritas:</h3>
    <ol style="padding-left: 5mm; space-y: 2.5mm;">
      <li>
        <strong>Peringkat Otoritatif Otonom (1..935):</strong>
        Urutan baris pada tabel diatur secara deterministik menggunakan nilai integer peringkat tunggal yang <strong>100% selaras dengan nomor baris pada Google Sheets TPW</strong>. Baris 1 secara konsisten adalah jemaat <strong>3855</strong> (Probabilitas 88.00%), disusul <strong>1057</strong>, <strong>4395</strong>, <strong>4257</strong>, dan <strong>2042</strong>.
      </li>
      <li>
        <strong>Fitur Smart Sorting Multi-Kolom:</strong>
        Pengguna dapat mengklik kepala kolom tabel untuk menyortir data:
        <ul style="padding-left: 5mm; margin-top: 1mm; space-y: 1mm;">
          <li><strong>Peringkat:</strong> Mengurutkan prioritas pelayanan (1 s/d 935).</li>
          <li><strong>Nomor:</strong> Mengurutkan secara numerik berdasarkan nomor ID jemaat.</li>
          <li><strong>Probabilitas Berisiko:</strong> Mengurutkan probabilitas dengan <em>tie-breaker</em> deterministik peringkat otoritatif.</li>
          <li><strong>Status Kunjungan TPW:</strong> Mengelompokkan jemaat Belum vs Sudah Dikunjungi.</li>
        </ul>
      </li>
      <li>
        <strong>Panel Rincian Cepat Baris:</strong>
        Mengklik salah satu baris jemaat akan memperluas panel info cepat. Klik tombol <strong>Lihat Detail Jemaat</strong> untuk melompat langsung ke halaman profil dan grafik SHAP jemaat terkait.
      </li>
    </ol>
  </div>

  <div class="page-footer">
    <span>User Manual Book</span>
    <span class="page-number">13</span>
  </div>
</div>

<!-- HALAMAN 14: DETAIL JEMAAT - METRIK -->
<div class="page">
  <div class="page-header">
    <div class="page-title">Detail Jemaat & Penjelasan AI</div>
  </div>

  <div class="page-body">
    <div class="screenshot-frame" style="margin-bottom: 4mm;">
      <img src="{ss_05_metrics}" class="screenshot-img" alt="Detail Jemaat Metrik" />
    </div>

    <h3 style="margin-bottom: 2mm;">Profil Jemaat & 11 Variabel Input Kehadiran Longitudinal:</h3>
    <ul style="padding-left: 5mm; space-y: 2mm;">
      <li><strong>Pencarian Cepat ID Jemaat:</strong> Masukkan nomor ID jemaat anonim (misal <code>111</code> atau <code>3855</code>) pada kotak pencarian untuk menampilkan profil jemaat secara instan.</li>
      <li><strong>Banner Profil & Privasi Alamat:</strong> Menampilkan ID anonim, jenis kelamin, rayon wilayah domisili, serta alamat (pada lingkungan publik/dokumentasi, alamat rumah disamarkan demi menjaga privasi jemaat).</li>
      <li><strong>11 Variabel Input Model & Status Tidak Aktif:</strong>
        <ul style="padding-left: 5mm; margin-top: 1mm; space-y: 1mm;">
          <li><strong>Demografi &amp; Kehadiran Umum:</strong> <code>Gender</code>, <code>Wilayah</code>, <code>Total_Hadir_2024</code>, <code>Total_Hadir_2025</code>, <code>Active_Months_2025</code>, <code>Variability_2025</code>, dan <code>Trend_H2_H1_2025</code>.</li>
          <li><strong>Hari Raya, Komisi, &amp; Keluarga:</strong> <code>Rasio_Hari_Raya</code> (9 hari raya gerejawi), <code>Total_Hadir_Komisi_2025</code> (PW/Usindah), <code>Jumlah_Anak_Aktif_2025</code>, serta <code>Anak_Berhenti</code>.</li>
          <li><strong>Penanganan Jemaat Tidak Aktif / <em>Cold-Start</em>:</strong> Jemaat dengan <code>Total_Hadir_2025 = 0</code> (arsip lama atau jemaat baru yang belum memiliki tahun dasar penuh) ditampilkan pada kategori <em>Tidak Aktif</em> (probabilitas <code>N/A</code>) agar tidak keliru masuk prioritas penurunan.</li>
        </ul>
      </li>
    </ul>
  </div>

  <div class="page-footer">
    <span>User Manual Book</span>
    <span class="page-number">14</span>
  </div>
</div>

<!-- HALAMAN 15: DETAIL JEMAAT - LOCAL SHAP -->
<div class="page">
  <div class="page-header">
    <div class="page-title">Detail Jemaat & Penjelasan AI</div>
  </div>

  <div class="page-body">
    <div class="screenshot-frame" style="margin-bottom: 4mm;">
      <img src="{ss_06_shap}" class="screenshot-img" alt="Local SHAP Waterfall" />
    </div>

    <h3 style="margin-bottom: 2mm;">Interpretasi AI Transparan (Local SHAP Waterfall Plot):</h3>
    <p style="margin-bottom: 2.5mm;">
      Grafik SHAP Waterfall menjelaskan secara transparan faktor-faktor individual yang mendorong atau menahan risiko penurunan keaktifan pada jemaat yang dipilih:
    </p>

    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 3.5mm; margin-bottom: 3.5mm;">
      <div style="background: #fdf2f8; border-left: 4px solid #db2777; padding: 3mm 4mm; border-radius: 6px;">
        <strong style="color: #9d174d; font-size: 9.5pt;">Batang Magenta / Merah (+)</strong>
        <p style="font-size: 9pt; margin-top: 1mm;">Menunjukkan variabel yang <strong>mendorong kenaikan risiko</strong> ketidakhadiran (misal: penurunan hadir di semester 2 atau tidak aktif di komisi).</p>
      </div>

      <div style="background: #f8fafc; border-left: 4px solid #64748b; padding: 3mm 4mm; border-radius: 6px;">
        <strong style="color: #334155; font-size: 9.5pt;">Batang Abu-abu / Biru (-)</strong>
        <p style="font-size: 9pt; margin-top: 1mm;">Menunjukkan variabel pelindung yang <strong>menahan jemaat tetap aktif</strong> (misal: jumlah bulan aktif tinggi atau kehadiran komisi konsisten).</p>
      </div>
    </div>

    <p style="font-size: 9pt; color: #64748b;">
      Perhitungan dimulai dari nilai harapan dasar model (<em>Base Value</em>) dan diakumulasikan secara aditif oleh setiap fitur hingga mencapai nilai probabilitas akhir jemaat tersebut.
    </p>
  </div>

  <div class="page-footer">
    <span>User Manual Book</span>
    <span class="page-number">15</span>
  </div>
</div>

<!-- HALAMAN 16: KELOLA DATA & PEMBARUAN MODEL (/admin) -->
<div class="page">
  <div class="page-header">
    <div class="page-title">Kelola Data & Pembaruan Model (/admin)</div>
  </div>

  <div class="page-body">
    <div class="screenshot-frame" style="margin-bottom: 3.5mm;">
      <img src="{ss_13_admin}" class="screenshot-img" alt="Halaman Kelola Data dan Model" />
    </div>

    <h3 style="margin-bottom: 1.5mm;">Alur Pembaruan Dataset & Pelatihan Ulang (<em>Rolling-Window</em>):</h3>
    <ol style="padding-left: 5mm; space-y: 1.5mm; font-size: 9pt;">
      <li><strong>Pilih Mode Unggah:</strong> <strong>Mode 1</strong> menerima berkas tabel fitur siap latih (<code>.csv</code>/<code>.xlsx</code>, dilengkapi tombol unduh template), sedangkan <strong>Mode 2</strong> menerima berkas mentah Gerejasoft (Master Jemaat, Presensi Umum, Komisi, serta opsional multi-file Anak/Remaja).</li>
      <li><strong>Validasi Pra-Latih &amp; Deteksi <em>Cold-Start</em>:</strong> Sistem otomatis memeriksa kelengkapan 11 fitur terkunci, menolak variabel terlarang (sesi/jam check-in), menandai jemaat baru/arsip (<em>cold-start</em>), dan menampilkan pratinjau distribusi kelas.</li>
      <li><strong>Latih Ulang &amp; <em>Rollback</em> 1-Klik:</strong> Klik <strong>Latih Ulang Model</strong> (pada server lokal) untuk menjalankan <em>5-Fold Stratified CV</em> secara setara bagi Random Forest &amp; XGBoost, lalu membandingkan metrik <em>Sebelum vs Sesudah</em>. Kapan saja, tombol <strong>Pulihkan Baseline Skripsi</strong> mengembalikan artefak asli 935 jemaat.</li>
    </ol>
  </div>

  <div class="page-footer">
    <span>User Manual Book</span>
    <span class="page-number">16</span>
  </div>
</div>

<!-- HALAMAN 17: TENTANG DASBOR & KEMITRAAN (ABOUT) -->
<div class="page">
  <div class="page-header">
    <div class="page-title">Tentang Dasbor & Kemitraan</div>
  </div>

  <div class="page-body">
    <div style="display: flex; gap: 3.5mm; margin-bottom: 3.5mm;">
      <div style="flex: 1;" class="screenshot-frame">
        <img src="{ss_11_about_top}" class="screenshot-img" alt="Tentang Sistem Top" />
      </div>
      <div style="flex: 1;" class="screenshot-frame">
        <img src="{ss_12_about_bot}" class="screenshot-img" alt="Tentang Sistem Bottom" />
      </div>
    </div>

    <h3 style="margin-bottom: 2mm;">Informasi Akademik, Dosen Pembimbing, & Kemitraan:</h3>
    <ul style="padding-left: 5mm; space-y: 2mm; font-size: 9pt;">
      <li><strong>Civitas Akademika:</strong> Dirancang oleh <strong>Eunice Eugenia Karta (NPM: 535230177)</strong> di bawah bimbingan <strong>Ibu Lely Hiryanto, S.T., M.Sc., Ph.D.</strong> pada Program Studi Teknik Informatika, FTI, Universitas Tarumanagara (T.A. 2026/2027).</li>
      <li><strong>Mitra Organisasi Resmi:</strong> Dilaksanakan atas kemitraan dan izin resmi Majelis Jemaat <strong>Gereja Kristus Bogor (GKB)</strong>, Jl. Siliwangi No. 51 Bogor, melalui Surat Keputusan Izin <strong>No. 526/MGKB-09/2026</strong>.</li>
      <li><strong>Landasan Etika Privasi:</strong> Seluruh data dianonimkan (hanya kode nomor tanpa nama lengkap), data spasial dikodekan dalam wilayah, dan bebas dari variabel bias seperti sesi ibadah.</li>
      <li><strong>Fitur Buku Panduan Terintegrasi:</strong> Pengguna dapat membaca panduan via modal interaktif atau mengunduh berkas PDF kapan saja.</li>
    </ul>
  </div>

  <div class="page-footer">
    <span>User Manual Book</span>
    <span class="page-number">17</span>
  </div>
</div>

<!-- HALAMAN 18: DIVIDER 04 -->
<div class="page page-gradient" style="display: flex; flex-direction: column; justify-content: center; padding-left: 24mm;">
  <div style="font-size: 54pt; font-weight: 300; color: #cbd5e1; margin-bottom: 3mm;">04</div>
  <div style="font-size: 24pt; font-weight: 700; color: #ffffff; letter-spacing: 0.1em;">Informasi, Evaluasi, &amp; Simulasi Model</div>
  <div class="page-footer">
    <span>User Manual Book</span>
    <span class="page-number">18</span>
  </div>
</div>

<!-- HALAMAN 19: INFORMASI MODEL - RINGKASAN AWAM -->
<div class="page">
  <div class="page-header">
    <div class="page-title">Informasi & Evaluasi Model</div>
  </div>

  <div class="page-body">
    <div class="screenshot-frame" style="margin-bottom: 4mm;">
      <img src="{ss_07_ringkasan}" class="screenshot-img" alt="Model Ringkasan Awam" />
    </div>

    <h3 style="margin-bottom: 2mm;">Kemampuan Utama Sistem dalam Bahasa Awam:</h3>
    <div style="display: flex; flex-direction: column; gap: 2.5mm;">
      <div style="background: #faf5ff; border: 1px solid #f3e8ff; border-radius: 8px; padding: 2.5mm 3.5mm;">
        <strong style="color: #6b21a8; font-size: 9.5pt;">Daya Tangkap Jemaat (Recall 83.33%):</strong>
        <p style="font-size: 9pt; margin-top: 0.5mm;">Dari setiap 100 jemaat yang aslinya mengalami penurunan keaktifan drastis, sistem berhasil menangkap sekitar <strong>83 orang</strong>. Ini menjadi fokus utama pelayanan agar jemaat tidak luput diperhatikan.</p>
      </div>

      <div style="background: #faf5ff; border: 1px solid #f3e8ff; border-radius: 8px; padding: 2.5mm 3.5mm;">
        <strong style="color: #6b21a8; font-size: 9.5pt;">Ketepatan Peringatan (Presisi 47.62%):</strong>
        <p style="font-size: 9pt; margin-top: 0.5mm;">Dari setiap 100 jemaat yang ditandai berisiko oleh sistem, sekitar <strong>48 orang terbukti benar-benar mengalami krisis presensi</strong>. Sisanya adalah alarm awal positif yang tetap bermanfaat untuk disapa.</p>
      </div>

      <div style="background: #faf5ff; border: 1px solid #f3e8ff; border-radius: 8px; padding: 2.5mm 3.5mm;">
        <strong style="color: #6b21a8; font-size: 9.5pt;">Akurasi Keseluruhan (79.14%) & F1-Score (60.61%):</strong>
        <p style="font-size: 9pt; margin-top: 0.5mm;">Tingkat ketepatan tebakan sistem secara menyeluruh untuk membedakan jemaat Aman dan Berisiko pada data uji 187 jemaat yang belum pernah dilihat model saat pelatihan.</p>
      </div>
    </div>
  </div>

  <div class="page-footer">
    <span>User Manual Book</span>
    <span class="page-number">19</span>
  </div>
</div>

<!-- HALAMAN 20: INFORMASI MODEL - PERBANDINGAN & DIAGNOSTIK -->
<div class="page">
  <div class="page-header">
    <div class="page-title">Informasi & Evaluasi Model</div>
  </div>

  <div class="page-body">
    <div style="display: flex; gap: 3.5mm; margin-bottom: 3.5mm;">
      <div style="flex: 1.1;" class="screenshot-frame">
        <img src="{ss_09_metrics}" class="screenshot-img" alt="Perbandingan Metrik" />
      </div>
      <div style="flex: 0.9;" class="screenshot-frame">
        <img src="{ss_09b_roc}" class="screenshot-img" alt="Matriks Konfusi & ROC" />
      </div>
    </div>

    <h3 style="margin-bottom: 2mm;">Perbandingan Ilmiah Random Forest vs XGBoost:</h3>
    <ol style="padding-left: 5mm; space-y: 2mm;">
      <li>
        <strong>Membandingkan Hasil Evaluasi:</strong>
        Perhatikan nilai <em>Recall</em> untuk mengetahui daya tangkap model mendeteksi jemaat berisiko, serta <em>F1-Score</em> untuk mengukur keseimbangan antara ketepatan dan sensitivitas. Random Forest unggul dalam stabilitas generalisasi (F1: 60.61% vs 60.19%).
      </li>
      <li>
        <strong>Membaca Matriks Konfusi:</strong>
        Perhatikan nilai <strong>TP (30)</strong> jemaat berisiko yang berhasil dideteksi, dan <strong>FN (6)</strong> jemaat berisiko yang terlewat. Angka False Negative yang sangat kecil membuktikan efektivitas sistem sebagai instrumen <em>early warning</em>.
      </li>
      <li>
        <strong>Kurva ROC & Nilai AUC:</strong>
        Nilai AUC sebesar <strong>0.876</strong> menunjukkan kemampuan luar biasa dalam memisahkan jemaat berisiko dari jemaat aman pada berbagai tingkat ambang batas.
      </li>
    </ol>
  </div>

  <div class="page-footer">
    <span>User Manual Book</span>
    <span class="page-number">20</span>
  </div>
</div>

<!-- HALAMAN 21: INFORMASI MODEL - SHAP GLOBAL -->
<div class="page">
  <div class="page-header">
    <div class="page-title">Informasi & Evaluasi Model</div>
  </div>

  <div class="page-body">
    <div class="screenshot-frame" style="margin-bottom: 4mm;">
      <img src="{ss_08_faktor}" class="screenshot-img" alt="Faktor Penentu SHAP" />
    </div>

    <h3 style="margin-bottom: 2mm;">Variabel Paling Berpengaruh Terhadap Risiko (SHAP Global):</h3>
    <p style="margin-bottom: 2mm;">
      Tingkat kepentingan fitur global dihitung berdasarkan rata-rata nilai mutlak SHAP (<em>Mean Absolute SHAP</em>) untuk mengukur seberapa kuat suatu variabel mempengaruhi keputusan model:
    </p>

    <ol style="padding-left: 5mm; space-y: 1.5mm; font-size: 9pt;">
      <li><strong>Active Months 2025:</strong> Variabel paling dominan; semakin sering jemaat hadir lintas bulan, semakin rendah risikonya untuk undur.</li>
      <li><strong>Total Hadir 2025:</strong> Volume kehadiran reguler sepanjang tahun dasar.</li>
      <li><strong>Trend H2 vs H1 2025:</strong> Penurunan kehadiran pada paruh kedua tahun menjadi sinyal peringatan dini paling nyata.</li>
      <li><strong>Variability 2025:</strong> Fluktuasi ketidakteraturan kehadiran mingguan jemaat.</li>
      <li><strong>Rasio Hari Raya:</strong> Kehadiran pada ibadah besar (Natal & Paskah) mencerminkan keterikatan emosional jemaat dengan gereja.</li>
      <li><strong>Keterlibatan Komisi (PW / Usindah):</strong> Persekutuan kategorial terbukti efektif menjadi jangkar persekutuan jemaat.</li>
    </ol>
  </div>

  <div class="page-footer">
    <span>User Manual Book</span>
    <span class="page-number">21</span>
  </div>
</div>

<!-- HALAMAN 22: INFORMASI MODEL - METODOLOGI & FITUR TERKUNCI -->
<div class="page">
  <div class="page-header">
    <div class="page-title">Informasi & Evaluasi Model</div>
  </div>

  <div class="page-body">
    <div class="screenshot-frame" style="margin-bottom: 4mm;">
      <img src="{ss_10_metodologi}" class="screenshot-img" alt="11 Fitur Terkunci" />
    </div>

    <h3 style="margin-bottom: 2mm;">Katalog 11 Fitur Prediktor Terkunci & Audit Ilmiah:</h3>
    <ul style="padding-left: 5mm; space-y: 1.5mm; font-size: 9pt;">
      <li><strong>Volume Presensi:</strong> <code>Total_Hadir_2024</code>, <code>Total_Hadir_2025</code>, dan <code>Active_Months_2025</code>.</li>
      <li><strong>Kestabilan & Tren:</strong> <code>Variability_2025</code> dan <code>Trend_H2_H1_2025</code>.</li>
      <li><strong>Keterikatan Khusus:</strong> <code>Rasio_Hari_Raya</code> dan <code>Total_Hadir_Komisi_2025</code>.</li>
      <li><strong>Keluarga & Demografi:</strong> <code>Jumlah_Anak_Aktif_2025</code>, <code>Anak_Berhenti</code>, <code>Gender</code>, dan <code>Wilayah</code>.</li>
    </ul>

    <div class="callout-box callout-warning" style="margin-top: 3.5mm;">
      <strong>Pencegahan Data Leakage &amp; Konfirmasi Resmi GKB (9 Des 2026):</strong> Fitur historis 2024–2025 dipisahkan secara temporal dari target 2026 tanpa variabel terlarang (sesi/jam check-in). Tab ini menyajikan audit validasi label (97,8% selaras absen &ge; 8 minggu), ablasi 5 strategi <em>class imbalance</em>, serta status konfirmasi tertulis Ketua Umum Majelis Jemaat GKB.
    </div>
  </div>

  <div class="page-footer">
    <span>User Manual Book</span>
    <span class="page-number">22</span>
  </div>
</div>

<!-- HALAMAN 23: INFORMASI MODEL - SIMULASI PREDIKSI 11 INPUT -->
<div class="page">
  <div class="page-header">
    <div class="page-title">Simulasi Prediksi (11 Input)</div>
  </div>

  <div class="page-body">
    <div class="screenshot-frame" style="margin-bottom: 3.5mm;">
      <img src="{ss_10b_simulasi}" class="screenshot-img" alt="Simulasi Prediksi 11 Input" />
    </div>

    <h3 style="margin-bottom: 1.5mm;">Uji Interaktif Skenario Jemaat Baru (Tab 5 <em>Simulasi Prediksi</em>):</h3>
    <ul style="padding-left: 5mm; space-y: 1.5mm; font-size: 9pt;">
      <li><strong>Transparansi 11 Input Eksplisit:</strong> Menampilkan seluruh 11 atribut masukan secara terstruktur (Demografi, Kehadiran Umum, Hari Raya, Komisi, dan Keluarga) yang langsung diproses oleh <code>preprocessor.pkl</code>, model Random Forest, dan XGBoost.</li>
      <li><strong>6 Preset Skenario Uji (<code>SIM-01</code> s.d. <code>SIM-06</code>):</strong> Pengguna dapat memilih skenario siap pakai (penurunan drastis, anak berhenti SM, kasus batas/<em>borderline</em>, aktif komisi, konsisten aktif, maupun arsip 0 hadir) atau mengubah angka secara manual.</li>
      <li><strong>Penjelasan SHAP Lokal (Lokal &amp; Pratinjau Vercel):</strong> Klik <strong>Prediksi Risiko Sekarang</strong> untuk melihat skor RF vs XGBoost, status operasional, dan 10 faktor TreeSHAP lokal. Pada pratinjau daring Vercel, ke-6 preset (<code>SIM-01</code>–<code>SIM-06</code>) berjalan langsung; untuk angka kustom bebas, jalankan backend FastAPI lokal.</li>
    </ul>
  </div>

  <div class="page-footer">
    <span>User Manual Book</span>
    <span class="page-number">23</span>
  </div>
</div>

<!-- HALAMAN 24: DIVIDER 05 -->
<div class="page page-gradient" style="display: flex; flex-direction: column; justify-content: center; padding-left: 24mm;">
  <div style="font-size: 54pt; font-weight: 300; color: #cbd5e1; margin-bottom: 3mm;">05</div>
  <div style="font-size: 22pt; font-weight: 700; color: #ffffff; letter-spacing: 0.08em;">Pertanyaan Umum & Bantuan</div>
  <div class="page-footer">
    <span>User Manual Book</span>
    <span class="page-number">24</span>
  </div>
</div>

<!-- HALAMAN 25: FAQ / TROUBLESHOOTING (PERFECT UNIFORM BADGES & CARDS) -->
<div class="page">
  <div class="page-header">
    <div class="page-title">Pertanyaan Umum & Bantuan (FAQ)</div>
  </div>

  <div class="page-body">
    <div style="display: flex; flex-direction: column; gap: 3.5mm;">
      
      <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 10px; padding: 4.5mm 5mm; box-shadow: 0 2px 5px rgba(0,0,0,0.02);">
        <div style="display: flex; align-items: center; gap: 3mm; margin-bottom: 2mm;">
          <span style="font-size: 8.5pt; font-weight: 800; color: #7e22ce; background: #faf5ff; border: 1px solid #e9d5ff; padding: 1.5mm 3.5mm; border-radius: 6px; white-space: nowrap; flex-shrink: 0;">TANYA 01</span>
          <strong style="color: #0f172a; font-size: 10pt;">Apakah pengurus komisi atau majelis wilayah dapat mendaftar akun secara mandiri?</strong>
        </div>
        <p style="color: #475569; font-size: 9.5pt; padding-left: 1mm;">Tidak. Pendaftaran akun mandiri ditiadakan demi menjaga keamanan dan privasi data jemaat. Seluruh akun dan kredensial akses dikelola secara terpusat oleh Sekretariat GKB atau Administrator IT Gereja.</p>
      </div>

      <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 10px; padding: 4.5mm 5mm; box-shadow: 0 2px 5px rgba(0,0,0,0.02);">
        <div style="display: flex; align-items: center; gap: 3mm; margin-bottom: 2mm;">
          <span style="font-size: 8.5pt; font-weight: 800; color: #7e22ce; background: #faf5ff; border: 1px solid #e9d5ff; padding: 1.5mm 3.5mm; border-radius: 6px; white-space: nowrap; flex-shrink: 0;">TANYA 02</span>
          <strong style="color: #0f172a; font-size: 10pt;">Mengapa hasil prediksi Random Forest dan XGBoost dapat sedikit berbeda?</strong>
        </div>
        <p style="color: #475569; font-size: 9.5pt; padding-left: 1mm;">Kedua model menggunakan pendekatan matematika yang berbeda (<em>bagging</em> pohon keputusan independen pada RF vs <em>boosting</em> perbaikan galat bertahap pada XGBoost). Pengurus disarankan memperhatikan jemaat yang ditandai berisiko oleh salah satu atau kedua model.</p>
      </div>

      <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 10px; padding: 4.5mm 5mm; box-shadow: 0 2px 5px rgba(0,0,0,0.02);">
        <div style="display: flex; align-items: center; gap: 3mm; margin-bottom: 2mm;">
          <span style="font-size: 8.5pt; font-weight: 800; color: #7e22ce; background: #faf5ff; border: 1px solid #e9d5ff; padding: 1.5mm 3.5mm; border-radius: 6px; white-space: nowrap; flex-shrink: 0;">TANYA 03</span>
          <strong style="color: #0f172a; font-size: 10pt;">Bagaimana prosedur pembaruan data presensi jemaat ke dalam website?</strong>
        </div>
        <p style="color: #475569; font-size: 9.5pt; padding-left: 1mm;">Admin gereja dapat mengunggah data periode terbaru secara mandiri melalui menu <strong>Kelola Data &amp; Model (<code>/admin</code>)</strong> pada server lokal menggunakan Mode 1 (CSV/XLSX template) atau Mode 2 (file mentah Gerejasoft), menjalankan validasi otomatis, melatih ulang model dengan jendela geser (<em>rolling window</em>), serta melakukan <em>rollback</em> 1-klik ke baseline skripsi kapan saja.</p>
      </div>

      <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 10px; padding: 4.5mm 5mm; box-shadow: 0 2px 5px rgba(0,0,0,0.02);">
        <div style="display: flex; align-items: center; gap: 3mm; margin-bottom: 2mm;">
          <span style="font-size: 8.5pt; font-weight: 800; color: #7e22ce; background: #faf5ff; border: 1px solid #e9d5ff; padding: 1.5mm 3.5mm; border-radius: 6px; white-space: nowrap; flex-shrink: 0;">TANYA 04</span>
          <strong style="color: #0f172a; font-size: 10pt;">Bagaimana alur kerja sinkronisasi kunjungan jemaat pada Google Sheets TPW?</strong>
        </div>
        <p style="color: #475569; font-size: 9.5pt; padding-left: 1mm;">Pengurus wilayah memperbarui kolom status kunjungan pada Google Sheets resmi TPW. Tombol <strong>Sinkronkan</strong> di dasbor akan menarik data terkini secara instan dan memperbarui progres persentase kunjungan secara real-time.</p>
      </div>

    </div>
  </div>

  <div class="page-footer">
    <span>User Manual Book</span>
    <span class="page-number">25</span>
  </div>
</div>

<!-- HALAMAN 26: PENUTUP / TERIMA KASIH -->
<div class="page page-gradient" style="display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center; padding: 0 20mm;">
  <h1 style="font-size: 42pt; font-weight: 800; color: #ffffff !important; letter-spacing: 0.05em; margin-bottom: 6mm;">Terima Kasih</h1>
  
  <p style="font-size: 13.5pt; line-height: 1.65; color: #ffffff !important; max-width: 140mm; margin-bottom: 9mm;">
    Semoga Sistem Peringatan Dini Penurunan Keaktifan Presensi Jemaat ini menjadi berkat dan mendukung pelayanan penggembalaan di Gereja Kristus Bogor.
  </p>

  <div style="border-top: 1px solid rgba(255, 255, 255, 0.4); padding-top: 6mm; width: 110mm;">
    <div style="font-size: 11.5pt; font-weight: 800; color: #ffffff !important;">GKB Attendance Risk Dashboard</div>
    <div style="font-size: 9.5pt; color: rgba(255, 255, 255, 0.85) !important; margin-top: 1mm;">Tahun Akademik 2026/2027 &bull; Universitas Tarumanagara Jakarta</div>
  </div>

  <div class="page-footer">
    <span>User Manual Book</span>
    <span class="page-number">26</span>
  </div>
</div>

</body>
</html>
"""

html_path = os.path.join(DOCS_DIR, "user_manual.html")
with open(html_path, "w", encoding="utf-8") as f:
    f.write(html_content)

print(f"HTML generated successfully: {html_path} ({os.path.getsize(html_path)} bytes)")

pdf_path = os.path.join(OUT_PDF_DIR, "User_Manual_GKB_Attendance_Risk_Dashboard.pdf")
print(f"Compiling PDF via Puppeteer to: {pdf_path}")

html_url = "file:///" + html_path.replace("\\", "/")
pdf_dest = pdf_path.replace("\\", "/")

compile_script = f"""
import puppeteer from '../frontend/node_modules/puppeteer/lib/puppeteer/puppeteer.js';

async function generate() {{
  const browser = await puppeteer.launch({{
    executablePath: 'C:\\\\Program Files\\\\Google\\\\Chrome\\\\Application\\\\chrome.exe',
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
  console.log('PDF compile finished!');
}}
generate();
"""

script_temp = os.path.join(BASE_DIR, "scripts", "compile_pdf.mjs")
with open(script_temp, "w", encoding="utf-8") as f:
    f.write(compile_script)

res = subprocess.run(["node", script_temp], capture_output=True, text=True)
print("Puppeteer output:", res.stdout)
if res.stderr:
    print("Puppeteer stderr:", res.stderr)

# Verify with PyMuPDF
if os.path.exists(pdf_path):
    doc = pymupdf.open(pdf_path)
    page_count = len(doc)
    rect = doc[0].rect
    print("VERIFICATION SUCCESS:")
    print(f"- Total Pages: {page_count}")
    print(f"- Page 1 Dimensions: {rect.width:.2f} x {rect.height:.2f} points (Exact A4: {rect.width*25.4/72:.1f} x {rect.height*25.4/72:.1f} mm)")
    print(f"- File Size: {os.path.getsize(pdf_path):,} bytes")
    doc.close()
    if os.path.exists(script_temp):
        os.remove(script_temp)
else:
    print("ERROR: PDF was not created!")
