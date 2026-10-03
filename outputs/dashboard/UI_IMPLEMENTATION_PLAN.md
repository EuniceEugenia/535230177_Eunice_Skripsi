# UI IMPLEMENTATION PLAN: GKB DASHBOARD TO STITCH DESIGN

## 1. Executive Summary
Dokumen ini menyajikan rencana strategis untuk mengadaptasi antarmuka visual (UI) dari prototipe Streamlit saat ini agar menyamai standar desain profesional dari Google Stitch, tanpa merusak atau mengubah pipeline metodologi penelitian (data, model, preprocessing, dan metrik). Rencana ini mencakup audit visual, analisis kesenjangan (visual gap), evaluasi tiga strategi implementasi, rancangan fase implementasi, dan analisis risiko, untuk membantu pengambilan keputusan yang tepat pada batas lingkup skripsi akademis.

## 2. Current UI Audit
- **What Streamlit currently provides:** Layout berbasis grid bawaan, komponen interaktif standar (sidebar, form, selectbox, multiselect), tabel responsif (`st.dataframe`), dan metrik statis (`st.metric`). Penggunaan CSS terbatas (unsafe_allow_html) hanya mengubah font dan warna dasar.
- **What Stitch visually provides:** Desain modern bersistem, hierarki visual yang jelas, komponen berbasis kartu (card-based UI) dengan shadow dan border-radius seragam, penggunaan warna institusional (Deep Purple & Magenta) secara fungsional, dan visualisasi data interaktif/modern.
- **Where the visual mismatch comes from:** Batasan native styling Streamlit. Streamlit secara default memiliki margin/padding besar, border kaku, dan komponen navigasi (radio/sidebar) yang tidak bisa dikustomisasi secara mendalam tanpa injeksi CSS yang kompleks (hacky).
- **What can realistically be reproduced in Streamlit:** Palette warna dasar, tipografi (menggunakan Google Fonts), grid dasar (kolom), format tabel sederhana, dan penggantian chart statis menjadi interaktif menggunakan Plotly.
- **What is difficult/impossible to reproduce cleanly:** Animasi mikro, kustomisasi absolut pada komponen native (seperti dropdown box), navigasi sidebar kustom (dengan icon/hover state ala modern web app), dan responsivitas absolut pada semua ukuran perangkat genggam.
- **Is current architecture sufficient?** Ya. Secara fungsional dan akademis, arsitektur saat ini sangat cukup untuk mendemonstrasikan hasil model klasifikasi sesuai objektif skripsi.

## 3. Stitch Design Specification
Berdasarkan "Ecclesia Institutional" Design System:
- **Color:**
  - Primary: `#7A3691` (Deep Purple)
  - Secondary/Risk: `#CD2179` (Magenta)
  - Safe/Positive: `#10B981` (Emerald Green)
  - Background: `#F8F9FA` (Off-white)
  - Surface/Card: `#FFFFFF`
  - Text: `#1F2937` (Dark Gray)
  - Muted Text: `#6B7280`
  - Borders: `#E5E7EB`
- **Typography:**
  - Font families: `Inter`, `Satoshi` (sans-serif)
  - Title hierarchy: H1 (24px, Bold, Primary), H2 (18px, SemiBold), Body (14px, Regular), Labels (12px, Medium)
- **Layout:**
  - Sidebar tetap di kiri (250px)
  - Layout konten terpusat berbasis Grid (max 1200px)
  - Spacing: 16px/24px padding antar elemen
- **Components:**
  - KPI Cards: Berbentuk kotak dengan border tipis, *subtle shadow*, dan warna angka yang tegas.
  - Badges: Pill-shaped untuk status risiko.
  - Tables: Header tebal berwarna primer, baris selang-seling (striped) atau padding rapi.
- **Visual Style:**
  - Border-radius: 8px (Cards & Buttons)
  - Shadows: `0 1px 3px rgba(0,0,0,0.1)`

## 4. Visual Gap Analysis

| Area | Current Streamlit | Stitch Target | Difficulty | Possible in Streamlit? |
|------|-------------------|---------------|------------|--------------------------|
| **Sidebar** | Native radio/selectbox, warna seragam | Menu list modern dengan icon & hover state | Medium | Partially (via CSS hacks) |
| **Header** | Standard Markdown H1-H3 | Custom padding, breadcrumbs, align center/left | Low | Yes |
| **KPI cards** | `st.metric` standar tanpa border tegas | Custom cards dengan icon dan shadow | Medium | Yes (via HTML/CSS atau custom `st.markdown`) |
| **Filters** | Native Streamlit widgets | Inline, clean, styled dropdowns | High | Partially (styled via CSS, but behavior locked) |
| **Tables** | `st.dataframe` standar dengan Pandas Styler | Styled DataGrid dengan pagination kustom | Low | Yes (via `st.dataframe` config / ag-grid) |
| **Charts** | `matplotlib` statis (Pie & Bar) | Interaktif, modern tooltip, warna dinamis | Low | Yes (via `Plotly`) |
| **Member detail** | Kolom teks standar | Card UI dengan pemisah visual antar blok data | Medium | Yes (menggunakan kolom dan container) |
| **SHAP** | Matplotlib Horizontal Bar Chart | Interaktif, label jelas, warna Stitch | Low | Yes (diganti ke `Plotly` bar chart) |
| **Model cards** | Teks `st.info` & `st.warning` | Card layout rapi sejajar tanpa prioritas pemenang | Low | Yes |
| **Spacing** | Default Streamlit (lebar) | Rapat, padat (Compact) | High | Partially (butuh CSS hack menyeluruh) |
| **Typography**| Inter ter-apply global via CSS | Inter + hierarki berat font yang presisi | Medium | Yes (via custom CSS) |
| **Navigation**| Native radio button list | Styled menu links | High | No (tanpa modifikasi hacky) |

## 5. Option A Analysis (Streamlit + CSS + Plotly)
- **Visual Similarity:** Sedang (Mampu mendekati palet warna, tipografi, dan chart, tapi gagal mereplikasi secara presisi di area form widget dan navigasi).
- **Development Effort:** Rendah - Sedang (Injeksi CSS custom dan pergantian `matplotlib` ke `plotly`).
- **Maintainability:** Tinggi (100% Python murni).
- **Risk:** Rendah (Nyaris tidak ada risiko merusak logika backend karena berjalan di satu runtime yang sama).
- **Suitability for Skripsi:** Sangat Tinggi (Sesuai dengan esensi penelitian Data Science).
- **Expected Quality:** Fungsional profesional.

## 6. Option B Analysis (Streamlit + Custom Frontend Components)
- **Visual Similarity:** Tinggi (Menggunakan custom HTML/JS/CSS untuk card, navigasi, dan komponen tabel melalui `st.components.v1`).
- **Development Effort:** Sedang - Tinggi (Harus memisahkan logika rendering ke JS/HTML statis lalu dihubungkan via state).
- **Maintainability:** Sedang (Membutuhkan pengelolaan dua bahasa: Python dan JS/CSS snippets).
- **Dependencies:** Bertambah (Mungkin butuh modul Streamlit-specific komponen pihak ketiga).
- **Suitability for Skripsi:** Cukup (Bisa dilakukan bila presentasi UI diwajibkan setara aplikasi produksi).
- **Risk:** Sedang (State management Streamlit dengan komponen JS pihak ketiga kadang tidak stabil).

## 7. Option C Analysis (Separate Frontend + Python Backend)
- **Visual Similarity:** Sangat Tinggi / Sempurna (100% Pixel Perfect dengan desain Stitch menggunakan React/Next.js + Tailwind).
- **Development Effort:** Sangat Tinggi (Membangun arsitektur API dengan FastAPI, setup frontend Next.js dari awal).
- **Architecture Complexity:** Tinggi (Microservices: Backend server + Frontend server).
- **Debugging & Deployment:** Kompleks (Dua sistem terpisah yang harus di-deploy di cloud berbeda / butuh Docker).
- **Thesis Scope Impact:** **Overengineering.** Skripsi ini adalah skripsi perancangan model prediktif (Data Science), BUKAN rekayasa perangkat lunak full-stack.
- **Risk:** Sangat Tinggi (Banyak variabel baru berpotensi memunculkan bugs CORS, API latency, sinkronisasi state).

## 8. Minimum Viable UI
Tanpa memandang teknologi, struktur aplikasi harus mencakup 4 halaman utama:
1. **Overview:** Total Jemaat (938), Risk Counts, Pie Chart Distribusi.
2. **Priority Jemaat:** Tabel (ID, Wilayah, Probability, Kelas), Filter (Wilayah, Risiko), Search Box.
3. **Detail Jemaat & SHAP:** Fitur Demografi & Historis (Gender, Wilayah, Total_Hadir 2024/2025, Active Mos, Variability, Trend H2-H1), Prediksi Kandidat Setara (RF & XGBoost side-by-side), Plot SHAP individual.
4. **Model Information:** Penjelasan threshold (RF: 0.45, XGB: 0.55), metrik akhir yang valid (Hold-out test Acc, F1, ROC-AUC), dan list 7 locked predictors.

## 9. Recommended Phased Implementation Approach
Dekomposisi pekerjaan disarankan menggunakan **Option A (Streamlit + Advanced CSS + Plotly)** karena aman, cepat, dan sesuai lingkup skripsi.

- **PHASE 0 — Architecture Decision:** Finalisasi penentuan opsi (Misal: Option A).
- **PHASE 1 — Design System (CSS/Theme):** 
  - *Objektif:* Menanamkan file `style.css` global untuk mengatur tipografi, margin, dan base colors.
  - *File affected:* `app/dashboard.py`, `app/style.css`
- **PHASE 2 — Layout & Navigation:**
  - *Objektif:* Membuat kustomisasi sidebar navigasi agar lebih mirip menu Stitch.
- **PHASE 3 — Components & Metrics:**
  - *Objektif:* Membuat fungsi render HTML/CSS untuk KPI Cards menggunakan `st.markdown(html, unsafe_allow_html=True)`.
- **PHASE 4 — Data/Table Refinement:**
  - *Objektif:* Memperbaiki visual tabel menggunakan `st.dataframe(use_container_width=True)` dan color styler.
- **PHASE 5 — Interactive Charts & SHAP (Plotly):**
  - *Objektif:* Mengganti semua rendering visual dari `matplotlib` statis ke grafik interaktif dari `plotly.express` / `plotly.graph_objects`.
- **PHASE 6 — Visual Verification & Polishing:**
  - *Objektif:* Sinkronisasi whitespace dan responsive columns.
- **PHASE 7 — Manual Verification:**
  - *Objektif:* Testing end-to-end dengan panduan manual verification.

## 10. Risks
- **Scope Creep (Semua Opsi):** Menghabiskan berminggu-minggu mengejar kesempurnaan pixel-perfect UI.
- **Implementation Risk (Opt B & C):** Kesulitan mengikat model machine learning `.pkl` dengan React/JS framework.
- **Reproducibility Risk:** Terlalu banyak environment dependencies jika menggunakan Option C.
- **Demo Risk:** Aplikasi terpisah (Option C) dapat gagal saat presentasi sidang jika server API mati/timeout, sementara Option A (Streamlit) menjamin satu kesatuan runtime.

## 11. Manual Verification Plan
Pengecekan akhir harus memvalidasi ID *Golden Test*: **111, 144, 145**.
1. Jalankan dashboard dan buka tab "Detail Jemaat".
2. Cari dan pilih ID 111.
3. Bandingkan Fitur demografi/historis (Misal: 111 adalah Wanita, Wil: 6, Hadir '25: 41).
4. Verifikasi prediksi Random Forest (Prob: 7.17%, Kelas: Aman, Threshold: 0.45).
5. Verifikasi prediksi XGBoost (Prob: 9.95%, Kelas: Aman, Threshold: 0.55).
6. Ulangi untuk ID 144 dan 145.
7. Konfirmasi grafik SHAP muncul dan mencantumkan fitur prediktor yang valid (tanpa fitur bocor seperti Sektor, Usia, dsb.).

## 12. Required Next Decision
Mohon instruksi final dari pengguna mengenai strategi mana yang akan diambil:
- **Pilih OPTION A:** Lanjutkan peningkatan visual secara maksimal di dalam lingkup Streamlit + Plotly. (Sangat Direkomendasikan)
- **Pilih OPTION B:** Lanjutkan dengan framework Streamlit + Modul Custom JS/HTML. (Perlu waktu lebih)
- **Pilih OPTION C:** Ganti total arsitektur ke FastAPI + React/Next.js. (Sangat tidak direkomendasikan untuk ruang lingkup saat ini)
