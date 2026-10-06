# Panduan & Contoh Perhitungan Sistem AI (Step-by-Step)

## Prediksi Risiko Penurunan Keaktifan Jemaat — Gereja Kristus Bogor

**Eunice Eugenia Karta | NPM: 535230177**

> **Tujuan Dokumen:** Dokumen ini disusun khusus agar **siapa saja (termasuk yang tidak berlatar belakang IT)** dapat memahami bagaimana sistem *Artificial Intelligence* (AI) bekerja di balik layar, dari mulai menerima data mentah hingga mengambil keputusan prediksi risiko untuk jemaat. Semua angka di bawah ini adalah data asli dari eksperimen terbaru sistem (menggunakan 935 jemaat unik dan 11 fitur perilaku).

---

## BAGIAN A — PERSIAPAN DATA (MEMAHAMI BAHAN BAKU MODEL)

Sistem Artificial Intelligence (AI) dapat dianalogikan sebagai sebuah proses pembelajaran. Model membutuhkan sekumpulan data historis sebagai bahan dasar untuk belajar memprediksi. Namun, model komputasi tidak dapat memproses data berupa teks secara langsung; seluruh informasi harus dikonversi menjadi representasi numerik (angka).

### A.1 Mempersiapkan 11 Indikator Perilaku Jemaat
Untuk memprediksi risiko jemaat dengan akurat, model menggunakan 11 indikator (*features*) sebagai berikut:
1. **Gender:** Pria / Wanita
2. **Wilayah:** Area tempat tinggal (Wilayah 1-12, Luar Kota/LK)
3. **Total Hadir 2024:** Jumlah kedatangan di tahun 2024
4. **Total Hadir 2025:** Jumlah kedatangan di tahun 2025
5. **Active Months 2025:** Jumlah bulan di mana jemaat hadir minimal 1 kali (0-12 bulan)
6. **Variability 2025:** Seberapa sering kehadiran jemaat berfluktuasi bolong-bolong (semakin tinggi angkanya, semakin tidak konsisten)
7. **Trend H2-H1 2025:** Selisih kehadiran semester 2 dikurangi semester 1 (Minus = makin jarang ke gereja di akhir tahun)
8. **Rasio Hari Raya:** Persentase kedatangan di hari raya gerejawi (Natal, Paskah, dll)
9. **Aktif Komisi 2025:** Apakah aktif di Persekutuan Wanita / Usia Indah (Ya/Tidak)
10. **Jumlah Anak Aktif 2025:** Berapa anak/remaja yang tertaut di data Sekolah Minggu
11. **Anak Berhenti:** Apakah ada anak yang tiba-tiba berhenti hadir di tahun 2025 (Ya/Tidak)

### A.2 Pengubahan Teks menjadi Angka (One-Hot Encoding)
AI tidak mengerti kata "Wanita" atau "Wilayah 6". Oleh karena itu, kita memecahnya menggunakan *One-Hot Encoding* (Memberi angka 1 jika Ya, 0 jika Tidak).

**Contoh 1 Jemaat:**
* Asli: `Gender = Pria`, `Wilayah = LK`.
* Diubah menjadi: `Gender_Pria = 1`, `Gender_Wanita = 0`, `Wilayah_LK = 1`, `Wilayah_1 = 0` (dan seterusnya).

> **Hasil Akhir:** Dari 11 indikator asli, sistem mengubahnya menjadi **25 kolom angka (fitur numerik)** yang siap dikunyah oleh AI.

---

## BAGIAN B — PROSES BELAJAR AI (TRAIN & TEST)

Sama halnya dengan menguji kemampuan seorang siswa, model AI tidak dievaluasi menggunakan data yang sama dengan yang dipelajarinya. Hal ini bertujuan untuk mengukur kemampuan aslinya dalam menghadapi data baru yang belum pernah dilihat sebelumnya.

### B.1 Pembagian Data (80% Belajar, 20% Ujian)
Dari total **935 jemaat**, data dibagi menjadi 2 bagian secara acak namun dengan proporsi yang adil (*Stratified Split*):
* **Data Latih (Train Set):** 748 jemaat (602 Aman, 146 Berisiko) — *Digunakan model untuk belajar pola.*
* **Data Uji (Test Set):** 187 jemaat (151 Aman, 36 Berisiko) — *Disembunyikan, baru digunakan di akhir untuk tes.*

### B.2 Menangani Ketimpangan Data (Imbalance Handling)
**Masalah:** Mayoritas jemaat adalah jemaat yang AMAN (602 orang) dibandingkan yang BERISIKO (146 orang). Jika AI tidak diberi peringatan, ia akan malas dan selalu menebak "Aman" untuk mencari aman, akibatnya jemaat berisiko akan terlewatkan.
**Solusi:** Kita memberi "bobot hukuman" jika AI salah menebak jemaat yang berisiko.
* **Perhitungan Bobot (XGBoost):** 602 (Aman) / 146 (Berisiko) = **4.12**
* **Artinya:** Satu jemaat berisiko dianggap **4.12 kali lebih penting** daripada satu jemaat aman saat AI sedang belajar.

---

## BAGIAN C — BAGAIMANA AI MEMBUAT KEPUTUSAN?

Kita menggunakan dua algoritma terbaik: **Random Forest** dan **XGBoost**. Keduanya menggunakan sistem "Pengambilan Keputusan Beranting" (*Decision Tree*).

### C.1 Random Forest (Sistem Pemungutan Suara Mayoritas)
Algoritma Random Forest dapat dianalogikan sebagai 100 pengambil keputusan (Decision Trees) yang menelaah data jemaat secara mandiri dan bersama-sama melakukan pemungutan suara (voting).
1. Setiap detektif (pohon) akan melihat indikator jemaat dan memberikan voting: "Aman" atau "Berisiko".
2. Hasil akhirnya adalah **Probabilitas (0 sampai 1)** yang merupakan rata-rata suara mereka.
   * *Contoh:* Jika dari 100 detektif, ada 60 yang bilang Berisiko, maka probabilitasnya adalah **0.60 (60%)**.

### C.2 XGBoost (Sistem Belajar dari Kesalahan Beruntun)
Algoritma XGBoost menggunakan pendekatan yang berbeda. Ia bekerja layaknya sebuah sistem evaluasi beruntun yang terus-menerus memperbaiki kesalahannya sendiri dari tahap ke tahap.
1. Model membuat prediksi dasar pada iterasi pertama.
2. Setiap kali model melakukan kesalahan prediksi (terutama salah menebak jemaat berisiko, karena ingat bobotnya 4.12x lebih besar), model akan menyesuaikan dan memperbaiki bobot perhitungannya pada iterasi berikutnya.
3. Setelah 100 perbaikan, ia mengeluarkan prediksi probabilitas akhir (misalnya **0.65 (65%)**).

---

## BAGIAN D — MEMBACA HASIL (THRESHOLD DAN CONFUSION MATRIX)

AI tidak mengeluarkan jawaban "Ya" atau "Tidak". Ia mengeluarkan probabilitas kepastian (0% - 100%). Kapan kita harus menganggap seseorang Berisiko? Disinilah batas (*Threshold*) digunakan.

### D.1 Penyesuaian Batas Sensitivitas (Threshold Tuning)
Secara standar, batas penentu adalah 0.50 (50%). Namun, untuk mendeteksi dini *churn*, kita ingin model lebih waspada (sensitif). 
* Batas XGBoost yang dipakai: **0.35** (35%)
* Batas Random Forest yang dipakai: **0.45** (45%)
*Catatan: Nilai ini bukan ditebak, melainkan dicari secara matematis (Tuning) agar mendeteksi jemaat berisiko sebanyak mungkin tanpa terlalu sering menuduh salah.*

### D.2 Membaca Tabel Evaluasi Ujian (Confusion Matrix)
Dari 187 jemaat *Data Uji*, kita melihat seberapa pintar AI kita. Berikut adalah hasil ujian algoritma **XGBoost**:

| Aktual vs Tebakan AI | AI Menebak AMAN | AI Menebak BERISIKO |
| ------------------- | :-----------------: | :--------------------: |
| **Aslinya AMAN** (151) | **112 (Tebakan Benar)** | 39 (Tebakan Salah - *False Alarm*) |
| **Aslinya BERISIKO** (36) | 8 (AI Terlewat/Gagal) | **28 (Deteksi Sukses)** |

**Cara membaca performanya (Metrik):**
1. **Recall (Sensitivitas) = 77.8%**
   * *Rumus:* 28 Deteksi Sukses / Total 36 Aslinya Berisiko.
   * *Artinya:* Dari seluruh jemaat yang *benar-benar berisiko pergi*, AI berhasil menangkap dan menyelamatkan 77.8% di antaranya.
2. **Precision (Ketepatan) = 41.8%**
   * *Rumus:* 28 Deteksi Sukses / Total 67 (28+39) orang yang ditebak Berisiko.
   * *Artinya:* Saat AI membunyikan alarm "Orang ini Berisiko!", kemungkinan ia benar-benar berisiko adalah 41.8%. Sisanya (58.2%) adalah alarm palsu (jemaatnya sebenarnya aman).
3. **Mengapa banyak alarm palsu?** Karena kita memilih untuk "Sedia payung sebelum hujan". Dalam pelayanan pastoral, jauh lebih baik menyapa 39 orang yang ternyata aman, daripada kehilangan 28 jemaat tanpa kita sadari.

> **(Perbandingan Tambahan)** Model Random Forest memiliki *Recall* hingga **83.3%** (menangkap 30 dari 36 orang), namun dengan alarm palsu yang tidak jauh beda (35 orang). Pengguna (Majelis) bebas memilih melihat prediksi dari AI mana di Dashboard.

---

## BAGIAN E — KESIMPULAN CARA KERJA DASHBOARD

Secara garis besar, saat Anda menggunakan *Dashboard*, beginilah alur yang terjadi dalam hitungan milidetik:

1. **Dashboard (Frontend)** mengirimkan data 11 fitur jemaat (Misal: Hadir 25 kali, Variabilitas Tinggi, Anak tidak hadir).
2. **Backend (Otak AI)** membaca arsip file `.pkl` (yang berisi rumus dari ratusan pohon XGBoost/RF yang sudah ahli tadi).
3. AI mengkalkulasi probabilitas risiko orang tersebut.
4. Jika probabilitas melewati batas (*Threshold*) 0.55 untuk XGBoost, sistem memberi cap **"Berisiko"**.
5. Sistem (SHAP) menerjemahkan keputusan tersebut: *"Jemaat ini berisiko sebesar 65% karena trennya menurun di akhir tahun dan variabilitasnya tidak stabil."*
6. Hasilnya tampil cantik di layar Anda!
