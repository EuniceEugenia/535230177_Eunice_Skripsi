# Justifikasi Ilmiah Standar Label, Penanganan *Class Imbalance*, dan Arsitektur Keberlanjutan

**Perancangan Skripsi:** Prediksi Risiko Penurunan Keaktifan Jemaat Menggunakan Random Forest dan XGBoost pada Gereja Kristus Bogor  
**Mahasiswa:** Eunice Eugenia Karta (NPM: 535230177)  
**Sumber Verifikasi Eksekusi:** `src/analysis/16_audit_label_and_imbalance.py` & `scripts/build_expert_verification_pdf.py`

> Dokumen ini merangkum seluruh bukti empiris terverifikasi dari eksekusi skrip audit untuk diselaraskan ke dalam Bab 2, Bab 3, Bab 4, dan Bab 5 naskah skripsi guna menjawab catatan dewan penguji sidang.

---

## 1. Justifikasi Penentuan Label & Verifikasi Standar Aman vs Berisiko

### 1.1 Landasan Konseptual *Proxy Labeling* pada Domain *Non-Contractual Churn*
Keanggotaan jemaat pada organisasi gereja termasuk dalam kategori *non-contractual setting* [1], yaitu kondisi di mana anggota tidak mengajukan pemutusan keanggotaan secara administratif formal ketika mulai berhenti berpartisipasi. Pada domain semacam ini, penurunan intensitas partisipasi (*behavioral churn*) didefinisikan secara objektif melalui perbandingan laju kehadiran antar jendela waktu (*temporal split*) [2].

Dalam perancangan ini, jendela waktu dipisahkan secara ketat untuk mencegah kebocoran data (*zero temporal data leakage*):
- **Periode Fitur ($X$):** 10 November–31 Desember 2024 (8 Minggu efektif) dan 1 Januari–31 Desember 2025 (52 Minggu penuh).
- **Periode Target ($Y$):** 1 Januari–19 Juli 2026 (29 Minggu observasi).

Formulasi matematis penetapan label biner `Risiko_Turun`:
$$\text{Rata}_{2025} = \frac{\text{Total\_Hadir\_2025}}{52}, \qquad \text{Rata}_{2026} = \frac{\text{Total\_Hadir\_2026}}{29}$$
$$\text{Risiko\_Turun} = 1 \iff (\text{Rata}_{2025} > 0) \land (\text{Rata}_{2026} < 0{,}5 \times \text{Rata}_{2025}) \land (\text{Hadir\_Komisi\_2026} = 0)$$

### 1.2 Bukti Kuantitatif Keselarasan Label terhadap Kriteria Wawancara GKB
Berdasarkan wawancara dengan Ketua Umum Majelis Jemaat Gereja Kristus Bogor (**Pdt. Andreas Pilipus, M.Th.**), indikasi awal jemaat yang memerlukan perhatian *follow-up* pastoral adalah ketidakhadiran selama **2–3 bulan berturut-turut** ($\approx 8\text{–}12$ minggu), sedangkan ketidakhadiran **6 bulan berturut-turut** dikategorikan tidak aktif.

Hasil audit empiris pada data observasi aktual 2026 ($N = 935$):

| Indikator Realitas Kehadiran 2026 | `Risiko_Turun = 1` ($N = 182$) | `Risiko_Turun = 0` Aktif 2025 ($N = 626$) | Interpretasi Validasi |
| :--- | :---: | :---: | :--- |
| Absen $\ge 8$ minggu berturut-turut (~2 bulan) | **178 / 182 (97,80%)** | — | Hampir seluruh kelas Berisiko memenuhi kriteria absen $\ge 2$ bulan GKB |
| Absen $\ge 12$ minggu berturut-turut (~3 bulan) | **168 / 182 (92,31%)** | — | Mayoritas sangat tinggi melampaui batas 3 bulan berturut-turut |
| Absen $\ge 2$ bulan kalender penuh berturut-turut | **176 / 182 (96,70%)** | 166 / 626 (26,52%) | Pemisahan perilaku yang kontras antara kelas Berisiko dan Aman |
| Absen $\ge 3$ bulan kalender penuh berturut-turut | **162 / 182 (89,01%)** | 81 / 626 (12,94%) | 89% kelas Berisiko mengalami kekosongan $\ge 3$ bulan penuh |
| 0 kehadiran total selama 7 bulan di 2026 | **116 / 182 (63,74%)** | 2 / 626 (0,32%) | 2 jemaat di kelas 0 tetap aktif pada Komisi PW/Usindah 2026 (*safety net*) |
| Diselamatkan *Safety Net* Komisi 2026 | **6 jemaat** (188 $\to$ 182) | — | Mencegah pelabelan keliru pada jemaat aktif di Komisi PW/Usindah |

### 1.3 Analisis Sensitivitas Ambang Penurunan (30% s.d. 70%)
Untuk memverifikasi bahwa ambang penurunan **$> 50\%$** tidak ditetapkan secara sembarangan, dilakukan uji sensitivitas pada rentang 30%–70% (grafik 300 DPI tersimpan di `figures/label_threshold_sensitivity.png`):

| Aturan Ambang Penurunan (+ Komisi 2026 = 0) | Jumlah Berisiko | Proporsi Populasi | Irisan Absen $\ge 8$ Minggu | Irisan Absen $\ge 3$ Bulan | RF 5-Fold CV AUC | XGB 5-Fold CV AUC |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Penurunan $> 30\%$ | 262 | 28,02% | 88,17% | 67,18% | 0,7806 | 0,7857 |
| Penurunan $> 40\%$ | 228 | 24,39% | 94,30% | 76,75% | 0,8001 | 0,8008 |
| **Penurunan $> 50\%$ (Terpilih)** | **182** | **19,47%** | **97,80%** | **89,01%** | **0,8347** | **0,8383** |
| Penurunan $> 60\%$ | 163 | 17,43% | 99,39% | 92,02% | 0,8413 | 0,8437 |
| Penurunan $> 70\%$ | 139 | 14,87% | 99,28% | 98,56% | 0,8642 | 0,8727 |

Ambang **$> 50\%$** merupakan titik optimal (*knee point*): ambang 30%–40% terlalu sensitif terhadap fluktuasi normal (sakit/dinas/liburan) dan menurunkan keterpisahan model (AUC turun ke 0,78–0,80), sedangkan ambang 60%–70% terlalu ketat sehingga berisiko menunda deteksi dini (*delayed detection*) terhadap jemaat yang sudah mulai jarang hadir.

### 1.4 Audit Kohort Populasi Penuh ($N = 935$) vs Kohort Aktif 2025 ($N = 808$)
Sebanyak 127 jemaat memiliki `Total_Hadir_2025 = 0` dan dipisahkan sebagai kategori arsip **Tidak Aktif** pada antarmuka dasbor. Untuk memastikan bahwa keberadaan 127 jemaat tersebut pada dataset pelatihan ($N = 935$) tidak menggelembungkan kinerja model, dilakukan audit pembandingan terhadap pelatihan murni pada kohort aktif 2025 ($N = 808$, Test Set $= 162$):

| Kohort Evaluasi | Kandidat Model | Threshold | Recall | Precision | F1-Score | ROC-AUC | PR-AUC |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Populasi Penuh ($N = 935$, Test $= 187$) | Random Forest | 0,45 | 83,33% | 47,62% | **60,61%** | 0,8756 | 0,5953 |
| Populasi Penuh ($N = 935$, Test $= 187$) | XGBoost | 0,55 | 86,11% | 46,27% | **60,19%** | 0,8717 | 0,5585 |
| Kohort Aktif 2025 ($N = 808$, Test $= 162$) | Random Forest | 0,45 | 83,33% | 47,62% | **60,61%** | 0,8362 | **0,6368** |
| Kohort Aktif 2025 ($N = 808$, Test $= 162$) | XGBoost | 0,55 | 77,78% | 47,46% | **58,95%** | 0,8372 | **0,6057** |

Hasil audit membuktikan bahwa tanpa 127 jemaat non-aktif sekalipun, Random Forest mempertahankan F1-Score identik (**60,61%**) dengan peningkatan PR-AUC menjadi **0,6368**, dan kedua model tetap memiliki daya diskriminasi solid (ROC-AUC $> 0{,}83$).

### 1.5 Konfirmasi Formal Pihak Gereja Kristus Bogor (Lembar Konfirmasi Usulan Indikator & Kriteria)
Untuk memastikan bahwa usulan indikator masukan maupun rumusan kriteria penetapan status keaktifan (*Berisiko*, *Aman*, dan *Tidak Aktif*) tidak disusun secara sepihak, skrip `scripts/build_expert_verification_pdf.py` menghasilkan dokumen formal 1 halaman A4 hitam-putih `outputs/audit/Lembar_Konfirmasi_Kriteria_Label_GKB.pdf` yang memuat:
1. **Bagian A — Ringkasan 11 Indikator Historis (2024–2025):** pengelompokan non-teknis atas 4 kelompok faktor (Demografi & Wilayah, Pola Kehadiran Ibadah Umum, 9 Hari Raya & Komisi PW/Usindah, serta Konteks Keluarga Anak/Remaja, tanpa menggunakan sesi/jam ibadah).
2. **Bagian B — Usulan Kriteria Tiga Kategori Status (2026):** definisi operasional *Berisiko*, *Aman*, dan *Tidak Aktif* beserta pertimbangan pastoral dan bukti empiris data GKB 2026 (`97,8%` absen $\ge 8$ minggu beruntun).
3. **Konfirmasi & Blok Tanda Tangan Resmi:** pernyataan konfirmasi bahwa usulan indikator dan kriteria dinilai masuk akal (*reasonable*) dan relevan sebagai alat bantu pendukung awal pelayanan pastoral (bukan keputusan mutlak), dengan blok tanda tangan Ketua Umum Majelis Jemaat Gereja Kristus Bogor (**Pdt. Andreas Pilipus, M.Th.**) yang siap dilampirkan langsung pada bagian *Lampiran* naskah skripsi.

---

## 2. Justifikasi Penanganan *Class Imbalance* (Studi Ablasi Empiris)

Dataset perancangan ini memiliki rasio ketimpangan kelas sedang (*moderate imbalance*) sebesar **80,53% Aman (753) : 19,47% Berisiko (182)** atau rasio **4,123 : 1** pada *train set* ($602 : 146$). Berdasarkan literatur *imbalanced learning* [3], [4], strategi *cost-sensitive learning* (`class_weight='balanced'` dan `scale_pos_weight`) direkomendasikan untuk data tabular berfitur kategorikal *One-Hot Encoding* dibandingkan teknik interpolasi sintetis (SMOTE) karena menjaga keaslian distribusi observasi riil tanpa menciptakan rekaman jemaat fiktif.

Hasil studi ablasi empiris pada **5-Fold Stratified CV** dan **Frozen Test Set ($N = 187$)** (`figures/imbalance_ablation_comparison.png`):

| Kandidat Model | Strategi Penanganan Imbalance | Threshold | CV F1 (5-Fold) | CV AUC | Test Recall | Test Precision | **Test F1** | Test ROC-AUC | FN (Terlewat) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Random Forest | Tanpa Penanganan (*No-Weight*) | 0,50 | 0,3765 | 0,8106 | 33,33% | 66,67% | 44,44% | 0,8863 | **24** |
| **Random Forest** | **Cost-Sensitive (`class_weight='balanced'`)** | **0,45** | **0,5323** | **0,8148** | **83,33%** | **47,62%** | **60,61%** | **0,8755** | **6** |
| Random Forest | Random Oversampling | 0,50 | 0,5208 | 0,8111 | 83,33% | 48,39% | 61,22% | 0,8782 | 6 |
| Random Forest | Random Undersampling | 0,50 | 0,5141 | 0,7987 | 83,33% | 42,86% | 56,60% | 0,8889 | 6 |
| Random Forest | SMOTE (Interpolasi k-NN) | 0,50 | 0,4686 | 0,8075 | 63,89% | 51,11% | 56,79% | 0,8714 | 13 |
| XGBoost | Tanpa Penanganan (*No-Weight*) | 0,50 | 0,1312 | 0,8088 | **2,78%** | 50,00% | **5,26%** | 0,8845 | **35** |
| **XGBoost** | **Cost-Sensitive (`scale_pos_weight=4.123`)** | **0,55** | **0,5414** | **0,8116** | **86,11%** | **46,27%** | **60,19%** | **0,8717** | **5** |
| XGBoost | Random Oversampling | 0,50 | 0,5330 | 0,8116 | 86,11% | 41,89% | 56,36% | 0,8735 | 5 |
| XGBoost | Random Undersampling | 0,50 | 0,5197 | 0,7978 | 88,89% | 42,67% | 57,66% | 0,8730 | 4 |
| XGBoost | SMOTE (Interpolasi k-NN) | 0,50 | 0,5342 | 0,7939 | 80,56% | 46,03% | 58,59% | 0,8901 | 7 |

**Kesimpulan Empiris Ablasi:**
1. **Tanpa penanganan (*No-Weight*) gagal total sebagai *early warning***: Random Forest melewatkan 24/36 jemaat berisiko (Recall 33,33%), sementara XGBoost kolaps total dengan hanya mendeteksi 1/36 jemaat (Recall 2,78%, F1 5,26%).
2. **Cost-Sensitive Class Weighting menempati peringkat #1 pada 5-Fold Stratified CV untuk kedua model**: menghasilkan CV F1 dan CV AUC tertinggi pada Random Forest (`0,5323` / `0,8148`) maupun XGBoost (`0,5414` / `0,8116`), sekaligus mempertahankan keaslian data tanpa duplikasi (*oversampling*), tanpa kehilangan ~75% data mayoritas (*undersampling*), dan tanpa interpolasi biner fiktif pada 16 kolom *One-Hot Encoding* (*SMOTE*).

---

## 3. Keberlanjutan Sistem (*Rolling-Window*) & Batasan Generalisasi

1. **Klasifikasi Tabular Non-Time-Series dengan *Rolling-Window Periodic Retraining*:**
   Perancangan ini tidak menggunakan pemodelan *time-series forecasting* (seperti ARIMA/LSTM) mengingat histori absensi digital GKB baru mencakup ~1,5 tahun. Keberlanjutan antar-tahun diwujudkan melalui halaman Administrator (`/admin`) dengan mekanisme ***Rolling-Window Retraining*** (mis. Siklus 1: fitur 2024–2025 $\to$ target 2026; Siklus 2: fitur 2025–2026 $\to$ target 2027) yang didukung oleh input label periode dinamis dan alias kolom agnostik-tahun.
2. **Batasan Generalisasi untuk Gereja Lain (Saran Pengembangan Bab 5.2):**
   - Pada **Mode 1 (Template 11 Fitur)**, `OneHotEncoder` dan seluruh antarmuka membaca daftar `Wilayah` serta jumlah jemaat secara dinamis sehingga dapat digunakan apabila data telah dipetakan ke format 11 atribut baku.
   - Ekstraksi mentah (**Mode 2**) bergantung pada format ekspor **Gerejasoft GKB** (termasuk singkatan alamat Bogor `BNR/BSI/BTN`, 9 Hari Raya GKB, dan struktur Komisi PW/Usindah) serta kurasi/izin data oleh Majelis Jemaat. Oleh karena itu, pembangunan konektor ETL lintas vendor aplikasi gereja lain, *custom feature builder*, serta peralihan menuju pemodelan *time-series / survival analysis* (apabila data digital $\ge 3\text{–}5$ tahun telah tersedia) ditetapkan secara eksplisit sebagai keterbatasan perancangan dan saran pengembangan masa mendatang.

---

## Referensi (Format IEEE)

[1] P. S. Fader, B. G. S. Hardie, and K. L. Lee, "Counting your customers the easy way: An alternative to the Pareto/NBD model," *Marketing Science*, vol. 24, no. 2, pp. 275–284, 2005.  
[2] K. Coussement and D. Van den Poel, "Churn prediction in subscription services: An application of support vector machines while comparing two parameter-selection techniques," *Expert Systems with Applications*, vol. 34, no. 1, pp. 313–327, 2008.  
[3] H. He and E. A. Garcia, "Learning from imbalanced data," *IEEE Transactions on Knowledge and Data Engineering*, vol. 21, no. 9, pp. 1263–1284, 2009.  
[4] A. Fernández, S. García, M. Galar, R. C. Prati, B. Krawczyk, and F. Herrera, *Learning from Imbalanced Data Sets*. Cham, Switzerland: Springer, 2018.
