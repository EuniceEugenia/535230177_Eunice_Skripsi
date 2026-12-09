# Penjelasan Algoritma AI (Versi Teknis & Matematis)

## Prediksi Risiko Penurunan Keaktifan Jemaat — Gereja Kristus Bogor

**Eunice Eugenia Karta | NPM: 535230177**

> **Tujuan Dokumen:** Dokumen ini disusun untuk pembaca berlatar belakang IT (seperti Dosen Penguji atau Praktisi Data) yang ingin melihat representasi matematis dan teknis dari tahapan *pemodelan prediktif* di balik sistem ini. Semua perhitungan menggunakan rasio dan parameter dari *training* mutakhir (935 dataset, 11 fitur).

---

## BAGIAN A — FORMULASI TARGET LABEL (PROXY LABEL Y) & DATA PREPARATION

### A.1 Konstruksi Target Label (Proxy Label: `Risiko_Turun`)
Karena Gereja Kristus Bogor tidak memiliki label riil *churn* yang terstandarisasi, target klasifikasi dirumuskan sebagai *proxy label* biner ($Y \in \{0, 1\}$) melalui pemisahan jendela waktu (*Temporal Split*):
* **Feature Window (Periode Pengamatan Fitur):** 10 November 2024 s.d. 31 Desember 2025 (52 minggu efektif pada 2025).
* **Target Window (Periode Pengamatan Luaran):** 1 Januari 2026 s.d. 19 Juli 2026 (29 minggu pengamatan).

Formulasi matematis penetapan target label dihitung sebagai berikut:
1. Menghitung rata-rata kehadiran mingguan pada periode dasar:
   `Rata_2025 = Total_Hadir_2025 / 52`
2. Menghitung rata-rata kehadiran mingguan pada periode target:
   `Rata_2026 = Total_Hadir_2026 / 29`
3. Menetapkan status biner `Risiko_Turun`:
   `Risiko_Turun = 1` JIKA:
   `(Rata_2025 > 0)` DAN `(Rata_2026 < 0.5 * Rata_2025)` DAN `(Total_Hadir_Komisi_2026 == 0)`
   Jika tidak memenuhi ketiga syarat di atas, maka `Risiko_Turun = 0` (Aman).

**Justifikasi Bisnis & Konseptual Safety Net Komisi:**
Penurunan kehadiran ibadah umum lebih dari 50% merefleksikan penurunan atensi jemaat secara drastis. Namun, jika jemaat tersebut masih tercatat hadir di ibadah kategorial (Komisi Persekutuan Wanita atau Usia Indah) pada tahun 2026 (walaupun hanya 1-2 kali), jemaat tersebut tidak dikategorikan sebagai *churn/berisiko*. Partisipasi komisi berfungsi sebagai *safety net* yang membuktikan keterikatan relasional jemaat dengan komunitas gereja masih aktif.

---

### A.2 Pembagian Data (Train-Test Split) dengan Stratifikasi
Dataset berjumlah 935 jemaat dipisah menggunakan parameter `test_size=0.2`, `random_state=42`, dan `stratify=y` untuk menjaga distribusi kelas (*Imbalance Data*).
* **Total Dataset:** 935 jemaat (753 Aman / 80.53%, 182 Berisiko / 19.47%)
* **Train Set (80%):** 748 jemaat (602 Aman, 146 Berisiko)
* **Test Set (20%):** 187 jemaat (151 Aman, 36 Berisiko)
Rasio ketimpangan kelas di kedua set tetap terjaga secara konsisten pada proporsi **4.12 : 1** (Aman : Berisiko).

---

### A.3 Matriks Fitur (11 Fitur Input) & Prapemrosesan
Sistem mengekstrak 11 fitur prediktif dari data historis sebelum periode target (hingga 31 Desember 2025):
1. `Gender` (Kategorikal: Pria, Wanita)
2. `Wilayah` (Kategorikal: Wilayah 1-12, LK)
3. `Total_Hadir_2024` (Numerik: Kehadiran efektif 10 Nov - 31 Des 2024)
4. `Total_Hadir_2025` (Numerik: Kehadiran ibadah umum 2025)
5. `Active_Months_2025` (Numerik: Bulan aktif dengan minimal 1 kehadiran, 0-12)
6. `Variability_2025` (Numerik: Standar deviasi kehadiran bulanan)
7. `Trend_H2_H1_2025` (Numerik: Selisih kehadiran Semester 2 dikurangi Semester 1)
8. `Rasio_Hari_Raya` (Numerik: Rasio kehadiran ibadah raya gerejawi)
9. `Total_Hadir_Komisi_2025` (Numerik: Total akumulasi kehadiran pada ibadah kategorial PW/Usindah sepanjang 2025)
10. `Jumlah_Anak_Aktif_2025` (Numerik: Jumlah anak/remaja aktif yang terhubung via Fuzzy String Matching Levenshtein > 90% dengan kamus normalisasi alamat `ADDRESS_ACRONYMS`)
11. `Anak_Berhenti` (Biner: Indikasi anak/remaja yang berhenti hadir pada 2025)

Untuk fitur kategorikal (`Gender` dan `Wilayah`), diterapkan *One-Hot Encoding* (`OneHotEncoder(handle_unknown='ignore', sparse_output=False)` tanpa `drop='first'`). Kategori 'Luar Kota (Jakarta)' dan 'LK' dikonsolidasikan menjadi satu variabel biner `Wilayah_LK`, sementara nilai kosong diimputasi sebagai `Unknown`. Matriks akhir menghasilkan tepat **25 kolom numerik** pasca-OHE (**2 kategori Gender** + **14 kategori Wilayah** `1..12, LK, Unknown` + **9 fitur numerik/biner**). Prapemrosesan mempertahankan skala asli (*passthrough/scale-invariance*) karena model berbasis pohon kebal terhadap penskalaan monotonik.

---

## BAGIAN B — PELATIHAN MODEL RANDOM FOREST

### B.1 Penanganan Class Imbalance (`class_weight='balanced'`)
Karena jumlah jemaat Berisiko merupakan kelas minoritas (19.5%), penalti kesalahan (*loss penalty*) disesuaikan secara berbanding terbalik dengan frekuensi kelas:
* **Bobot Kelas 0 (Aman):** `748 / (2 x 602) = 0.621`
* **Bobot Kelas 1 (Berisiko):** `748 / (2 x 146) = 2.561`
Perbandingan penalti berbobot **4.123 kali lipat**, mengarahkan model untuk memaksimalkan *Recall* pada kelas positif.

### B.2 Kriteria Pemisahan Node (Gini Impurity)
Pada setiap simpul pohon (*decision tree*), pemilihan pemisahan cabang (*split*) dihitung berdasarkan kriteria *Gini Impurity*:
* **Rumus:** `Gini = 1 - (p_Aman)^2 - (p_Berisiko)^2`
* Subset fitur yang dievaluasi secara acak pada tiap *split* adalah `sqrt(25) = 5` fitur. Cabang dengan *Information Gain* terbesar dipilih.

### B.3 Ensembel Bagging & Penyesuaian Threshold
Model Random Forest final hasil *GridSearchCV* (`RF-04`: `n_estimators=200`, `max_depth=5`, `min_samples_leaf=5`) mengombinasikan **200 *decision trees*** independen (*bootstrap aggregation*). Output berupa probabilitas agregat suara mayoritas.
* **Threshold Optimal Hasil Tuning:** **0.45** (dioptimalkan dari 5-Fold Stratified Cross-Validation). Jika $P(\text{Berisiko}) \ge 0.45$, sampel diprediksi ke kelas 1.

---

## BAGIAN C — PELATIHAN MODEL XGBOOST (EXtreme Gradient Boosting)

### C.1 Penanganan Class Imbalance (`scale_pos_weight`)
Parameter `scale_pos_weight` mengalikan nilai *Gradient* ($g$) pada turunan pertama *Loss Function* untuk kelas minoritas:
* **Nilai:** `scale_pos_weight = 602 / 146 = 4.123`

### C.2 Log-Odds Awal ($F_0$)
XGBoost melakukan optimasi di ruang *Log-Odds*. Pohon dasar ($F_0$) diinisialisasi menggunakan proporsi dasar kelas positif pada *Train Set*:
* $p_0 = 146 / 748 = 0.195$
* $F_0 = \ln(p_0 / (1 - p_0)) = \ln(0.195 / 0.805) = -1.417$

### C.3 Siklus Boosting (Gradient & Hessian)
Pada konfigurasi final hasil *GridSearchCV* (`XGB-02`: `n_estimators=200`, `max_depth=3`, `learning_rate=0.01`), algoritma berjalan sepanjang **200 iterasi *boosting*** dengan menghitung turunan pertama (*Gradient / g*) dan turunan kedua (*Hessian / h*):
* $g = \text{prediksi} - \text{aktual}$ (dikalikan 4.123 untuk sampel positif aktual).
* $h = \text{prediksi} \times (1 - \text{prediksi})$
Pohon baru dibangun untuk meminimalkan *Loss Function* dengan bobot daun (*leaf weight*): $w^* = -\sum g / (\sum h + \lambda)$.
* **Threshold Optimal Hasil Tuning:** **0.55**.

---

## BAGIAN D — HASIL METRIK EVALUASI TERVERIFIKASI PADA TEST SET

Pengujian dilakukan pada *unseen test set* (187 observasi: 151 Aman, 36 Berisiko).

### D.1 Matriks Evaluasi Komparatif

| Metrik Evaluasi | Random Forest (Cutoff 0.45) | XGBoost (Cutoff 0.55) |
| :--- | :---: | :---: |
| **Accuracy** | **79.14% (0.7914)** | **78.07% (0.7807)** |
| **Recall (Deteksi Risiko)** | **83.33% (0.8333)** | **86.11% (0.8611)** |
| **Precision** | **47.62% (0.4762)** | **46.27% (0.4627)** |
| **F1-Score** | **60.61% (0.6061)** | **60.19% (0.6019)** |
| **Specificity** | **78.15% (0.7815)** | **76.16% (0.7616)** |
| **ROC-AUC** | **0.8756** | **0.8717** |
| **Average Precision (PR-AUC)** | **0.5953** | **0.5585** |

### D.2 Rincian Confusion Matrix

1. **Random Forest (Threshold 0.45):**
   * True Positive (TP): **30** (Jemaat berisiko berhasil terdeteksi)
   * True Negative (TN): **118** (Jemaat aman terklasifikasi benar)
   * False Positive (FP): **33** (Alarm peringatan palsu)
   * False Negative (FN): **6** (Jemaat berisiko yang terlewat)

2. **XGBoost (Threshold 0.55):**
   * True Positive (TP): **31** (Jemaat berisiko berhasil terdeteksi)
   * True Negative (TN): **115** (Jemaat aman terklasifikasi benar)
   * False Positive (FP): **36** (Alarm peringatan palsu)
   * False Negative (FN): **5** (Jemaat berisiko yang terlewat)

### D.3 Analisis Trade-Off dan Prioritas Pelayanan
Kedua kandidat model menunjukkan performa yang setara dan solid dengan nilai AUC di atas 0.87. Sesuai prinsip *early warning system*, metrik **Recall** diprioritaskan untuk meminimalkan *False Negative* (kasus kegagalan mendeteksi jemaat yang berisiko keluar), di mana XGBoost menangkap 31 dari 36 kasus (86.11%) dan Random Forest menangkap 30 dari 36 kasus (83.33%). 

Sementara itu, Random Forest memiliki keunggulan pada *Precision* (47.62%) dan *Specificity* (78.15%), yang mampu menekan jumlah *False Positive* ke angka 33 kasus sehingga F1-Score mencapai **60.61%**. Seluruh luaran model ini diintegrasikan ke dalam antarmuka web dashboard beserta penjelasan visual SHAP untuk mendukung objektivitas pastoral majelis jemaat.
