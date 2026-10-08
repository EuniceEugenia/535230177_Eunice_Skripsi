# Penjelasan Algoritma AI (Versi Teknis & Matematis)

## Prediksi Risiko Penurunan Keaktifan Jemaat — Gereja Kristus Bogor

**Eunice Eugenia Karta | NPM: 535230177**

> **Tujuan Dokumen:** Dokumen ini disusun untuk pembaca berlatar belakang IT (seperti Dosen Penguji atau Praktisi Data) yang ingin melihat representasi matematis dan teknis dari tahapan *pemodelan prediktif* di balik sistem ini. Semua perhitungan menggunakan rasio dan parameter dari *training* mutakhir (935 dataset, 11 fitur).

---

## BAGIAN A — PERSIAPAN DATA DAN PREPROCESSING

### A.1 Pembagian Data (Train-Test Split) dengan Stratifikasi
Dataset berjumlah 935 jemaat dipisah menggunakan parameter `test_size=0.2` dan `stratify=y` untuk menjaga distribusi kelas (Imbalance Data).
* **Train Set (80%):** 748 jemaat (602 Aman, 146 Berisiko)
* **Test Set (20%):** 187 jemaat (151 Aman, 36 Berisiko)
Rasio ketimpangan kelas di kedua set tetap terjaga pada proporsi **4.12 : 1** (Aman : Berisiko).

### A.2 Ekstraksi Fitur (Feature Engineering) & Encoding
Sistem mengekstrak 11 fitur mentah (demografi, historis kehadiran 2024-2025, dan relasional sekolah minggu/komisi). Untuk fitur kategorikal seperti `Gender` dan `Wilayah`, dilakukan *One-Hot Encoding* (OHE) untuk menghindari asumsi ordinalitas. 
* **Input Mentah:** 11 Fitur
* **Output Dimensi OHE:** Matriks *input* berukuran 748 x 25 (*Train*) dan 187 x 25 (*Test*). Kategori 'Luar Kota (Jakarta)' dan 'LK' telah digabungkan menjadi satu variabel biner `Wilayah_LK`.

---

## BAGIAN B — PELATIHAN MODEL RANDOM FOREST

### B.1 Penanganan Class Imbalance (`class_weight='balanced'`)
Karena jumlah jemaat Berisiko sangat sedikit, penalti kesalahan (bobot kelas) disesuaikan secara berbanding terbalik dengan frekuensi kelas.
* **Bobot Kelas 0 (Aman):** `748 / (2 x 602) = 0.62`
* **Bobot Kelas 1 (Berisiko):** `748 / (2 x 146) = 2.56`
Perbandingan bobot adalah **4.12 kali lipat**, memaksa model lebih peka terhadap jemaat berisiko (Meningkatkan parameter *Recall*).

### B.2 Perhitungan Gini Impurity (Information Gain)
Dalam proses rekursif pembentukan *Decision Tree*, Random Forest membagi *node* menggunakan kriteria *Gini Impurity*.
* **Rumus:** `Gini = 1 - (p_Aman)^2 - (p_Berisiko)^2`
* **Cara Kerja:** Model mengevaluasi *threshold* acak pada subset 4 fitur (`sqrt(25)`) pada tiap *node*, lalu menghitung selisih Gini antara *Parent Node* dan *Weighted Child Nodes*. Batas pemisahan (misal: `Trend_H2_H1_2025 < -0.5`) yang menghasilkan *Information Gain* terbesar akan dipilih sebagai cabang.

### B.3 Majority Voting & Threshold Tuning
Model membangun 100 *Decision Trees* independen via teknik *Bagging*.
* Output setiap pohon adalah probabilitas (0 atau 1). Jika 65 pohon memprediksi 'Berisiko', maka P(Berisiko) = 0.65.
* **Threshold Optimal:** Daripada menggunakan batas statis 0.50, sistem menggeser *threshold* penentu ke angka **0.40**. Artinya, jika P(Berisiko) >= 0.40, jemaat langsung diklasifikasikan ke kelas 1.

---

## BAGIAN C — PELATIHAN MODEL XGBOOST (EXtreme Gradient Boosting)

### C.1 Penanganan Class Imbalance (`scale_pos_weight`)
*Parameter* ini mengalikan nilai *Gradient* (g) pada turunan pertama *Loss Function* untuk kelas minoritas.
* **Nilai:** `scale_pos_weight = 602 / 146 = 4.123`

### C.2 Log-Odds Awal (F0)
XGBoost melakukan optimasi di ruang *Log-Odds*. Pohon pertama (F0) diinisialisasi menggunakan probabilitas (*p0*) dasar dari set latih.
* `p0 = 146 / 748 = 0.195`
* `F0 = log(p0 / (1 - p0)) = log(0.195 / 0.805) = -1.417`
Prediksi awal seluruh jemaat adalah -1.417 (setara dengan probabilitas 19.5%).

### C.3 Siklus Boosting (Gradient & Hessian)
Pada iterasi ke-1 hingga 100, algoritma menghitung turunan pertama (*Gradient / g*) dan turunan kedua (*Hessian / h*).
* `g = prediksi - aktual` (dikalikan 4.123 untuk aktual berisiko).
* `h = prediksi x (1 - prediksi)`
Pohon baru (*w**) dibangun untuk meminimalkan nilai *Loss* dengan menghitung bobot terminal daun (leaf weight): `w* = -Sigma(g) / (Sigma(h) + lambda)`.
* Update prediksi: `F1 = F0 + (learning_rate * w*)`

---

## BAGIAN D — HASIL METRIK EVALUASI TERAKHIR

Pada data *Test Set* (187 jemaat: 151 Aman, 36 Berisiko), kedua kandidat model diukur menggunakan batas probabilitas hasil *tuning* (Random Forest = 0.40, XGBoost = 0.55).

### D.1 Matriks Evaluasi XGBoost (Cutoff 0.55)
Berdasarkan *Confusion Matrix*: True Negative (115), False Positive (36), False Negative (5), True Positive (31).
* **Accuracy:** `(115 + 31) / 187 = 0.7807 (78.1%)`
* **Recall:** `31 / (31 + 5) = 0.8611 (86.1%)`
* **Precision:** `31 / (31 + 36) = 0.4627 (46.3%)`
* **F1-Score:** `0.6019 (60.2%)`
* **Specificity:** `115 / (115 + 36) = 0.7616 (76.2%)`
* **ROC-AUC:** `0.8717`

### D.2 Matriks Evaluasi Random Forest (Cutoff 0.40)
Berdasarkan *Confusion Matrix*: True Negative (111), False Positive (40), False Negative (6), True Positive (30).
* **Accuracy:** `(111 + 30) / 187 = 0.7540 (75.4%)`
* **Recall:** `30 / (30 + 6) = 0.8333 (83.3%)`
* **Precision:** `30 / (30 + 40) = 0.4286 (42.9%)`
* **F1-Score:** `0.5660 (56.6%)`
* **Specificity:** `111 / (111 + 40) = 0.7351 (73.5%)`
* **ROC-AUC:** `0.8720`

### D.3 Mengapa Recall Menjadi Prioritas?
Dalam konteks retensi jemaat, *False Negative* (model gagal mendeteksi jemaat yang benar-benar akan pergi) merupakan kerugian *irreversible*. Sebaliknya, *False Positive* (alarm palsu pada jemaat aman) hanya memakan sedikit biaya pastoral (sapaan / kunjungan). Kedua kandidat model berhasil menekan *False Negative* hingga titik terendah (hanya tersisa 5 kasus pada XGBoost dan 6 kasus pada Random Forest dari total 36 jemaat berisiko).
