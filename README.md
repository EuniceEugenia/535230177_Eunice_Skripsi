
# Prediksi Risiko Penurunan Keaktifan Jemaat

### Menggunakan Random Forest dan XGBoost — Gereja Kristus Bogor

> **Skripsi Perancangan** — Eunice Eugenia Karta (NPM: 535230177)
> Program Studi Teknik Informatika, Universitas Tarumanagara

---

## 🚀 Akses Cepat Komponen Program Skripsi

| Komponen | Lokasi / Tautan Akses | Keterangan |
| :--- | :--- | :--- |
| **Program Skripsi Siap Digunakan (Live Web App)** | [https://535230177-eunice-skripsi-six.vercel.app/](https://535230177-eunice-skripsi-six.vercel.app/) | Pratinjau daring aktif (*Vercel Serverless*, teranonimisasi) lengkap dengan 6 menu utama & 6 preset simulasi (`SIM-01`–`SIM-06`). |
| **Program Skripsi Siap Digunakan (Lokal Windows)** | [`run_app.bat`](run_app.bat) | Skrip peluncur satu-klik untuk menjalankan Backend FastAPI (`:8000`) & Frontend React/Vite (`:5173`) sekaligus membuka peramban secara otomatis (bekerja pada *fresh clone* dengan dataset teranonimisasi). |
| **File Instalasi Program** | [`install.bat`](install.bat), [`requirements.txt`](requirements.txt), [`frontend/package.json`](frontend/package.json), [`.env.example`](.env.example) | Skrip instalasi otomatis Windows (membuat `venv`, instalasi dependensi Python & Node.js, serta inisialisasi `.env` lokal). |
| **Manual Pemakaian Program** | [`User_Manual_GKB_Attendance_Risk_Dashboard.pdf`](frontend/public/docs/User_Manual_GKB_Attendance_Risk_Dashboard.pdf) | Buku Panduan Pengguna resmi (26 halaman A4) dilengkapi tangkapan layar aktual; dapat juga diunduh langsung dari menu **Tentang (`/about`)**. |
| **Listing Program** | [`src/analysis/`](src/analysis/), [`backend/`](backend/), [`frontend/src/`](frontend/src/), [`frontend/api/`](frontend/api/), [`scripts/`](scripts/) | Seluruh kode sumber pipeline ML (`01`–`16`), API FastAPI/Serverless, antarmuka React/Vite, pengujian otomatis `pytest`, dan utilitas dokumentasi. |

---

## 📋 Deskripsi Proyek

Perancangan ini bertujuan membangun sistem prediksi dini (*early warning*) untuk mengidentifikasi jemaat yang berisiko mengalami penurunan keaktifan ibadah. Sistem menggunakan data historis kehadiran longitudinal (mulai efektif 10 Nov 2024–2025) dan informasi demografis jemaat sebagai fitur, dengan **Random Forest** dan **XGBoost** sebagai dua kandidat model klasifikasi yang dievaluasi secara setara.

**Label target (`Risiko_Turun`)** didefinisikan berdasarkan penurunan rata-rata kehadiran Hari Minggu lebih dari 50% antara periode 2025 dan s.d. 19 Juli 2026:

```
Rata_2025 = Total_Hadir_2025_Sunday / 52
Rata_2026 = Total_Hadir_2026_Sunday / 29

Risiko_Turun = 1  jika Rata_2025 > 0 DAN Rata_2026 < 0.5 × Rata_2025 DAN jemaat TIDAK AKTIF di Komisi (PW/Usindah) pada 2026
Risiko_Turun = 0  (Aman) jika sebaliknya
```

> ⚠️ `Total_Hadir_2026` **hanya** digunakan untuk membentuk label target dan di-*drop* dari matriks fitur untuk mencegah *data leakage*.

---

## 📁 Struktur Direktori

```
📦 Code/
├── 📂 dataset/
│   ├── 📂 raw/                          # Data mentah asli dari gereja (Laporan, Anak, Remaja, Komisi, Izin)
│   ├── 📂 reference/                    # Data referensi
│   ├── 📂 standardized/                 # Data terstandarisasi (.xlsx)
│   └── 📂 processed/
│       └── dataset_jemaat_final.csv     # Dataset final (935 baris × 8 kolom)
│
├── 📂 figures/                          # Gambar evaluasi & explainability resmi Bab 4 (300 DPI)
├── 📂 src/
│   └── 📂 analysis/
│       ├── 01_generate_dataset.py                # Rekonstruksi dataset murni dari raw Gerejasoft (filter footer Total)
│       ├── feature_engineering.py                # Single Source of Truth (11 fitur, normalisasi, validator upload)
│       ├── training_pipeline.py                  # Modul retraining deterministik, hot-reload, backup & rollback
│       ├── shap_utils.py                         # Modul utilitas TreeExplainer & format SHAP
│       ├── 02_audit_missing_wilayah.py           # Audit missingness & distribusi
│       ├── 03_feature_lock_leakage_audit.py      # Mencegah feature leakage
│       ├── 04_audit_train_test_contamination.py  # Audit contamination
│       ├── 05_preprocessing_pipeline.py          # Data cleaning, OHE (25 kolom), splitting
│       ├── 06_baseline_modeling.py               # Pelatihan model baseline (RF & XGB)
│       ├── 07_final_tuning_and_threshold.py      # Hyperparameter tuning (GridSearchCV) & OOF threshold
│       ├── 08_audit_tuning_threshold.py          # Audit performa train/val
│       ├── 09_final_test_evaluation.py           # Evaluasi akhir di data uji tak terlihat
│       ├── 10_shap_final.py                      # Explainable AI (SHAP)
│       ├── 11_audit_shap_model_integrity.py      # Audit integritas dari explainability
│       ├── 12_export_dashboard_metrics.py        # Ekspor model_metrics.json & dataset_metadata.json dinamis
│       ├── 13_audit_scaling_and_robustness.py    # Audit scale-invariance & multi-seed robustness
│       ├── 14_generate_figures.py                # Visualisasi grafik resolusi tinggi (300 DPI)
│       ├── 15_ueq_analysis.py                    # Analisis evaluasi pengguna (UEQ) & grafik benchmark
│       ├── 16_audit_label_and_imbalance.py       # Audit keselarasan label GKB, sensitivitas, kohort 808, & ablasi imbalance
│       └── generate_visit_template.py            # Pembuatan template lembar kerja TPW (Excel/CSV)
│
├── 📂 scripts/                          # Utilitas generator PDF (User Manual, Lembar Konfirmasi GKB) & flowchart 300 DPI (`generate_flowcharts.py`)
│
├── 📂 outputs/
│   ├── 📂 models/                       # Model terlatih (.pkl) & preprocessor
│   ├── 📂 modeling/                     # Hasil evaluasi, metrik, & confusion matrix
│   ├── 📂 audit/                        # Laporan audit integritas, ablasi imbalance, & lembar verifikasi GKB
│   ├── 📂 backups/                      # Snapshot otomatis & baseline_skripsi untuk rollback 1-klik
│   ├── 📂 dashboard/                    # Hasil komputasi SHAP, metadata dinamis, & dataset dasbor
│   ├── 📂 sheets/                       # Template & sinkronisasi tindak lanjut TPW (Google Sheets)
│   └── 📂 ueq/                          # Hasil analisis kuesioner UEQ teranonimisasi
│
├── 📂 report/                           # Dokumen analisis teknis & evaluasi skripsi
│
├── 📂 backend/                          # Backend API menggunakan FastAPI
├── 📂 frontend/                         # Frontend WebApp menggunakan React (Vite)
├── install.bat                          # Skrip instalasi otomatis 1-klik (Windows)
├── run_app.bat                          # Skrip peluncur aplikasi siap digunakan 1-klik (Windows)
├── .env.example                         # Templat konfigurasi kredensial & secret lokal
├── requirements.txt                     # Daftar dependensi Python
└── README.md                            # Dokumentasi perancangan ini
```

---

## 🗃️ Dataset


| Atribut           | Detail                                                                                                                                                                                                         |
| ------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Sumber**        | Perangkat lunak manajemen gereja "Gerejasoft" pada Gereja Kristus Bogor (GKB) *(Izin resmi penggunaan data telah diberikan melalui Surat Persetujuan Majelis Jemaat GKB No. 526/MGKB-09/2026, terlampir pada naskah skripsi; berkas scan bertanda tangan & stempel basah dikecualikan dari repositori publik demi keamanan dokumen)* |
| **Periode**       | 2024 – 2026                                                                                                                                                                                                   |
| **Dimensi Final** | **935 baris** (jemaat unik)                                                                                                                                                                                    |
| **Format**        | `.csv`                                                                                                                                                                                                         |

### Kolom Dataset Final (Awal)


| Kolom              | Tipe         | Keterangan                                                  |
| -------------------- | -------------- | ------------------------------------------------------------- |
| `Nomor`            | Integer      | ID anonim jemaat (tidak mengandung nama/identitas)          |
| `Gender`           | Kategorikal  | Jenis kelamin jemaat (encoded)                              |
| `Alamat`           | String       | Alamat jemaat (digunakan untuk algoritma Fuzzy Matching)    |
| `Wilayah`          | Kategorikal  | Wilayah domisili jemaat (encoded, dirahasiakan)             |
| `Total_Hadir_2024` | Integer      | Total kehadiran ibadah (mulai efektif 10 Nov - 31 Des 2024) |
| `Total_Hadir_2025` | Integer      | Total kehadiran ibadah sepanjang 2025 (Hari Minggu)         |
| `Total_Hadir_2026` | Integer      | Total kehadiran Jan–19 Jul 2026*(hanya untuk label)*       |
| `Risiko_Turun`     | Binary (0/1) | **Label target** — 1=Berisiko, 0=Aman                      |

### Matriks Fitur Final (X) - 11 Fitur

1. `Gender` (Kategorikal)
2. `Wilayah` (Kategorikal)
3. `Total_Hadir_2024` (Numerik) — Terhitung mulai masa efektif absensi (10 November 2024).
4. `Total_Hadir_2025` (Numerik)
5. `Active_Months_2025` (Numerik)
6. `Variability_2025` (Numerik)
7. `Trend_H2_H1_2025` (Numerik)
8. `Rasio_Hari_Raya` (Numerik) — proporsi kehadiran dari total 9 Hari Raya (Rabu Abu, Minggu Palma, Kamis Putih, Jumat Agung, Paskah, Kenaikan Yesus Kristus, Pentakosta, Natal, dan Malam Tahun Baru)
9. `Total_Hadir_Komisi_2025` (Numerik) — Akumulasi frekuensi kehadiran jemaat pada kegiatan ibadah Komisi (Persekutuan Wanita / Usia Indah) sepanjang tahun 2025.
10. `Jumlah_Anak_Aktif_2025` (Numerik) — Jumlah anak/remaja yang tertaut dengan jemaat ini (via *Fuzzy String Matching* Levenshtein > 90% dengan kamus normalisasi alamat `ADDRESS_ACRONYMS`) yang rutin hadir di ibadah tahun 2025.
11. `Anak_Berhenti` (Biner) — Apakah ada anak/remaja dari jemaat ini yang tiba-tiba berhenti hadir di tahun 2025 (churn).

> ⚠️ Fitur "Sesi Ibadah" dan "Jam Check-in" **tidak digunakan** dalam perancangan ini. Pasca-encoding (`OneHotEncoder(handle_unknown='ignore', sparse_output=False)`), 11 fitur tersebut membentuk tepat **25 kolom matriks fitur**: 2 kategori `Gender` (`Pria`, `Wanita`), 14 kategori `Wilayah` (`1` s.d. `12`, `LK`, `Unknown`), dan 9 fitur numerik/biner.

### Distribusi Label


| Kelas         | Jumlah | Proporsi |
| --------------- | -------- | ---------- |
| 0 — Aman     | 753    | 80.53%   |
| 1 — Berisiko | 182    | 19.47%   |

> **Imbalance ratio ≈ 81:19 (4.12 : 1)** → ditangani dengan *class weighting* pada kedua model (`class_weight='balanced'` untuk Random Forest dan `scale_pos_weight=4.123` untuk XGBoost).

---

## 🤖 Model & Konfigurasi

### A. Random Forest


| Parameter      | Keterangan                                                        |
| ---------------- | ------------------------------------------------------------------- |
| `class_weight` | `'balanced'` (Bobot penalti kelas Berisiko: 2.561 vs Aman: 0.621) |
| `random_state` | 42 (Reproducibility)                                              |
| `threshold`    | 0.45 (Optimal dari 5-Fold Cross-Validation)                       |

### B. XGBoost


| Parameter          | Keterangan                                          |
| -------------------- | ----------------------------------------------------- |
| `scale_pos_weight` | 4.123 (Rasio 602 sampel Aman / 146 sampel Berisiko) |
| `random_state`     | 42 (Reproducibility)                                |
| `threshold`        | 0.55 (Optimal dari 5-Fold Cross-Validation)         |

Kedua model dituning secara ekstensif menggunakan `GridSearchCV` di pipeline `07`.

---

## 📊 Metrik Evaluasi


| Metrik       | Rumus                     | Prioritas     |
| -------------- | --------------------------- | --------------- |
| **Recall**   | `TP / (TP + FN)`          | ⭐⭐⭐ Utama  |
| **F1-Score** | `2 × (P × R) / (P + R)` | ⭐⭐⭐ Utama  |
| Precision    | `TP / (TP + FP)`          | ⭐⭐ Sekunder |
| Accuracy     | `(TP+TN) / Total`         | ⭐ Pelengkap  |
| ROC-AUC      | Luas kurva ROC            | ⭐⭐ Sekunder |

> **Mengapa Recall diprioritaskan?** False Negative (jemaat berisiko yang tidak terdeteksi) berdampak lebih fatal — gereja kehilangan kesempatan intervensi pastoral secara proaktif.

### Hasil Evaluasi Data Uji (Test Set, N = 187)

Evaluasi dilakukan secara adil (*head-to-head*) pada data uji tak terlihat (20% holdout, 151 Aman vs 36 Berisiko):


| Metrik Evaluasi                   | Random Forest (Tuned) |  XGBoost (Tuned)  |
| :---------------------------------- | :---------------------: | :------------------: |
| **Ambang Keputusan (Threshold)**  |       **0.45**       |      **0.55**      |
| **Recall (Kelas 1 - Berisiko)**   |  **83.33%** (30/36)  | **86.11%** (31/36) |
| **F1-Score (Kelas 1 - Berisiko)** |      **0.6061**      |     **0.6019**     |
| Precision (Kelas 1 - Berisiko)    |    47.62% (30/63)    |   46.27% (31/67)   |
| Accuracy                          |        79.14%        |       78.07%       |
| Specificity (Kelas 0 - Aman)      |   78.15% (118/151)   |  76.16% (115/151)  |
| ROC-AUC                           |        0.8756        |       0.8717       |
| PR-AUC (Average Precision)        |        0.5953        |       0.5585       |

> **Verifikasi Standar Label & Studi Ablasi Imbalance:** Usulan 11 indikator dan rumusan kategori status (`Berisiko`, `Aman`, `Tidak Aktif`) telah memperoleh **konfirmasi tertulis dan stempel resmi Ketua Umum Majelis Jemaat GKB (Pdt. Andreas Pilipus, M.Th.) pada 9 Desember 2026**. Dokumentasi bukti empiris lengkap (keselarasan 97,80% dengan kriteria absen ≥ 8 minggu GKB, sensitivitas ambang 30%–70%, audit kohort aktif $N = 808$, serta perbandingan 5 strategi *class imbalance*) tersedia pada [Justifikasi_Label_dan_Class_Imbalance.md](report/Justifikasi_Label_dan_Class_Imbalance.md) dan dapat ditinjau langsung pada menu **Informasi Model → Metodologi & Audit** serta **Simulasi Prediksi** (`/models?tab=simulasi`).

---

## 🔍 Explainability (SHAP)

Analisis SHAP menggunakan **TreeExplainer** diterapkan pada **kedua model** untuk transparansi dan interpretabilitas. Pipeline `10` secara otomatis menghasilkan nilai SHAP dan menyimpannya di folder `outputs/dashboard/` untuk di-render oleh Frontend WebApp.

---

## 👥 Evaluasi Pengalaman Pengguna (UEQ)

Pengujian dengan calon pengguna akhir ($N = 10$ responden: 7 Majelis Jemaat, 1 Bagian Tata Usaha, 1 Rohaniwan, dan 1 Penguji/Evaluator Eksternal) menggunakan instrumen **User Experience Questionnaire (UEQ)** 26 butir (skala simetris `-3` s.d. `+3`) menghasilkan ringkasan berikut (rincian lengkap pada [Analisis_Evaluasi_UEQ.md](report/Analisis_Evaluasi_UEQ.md)):


| Skala UEQ                       | Rata-rata (*Mean*) | Simpangan Baku (*SD*) | Kategori Benchmark (*Schrepp et al., 2017*) |
| :-------------------------------- | :------------------: | :---------------------: | :-------------------------------------------: |
| **Attractiveness** (Daya Tarik) |       +1.47       |         0.87         |                Above Average                |
| **Perspicuity** (Kejelasan)     |       +0.65       |         1.07         |                Below Average                |
| **Efficiency** (Efisiensi)      |       +1.85       |         0.87         |                  Excellent                  |
| **Dependability** (Ketepatan)   |       +1.45       |         0.70         |                Above Average                |
| **Stimulation** (Stimulasi)     |       +1.55       |         0.86         |                  Excellent                  |
| **Novelty** (Kebaruan)          |       +1.70       |         0.90         |                  Excellent                  |

> **Ringkasan Kualitas Tingkat Tinggi**: *Attractiveness* (+1.47), *Pragmatic Quality* (+1.32), dan *Hedonic Quality* (+1.63).

---

## 🛠️ Teknologi & Library Utama

Sistem ini dibangun menggunakan arsitektur pemisahan *backend* (pengolahan AI) dan *frontend* (antarmuka pengguna), dengan ragam dependensi sebagai berikut:

### 1. Data Science & Machine Learning (Python)

- **`pandas` & `numpy`**: Digunakan untuk manipulasi data mentah, matriks ketidakhadiran, serta transformasi fitur tabular.
- **`scikit-learn`**: Menyediakan *Random Forest Classifier*, modul pembagian data (*train_test_split* dengan stratifikasi), metrik evaluasi (F1-score, Recall, Confusion Matrix), dan *StandardScaler/OneHotEncoder*.
- **`xgboost`**: Library implementasi algoritma Gradient Boosting berkinerja tinggi, yang optimal untuk klasifikasi data tidak seimbang.
- **`shap` (SHapley Additive exPlanations)**: Digunakan untuk membuat model *TreeExplainer*, membedah kontribusi individual masing-masing fitur terhadap hasil prediksi *(Global & Local Interpretability)*.
- **`thefuzz`**: Menerapkan algoritma *Fuzzy String Matching* (Levenshtein distance) untuk melakukan *Record Linkage* penggabungan data jemaat Umum dan Anak berdasarkan kedekatan alamat.

### 2. Backend Server & API

- **`FastAPI` & `python-multipart`**: Framework web modern berkinerja tinggi berbasis *Python* untuk mendirikan server API, menangani unggah berkas multi-part (`/admin`), dan menjembatani komunikasi antara antarmuka React dengan model prediksi (`.pkl`).
- **`Uvicorn`**: Server ASGI super cepat untuk menjalankan aplikasi web FastAPI secara asinkron.
- **`openpyxl`**: Library pengolah spreadsheet sisi server untuk membaca berkas Excel mentah Gerejasoft dan menghasilkan templat `.xlsx` (`Template_Dataset_GKB_11Fitur.xlsx` & `Template_Kunjungan_TPW.xlsx`).

### 3. Frontend WebApp & Visualisasi (Javascript)

- **`React.js` dengan `Vite`**: *Library* reaktif untuk membangun antarmuka pengguna interaktif (SPA) yang cepat. Vite digunakan sebagai *build tool* (bundler) yang sangat ringan dan kilat.
- **`TailwindCSS`**: *Framework* CSS berbasis *utility-first* untuk proses desain UI yang responsif dan konsisten dengan sangat cepat.
- **`Plotly.js` (`react-plotly.js`)**: *Library* diagram/grafik interaktif untuk merender visualisasi komposisi kelas prediksi, metrik evaluasi, kurva ROC, serta kontribusi SHAP global dan lokal (*waterfall*).
- **`lucide-react`**: Kumpulan set ikon vektor profesional.

### 4. Deployment & Hosting

- **`Vercel`**: *Platform cloud hosting* mutakhir untuk men-deploy frontend web berbasis *React/Vite* secara otomatis (CI/CD) dari repositori Git, menawarkan CDN global yang efisien.

---

## ⚙️ Cara Menjalankan

### Opsi A — Instalasi & Peluncuran Cepat 1-Klik (Windows)

Cocok untuk menjalankan aplikasi secara langsung pada hasil *fresh clone* repositori publik (otomatis menggunakan artefak model terlatih dan dataset teranonimisasi di `frontend/outputs/dashboard/`):

1. Klik ganda atau jalankan **`install.bat`** untuk membuat virtual environment (`venv`), menginstal dependensi Python (`requirements.txt`) dan Frontend (`npm install`), serta menginisialisasi berkas `.env` lokal secara aman.
2. Klik ganda atau jalankan **`run_app.bat`** untuk menyalakan Backend FastAPI (`http://127.0.0.1:8000`) dan Frontend React/Vite (`http://localhost:5173`) lalu membuka aplikasi otomatis di peramban.

> **Pratinjau Daring Tanpa Instalasi**: Aplikasi juga dapat diakses langsung di **[https://535230177-eunice-skripsi-six.vercel.app/](https://535230177-eunice-skripsi-six.vercel.app/)** dengan panduan operasional lengkap pada **[User_Manual_GKB_Attendance_Risk_Dashboard.pdf](frontend/public/docs/User_Manual_GKB_Attendance_Risk_Dashboard.pdf)**.

### Opsi B — Instalasi & Eksekusi Manual (Terminal)

#### 1. Persiapan Environment

```bash
# Buat virtual environment
python -m venv venv

# Aktifkan virtual environment
# Windows:
venv\Scripts\activate

# Install dependensi
pip install -r requirements.txt

# Konfigurasi environment lokal (salin template lalu WAJIB ganti nilai placeholder hash & secret)
copy .env.example .env
```

> ⚠️ Jika menyalin `.env.example` secara manual, pastikan nilai `REPLACE_WITH_YOUR_BCRYPT_HASH` dan `REPLACE_WITH_64_HEX_RANDOM_SECRET` diganti menggunakan perintah Python pada komentar `.env.example` agar proses autentikasi berjalan valid.

#### 2. Jalankan Pipeline Berurutan *(Opsional — Hanya Jika Memiliki Dataset Mentah Gerejasoft)*

```bash
python src/analysis/01_generate_dataset.py
python src/analysis/02_audit_missing_wilayah.py
python src/analysis/03_feature_lock_leakage_audit.py
python src/analysis/04_audit_train_test_contamination.py
python src/analysis/05_preprocessing_pipeline.py
python src/analysis/06_baseline_modeling.py
python src/analysis/07_final_tuning_and_threshold.py
python src/analysis/08_audit_tuning_threshold.py
python src/analysis/09_final_test_evaluation.py
python src/analysis/10_shap_final.py
python src/analysis/11_audit_shap_model_integrity.py
python src/analysis/12_export_dashboard_metrics.py
python src/analysis/13_audit_scaling_and_robustness.py
python src/analysis/14_generate_figures.py
python src/analysis/15_ueq_analysis.py
python src/analysis/16_audit_label_and_imbalance.py
python scripts/build_expert_verification_pdf.py
```

#### 3. Menjalankan Backend API (FastAPI)

```bash
uvicorn backend.main:app --reload --port 8000
```

Backend akan aktif di `http://localhost:8000`. Dokumentasi interaktif Swagger API tersedia di `http://localhost:8000/docs`.

#### 4. Menjalankan Frontend WebApp (React / Vite)

```bash
cd frontend
npm install
npm run dev
```

Dashboard akan aktif di `http://localhost:5173`.
Atur akun login terpusat GKB melalui berkas `.env` lokal (berdasarkan templat [.env.example](.env.example)):

- `DASHBOARD_ADMIN_EMAIL`: email akun operasional terpusat.
- `DASHBOARD_ADMIN_PASSWORD_HASH`: *bcrypt hash* kata sandi akun.
- `DASHBOARD_SESSION_SECRET`: kunci acak 64-heksadesimal untuk penandatanganan *cookie* sesi HMAC pada deployment Vercel Serverless.

> **Catatan Arsitektur Pembaruan Data (*Rolling-Window Retraining*) & Mode Daring Vercel:** Sistem ini menggunakan klasifikasi biner tabular supervisi (*non-time-series*). Fitur unggah dataset baru (Mode 1 CSV/XLSX & Mode 2 Ekspor Mentah Gerejasoft otomatis membaca tanggal & minggu aktual + opsi replikasi baseline skripsi), peringatan *cold-start* jemaat baru, pelatihan ulang RF & XGBoost, *hot-reload*, *rollback* ke baseline skripsi, serta simulasi prediksi angka kustom bebas secara *real-time* berjalan penuh pada server backend FastAPI lokal. Pada deployment Vercel Serverless (*read-only*), modul `/admin` berjalan dalam mode *Validate & Preview*, sedangkan pada **Simulasi Prediksi (`/models?tab=simulasi`)**, seluruh **6 preset skenario uji (`SIM-01` s.d. `SIM-06`)** dapat langsung dijalankan secara daring (dengan hasil probabilitas RF/XGB dan Top-10 TreeSHAP pra-komputasi).

#### 5. Menjalankan Automated Test Suite & Linting

```bash
# Backend automated test suite (10 kasus uji; portabel pada fresh clone publik, test raw Excel otomatis skip jika dataset mentah tidak tersedia)
pytest backend -v

# Python linting
ruff check backend src scripts frontend/api

# Frontend linting & production build
cd frontend
npm run lint
npm run build
```

Mencakup **10 kasus uji otomatis `pytest`** untuk pengujian autentikasi, proteksi SSRF tautan Google Sheets, tanda tangan sesi HMAC, resolusi kolom `Alamat` opsional dari Google Sheets TPW (`test_auth_api.py`), *golden contract* API & paritas lokal vs Vercel (`test_golden_api.py`), validasi/retrain/rollback `/admin`, inferensi `/api/predict/single`, serta preset simulasi serverless Vercel (`test_admin_and_predict.py`).

---

## 🔒 Privasi & Etika Data

- **Izin Resmi**: Sumber data mentah didapatkan secara sah dari sistem Gerejasoft berdasarkan Surat Persetujuan Penggunaan Data Majelis Jemaat GKB No. 526/MGKB-09/2026 (terlampir pada naskah skripsi; berkas scan bertanda tangan dan stempel asli dikecualikan dari repositori publik).
- **Anonimisasi**: ID jemaat hanya menggunakan kolom `Nomor` tanpa nama lengkap atau identitas pribadi. Berkas `outputs/modeling/phase_final/*_oof_predictions.csv` hanya memuat 2 kolom numerik anonim (`OOF_Prob`, `y_true`) tanpa ID maupun *quasi-identifier*.
- **Kerahasiaan Alamat & Geospasial (Repositori Publik)**: Wilayah direpresentasikan dalam bentuk *encoded category* (`1`–`12`, `LK`, `Unknown`). Pada repositori publik GitHub, artefak `frontend/outputs/dashboard/dashboard_data.csv`, tangkapan layar, Buku Panduan (26 halaman), dan deployment Vercel, seluruh kolom `Alamat` disamarkan secara otomatis menjadi `"Dirahasiakan (Privasi Jemaat)"`, sementara berkas mentah, rekaman demo lokal (`.mp4`), konfigurasi `.env`, dan tabel lokal ber-alamat (`outputs/dashboard/dashboard_data.csv`, `outputs/sheets/private/`) dikecualikan melalui `.gitignore`. Untuk kebutuhan pelayanan internal, apabila pengurus GKB menautkan Google Sheets TPW privat yang memuat kolom opsional `Alamat`, halaman Detail Jemaat (`/member`) dapat menampilkan alamat jemaat secara dinamis dari lembar kerja tersebut tanpa pernah menyimpan data alamat di repositori Git.
- **Sinkronisasi Artefak Template TPW (`sheets/`)**: Template kunjungan (`Template_Kunjungan_TPW.xlsx` dan `kunjungan_tpw.csv`) disinkronkan di 3 lokasi secara terencana—`outputs/sheets/` (output pipeline lokal), `frontend/outputs/sheets/` (dipaketkan ke fungsi Vercel Serverless via `vercel.json`), dan `frontend/public/sheets/` (unduhan statis langsung di peramban).
- Data hanya digunakan untuk keperluan akademis perancangan skripsi ini.

---

## 👩‍💻 Informasi Penulis


|                      |                                 |
| ---------------------- | --------------------------------- |
| **Nama**             | Eunice Eugenia Karta            |
| **NPM**              | 535230177                       |
| **Program Studi**    | Teknik Informatika              |
| **Universitas**      | Universitas Tarumanagara        |
| **Dosen Pembimbing** | Lely Hiryanto, ST., M.Sc., PhD. |
| **Tahun Akademik**   | 2026/2027                       |
