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
2. **Wilayah:** Area tempat tinggal (14 kategori: Wilayah 1–12, Luar Kota/LK, dan Tidak Diketahui/Unknown)
3. **Total Hadir 2024:** Jumlah kedatangan di tahun 2024 (periode efektif 10 Nov - 31 Des 2024)
4. **Total Hadir 2025:** Jumlah kedatangan di tahun 2025 (ibadah umum Minggu)
5. **Active Months 2025:** Jumlah bulan di mana jemaat hadir minimal 1 kali (0-12 bulan)
6. **Variability 2025:** Seberapa sering kehadiran jemaat berfluktuasi bolong-bolong (semakin tinggi angkanya, semakin tidak konsisten)
7. **Trend H2-H1 2025:** Selisih kehadiran semester 2 dikurangi semester 1 (Minus = makin jarang ke gereja di akhir tahun)
8. **Rasio Hari Raya:** Persentase kedatangan di hari raya gerejawi (Natal, Paskah, dll)
9. **Total Hadir Komisi 2025 (Jemaat Pernah Ikut Komisi):** Total frekuensi kehadiran jemaat pada ibadah kategorial (Persekutuan Wanita / Usia Indah) sepanjang tahun 2025 (berupa angka: 0, 1, 2, dst). Indikator ini mengukur keikutsertaan persekutuan tambahan di luar ibadah umum.
10. **Jumlah Anak Aktif 2025:** Berapa anak/remaja yang tertaut di data Sekolah Minggu (dihubungkan otomatis menggunakan pencocokan alamat cerdas berbasis kamus singkatan seperti BNR, BSI, dll)
11. **Anak Berhenti:** Apakah ada anak yang tiba-tiba berhenti hadir di tahun 2025 (Ya/Tidak)

### A.2 Bagaimana Menentukan Siapa yang "Berisiko"? (Aturan Target Label)
Sebelum AI belajar, sistem menetapkan siapa jemaat yang berstatus **"Berisiko"** dan **"Aman"** berdasarkan data riil kehadiran di awal tahun 2026 (Januari hingga 19 Juli 2026):
1. **Penurunan Drastis Ibadah Umum:** Rata-rata kehadiran jemaat di ibadah Minggu pada tahun 2026 anjlok lebih dari 50% dibanding rata-rata kehadirannya di tahun 2025.
2. **Jaring Pengaman Komisi (Safety Net):** Jemaat tersebut **benar-benar tidak pernah hadir sama sekali** di ibadah komisi (Persekutuan Wanita atau Usia Indah) pada tahun 2026.

> **Mengapa Aturan Komisi Ini Sangat Penting?**
> Seseorang yang mulai jarang ke ibadah umum hari Minggu belum tentu meninggalkan gereja jika ia masih aktif bersekutu di kegiatan komisi. Jika ia masih hadir di komisi walau hanya 1 atau 2 kali, gereja menganggap jemaat tersebut masih terhubung dengan komunitas, sehingga statusnya tetap **AMAN**. Jemaat baru diberi label **BERISIKO** jika kedua pintunya benar-benar tertutup (ibadah Minggu anjlok DAN komisi 0).

### A.3 Pengubahan Teks menjadi Angka (One-Hot Encoding)
AI tidak mengerti kata "Wanita" atau "Wilayah 6". Oleh karena itu, kita memecahnya menggunakan *One-Hot Encoding* (Memberi angka 1 jika Ya, 0 jika Tidak).

**Contoh 1 Jemaat:**
* Asli: `Gender = Pria`, `Wilayah = LK`.
* Diubah menjadi: `Gender_Pria = 1`, `Gender_Wanita = 0`, `Wilayah_LK = 1`, `Wilayah_1 = 0` (dan seterusnya).

> **Hasil Akhir:** Dari 11 indikator asli, sistem mengubahnya menjadi **25 kolom angka (fitur numerik)** yang siap dipelajari oleh AI tanpa mengubah skala aslinya (*scale-invariance*).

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
Algoritma Random Forest final hasil optimasi dapat dianalogikan sebagai **200 pengambil keputusan** (*Decision Trees*) yang menelaah data jemaat secara mandiri dan bersama-sama melakukan pemungutan suara (*voting*).
1. Setiap detektif (pohon) akan melihat indikator jemaat dan memberikan voting: "Aman" atau "Berisiko".
2. Hasil akhirnya adalah **Probabilitas (0 sampai 1)** yang merupakan rata-rata suara mereka.
   * *Contoh:* Jika dari 200 detektif, ada 120 yang menilai Berisiko, maka probabilitasnya adalah **0.60 (60%)**.

### C.2 XGBoost (Sistem Belajar dari Kesalahan Beruntun)
Algoritma XGBoost menggunakan pendekatan yang berbeda. Ia bekerja layaknya sebuah sistem evaluasi beruntun yang terus-menerus memperbaiki kesalahannya sendiri dari tahap ke tahap.
1. Model membuat prediksi dasar pada iterasi pertama.
2. Setiap kali model melakukan kesalahan prediksi (terutama salah menebak jemaat berisiko, karena ingat bobotnya 4.12x lebih besar), model akan menyesuaikan dan memperbaiki bobot perhitungannya pada iterasi berikutnya.
3. Setelah **200 tahap perbaikan** (*boosting*), ia mengeluarkan prediksi probabilitas akhir (misalnya **0.65 (65%)**).

---

## BAGIAN D — MEMBACA HASIL (THRESHOLD DAN CONFUSION MATRIX)

AI tidak mengeluarkan jawaban "Ya" atau "Tidak". Ia mengeluarkan probabilitas kepastian (0% - 100%). Kapan kita harus menganggap seseorang Berisiko? Disinilah batas (*Threshold*) digunakan.

### D.1 Penyesuaian Batas Sensitivitas (Threshold Tuning)
Secara standar, batas penentu adalah 0.50 (50%). Namun, untuk mendeteksi dini *churn*, kita ingin model lebih waspada (sensitif). 
* Batas XGBoost yang dipakai: **0.55** (55%)
* Batas Random Forest yang dipakai: **0.45** (45%)
*Catatan: Nilai batas ini dicari secara matematis melalui pengujian 5-Fold Cross-Validation agar mendeteksi jemaat berisiko sebanyak mungkin tanpa terlalu sering membunyikan alarm palsu.*

### D.2 Membaca Tabel Evaluasi Ujian (Confusion Matrix)
Dari 187 jemaat *Data Uji*, kita melihat seberapa pintar kedua kandidat AI kita:

#### 1. Hasil Ujian XGBoost (Batas 0.55)
| Aktual vs Tebakan AI | AI Menebak AMAN | AI Menebak BERISIKO |
| ------------------- | :-----------------: | :--------------------: |
| **Aslinya AMAN** (151) | **115 (Tebakan Benar)** | 36 (Alarm Palsu) |
| **Aslinya BERISIKO** (36) | 5 (AI Terlewat/Gagal) | **31 (Deteksi Sukses - 86.1%)** |

* **Recall (Sensitivitas) = 86.1%:** Dari 36 jemaat berisiko, AI menangkap 31 orang (hanya terlewat 5).
* **Precision (Ketepatan) = 46.3%:** Dari 67 orang yang ditebak berisiko, 31 orang benar-benar berisiko.
* **F1-Score = 60.2%**

#### 2. Hasil Ujian Random Forest (Batas 0.45)
| Aktual vs Tebakan AI | AI Menebak AMAN | AI Menebak BERISIKO |
| ------------------- | :-----------------: | :--------------------: |
| **Aslinya AMAN** (151) | **118 (Tebakan Benar)** | 33 (Alarm Palsu) |
| **Aslinya BERISIKO** (36) | 6 (AI Terlewat/Gagal) | **30 (Deteksi Sukses - 83.3%)** |

* **Recall (Sensitivitas) = 83.3%:** AI menangkap 30 dari 36 jemaat berisiko (hanya terlewat 6).
* **Precision (Ketepatan) = 47.6%:** Alarm palsu berhasil ditekan menjadi 33 kasus (lebih sedikit daripada XGBoost).
* **F1-Score = 60.6%** (Paling seimbang dan optimal).

### D.3 Mengapa Menoleransi Alarm Palsu?
Dalam pelayanan pastoral gereja, jauh lebih baik mendatangi 33 atau 36 orang yang ternyata masih aman (sekadar menyapa/kunjungan kasih), daripada kehilangan 30 atau 31 jemaat tanpa gereja pernah menyadarinya sama sekali.

---

## BAGIAN E — KESIMPULAN CARA KERJA DASHBOARD

Secara garis besar, saat Anda menggunakan *Dashboard*, beginilah alur yang terjadi dalam hitungan milidetik:

1. **Dashboard (Frontend)** mengirimkan data 11 fitur jemaat (misal: Total hadir, keikutsertaan komisi, variabilitas kehadiran, status anak).
2. **Backend (Otak AI)** membaca model `.pkl` (Random Forest atau XGBoost).
3. AI mengkalkulasi probabilitas risiko jemaat tersebut.
4. Jika probabilitas melewati batas *threshold*, sistem menandai jemaat sebagai **"Berisiko"**.
5. Modul **Explainable AI (SHAP)** menerjemahkan alasan keputusan: *"Jemaat ini berisiko 65% karena tren kehadiran di akhir tahun anjlok dan riwayat kehadiran komisi rendah."*
6. Informasi prioritas dan penjelasan visual tersaji langsung di layar untuk membantu Majelis Jemaat mengambil tindakan pastoral secara tepat sasaran.

