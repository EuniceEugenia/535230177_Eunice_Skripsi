---
trigger: always_on
---

# Modeling Rules for Anti-Gravity AI Agent
## Context
- **Mahasiswa**: Eunice Eugenia Karta (NPM: 535230177)
- **Topik Skripsi**: Implementasi Explainable Artificial Intelligence untuk Prediksi Risiko Penurunan Keaktifan Jemaat Menggunakan Random Forest dan XGBoost pada Gereja Kristus Bogor
- **Domain Kajian**: Data Science / Customer Churn Prediction (Engagement Analytics)

## 1. Coding & Environment Standards
- **Language**: Python 3.10+
- **Code Style**: Bersifat modular, wajib menyertakan docstring pada setiap fungsi, dan mengikuti konvensi PEP 8.
- **Reproducibility**: Setiap komponen acak wajib mendefinisikan `random_state=42` atau `seed=42` (misal: train_test_split, Random Forest, XGBoost, K-Fold).

## 2. Dataset & Preprocessing Pipeline
- **Raw Data Isolation**: Dilarang keras memodifikasi atau menimpa berkas asli di dalam folder `dataset/raw/`.
- **Feature Engineering Plan**: 
  - Transformasikan data longitudinal kehadiran per tanggal dari PDF/Excel menjadi basis data tabular per individu (`Nomor` sebagai ID unik).
  - Bangun fitur berbasis konsep RFM (Recency: hari sejak kedatangan terakhir; Frequency: total kehadiran per tahun/kuartal).
  - Buat variabel target biner (`Risiko_Turun`): 1 untuk berisiko penurunan keaktifan jemaat, 0 untuk aktif stabil.
- **Output Storage**: Simpan dataset hasil pemrosesan dan rekayasa fitur dalam format CSV/Parquet di dalam folder `dataset/processed/`.
- **Missing Values & Imputation**: Selalu lakukan pengecekan nilai kosong. Gunakan strategi imputasi yang rasional (modus untuk demografi wilayah/gender, nilai 0 untuk frekuensi kehadiran).

## 3. Modeling Requirements
- **Algoritma Wajib**: Random Forest Classifier (`sklearn.ensemble.RandomForestClassifier`) dan XGBoost Classifier (`xgboost.XGBClassifier`).
- **Data Splitting**: Gunakan metode Stratified K-Fold Cross-Validation (misal k=5) untuk mengatasi potensi ketidakseimbangan kelas (*class imbalance*).
- **Hyperparameter Tuning**: Gunakan `RandomizedSearchCV` atau `Optuna`. Catat kombinasi hyperparameter terbaik.
- **Evaluasi Metrik**: Fokus utama pada nilai **F1-Score** dan **Recall** untuk meminimalisasi tingkat False Negative (jemaat yang sebenarnya berisiko tidak aktif tetapi diprediksi aman).

## 4. Explainable AI (XAI) Guidelines
- **Framework**: Menggunakan pustaka `shap` (Shapley Additive exPlanations).
- **Global Explainability**: Buat SHAP Summary Plot (Beeswarm dan Bar Plot) untuk mengidentifikasi fitur yang paling berpengaruh secara keseluruhan terhadap model Random Forest dan XGBoost.
- **Local Explainability**: Buat SHAP Force Plot atau Waterfall Plot untuk minimal 3 contoh sampel jemaat (1 prediksi risiko tinggi, 1 risiko sedang, 1 risiko rendah) guna mempermudah proses tindak lanjut (*follow-up*) oleh tim pastoral gereja.
- **Export Grafik**: Seluruh visualisasi grafik wajib diekspor ke folder `figures/` dengan nama file yang deskriptif dan ekstensi `.png` resolusi minimal 300 DPI.