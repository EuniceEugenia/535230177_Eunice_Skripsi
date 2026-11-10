# Analisis Evaluasi User Experience Questionnaire (UEQ)

**Perancangan Sistem Prediksi Risiko Penurunan Keaktifan Jemaat**  
**Gereja Kristus Bogor**  
*Mahasiswa: Eunice Eugenia Karta (NPM: 535230177)*  
*Sumber Data Terverifikasi: [ueq_summary.json](../outputs/ueq/ueq_summary.json) & `src/analysis/15_ueq_analysis.py`*

---

## 1. Profil Responden Teranonimisasi ($N = 10$)

Evaluasi pengalaman pengguna (*user experience*) dilaksanakan menggunakan instrumen baku **User Experience Questionnaire (UEQ)** versi Bahasa Indonesia yang terdiri atas 26 butir pasangan kata sifat bertentangan (*semantic differential*) pada rentang penilaian `1` s.d. `7` [1], [2]. Seluruh identitas email responden telah dianonimkan menjadi `R01` s.d. `R10` untuk menjaga privasi.

**Tabel 1. Profil Agregat Responden Pengujian UEQ ($N = 10$)**

| Karakteristik Responden | Kategori / Statistik | Nilai |
| :--- | :--- | :---: |
| **Jumlah Total Responden** | Keseluruhan Sampel | **10 orang** |
| **Peran Pelayanan** | Majelis Jemaat (MJ) | 7 orang (70%) |
| | Bagian Tata Usaha (TU) | 1 orang (10%) |
| | Rohaniwan | 1 orang (10%) |
| | Penguji / Evaluator Eksternal | 1 orang (10%) |
| **Frekuensi Penggunaan Aplikasi/Dasbor** | Rata-rata (Skala 1–5) | **3,60** (Rentang: 2 – 5) |
| **Paparan Demonstrasi Sebelumnya** | Belum Pernah | 10 orang (100%) |

---

## 2. Hasil Evaluasi 6 Skala UEQ dan Pemetaan Benchmark Global

Skor mentah responden (`1` s.d. `7`) ditransformasikan ke dalam skala simetris UEQ `[-3,00, +3,00]` dengan penyesuaian polaritas untuk 13 butir berarah terbalik (`Positif -> Negatif`) dan 13 butir berarah normal (`Negatif -> Positif`). Interval kepercayaan 95% (*95% CI*) dihitung menggunakan distribusi-$t$ ($df = 9$, $t_{0,975} = 2,2622$), sedangkan pemetaan kategori kualitas merujuk pada norma dataset *UEQ Benchmark* oleh Schrepp, Hinderks, dan Thomaschewski (2017) [3].

**Tabel 2. Rekapitulasi Skor 6 Skala UEQ dan Perbandingan Benchmark ($N = 10$)**

| Skala UEQ | Jumlah Butir | Rata-rata (*Mean*) | Simpangan Baku (*SD*) | Varians | *95% CI* ($t$-dist) | Cronbach's $\alpha$ | Kategori Benchmark |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Daya Tarik (*Attractiveness*)** | 6 | **+1,47** (`1,4667`) | 0,8671 | 0,7519 | [0,85 ; 2,09] | 0,8936 | **Above Average** |
| **Kejelasan (*Perspicuity*)** | 4 | **+0,65** (`0,6500`) | 1,0685 | 1,1417 | [-0,11 ; 1,41] | 0,8727 | **Below Average** |
| **Efisiensi (*Efficiency*)** | 4 | **+1,85** (`1,8500`) | 0,8676 | 0,7528 | [1,23 ; 2,47] | 0,9127 | **Excellent** |
| **Ketepatan (*Dependability*)** | 4 | **+1,45** (`1,4500`) | 0,6952 | 0,4833 | [0,95 ; 1,95] | 0,4330 | **Above Average** |
| **Stimulasi (*Stimulation*)** | 4 | **+1,55** (`1,5500`) | 0,8644 | 0,7472 | [0,93 ; 2,17] | 0,6543 | **Excellent** |
| **Kebaruan (*Novelty*)** | 4 | **+1,70** (`1,7000`) | 0,8960 | 0,8028 | [1,06 ; 2,34] | 0,8651 | **Excellent** |

*Catatan Reliabilitas:* Pada ukuran sampel evaluasi lapangan terbatas ($N = 10$), nilai koefisien Cronbach's $\alpha$ bersifat indikatif. Empat skala menunjukkan konsistensi internal yang sangat baik ($\alpha > 0,86$), *Stimulation* berada pada tingkat moderat ($\alpha = 0,6543$), sedangkan *Dependability* menunjukkan $\alpha = 0,4330$ akibat variasi respons pada butir *Aman/Tidak aman* (`Item 17`, rentang `-3,0` s.d. `+2,0`).

Visualisasi perbandingan ke-6 skala terhadap pita benchmark global disajikan pada berkas [ueq_benchmark_comparison.png](../figures/ueq_benchmark_comparison.png).

---

## 3. Kualitas Tingkat Tinggi (*Attractiveness, Pragmatic, Hedonic*)

Berdasarkan pengelompokan UEQ Handbook [2], rata-rata kualitas pragmatis (aspek fungsional berorientasi tugas: *Perspicuity, Efficiency, Dependability*) dan kualitas hedonis (aspek non-tugas/pengalaman emosional: *Stimulation, Novelty*) terangkum pada Tabel 3 dan grafik [ueq_pragmatic_hedonic.png](../figures/ueq_pragmatic_hedonic.png).

**Tabel 3. Ringkasan Kualitas Tingkat Tinggi UEQ ($N = 10$)**

| Dimensi Kualitas | Skala Pembentuk | *Mean* | *SD* | *95% CI* ($t$-dist) | Interpretasi Umum ($> +0,80$) |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **Daya Tarik (*Attractiveness*)** | *Attractiveness* | **+1,47** (`1,4667`) | 0,8671 | [0,85 ; 2,09] | Evaluasi Positif Kuat |
| **Kualitas Pragmatis** | *Perspicuity, Efficiency, Dependability* | **+1,32** (`1,3167`) | 0,6836 | [0,83 ; 1,81] | Evaluasi Positif |
| **Kualitas Hedonis** | *Stimulation, Novelty* | **+1,63** (`1,6250`) | 0,8292 | [1,03 ; 2,22] | Evaluasi Positif Sangat Kuat |

---

## 4. Uji Konsistensi Responden dan Analisis Sensitivitas ($N = 10$ vs $N = 9$)

Sesuai prosedur pemeriksaan kualitas data UEQ (*Data Consistency Check*) [2], setiap responden diperiksa apakah memiliki selisih skor $> 3$ di dalam satu skala pada $\ge 3$ skala (indikator kritis ketidakkonsistenan), serta apakah terdapat pola pengisian jawaban identik dominan (*straight-lining*).

1. **Tidak Ada Responden Kritis ($\ge 3$ Skala Inkonsisten)**: Sebanyak 8 responden memiliki 0 skala inkonsisten, sedangkan 2 responden (`R03` pada skala *Dependability* dan `R10` pada skala *Stimulation*) masing-masing hanya mencatat 1 skala dengan selisih $> 3$, sehingga tetap lolos standar konsistensi UEQ.
2. **Temuan Pola Jawaban Netral Dominan (`R01`)**: Responden `R01` (Bagian Tata Usaha) tercatat memilih nilai mentah `4` (netral) pada 20 dari 26 butir pertanyaan, sehingga berkontribusi menarik nilai rata-rata agregat ke arah nol.

Untuk membuktikan kekokohan temuan, dilakukan analisis sensitivitas dengan membandingkan hasil seluruh responden ($N = 10$) terhadap subset non-datar yang sepenuhnya konsisten ($N = 9$, tanpa `R01`).

**Tabel 4. Perbandingan Sensitivitas Skor UEQ ($N = 10$ Penuh vs $N = 9$ Subset Konsisten Non-Datar)**

| Skala UEQ | *Mean* ($N = 10$) | Benchmark ($N = 10$) | *Mean* ($N = 9$) | Benchmark ($N = 9$) |
| :--- | :---: | :---: | :---: | :---: |
| **Attractiveness** | +1,47 | Above Average | **+1,61** | **Good** |
| **Perspicuity** | +0,65 | Below Average | **+0,69** | **Below Average** |
| **Efficiency** | +1,85 | Excellent | **+2,03** | **Excellent** |
| **Dependability** | +1,45 | Above Average | **+1,58** | **Good** |
| **Stimulation** | +1,55 | Excellent | **+1,69** | **Excellent** |
| **Novelty** | +1,70 | Excellent | **+1,86** | **Excellent** |

Hasil uji sensitivitas mengonfirmasi pola yang konsisten: nilai **Efficiency, Stimulation, dan Novelty** tetap berada pada kategori **Excellent**, **Attractiveness** dan **Dependability** meningkat ke kategori **Good**, sementara **Perspicuity** secara konsisten berada pada kategori **Below Average** baik pada $N = 10$ maupun $N = 9$.

---

## 5. Profil Per Butir (26 Item) dan Sintesis Masukan Kualitatif

Visualisasi profil rata-rata ke-26 butir tersedia pada [ueq_item_profile.png](../figures/ueq_item_profile.png), sedangkan rincian numeriknya terdokumentasi di [ueq_item_summary.csv](../outputs/ueq/ueq_item_summary.csv).

### 5.1 Butir Kekuatan Utama dan Butir Titik Perbaikan
- **Kekuatan Sistem (Skor $\ge +1,90$)**:
  - `Item 5` (*Bermanfaat – Kurang bermanfaat*, Stimulation): **+2,40**
  - `Item 12` (*Baik – Buruk*, Attractiveness): **+2,20**
  - `Item 11` (*Menghalangi – Mendukung*, Dependability): **+2,20**
  - `Item 23` (*Terorganisasi – Berantakan*, Efficiency): **+2,20**
  - `Item 26` (*Konservatif – Inovatif*, Novelty): **+2,20**
  - `Item 20` (*Tidak efisien – Efisien*, Efficiency): **+2,00**
  - `Item 3` (*Kreatif – Monoton*, Novelty) & `Item 19` (*Memenuhi ekspektasi*): **+1,90**
- **Titik Kelemahan Spesifik (Skor $< +0,80$)**:
  - `Item 13` (*Rumit – Sederhana*, Perspicuity): **-0,10** *(satu-satunya butir bernilai negatif)*
  - `Item 6` (*Membosankan – Mengasyikkan*, Stimulation): **+0,40**
  - `Item 4` (*Mudah dipelajari – Sulit dipelajari*, Perspicuity): **+0,70**

### 5.2 Triangulasi Kuantitatif (*Perspicuity*) dengan Masukan Kualitatif Responden
Skor **Perspicuity (+0,65, *Below Average*)** serta skor negatif pada butir *Rumit – Sederhana* (**-0,10**) selaras langsung dengan masukan kualitatif tertulis dari para responden pada [ueq_qualitative_feedback.csv](../outputs/ueq/ueq_qualitative_feedback.csv):

1. **Kesenjangan Terminologi Teknis Machine Learning & SHAP (`R04`, `R06`, `R07`, `R08`, `R09`)**:
   - `R06` (Rohaniwan) menyoroti bahwa istilah analisis data seperti *SHAP, ROC, Precision, Recall,* dan *F1-Score* terasa terlalu teknis bagi pelayan gereja non-IT.
   - `R07` dan `R08` (Majelis Jemaat) menyatakan perlunya penjelasan praktis mengenai perbedaan pemanfaatan *Random Forest vs XGBoost* serta cara memanfaatkan halaman *Model Information*.
   - `R04` (Evaluator Eksternal) mencatat adanya percampuran bahasa Inggris–Indonesia, nama fitur teknis mentah pada grafik SHAP (misalnya `numerical__Active_Months_2025`), serta kepadatan tulisan pada plot SHAP.
   - `R09` (Majelis Jemaat) menyarankan perlunya sesi pelatihan singkat (*onboarding training*) saat penggunaan awal.
2. **Kendala Navigasi & Perilaku Aplikasi Lapangan (`R02`, `R04`, `R05`)**:
   - `R04` melaporkan terjadinya galat *404 Not Found* saat melakukan *refresh* atau mengakses langsung URL `/priority` pada lingkungan *deployment* produksi (terverifikasi pada konfigurasi `frontend/vercel.json` yang belum memiliki *SPA fallback rewrite* ke `/index.html`), serta menyarankan fitur pengurutan kolom (*column sorting*) pada tabel prioritas.
   - `R02` (Majelis Jemaat) menyarankan agar kartu ringkasan status (*Berisiko, Aman, Tidak Aktif*) pada halaman *Overview* dapat diklik langsung menuju daftar terkait.
   - `R05` (Majelis Jemaat) mengusulkan pencarian berdasarkan nomor anggota jemaat (fitur pencarian nomor jemaat sebenarnya telah tersedia pada *Priority* dan *Member Detail*, mengindikasikan perlunya penonjolan elemen pencarian pada orientasi pengguna).
3. **Kebutuhan Operasional Pelayanan Pastoral Lanjutan (`R02`, `R04`, `R06`)**:
   - `R06` menekankan pentingnya pengelompokan jemaat berdasarkan **unit keluarga** agar tim pelawatan dapat menjangkau anggota keluarga secara kolektif.
   - `R02` dan `R04` mengusulkan fitur pencatatan status tindak lanjut (*follow-up log*), pengingat (*reminder*), serta informasi kontak/ketua wilayah yang terintegrasi untuk mempermudah tindak lanjut di lapangan.

---

## Referensi Metodologis UEQ
- [1] H. B. Santoso, M. Schrepp, R. Yugo Kartono Isal, A. Y. Utomo, dan B. Priyogi, "Measuring user experience of the student-centered e-learning environment," *Journal of Educators Online*, vol. 13, no. 1, hlm. 58–79, 2016.
- [2] M. Schrepp, *User Experience Questionnaire Handbook: All you need to know to apply the UEQ successfully in your projects*, Version 8, 2019.
- [3] M. Schrepp, A. Hinderks, dan J. Thomaschewski, "Construction of a benchmark for the user experience questionnaire (UEQ)," *International Journal of Interactive Multimedia and Artificial Intelligence*, vol. 4, no. 4, hlm. 40–44, 2017.

