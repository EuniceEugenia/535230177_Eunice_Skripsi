# Panduan Revisi Kalimat Draft Naskah (Word) Bab I dan Bab III

Dokumen ini memuat **daftar lokasi subbab, kalimat asli dalam naskah draft proposal**, serta **rekomendasi kalimat pengganti** yang siap kamu *copy-paste* langsung ke Microsoft Word.

Seluruh revisi ditujukan untuk:
1. **Menyelaraskan cakupan sistem dengan implementasi aktual** (5 halaman frontend React, backend FastAPI, model inferensi, SHAP explainability, dan filter wilayah) agar tidak menjanjikan fitur spekulatif (*upload*, *export*, *role pastoral*, dsb.).
2. **Memperjelas metodologi data split**: pembagian 80:20 *hold-out test set* untuk evaluasi akhir, sedangkan *Stratified 5-Fold Cross-Validation* digunakan untuk tuning parameter dan pencarian threshold optimal di data latih.
3. **Memperbaiki nomor rujukan lampiran yang keliru (*cross-reference typo*)**.

---

## 1. BAB I: Subbab 1.3 Komponen Rancangan (Halaman 9–10)

### Lokasi 1: Paragraf Terakhir Subbab 1.3
* **Letak**: Halaman 9–10 (sebelum masuk ke subbab 1.4 Spesifikasi Rancangan).
* **Teks Asli di Naskah Word**:
  > "Berdasarkan kebutuhan pihak Gereja Kristus Bogor, aplikasi dirancang dalam bentuk aplikasi berbasis web sebagai media untuk menyajikan hasil klasifikasi dan interpretasi model. Aplikasi menyediakan fitur autentikasi pengguna, pengelolaan data kehadiran, klasifikasi risiko, visualisasi hasil klasifikasi, interpretasi menggunakan SHAP, serta daftar prioritas jemaat yang memerlukan perhatian lebih lanjut. Aplikasi juga menyediakan fitur pencatatan status tindak lanjut untuk membantu pihak yang berwenang memantau proses tindak lanjut terhadap jemaat yang menjadi prioritas. Hak akses pengguna disesuaikan dengan kewenangan masing-masing sehingga pengelolaan data dan informasi tindak lanjut dapat dilakukan secara terkontrol."

* **Ubah Menjadi**:
  > "Berdasarkan kebutuhan pihak Gereja Kristus Bogor, aplikasi dirancang dalam bentuk aplikasi berbasis web sebagai media untuk menyajikan hasil klasifikasi dan interpretasi model secara interaktif. Aplikasi menyediakan modul autentikasi pengguna untuk melindungi akses data jemaat, dasbor ringkasan (*Overview*) yang merangkum indikator kinerja utama (*KPI Cards*) dan distribusi risiko per wilayah, daftar prioritas jemaat (*Priority Members*) yang diurutkan berdasarkan tingkat probabilitas risiko tertinggi, modul detail jemaat yang dilengkapi visualisasi kontribusi fitur *Explainable AI* menggunakan SHAP (*TreeExplainer*), serta halaman informasi model (*Model Info*) yang menyajikan dokumentasi perbandingan performa kandidat model Random Forest dan XGBoost."

---

## 2. BAB I: Subbab 1.4 Spesifikasi Rancangan (Halaman 10–11)

### Lokasi 2: Poin-Poin Spesifikasi Rancangan
* **Letak**: Halaman 10–11, Poin 1 sampai 6.
* **Teks Asli di Naskah Word**:
  > "1. Modul Autentikasi: Digunakan untuk mengatur proses masuk pengguna ke dalam aplikasi dan membatasi akses fitur berdasarkan hak akses yang telah ditentukan.  
  > 2. Modul Pengelolaan Data: Digunakan untuk memasukkan atau mengunggah data kehadiran jemaat yang diperlukan dalam proses klasifikasi risiko sesuai dengan struktur dan atribut yang dibutuhkan sistem.  
  > 3. Modul Klasifikasi Risiko: Digunakan untuk menjalankan algoritma Random Forest Classifier dan XGBoost sebagai kandidat model untuk mengklasifikasikan risiko penurunan keaktifan jemaat berdasarkan data yang tersedia. Pemilihan model yang akan diimplementasikan didasarkan pada hasil perbandingan kinerja kedua algoritma tersebut.  
  > 4. Modul Interpretasi Hasil: Digunakan untuk menampilkan interpretasi hasil klasifikasi menggunakan SHAP, baik secara global maupun individual, sehingga pengguna dapat melihat kontribusi fitur terhadap hasil klasifikasi.  
  > 5. Modul Visualisasi dan Prioritas Jemaat: Digunakan untuk menyajikan hasil klasifikasi dalam bentuk tabel dan visualisasi serta menampilkan daftar jemaat berdasarkan hasil klasifikasi sebagai informasi pendukung dalam menentukan prioritas tindak lanjut.  
  > 6. Modul Informasi dan Tindak Lanjut: Digunakan untuk menampilkan informasi mengenai aplikasi dan perancangan serta mencatat status tindak lanjut terhadap jemaat yang menjadi prioritas. Fitur ini dibatasi pada pencatatan dan pemantauan status tindak lanjut dan tidak mencakup pengelolaan pelayanan pastoral secara keseluruhan."

* **Ubah Menjadi**:
  > "Spesifikasi rancangan aplikasi mencakup lima komponen antarmuka utama yang terintegrasi dengan layanan *Application Programming Interface* (API):  
  > 1. Modul Autentikasi: Berfungsi mengamankan akses ke dalam sistem antarmuka dasbor melalui verifikasi kredensial pengguna terdaftar (*token-based session*).  
  > 2. Modul Ringkasan Eksekutif (*Dashboard Overview*): Berfungsi menyajikan metrik agregat kehadiran jemaat, rasio kelas risiko, perbandingan tren kehadiran lintas tahun, serta visualisasi sebaran proporsi risiko pada tiap wilayah pelayanan gereja.  
  > 3. Modul Prioritas Jemaat (*Priority Members*): Berfungsi menampilkan tabel klasifikasi jemaat yang diurutkan secara dinamis berdasarkan nilai probabilitas risiko (*risk score*) tertinggi, disertai fasilitas penyaringan (*filtering*) berdasarkan wilayah domisili untuk mempermudah identifikasi awal.  
  > 4. Modul Detail Jemaat dan Interpretasi SHAP: Berfungsi menyajikan profil riwayat presensi individual jemaat secara longitudinal beserta visualisasi *waterfall plot* SHAP (*TreeExplainer*) yang menjelaskan kontribusi spesifik setiap fitur terhadap hasil prediksi jemaat bersangkutan.  
  > 5. Modul Informasi dan Komparasi Model: Berfungsi mendokumentasikan spesifikasi teknis kandidat model, matriks fitur masukan, serta visualisasi perbandingan metrik evaluasi klasifikasi (*Confusion Matrix*, kurva ROC-AUC, dan PR-AUC) antara Random Forest Classifier dan XGBoost."

---

## 3. BAB III: Subbab 3.1.2.1 Alur Training (Halaman 86–87)

### Lokasi 3: Penjelasan Skema Pembagian Data & Validasi Silang
* **Letak**: Halaman 86, paragraf pertama di bawah judul "3.1.2.1 Alur Training".
* **Teks Asli di Naskah Word**:
  > "Pada tahap training, dataset historis yang telah melalui proses pra-pemrosesan (sebagaimana diuraikan pada Bab II) langsung dibagi menjadi data pelatihan dan data pengujian. Secara keseluruhan, alur proses training ditunjukkan pada flowchart pada Lampiran 3. Pembagian data latih dan uji tidak hanya mempertahankan proporsi kelas, melainkan diterapkan secara ketat menggunakan skema validasi silang Stratified 5-Fold Cross-Validation. Skema K-Fold dengan stratifikasi (K=5) wajib digunakan guna menangani ketimpangan dataset (rasio aman 81 : risiko 19), memastikan representasi kelas berisiko dalam setiap rotasi lipatan eksperimen berjumlah setara secara statistik."

* **Ubah Menjadi**:
  > "Pada tahap pelatihan (*training*), dataset final yang telah melalui proses pra-pemrosesan terlebih dahulu dipisahkan menggunakan metode *Stratified Train-Test Split* dengan proporsi 80% sebagai data pelatihan (748 sampel jemaat) dan 20% sebagai data pengujian akhir tak terlihat (*unseen test set*, 187 sampel jemaat). Pemisahan secara terstratifikasi dilakukan untuk menjaga keseimbangan rasio ketimpangan kelas target (sekitar 81% Aman berbanding 19% Berisiko) pada kedua kelompok data. Selanjutnya, pada kelompok 80% data pelatihan, skema validasi silang *Stratified 5-Fold Cross-Validation* diterapkan untuk keperluan penalaan hiperparameter (*hyperparameter tuning*) melalui *GridSearchCV* serta penentuan nilai ambang batas probabilitas (*classification threshold*) yang optimal bagi masing-masing kandidat model. Secara keseluruhan, bagan alir proses pelatihan model disajikan pada Lampiran 3."

---

### Lokasi 4: Perbaikan Nomor Rujukan Lampiran Pembobotan
* **Letak**: Halaman 87, baris ke-4 s.d. 6 (tepat sebelum paragraf "Data pelatihan kemudian digunakan...").
* **Teks Asli di Naskah Word**:
  > "...sehingga model akan selalu menghasilkan stabilitas yang konstan pada setiap eksekusi. (Contoh perhitungan pembobotan terdapat pada Lampiran 7)."

* **Ubah Menjadi**:
  > "...sehingga model akan selalu menghasilkan stabilitas yang konstan pada setiap eksekusi. Contoh perhitungan pembobotan kelas penanganan *imbalance* disajikan pada Lampiran 8 untuk XGBoost (*scale_pos_weight*) dan Lampiran 9 untuk Random Forest (*class_weight*), sedangkan formulasi *proxy label* diuraikan pada Lampiran 7."

---

## 4. BAB III: Subbab 3.1.3 Rancangan Antarmuka (Halaman 88–90)

### Lokasi 5: Penjelasan Rinci Antarmuka Aplikasi
* **Letak**: Halaman 89–90 (seluruh paragraf setelah paragraf pengantar subbab 3.1.3).
* **Teks Asli di Naskah Word**:
  > "Halaman autentikasi digunakan sebagai halaman awal untuk membatasi akses terhadap aplikasi. Pengguna memasukkan informasi autentikasi sebelum dapat mengakses fungsi utama sistem. Setelah berhasil masuk, pengguna diarahkan menuju halaman dashboard yang menyajikan ringkasan informasi hasil klasifikasi dan kondisi data yang telah diproses.  
  > Halaman pengelolaan data digunakan untuk memasukkan atau mengunggah data historis dengan struktur yang sesuai dengan format fitur yang telah ditentukan pada tahap pengembangan model. Sistem melakukan pemeriksaan terhadap struktur data sebelum data diproses lebih lanjut. Tahap tersebut bertujuan untuk mengurangi kesalahan input yang dapat menyebabkan data tidak sesuai dengan kebutuhan model.  
  > Halaman hasil klasifikasi digunakan untuk menampilkan hasil prediksi setiap jemaat dalam bentuk kelas Berisiko atau Tidak Berisiko serta probabilitas yang dihasilkan model. Penyajian probabilitas diperlukan agar pengguna dapat mengetahui tingkat keyakinan relatif model terhadap kelas yang diberikan tanpa menganggap probabilitas tersebut sebagai ukuran kepastian kondisi jemaat.  
  > Halaman detail klasifikasi digunakan untuk menampilkan informasi yang lebih rinci mengenai hasil prediksi suatu jemaat. Halaman ini dapat dilengkapi dengan visualisasi SHAP yang menunjukkan kontribusi fitur terhadap hasil prediksi. SHAP pada konteks ini digunakan sebagai metode interpretasi model dan bukan sebagai bukti hubungan sebab-akibat antara suatu karakteristik dengan penurunan keaktifan jemaat. Konsep SHAP menjelaskan kontribusi fitur terhadap prediksi model melalui nilai atribusi fitur.  
  > Dashboard digunakan untuk menyajikan informasi hasil klasifikasi dalam bentuk yang lebih ringkas, seperti distribusi kelas, daftar jemaat berdasarkan hasil klasifikasi, probabilitas Berisiko, serta informasi interpretasi yang relevan. Apabila daftar prioritas tindak lanjut digunakan, mekanismenya harus didefinisikan secara eksplisit. Rancangan yang paling sederhana adalah mengurutkan jemaat berdasarkan probabilitas kelas Berisiko dari nilai tertinggi ke nilai terendah. Mekanisme tersebut merupakan pengurutan hasil prediksi, bukan model klasifikasi tambahan."

* **Ubah Menjadi**:
  > "Halaman autentikasi (*Login*) berfungsi sebagai gerbang keamanan awal untuk memvalidasi kredensial pengguna sebelum dapat mengakses modul analitik di dalam aplikasi.  
  > Halaman ringkasan (*Overview*) menyajikan visualisasi tingkat makro yang merangkum metrik utama, meliputi total populasi jemaat aktif teranalisis, jumlah serta persentase jemaat berisiko, komposisi distribusi kelas, dan perbandingan tingkat risiko pada masing-masing wilayah pelayanan gereja.  
  > Halaman prioritas jemaat (*Priority Members*) menyajikan daftar tabel jemaat yang secara otomatis diurutkan berdasarkan probabilitas risiko (*risk score*) dari nilai tertinggi ke terendah. Mekanisme pemeringkatan ini bertujuan mempermudah pelayan jemaat dalam menentukan urutan atensi tindak lanjut awal. Halaman ini turut dilengkapi fitur penyaringan (*filter*) wilayah sehingga pemantauan dapat difokuskan pada teritori pelayanan tertentu.  
  > Halaman detail jemaat (*Member Detail*) menyajikan riwayat keaktifan individual jemaat secara komprehensif, mencakup identitas anonim, domisili wilayah, rekapitulasi kehadiran longitudinal, serta grafik kontribusi fitur lokal berbasis nilai SHAP (*TreeExplainer*). Visualisasi SHAP ini memberikan transparansi mengenai atribut apa saja yang mendorong model menetapkan status berisiko pada jemaat bersangkutan.  
  > Halaman informasi model (*Model Info*) menyajikan dokumentasi teknis perbandingan performa klasifikasi antara Random Forest Classifier dan XGBoost pada data pengujian, mencakup metrik evaluasi, *confusion matrix*, kurva evaluasi, serta ringkasan kepentingan fitur (*global feature importance*) sebagai rujukan pemahaman bagi pengguna."

---

## 5. BAB III: Subbab 3.1.4 Rancangan Pengujian Sistem Terpadu (Halaman 90–91)

### Lokasi 6: Skenario Pengujian Black-Box
* **Letak**: Halaman 90–91, Poin 1 (Validasi Teknis melalui Black-Box Testing).
* **Teks Asli di Naskah Word**:
  > "1. Validasi Teknis melalui Black-Box Testing Sebelum diujicobakan kepada pihak Gereja Kristus Bogor, arsitektur back-end beserta front-end aplikasi diwajibkan lulus dari 8 skenario uji. Matriks pengujian tersebut meliputi: (1) Perlindungan sesi autentikasi, (2) Integritas kalkulasi dashboard KPI agregat kehadiran, (3) Penanganan asinkron fitur penyaringan wilayah, (4) Waktu dan ketepatan inferensi endpoint model, (5) Eksekusi visualisasi Explainable AI (SHAP Plot), (6) Sinkronisasi prioritas sorting, (7) Ketahanan fitur laporan ekspor (CSV/PDF), serta (8) Keamanan validasi anomali input tak wajar."

* **Ubah Menjadi**:
  > "1. Validasi Teknis melalui Pengujian Black-Box: Sebelum sistem dievaluasi oleh pengguna akhir dari pihak Gereja Kristus Bogor, seluruh fungsi antarmuka pengguna (*front-end*) dan titik akhir layanan antarmuka pemrograman aplikasi (*back-end API*) wajib melalui serangkaian skenario pengujian fungsional terstruktur dengan kriteria keberhasilan mutlak 100% (*Zero Defect Pass Rate*). Matriks pengujian fungsional mencakup: (1) Keamanan mekanisme autentikasi dan validasi *token session*, (2) Ketepatan penyajian metrik ringkasan eksekutif (*KPI cards*) pada dasbor *Overview*, (3) Fungsionalitas pengurutan jemaat berdasarkan skor probabilitas risiko tertinggi pada halaman prioritas, (4) Ketepatan mekanisme penyaringan (*filtering*) daftar jemaat berdasarkan wilayah pelayanan, (5) Ketepatan pengambilan dan pemuatan data profil jemaat individual pada halaman detail, (6) Keberhasilan perenderan visualisasi *waterfall plot* interpretasi SHAP lokal, (7) Konsistensi penyajian metrik komparasi model pada halaman informasi model, serta (8) Penanganan galat (*error handling*) dan ketahanan sistem saat menerima parameter kueri yang tidak valid."

---

## 6. BAB II: Subbab 2.9.1 Black-Box Testing (Halaman 73–74)

### Lokasi 7: Threshold Cutoff pada Boundary Value Analysis
* **Letak**: Halaman 73–74 (paragraf di bawah teknik Boundary Value Analysis).
* **Teks Asli di Naskah Word**:
  > "...seperti pengujian nilai ambang probabilitas klasifikasi (threshold cutoff) pada angka 0.45 dan 0.55, batas kuantitas data kehadiran, serta keakuratan penyaringan wilayah jemaat."

* **Ubah Menjadi**:
  > "...seperti pengujian nilai ambang probabilitas klasifikasi (*classification threshold cutoff*) yang dioptimalkan dari hasil validasi silang (nilai 0,45 untuk kandidat Random Forest dan 0,55 untuk kandidat XGBoost), validasi nilai batas kehadiran jemaat, serta keakuratan mekanisme penyaringan wilayah pelayanan jemaat."
