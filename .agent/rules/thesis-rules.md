---
trigger: always_on
---

# Thesis Rules & Writing Guidelines for Anti-Gravity AI Agent
## Context
- **Mahasiswa**: Eunice Eugenia Karta (NPM: 535230177)
- **Topik Skripsi**: Prediksi Risiko Penurunan Keaktifan Jemaat Menggunakan Random Forest dan XGBoost pada Gereja Kristus Bogor
- **Jenis Skripsi**: Perancangan

## 1. Tone & Terminology Standards (CRITICAL)
- **Perancangan vs Penelitian**: Selalu gunakan istilah **"perancangan ini"** atau **"sistem ini"** untuk merujuk pada karya skripsi ini. Kata "penelitian" HANYA boleh digunakan saat mengutip atau menyitir jurnal/karya orang lain.
- **Kandidat Model**: Selalu posisikan Random Forest dan XGBoost sebagai **"kandidat model"** secara setara. DILARANG menyebut Random Forest sebagai "model utama" atau XGBoost sebagai "model pembanding" sebelum ada bukti empiris dari hasil evaluasi Bab 4.
- **Formalitas**: Gunakan Bahasa Indonesia formal baku (PUEBI). Hindari kata ganti orang pertama (saya/kami/penulis), gunakan kalimat pasif.
- **Format Sitasi**: IEEE format (misal: [1], [2]). Wajib menggunakan referensi yang selaras dan mutakhir.

## 2. Document & Content Structure Alignment
- **Bab 1**: Fokuskan pada masalah *early warning* absensi jemaat. Fitur historis diekspansi mencakup frekuensi longitudinal (Ibadah Umum & Komisi PW/Usindah) dan demografi keluarga (status anak di Sekolah Minggu). **Dilarang menulis/menjanjikan variabel "sesi ibadah" dan "jam check-in".**
- **Bab 2**: Saat menjelaskan target (Label), wajib menyertakan formulasi matematis untuk threshold penurunan rata-rata >50% *dan* tidak aktif di Komisi. Berikan justifikasi bahwa ini adalah indikator churn yang realistis.
- **Bab 3**: Wajib secara eksplisit mendeskripsikan teknik *Record Linkage* menggunakan algoritma **Fuzzy String Matching** pada Alamat dengan pendekatan **Household-Level Aggregation** untuk mendeteksi status anak. Deskripsikan juga *Temporal Split* (Pemisahan Fitur 2024-2025 dan Target 2026) untuk mencegah *Data Leakage*, serta *class weighting* untuk *imbalance data*.

## 3. Data Privacy & Ethical Constraints
- **Anonymization**: Pastikan ID Jemaat hanya menggunakan fitur `Nomor` anonim. Jangan meng-generate nama palsu.
- **Wilayah & Alamat**: Representasikan wilayah utama dalam bentuk *encoded category*, namun data `Alamat` tetap boleh disertakan di sistem/dashboard sebagai pelengkap informatif berdasarkan izin yang telah diperoleh (selama tidak menyertakan nama lengkap jemaat).

## 4. Hallucination Guardrails for AI
- Jangan pernah mengarang hasil metrik, confusion matrix, atau visualisasi SHAP sebelum kode di `04_ModelTraining.ipynb` benar-benar dieksekusi.
- Jangan menambahkan metode yang *over-engineered* (seperti SMOTE, deep learning, dll) yang tidak disepakati di panduan ini. Gunakan metode yang sederhana, *defensible*, dan telah divalidasi ke dalam kode.