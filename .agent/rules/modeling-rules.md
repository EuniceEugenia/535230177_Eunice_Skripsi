---
trigger: always_on
---

# Modeling Rules for Anti-Gravity AI Agent
## Context
- **Mahasiswa**: Eunice Eugenia Karta (NPM: 535230177)
- **Topik Skripsi**: Prediksi Risiko Penurunan Keaktifan Jemaat Menggunakan Random Forest dan XGBoost pada Gereja Kristus Bogor
- **Domain Kajian**: Data Science / Customer Churn Prediction (Engagement Analytics)

## 1. Coding & Environment Standards
- **Language**: Python 3.10+
- **Code Style**: Bersifat modular, wajib menyertakan docstring, dan mengikuti konvensi PEP 8.
- **Reproducibility**: Setiap komponen acak wajib mendefinisikan `random_state=42` atau `seed=42`.

## 2. Dataset, Komisi, & Temporal Split Pipeline (CRITICAL)
- **Dimensi Dataset Final**: 935 baris (Jemaat Unik Dewasa). Data Anak dan Komisi wajib di-*merge* ke tabel jemaat unik ini.
- **Matriks Fitur (X)**: Gunakan 11 fitur: `Gender`, `Wilayah`, `Total_Hadir_2024` (mulai efektif 10 Nov - 31 Des), `Total_Hadir_2025`, `Active_Months_2025`, `Variability_2025`, `Trend_H2_H1_2025`, `Rasio_Hari_Raya`, `Aktif_Komisi_2025`, `Jumlah_Anak_Aktif_2025`, dan `Anak_Berhenti`. DILARANG KERAS menggunakan fitur "Sesi Ibadah" atau "Jam Check-in".
- **Target Label (Y - Proxy Label)**: Kolom `Risiko_Turun`. Kalkulasikan dengan rumus (Cutoff 19 Juli 2026): 
  - `Rata_2025 = Total_Hadir_2025 / 52`
  - `Rata_2026 = Total_Hadir_2026 / 29`
  - Jemaat Berisiko (1) JIKA `Rata_2025 > 0` AND `Rata_2026 < 0.5 * Rata_2025` AND Jemaat tersebut **TIDAK AKTIF** di Komisi (PW/Usindah) pada 2026. Jika tidak, Aman (0).
- **Fuzzy Matching Alamat**: Wajib menggunakan algoritma Fuzzy String Matching (Levenshtein) dengan ambang batas (threshold) > 90% untuk menautkan data Anak (berdasarkan Alamat) ke data Orang Tua (Umum). Terapkan pendekatan *Household-Level Aggregation* untuk menghindari bias pindah rumah. Alamat yang terlalu pendek (misal "Bogor") tidak boleh di-match.

## 3. Modeling Requirements (No Bias & Class Imbalance)
- **Kandidat Model**: Random Forest Classifier dan XGBoost Classifier berstatus SETARA sebagai kandidat model. Evaluasi keduanya secara adil.
- **Penanganan Class Imbalance (81:19)**: 
  - Saat split data, wajib gunakan `StratifiedKFold` atau `train_test_split` dengan `stratify=y`.
  - Wajib terapkan Class Weighting pada tingkat algoritma: `class_weight='balanced'` untuk Random Forest, dan hitung rasio `scale_pos_weight` untuk XGBoost.
- **Evaluasi Metrik**: Laporkan Accuracy, Precision, Recall, F1-Score, dan ROC-AUC. Fokuskan optimasi dan pelaporan pada nilai **Recall** dan **F1-Score** untuk mendeteksi kelas 1 (Berisiko).

## 4. Explainable AI (XAI) Guidelines
- **Framework**: Menggunakan `shap` (TreeExplainer). Wajib diterapkan pada KEDUA model (RF dan XGBoost) untuk perbandingan.
- **Global Explainability**: Buat SHAP Summary Plot (Beeswarm dan Bar Plot).
- **Local Explainability**: Buat SHAP Waterfall/Force Plot untuk minimal 3 contoh sampel (Berisiko, Aman, Borderline).
- **Export**: Simpan grafik visualisasi di `figures/` dengan nama deskriptif (.png, minimal 300 DPI).