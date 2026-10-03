# MANUAL VERIFICATION GUIDE
**GKB Attendance Risk Dashboard (Stitch Visual Theme)**

Panduan ini ditujukan bagi mahasiswa untuk melakukan verifikasi manual terhadap kesesuaian antara antarmuka dashboard (UI) dengan metrik historis dan model yang telah dikunci pada Phase 3G, setelah adaptasi desain visual Stitch.

---

## 1. SOURCE-OF-TRUTH MAPPING

Pastikan file-file berikut tidak dimodifikasi dan menjadi rujukan final:

- **Population / member data**: `dataset/processed/dataset_jemaat_final.csv`
- **Final RF**: `outputs/models/rf_tuned_train_only.pkl`
- **Final XGBoost**: `outputs/models/xgb_tuned_train_only.pkl`
- **Threshold**: RF = 0.45, XGBoost = 0.55
- **Preprocessor**: `outputs/models/preprocessor.pkl`
- **Dashboard data**: `outputs/dashboard/dashboard_data.csv`
- **SHAP**: `outputs/dashboard/shap_values_rf.pkl` & `outputs/dashboard/shap_values_xgb.pkl`

---

## 2. MANUAL CHECK — OVERVIEW

1. Buka dashboard (`streamlit run app/dashboard.py`).
2. Masuk ke halaman **"1. Overview"** dari Sidebar.
3. Cek total populasi.
4. **Expected**: 938 jemaat.
5. Konfirmasi distribusi risiko tampil dan warnanya mengikuti tema Stitch (Ungu `#7A3691` & Magenta `#CD2179` untuk Berisiko).
6. Pastikan *Wilayah filter* pada sidebar tidak error.

**Checklist:**
- [ ] Dashboard opens without error
- [ ] Total population = 938
- [ ] Risk distribution pie chart renders correctly
- [ ] Colors match Stitch theme
- [ ] No target leakage in UI

---

## 3. MANUAL CHECK — PRIORITY LIST

1. Masuk ke halaman **"2. Priority Jemaat"**.
2. Pastikan tabel memiliki kolom: Nomor, Wilayah, Probability Berisiko, Prediksi Risiko.
3. Tes filter `Wilayah`. Pastikan wilayah "Unknown" (missing data) bisa di-filter dengan aman dan tidak menyebabkan TypeError.
4. Coba pencarian Nomor untuk ID: **111, 144, 145**.
5. Pastikan ketiganya dapat ditemukan dan terurut secara descending berdasar probability model terpilih di sidebar.

---

## 4. GOLDEN TEST TABLE (Expected Values)

Gunakan tabel ini untuk memvalidasi halaman Detail Jemaat. Semua data berasal dari output model pipeline, BUKAN dari mock-data Stitch.

| ID | Gender | Wilayah | Hadir 2024 | Hadir 2025 | Active Mos | Variability | Trend | RF Prob | RF Class | XGB Prob | XGB Class |
|----|--------|---------|------------|------------|------------|-------------|-------|---------|----------|----------|-----------|
| 111| Wanita| 6       | 2          | 41         | 12         | 1.1873      | 3.0   | 7.17%   | Aman     | 9.95%    | Aman      |
| 144| Pria   | 2       | 8          | 48         | 12         | 0.9242      | 3.0   | 10.72%  | Aman     | 38.32%   | Aman      |
| 145| Wanita| 6       | 0          | 2          | 2          | 0.3727      | 0.0   | 58.86%  | Berisiko | 68.27%   | Berisiko  |

---

## 5. MANUAL CHECK — MEMBER DETAIL & SHAP (ID 111, 144, 145)

Masuk ke halaman **"3. Detail Jemaat & SHAP"**.
1. Masukkan ID 111, 144, dan 145.
2. Bandingkan **Probabilitas** dan **Prediksi Risiko** (Aman/Berisiko) untuk **KEDUA MODEL** yang kini tampil berdampingan (side-by-side).
3. Pastikan layout dan tipografi menggunakan style *Satoshi / Inter* sesuai Stitch.
4. Ganti model dari Sidebar, pastikan grafik SHAP berubah mengikuti model.
5. Cek wording penjelasan SHAP. HARUS: "Kontribusi fitur terhadap prediksi model". TIDAK BOLEH: "Penyebab jemaat tidak aktif".

**Checklist SHAP:**
- [ ] Feature names are valid (bukan Age, Distance, dll)
- [ ] No target appears
- [ ] No Total_Hadir_2026
- [ ] Colors in SHAP match Stitch palette (Magenta / Deep Purple)
- [ ] NO display of Age, Address, Ministry_Involvement

---

## 6. MANUAL CHECK — MODEL INFORMATION

Masuk ke halaman **"4. Model Information"**.
1. Konfirmasi bahwa kedua model (Random Forest & XGBoost) disejajarkan sebagai kandidat, TANPA ada label "Model Terpilih" atau "Baseline".
2. Verifikasi kebenaran angka berdasar evaluasi final di repositori, BUKAN dari desain dummy Stitch:
   - RF: Threshold 0.45, Acc 78.7%, F1 0.591, ROC-AUC 0.844
   - XGB: Threshold 0.55, Acc 80.3%, F1 0.626, ROC-AUC 0.838

**Checklist Model Info:**
- [ ] Metrics reflect true repository performance
- [ ] No "Winner" labeling
- [ ] 7 Locked Predictors clearly stated

---

## 7. FINAL HUMAN VERDICT

Jika seluruh halaman dapat diakses tanpa *traceback* atau broken chart, dan tidak ada angka fiktif Stitch yang muncul, maka centang PASS.

**FINAL HUMAN VERDICT:**
[PASS / NEED FIX]
