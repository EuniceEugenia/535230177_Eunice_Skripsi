# Prediksi Risiko Penurunan Keaktifan Jemaat

### Menggunakan Random Forest dan XGBoost — Gereja Kristus Bogor

> **Skripsi Perancangan** — Eunice Eugenia Karta (NPM: 535230177)
> Program Studi Sistem Informasi, Universitas Tarumanagara

---

## 📋 Deskripsi Proyek

Perancangan ini bertujuan membangun sistem prediksi dini (*early warning*) untuk mengidentifikasi jemaat yang berisiko mengalami penurunan keaktifan ibadah. Sistem menggunakan data historis kehadiran longitudinal (2024–2025) dan informasi demografis jemaat sebagai fitur, dengan **Random Forest** dan **XGBoost** sebagai dua kandidat model klasifikasi yang dievaluasi secara setara.

**Label target (`Risiko_Turun`)** didefinisikan berdasarkan penurunan rata-rata kehadiran lebih dari 50% antara periode 2025 dan awal 2026:

```
Rata_2025 = Total_Hadir_2025 / 12
Rata_2026 = Total_Hadir_2026 / 7

Risiko_Turun = 1  jika Rata_2025 > 0 DAN Rata_2026 < 0.5 × Rata_2025
Risiko_Turun = 0  (Aman) jika sebaliknya
```

> ⚠️ `Total_Hadir_2026` **hanya** digunakan untuk membentuk label target dan di-*drop* dari matriks fitur untuk mencegah *data leakage*.

---

## 📁 Struktur Direktori

```
📦 Code/
├── 📂 dataset/
│   ├── 📂 raw/                          # Data mentah dari sistem absensi GKB
│   │   ├── attendance_2024.xls.xlsx     # Rekap kehadiran jemaat tahun 2024
│   │   ├── attendance_2025.xls.xlsx     # Rekap kehadiran jemaat tahun 2025
│   │   └── attendance_2026.xls.xlsx     # Rekap kehadiran jemaat Jan–Jul 2026
│   └── 📂 processed/
│       ├── dataset_jemaat_final.csv     # Dataset final (938 baris × 7 kolom)
│       └── dataset_jemaat_final.xlsx    # Versi Excel dataset final
│
├── 📂 notebooks/
│   ├── 01_EDA.ipynb                     # Eksplorasi & visualisasi data awal
│   ├── 02_Preprocessing.ipynb           # Pembersihan & encoding fitur
│   ├── 03_FeatureEngineering.ipynb      # Konstruksi label & pemisahan fitur/target
│   ├── 04_ModelTraining.ipynb           # Pelatihan RF & XGBoost + evaluasi metrik
│   └── 05_SHAP.ipynb                    # Analisis explainability dengan SHAP
│
├── 📂 models/
│   ├── random_forest_model.pkl          # Model Random Forest terlatih
│   ├── xgboost_model.pkl                # Model XGBoost terlatih
│   ├── X_train.pkl                      # Fitur data latih
│   ├── X_test.pkl                       # Fitur data uji
│   ├── y_train.pkl                      # Label data latih
│   ├── y_test.pkl                       # Label data uji
│   └── feature_names.pkl                # Nama-nama fitur yang digunakan
│
├── 📂 figures/                          # Grafik hasil evaluasi & SHAP (≥300 DPI)
│   ├── confusion_matrix_comparison.png
│   ├── roc_auc_comparison.png
│   ├── shap_rf_bar.png
│   └── shap_rf_beeswarm.png
│
├── 📂 report/                           # Laporan & dokumentasi tambahan
├── 📂 app/                              # (Opsional) Antarmuka aplikasi
├── requirements.txt                     # Daftar dependensi Python
├── extract_pdf.py                       # Skrip utilitas ekstraksi data PDF
└── README.MD                            # Dokumentasi proyek ini
```

---

## 🗃️ Dataset

| Atribut                 | Detail                                                 |
| ----------------------- | ------------------------------------------------------ |
| **Sumber**        | Sistem absensi digital Gereja Kristus Bogor (GKB)      |
| **Periode**       | Januari 2024 – Juli 2026                              |
| **Dimensi Final** | **938 baris** (jemaat unik) × **7 kolom** |
| **Format**        | `.csv` dan `.xlsx`                                 |

### Kolom Dataset Final

| Kolom                | Tipe         | Keterangan                                           |
| -------------------- | ------------ | ---------------------------------------------------- |
| `Nomor`            | Integer      | ID anonim jemaat (tidak mengandung nama/identitas)   |
| `Gender`           | Kategorikal  | Jenis kelamin jemaat (encoded)                       |
| `Wilayah`          | Kategorikal  | Wilayah domisili jemaat (encoded, dirahasiakan)      |
| `Total_Hadir_2024` | Integer      | Total kehadiran ibadah sepanjang 2024                |
| `Total_Hadir_2025` | Integer      | Total kehadiran ibadah sepanjang 2025                |
| `Total_Hadir_2026` | Integer      | Total kehadiran Jan–Jul 2026*(hanya untuk label)* |
| `Risiko_Turun`     | Binary (0/1) | **Label target** — 1=Berisiko, 0=Aman         |

### Distribusi Label

| Kelas         | Jumlah | Proporsi |
| ------------- | ------ | -------- |
| 0 — Aman     | 742    | ~79%     |
| 1 — Berisiko | 196    | ~21%     |

> **Imbalance ratio ≈ 79:21** → ditangani dengan *class weighting* pada kedua model.

---

## 🔬 Metodologi

### Pipeline Perancangan

```
Data Mentah (Raw)
      │
      ▼
01_EDA.ipynb              ← Eksplorasi distribusi, missing values, outlier
      │
      ▼
02_Preprocessing.ipynb    ← Encoding Gender & Wilayah, cleaning
      │
      ▼
03_FeatureEngineering.ipynb
      │  ├─ Konstruksi label Risiko_Turun dari Total_Hadir_2026
      │  ├─ Drop Total_Hadir_2026 dari Feature Matrix (X)
      │  └─ Temporal Split: Fitur (2024-2025) → Target (proxy 2026)
      │
      ▼
04_ModelTraining.ipynb
      │  ├─ Stratified Train-Test Split (80:20, stratify=y)
      │  ├─ Random Forest  (class_weight='balanced')
      │  ├─ XGBoost        (scale_pos_weight = 593/157 ≈ 3.78)
      │  └─ Evaluasi: Accuracy, Precision, Recall, F1, ROC-AUC
      │
      ▼
05_SHAP.ipynb             ← Global & Local Explainability (TreeExplainer)
      │
      ▼
figures/                  ← Output visualisasi (.png, ≥300 DPI)
```

### Matriks Fitur (X)

| Fitur                | Tipe                  |
| -------------------- | --------------------- |
| `Gender`           | Kategorikal (encoded) |
| `Wilayah`          | Kategorikal (encoded) |
| `Total_Hadir_2024` | Numerik               |
| `Total_Hadir_2025` | Numerik               |

> ⚠️ Fitur "Sesi Ibadah" dan "Jam Check-in" **tidak digunakan** dalam perancangan ini.

---

## 🤖 Model & Konfigurasi

### A. Random Forest

| Parameter        | Nilai          | Keterangan                                  |
| ---------------- | -------------- | ------------------------------------------- |
| `n_estimators` | 100            | Jumlah pohon                                |
| `max_features` | `'sqrt'`     | √4 ≈ 2 fitur dipilih acak tiap split      |
| `class_weight` | `'balanced'` | Bobot kelas Berisiko ≈ 3.79× lebih tinggi |
| `random_state` | 42             | Reproducibility                             |

**Cara kerja:**

1. **Bootstrap Sampling** — setiap pohon mendapat sampel acak dengan pengembalian
2. **Random Feature Selection** — hanya √p = √4 = **2 fitur** dipilih tiap split
3. **Gini Impurity** — kriteria pemilihan split terbaik: `1 - Σ(pᵢ)²`
4. **Majority Voting** — 100 pohon voting, mayoritas menentukan prediksi akhir

### B. XGBoost

| Parameter              | Nilai               | Keterangan                         |
| ---------------------- | ------------------- | ---------------------------------- |
| `n_estimators`       | 100                 | Jumlah pohon boosting              |
| `learning_rate` (η) | 0.1                 | Laju pembaruan prediksi            |
| `scale_pos_weight`   | `593/157 ≈ 3.78` | Bobot kelas Berisiko pada gradient |
| `reg_lambda` (λ)    | 1                   | L2 regularization                  |
| `random_state`       | 42                  | Reproducibility                    |

**Cara kerja:**

1. **Prediksi Awal F₀** — log-odds proporsi kelas: `log(p₀ / (1−p₀))`
2. **Gradient & Hessian** — `g = −(y − p)` dan `h = p(1−p)` per data point
3. **Gain XGBoost** — memilih split terbaik berbasis g dan h (Newton's method)
4. **Output Leaf** — `w* = −Σg / (Σh + λ)`
5. **Update Prediksi** — `Fₜ = Fₜ₋₁ + η × output_pohon_t` (diulang 100×)

---

## 📊 Metrik Evaluasi

| Metrik             | Rumus                       | Prioritas     |
| ------------------ | --------------------------- | ------------- |
| **Recall**   | `TP / (TP + FN)`          | ⭐⭐⭐ Utama  |
| **F1-Score** | `2 × (P × R) / (P + R)` | ⭐⭐⭐ Utama  |
| Precision          | `TP / (TP + FP)`          | ⭐⭐ Sekunder |
| Accuracy           | `(TP+TN) / Total`         | ⭐ Pelengkap  |
| ROC-AUC            | Luas kurva ROC              | ⭐⭐ Sekunder |

> **Mengapa Recall diprioritaskan?** False Negative (jemaat berisiko yang tidak terdeteksi) berdampak lebih besar — gereja kehilangan kesempatan intervensi pastoral tepat waktu.

---

## 🔍 Explainability (SHAP)

Analisis SHAP menggunakan **TreeExplainer** diterapkan pada **kedua model** untuk transparansi dan interpretabilitas.

| Visualisasi          | File                         | Keterangan                                    |
| -------------------- | ---------------------------- | --------------------------------------------- |
| SHAP Bar Plot        | `shap_rf_bar.png`          | Rata-rata kontribusi fitur secara global (RF) |
| SHAP Beeswarm        | `shap_rf_beeswarm.png`     | Distribusi nilai SHAP per fitur (RF)          |
| Waterfall/Force Plot | *(dihasilkan di notebook)* | Penjelasan prediksi individual (≥3 sampel)   |

**Sampel untuk Local Explainability:**

- 1 jemaat **Berisiko** (TP)
- 1 jemaat **Aman** (TN)
- 1 jemaat **Borderline** (probabilitas ≈ 0.45–0.55)

---

## ⚙️ Cara Menjalankan

### 1. Persiapan Environment

```bash
# Clone repository
git clone <url-repo>

# Buat virtual environment
python -m venv venv

# Aktifkan virtual environment
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

# Install dependensi
pip install -r requirements.txt
```

### 2. Jalankan Notebook Secara Berurutan

```bash
jupyter notebook
```

| Urutan | Notebook                        | Output                          |
| ------ | ------------------------------- | ------------------------------- |
| 1️⃣  | `01_EDA.ipynb`                | Visualisasi distribusi data     |
| 2️⃣  | `02_Preprocessing.ipynb`      | Data bersih + encoded           |
| 3️⃣  | `03_FeatureEngineering.ipynb` | `dataset_jemaat_final.csv`    |
| 4️⃣  | `04_ModelTraining.ipynb`      | Model`.pkl` + metrik evaluasi |
| 5️⃣  | `05_SHAP.ipynb`               | Grafik SHAP di`figures/`      |

---

## 🛠️ Dependensi Utama

| Library          | Versi    | Kegunaan                               |
| ---------------- | -------- | -------------------------------------- |
| `pandas`       | ≥2.0.0  | Manipulasi data tabular                |
| `numpy`        | ≥1.24.0 | Operasi numerik                        |
| `scikit-learn` | ≥1.3.0  | Random Forest, preprocessing, evaluasi |
| `xgboost`      | ≥2.0.0  | XGBoost Classifier                     |
| `shap`         | ≥0.44.0 | Explainable AI (TreeExplainer)         |
| `matplotlib`   | ≥3.7.0  | Visualisasi                            |
| `seaborn`      | ≥0.12.0 | Visualisasi statistik                  |
| `joblib`       | ≥1.3.0  | Persistensi model                      |
| `openpyxl`     | ≥3.1.0  | Membaca file`.xlsx`                  |

---

## 🔒 Privasi & Etika Data

- **Anonimisasi**: ID jemaat hanya menggunakan kolom `Nomor` tanpa nama atau identitas pribadi.
- **Kerahasiaan Geospasial**: Wilayah direpresentasikan dalam bentuk *encoded category*, bukan nama lokasi asli.
- Data hanya digunakan untuk keperluan akademis perancangan skripsi ini.

---

## 📌 Catatan Penting

> ⚠️ **Mencegah Data Leakage**: Kolom `Total_Hadir_2026` **HANYA** digunakan untuk mengkonstruksi label `Risiko_Turun` di `03_FeatureEngineering.ipynb`. Kolom ini wajib di-*drop* dari matriks fitur (X) sebelum proses modeling.

> 📌 **Reproducibility**: Semua komponen acak menggunakan `random_state=42`.

> 📌 **Imbalance Handling**: Penanganan imbalance dilakukan di tingkat algoritma (*class weighting*), bukan *oversampling* (SMOTE tidak digunakan).

---

## 👩‍💻 Informasi Penulis

|                         |                          |
| ----------------------- | ------------------------ |
| **Nama**          | Eunice Eugenia Karta     |
| **NPM**           | 535230177                |
| **Program Studi** | Teknik Informatika       |
| **Universitas**   | Universitas Tarumanagara |
| **Tahun**         | 2026                     |
