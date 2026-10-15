# GEOSPATIAL FEATURE & METHODOLOGY ANALYSIS REPORT
**Tujuan:** Menganalisis masukan sidang proposal mengenai penggunaan fitur lokasi domisili/jarak berdasarkan bukti nyata (evidence-based) dari struktur data dan repository aktif.

---

### A. Executive Summary
Berdasarkan hasil READ-ONLY audit pada repositori, penggunaan fitur `Jarak_GKB` (via *geocoding*) **sangat tidak direkomendasikan** karena 42.7% populasi jemaat (401 dari 938) tidak memiliki rekaman alamat yang dapat di-*link* secara deterministik ke ID mereka. Sebagai alternatif yang jauh lebih *defensible* secara akademik dan aman, penggunaan fitur **`Sektor`** (sebagai makro-kategori yang diturunkan langsung dari `Wilayah`) sangat disarankan. Pendekatan ini menjawab masukan sidang terkait lokasi domisili tanpa melanggar kerahasiaan geospasial GKB dan tanpa merusak arsitektur pipeline.

### B. Evidence from Sidang
Berdasarkan kutipan catatan resmi sidang proposal:
* **Saran Penguji 1 & 2:** Menggunakan data tambahan seperti "jarak (alamat)" dan "lokasi domisili" untuk meningkatkan prediksi.
* **Instruksi Eksplisit Penguji 3:** "Lakukan pengujian juga untuk memastikan apakah fitur yang sudah dipilih tersebut memberikan pengaruh terhadap model yang dihasilkan."
* **Interpretasi Metodologis:** Catatan sidang **tidak mewajibkan** penggunaan *geocoding* API, metrik Euclidean/Haversine, atau *road distance*. Penguji menuntut inklusi informasi spasial ("di mana jemaat tinggal") dan pembuktian empiris apakah lokasi tersebut berpengaruh terhadap penurunan keaktifan. Agregasi domisili ke tingkat `Sektor` secara semantik telah menjawab tuntutan ini.

### C. Current Data Availability
| Feature | Data tersedia? | Mapping ke 938 ID? | Risiko leakage/Privasi? | Siap digunakan? |
| --- | --- | --- | --- | --- |
| **Sektor** (Diturunkan dari `Wilayah`) | Ya (836 dari 938) | Ya (Eksak & Deterministik) | Sangat Rendah | Ya |
| **Jarak_GKB** (Via Alamat mentah) | Tidak Lengkap | Hanya 537 dari 938 (Missing 401) | Sangat Tinggi | Tidak |

### D. Sector Feasibility
* **Struktur Wilayah → Sektor:** Mengacu pada file `dataset/reference/sektor/pembagian_sektor.jpeg`, Sektor adalah representasi geografis makro yang menaungi beberapa nomor Wilayah.
* **Linkage & Determinisme:** Saat ini, dari 938 sampel final, **836 jemaat memiliki record `Wilayah` yang valid**. Konversi `Wilayah` → `Sektor` dapat dilakukan dengan operasi kamus (*dictionary mapping*) 1-to-1 yang sederhana dan 100% deterministik. Nilai *null* pada Wilayah (102 jemaat) dapat disalurkan secara konsisten menjadi Sektor "Unknown".
* **Validitas:** Tidak diperlukan tebakan alamat manual, sehingga feature yang dihasilkan *defensible* dan stabil.

### E. Distance Feasibility
* **Metode:** Menghitung `Jarak_GKB` mengharuskan penggunaan API Eksternal (Google Maps/OSRM) untuk mengubah string Alamat menjadi Latitude/Longitude lalu menghitung *straight-line* atau *routing distance*.
* **Permasalahan Temporal:** Alamat yang tercatat bisa jadi merupakan alamat domisili di 2026. Jika alamat ini digunakan untuk memprediksi pola historis 2024-2025, hal ini memicu **Temporal Leakage** karena kita menggunakan informasi masa depan (alamat pasca-pindah) untuk memprediksi masa lalu.
* **Permasalahan Kelengkapan:** Data minimal (Alamat mentah) hilang sangat banyak (detail di Seksi F).

### F. Linkage Audit
Pemeriksaan kode otentik terhadap linkage antara 938 primary key (6-digit ID) dengan file raw/standardized (`dataset/standardized/*.xlsx`):
* **Total ID Populasi Skripsi:** 938 Jemaat.
* **Total ID yang memiliki `Alamat` tercatat:** 537 Jemaat.
* **Missing IDs:** 401 Jemaat (42.7%).
* **Kesimpulan:** Melakukan pemetaan Jarak_GKB hanya akan membuang hampir setengah data atau memaksa imputasi nilai rerata massal yang sangat bias. Penggunaan *fuzzy matching* dilarang karena dapat salah mengaitkan individu yang berbeda. Jarak tidak feasible.

### G. Methodological Comparison
* **Sektor:** Menjawab poin domisili, *linkage* 100% aman via `Wilayah`, melindungi privasi lokasi, implementasi *in-memory* tanpa *dependency* API.
* **Jarak_GKB:** Sangat granuler, tetapi cacat metodologi karena *missing value* 42.7%. Melanggar aturan pelindungan privasi GKB.
* **Sektor + Jarak_GKB:** Mubazir dan tetap mewarisi cacat dari `Jarak_GKB`.
* **Baseline Tanpa Geografis:** Aman, namun gagal menjawab saran sidang.

### H. Recommended Decision
**KEPUTUSAN UTAMA: Menggunakan fitur `Sektor` (sebagai turunan `Wilayah`) untuk merepresentasikan "Lokasi Domisili".**

**Alasan Evidence-Based:** 
1. Mengubah struktur alamat yang bolong (42.7% missing) menjadi variabel spasial (*Jarak*) adalah *bad practice* dalam Data Science yang akan ditolak saat sidang. 
2. Memanfaatkan `Wilayah` yang ketersediaannya jauh lebih tinggi (89%) lalu memetakannya secara makro ke `Sektor` terbukti empiris, dapat direproduksi, dan 100% mematuhi aturan privasi (*Thesis Rules: "Tetap representasikan wilayah dalam bentuk encoded category untuk menjaga kerahasiaan geospasial GKB."*).

### I. Recommended Next Experiment
Untuk menjawab tuntutan penguji terkait "membuktikan apakah fitur memberikan pengaruh", lakukan uji kontribusi fitur (Ablation Study) minimal dan sederhana pasca implementasi:
1. **Model A (Tanpa Geografis):** Predictors = `Gender` + `Total_Hadir_2024` + `Total_Hadir_2025`
2. **Model B (Geografis Granuler):** Predictors = Model A + `Wilayah`
3. **Model C (Geografis Makro):** Predictors = Model A + `Sektor`
Bandingkan Recall Kelas 1 dan F1-Score Kelas 1 di antara ketiganya. 
*Catatan Penting:* Saat menggunakan SHAP, jelaskan bahwa Importance tinggi menunjukkan korelasi/prediktabilitas, **bukan hubungan kausal** (contoh: Jemaat Sektor X berisiko turun bukan *karena* mereka tinggal di Sektor X, tetapi ada pola historis laten di kelompok demografi tersebut).

### J. Repository Impact
Jika rekomendasi **Sektor** disetujui, perubahan *source code* murni berfokus pada:
* `src/analysis/04_preprocessing_pipeline.py`: Menambahkan *dictionary mapping* statis `Wilayah → Sektor` sebelum tahapan klasifikasi. 
* Tidak ada skrip eksternal atau output privasi yang perlu berubah/dikompromikan. Pipeline tetap berjalan seperti semula dengan tambahan 1 feature hasil rekayasa.
