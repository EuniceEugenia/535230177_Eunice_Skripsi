# REACT MIGRATION MANUAL VERIFICATION GUIDE
**GKB Attendance Risk Dashboard**

Panduan ini ditujukan untuk memverifikasi fungsionalitas dan konsistensi data dari arsitektur baru (React + FastAPI) yang menggantikan Streamlit. Metodologi data science sama sekali tidak diubah.

---

## 1. RUNNING THE APPLICATION

**Terminal 1 (Backend - FastAPI):**
```bash
cd <repository_root>
uvicorn backend.main:app --reload
```

**Terminal 2 (Frontend - React):**
```bash
cd <repository_root>/frontend
npm run dev
```

Buka URL frontend di browser (contoh: `http://localhost:5173`).

---

## 2. PENGUJIAN HALAMAN (UI & UX)

### A. Overview
- [ ] Buka tab **Overview**.
- [ ] Verifikasi **Total Jemaat** harus persis **938**.
- [ ] Cek Pie Chart distribusi risiko untuk Random Forest dan XGBoost (ganti filter "Fokus Analisis").
- [ ] Pastikan tidak ada pesan error API (CORS atau Network Error).

### B. Priority Jemaat
- [ ] Buka tab **Priority Jemaat**.
- [ ] Pastikan tabel ter-*render* dan terurut berdasarkan probabilitas.
- [ ] Test Filter Wilayah: Coba filter "Unknown" untuk memastikan missing values di-handle dengan baik.
- [ ] Test fitur Pencarian (Search): Ketik nomor "111".

---

## 3. PENGUJIAN GOLDEN TESTS (ID 111, 144, 145)

Masuk ke halaman **Detail Jemaat & SHAP**. Anda harus menggunakan dropdown untuk memilih/mengetik Nomor Jemaat. Uji konsistensi model dengan referensi baku (Source of Truth) berikut:

### TEST 1: ID 111
1. **Identitas**: Wanita, Wilayah 6
2. **Fitur History**: Hadir 2024 = 2, Hadir 2025 = 41.
3. **Random Forest Prediksi**:
   - Probabilitas: **~7.17%**
   - Kelas: **Aman** (Threshold 0.45)
4. **XGBoost Prediksi**:
   - Probabilitas: **~9.95%**
   - Kelas: **Aman** (Threshold 0.55)

### TEST 2: ID 144
1. **Identitas**: Pria, Wilayah 2
2. **Fitur History**: Hadir 2024 = 8, Hadir 2025 = 48.
3. **Random Forest Prediksi**:
   - Probabilitas: **~10.72%**
   - Kelas: **Aman** 
4. **XGBoost Prediksi**:
   - Probabilitas: **~38.32%**
   - Kelas: **Aman** 

### TEST 3: ID 145
1. **Identitas**: Wanita, Wilayah 6
2. **Fitur History**: Hadir 2024 = 0, Hadir 2025 = 2.
3. **Random Forest Prediksi**:
   - Probabilitas: **~58.86%**
   - Kelas: **Berisiko**
4. **XGBoost Prediksi**:
   - Probabilitas: **~68.27%**
   - Kelas: **Berisiko**

---

## 4. PENGUJIAN VISUALISASI SHAP

Saat berada di halaman **Detail Jemaat & SHAP** untuk ID apa pun:
- [ ] Chart Plotly SHAP muncul di bawah hasil klasifikasi.
- [ ] Pastikan *dropdown* ganti model (RF/XGBoost) memperbarui chart.
- [ ] **Validasi Fitur**: Pastikan hanya 7 *locked predictors* (Gender, Wilayah, Total Hadir 2024, Total Hadir 2025, Active Months 2025, Variability 2025, Trend H2-H1 2025) yang muncul di sumbu y.
- [ ] **Data Privacy**: Pastikan Sektor, Jarak, Alamat, atau Usia TIDAK ADA di layar.
- [ ] Terdapat teks *disclaimer* bahwa SHAP hanya menunjukkan kontribusi pada prediksi, BUKAN hubungan sebab-akibat.

---

## 5. PENGUJIAN INFORMASI MODEL

Buka halaman **Model Information**:
- [ ] Metrik Random Forest dan XGBoost ditampilkan bersisian.
- [ ] Tidak ada klaim menyesatkan seperti "Model Terpilih" (Keduanya diberi label "Kandidat Model").
- [ ] Akurasi RF terbaca 77.66% dan XGBoost terbaca 79.26% (Sesuai artifact validasi *hold-out*).

---
Jika seluruh poin *Checklist* di atas tercentang hijau, migrasi React + FastAPI dinilai **SUKSES PENUH** tanpa merusak metodologi Data Science skripsi.
