---
trigger: always_on
---

# Thesis Rules & Writing Guidelines for Anti-Gravity AI Agent
## Context
- **Mahasiswa**: Eunice Eugenia Karta (NPM: 535230177)
- **Topik Skripsi**: Implementasi Explainable Artificial Intelligence untuk Prediksi Risiko Penurunan Keaktifan Jemaat Menggunakan Random Forest dan XGBoost pada Gereja Kristus Bogor
- **Mitra Data**: Gereja Kristus Bogor (GKB)
- **Target Capaian**: Menghasilkan sistem analisis prediksi keaktifan jemaat transparan yang mendukung SDG 9 (Industry, Innovation, and Infrastructure) dan SDG 16 (Peace, Justice, and Strong Institutions).

## 1. Tone & Writing Style
- **Bahasa**: Wajib menggunakan Bahasa Indonesia formal baku yang patuh pada PUEBI (Pedoman Umum Ejaan Bahasa Indonesia) dan KBBI.
- **Gaya Penulisan**: Gaya akademis, objektif, impersonal (hindari kata ganti orang pertama seperti "saya", "kami", "penulis", ganti dengan kalimat pasif atau konstruksi formal).
- **Format Sitasi**: Menggunakan standar format **IEEE** (misal: [1], [2]). Wajib merujuk pada referensi jurnal/konferensi terpercaya (maksimal 5 tahun terakhir untuk teori machine learning).

## 2. Document & Content Structure (Sesuai Panduan Universitas)
- **Bab 1: Pendahuluan**: Jelaskan latar belakang pentingnya keterlibatan jemaat, pergeseran dari pencatatan absensi manual ke analitik prediktif, rumusan masalah, tujuan, dan batasan masalah (termasuk anonimitas data).
- **Bab 2: Landasan Teori**: Penjelasan komprehensif mengenai *Data Mining*, siklus CRISP-DM/KDD, algoritma *Tree-Based* (Random Forest, XGBoost), masalah *Class Imbalance*, konsep *Explainable AI*, serta teori *Shapley Values* (SHAP).
- **Bab 3: Metodologi Penelitian**: Alur penelitian yang terstruktur meliputi pengumpulan data absensi jemaat (2024-2026), tahapan pra-pemrosesan data, ekstraksi fitur RFM, skenario pelatihan model, dan tahapan evaluasi XAI.
- **Bab 4: Hasil dan Pembahasan**: Penyajian performa model (Tabel perbandingan Akurasi, Precision, Recall, F1-Score) diikuti dengan visualisasi plot SHAP global dan lokal beserta analisis interpretasi data fungsionalnya untuk mitra.
- **Bab 5: Kesimpulan dan Saran**: Menjawab tujuan penelitian di Bab 1 serta memberikan rekomendasi pengembangan sistem (misal penambahan fitur atau integrasi ke sistem informasi gereja secara real-time).

## 3. Data Privacy & Ethical Constraints
- **Anonymization**: Pastikan tidak ada data identitas pribadi langsung (Nama Lengkap, Alamat Rumah Spesifik, Nomor Telepon) yang ditulis di dalam laporan. Identifikasi jemaat hanya diwakili oleh fitur `Nomor` (ID Jemaat unik anonim).
- **Mitra Agreement**: Sesuai dengan Surat Persetujuan Penggunaan Data, data operasional kehadiran gereja hanya boleh digunakan untuk kepentingan riset akademik skripsi dan publikasi ilmiah terikat, tidak untuk disebarluaskan secara bebas di luar repositori resmi.

## 4. Hallucination Guardrails for AI
- Jangan pernah mengarang atau mengalkulasi metrik performa model (seperti akurasi atau F1-score) di dalam teks laporan sebelum kode di dalam folder `notebooks/` selesai dieksekusi secara nyata. 
- Seluruh angka pencapaian harus merujuk langsung secara eksak pada output berkas log pengujian atau data frame di `notebooks/04_ModelTraining.ipynb`.