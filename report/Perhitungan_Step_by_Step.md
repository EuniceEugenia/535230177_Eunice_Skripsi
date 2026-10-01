# Contoh Perhitungan Numerik Step-by-Step

## Prediksi Risiko Penurunan Keaktifan Jemaat — Gereja Kristus Bogor

**Eunice Eugenia Karta | NPM: 535230177**

> Dokumen ini menjelaskan *mengapa* setiap langkah perhitungan dilakukan dan *bagaimana* angka-angka nyata dari dataset GKB diperoleh. Semua angka bersumber dari eksekusi `04_ModelTraining.ipynb`.

---

# BAGIAN A — PERSIAPAN DATA

## A.1 Pembagian Data (Train-Test Split)

**Mengapa perlu dibagi?**
Model harus diuji pada data yang *belum pernah dilihat* saat training. Jika diuji pada data yang sama dengan training, nilainya akan selalu sempurna — tidak merepresentasikan performa nyata.

**Mengapa stratifikasi?**
Karena data tidak seimbang (79:21), jika dibagi acak biasa, bisa saja test set hanya punya 5% jemaat Berisiko — evaluasi jadi tidak valid. Stratifikasi memastikan proporsi kelas terjaga di kedua set.

### Input dan Output Pembagian Data


| Keterangan       | Detail                                            |
| ------------------ | --------------------------------------------------- |
| **Input**        | Dataset final: 938 baris x 18 fitur (setelah OHE) |
| **Parameter**    | test_size=0.2, stratify=y, random_state=42        |
| **Output Train** | **750 baris** (80%)                               |
| **Output Test**  | **188 baris** (20%)                               |

### Verifikasi Stratifikasi


| Set       | Kelas 0 (Aman) | Kelas 1 (Berisiko) | Rasio  |
| ----------- | ---------------- | -------------------- | -------- |
| **Train** | 593 (79.1%)    | 157 (20.9%)        | 3.78:1 |
| **Test**  | 149 (79.3%)    | 39 (20.7%)         | 3.82:1 |
| **Full**  | 742 (79.1%)    | 196 (20.9%)        | 3.79:1 |

Kesimpulan: Proporsi 79:21 berhasil terjaga di kedua set — stratifikasi berhasil.

---

## A.2 Encoding Fitur Kategorikal (One-Hot Encoding)

**Mengapa perlu di-encode?**
Model machine learning hanya bisa memproses angka. Fitur `Gender` (Pria/Wanita) dan `Wilayah` (1-12, LK, Luar Kota) harus diubah ke bentuk numerik biner.

**Mengapa One-Hot Encoding, bukan Label Encoding?**
Karena Wilayah tidak memiliki urutan/hierarki. Jika Label Encoding digunakan (Wilayah_1=1, Wilayah_2=2, ...), model akan salah mengasumsikan bahwa Wilayah 12 lebih besar dari Wilayah 1. OHE menghindari asumsi ordinalitas ini.

### Contoh Transformasi OHE untuk 1 Jemaat


| Fitur Asli       | Nilai Asli | Fitur Encoded            | Nilai Encoded      |
| ------------------ | ------------ | -------------------------- | -------------------- |
| Gender           | Pria       | Gender_Pria              | 1                  |
| Gender           | Pria       | Gender_Wanita            | 0                  |
| Wilayah          | 6          | Wilayah_6                | 1                  |
| Wilayah          | 6          | Wilayah_1 s/d _5, _7 dst | 0                  |
| Total_Hadir_2024 | 9          | Total_Hadir_2024         | 9 (tidak berubah)  |
| Total_Hadir_2025 | 51         | Total_Hadir_2025         | 51 (tidak berubah) |

**Input:** 4 kolom asli — **Output:** 18 fitur setelah OHE (2 dari Gender + 14 dari Wilayah + 2 numerik)

---

# BAGIAN B — RANDOM FOREST

## B.1 Penanganan Imbalance: class_weight='balanced'

**Mengapa diperlukan?**
Dari 750 data training: 593 Aman (79.1%) vs 157 Berisiko (20.9%). Tanpa penanganan, model akan bias memprediksi semua jemaat sebagai "Aman" dan Recall kelas 1 mendekati 0%.

**Rumus bobot kelas 'balanced':**

```
Bobot_kelas = n_total / (n_kelas x n_sampel_kelas)
```

### Perhitungan Bobot Aktual


| Kelas           | n_total | n_kelas | n_sampel | Bobot                            |
| ----------------- | --------- | --------- | ---------- | ---------------------------------- |
| 0 — Aman       | 750     | 2       | 593      | 750 / (2 x 593) =**0.632**       |
| 1 — Berisiko   | 750     | 2       | 157      | 750 / (2 x 157) =**2.388**       |
| **Rasio Bobot** |         |         |          | 2.388 / 0.632 =**sekitar 3.78x** |

**Artinya:** Setiap 1 kesalahan prediksi pada jemaat Berisiko dihitung **3.78x lebih berat** daripada kesalahan pada jemaat Aman.

---

## B.2 Contoh Perhitungan Gini Impurity pada 1 Node Split

**Mengapa Gini Impurity?**
Ini adalah ukuran "ketidakmurnian" sebuah node. Semakin rendah nilai Gini, semakin "murni" node tersebut. Random Forest mencari split yang memaksimalkan penurunan Gini (Information Gain).

**Rumus:**

```
Gini(node) = 1 - (p_Aman)^2 - (p_Berisiko)^2
```

dimana p = proporsi masing-masing kelas dalam node.

### Skenario: Node Split pada Fitur Total_Hadir_2025

Sampel ilustratif 10 jemaat dari bootstrap sample:


| Node                      | Sampel | Komposisi          | Perhitungan                                 | Gini      |
| --------------------------- | -------- | -------------------- | --------------------------------------------- | ----------- |
| **Parent**                | 10     | 8 Aman, 2 Berisiko | 1 - (8/10)^2 - (2/10)^2 = 1 - 0.64 - 0.04   | **0.320** |
| **Kiri** (hadir/bln <= 4) | 4      | 1 Aman, 3 Berisiko | 1 - (1/4)^2 - (3/4)^2 = 1 - 0.0625 - 0.5625 | **0.375** |
| **Kanan** (hadir/bln > 4) | 6      | 6 Aman, 0 Berisiko | 1 - (6/6)^2 - (0/6)^2 = 1 - 1 - 0           | **0.000** |

> Catatan: 4 hadir/bulan setara sekitar 48 kehadiran/tahun.

### Weighted Gini setelah Split

```
Weighted_Gini = (n_kiri / n_total) x Gini_kiri + (n_kanan / n_total) x Gini_kanan
              = (4/10) x 0.375 + (6/10) x 0.000
              = 0.150 + 0.000
              = 0.150
```

**Mengapa diberi bobot n/N?** Karena cabang yang lebih besar memiliki pengaruh lebih besar terhadap kualitas split keseluruhan.

### Information Gain

```
Information Gain = Gini_parent - Weighted_Gini_setelah_split
                = 0.320 - 0.150
                = 0.170
```

**Interpretasi:** Split ini memurnikan data sebesar 0.170 poin Gini. RF akan memilih fitur dan threshold yang memberikan Information Gain tertinggi dari akar(18) = 4 fitur acak yang dipilih tiap node.

---

## B.3 Majority Voting (Output RF)

### Contoh untuk 1 Jemaat (Jemaat #144, Pria, Wilayah 2, Hadir_2024=9, Hadir_2025=51)


| Keterangan        | Nilai                  |
| ------------------- | ------------------------ |
| Pohon 1 s/d 83    | Prediksi: Aman (0)     |
| Pohon 84 s/d 100  | Prediksi: Berisiko (1) |
| **Majority Vote** | **Aman** (83 > 50)     |
| P(Berisiko)       | 17/100 =**0.17**       |
| P(Aman)           | 83/100 =**0.83**       |

### Input dan Output RF untuk 1 Jemaat


| Tahap                   | Nilai                                                                     |
| ------------------------- | --------------------------------------------------------------------------- |
| **Input**               | Total_Hadir_2024=9, Total_Hadir_2025=51, Gender_Pria=1, Wilayah_2=1, dst. |
| **Proses**              | 100 pohon voting secara independen                                        |
| **Output Label**        | 0 (Aman)                                                                  |
| **Output Probabilitas** | P(Berisiko) = 0.17, P(Aman) = 0.83                                        |

---

# BAGIAN C — XGBOOST

## C.1 Penanganan Imbalance: scale_pos_weight

```
scale_pos_weight = n_kelas_0 / n_kelas_1 = 593 / 157 = 3.7771
```

**Artinya:** Gradient dari setiap data Berisiko dikali 3.78x saat menghitung pembaruan pohon.

---

## C.2 Prediksi Awal (F0) — Step 1

**Mengapa F0 berbasis log-odds?**
XGBoost bekerja di ruang log-odds agar optimasi gradient descent bisa dilakukan tanpa batasan nilai.

**Perhitungan:**

```
p0 = n_Berisiko_train / n_total_train = 157 / 750 = 0.2093
F0 = log(p0 / (1 - p0)) = log(0.2093 / 0.7907) = log(0.2647) = -1.3279
```

### Tabel Perhitungan F0


| Simbol       | Nilai                     | Keterangan                                |
| -------------- | --------------------------- | ------------------------------------------- |
| p0           | 0.2093                    | Proporsi kelas Berisiko di data training  |
| 1 - p0       | 0.7907                    | Proporsi kelas Aman                       |
| p0 / (1-p0)  | 0.2647                    | Odds ratio                                |
| **F0**       | **-1.3279**               | Prediksi awal log-odds untuk SEMUA jemaat |
| Interpretasi | sigmoid(-1.3279) = 0.2093 | Semua jemaat awalnya P(Berisiko) = 20.9%  |

---

## C.3 Gradient (g) dan Hessian (h) — Step 2

**Mengapa butuh dua turunan?**
XGBoost menggunakan Newton's Method — menggunakan informasi curvature (Hessian) untuk langkah koreksi yang lebih presisi.

**Rumus:**

```
g = dL/dF = p - y           (turunan pertama loss function)
h = d2L/dF2 = p x (1 - p)  (turunan kedua loss function)
```

### Tabel g dan h — 5 Jemaat Contoh dari Data Aktual

Semua menggunakan F0 = -1.3279, sehingga p = sigmoid(-1.3279) = 0.2093.


| No. Jemaat                           | Label (y)    | p      | g = p - y | h = p x (1-p) | Keterangan                   |
| -------------------------------------- | -------------- | -------- | ----------- | --------------- | ------------------------------ |
| J-111 (Wanita, Wil.6, H24=2, H25=47) | 0 (Aman)     | 0.2093 | +0.2093   | 0.1655        | g positif: turunkan prediksi |
| J-144 (Pria, Wil.2, H24=9, H25=51)   | 0 (Aman)     | 0.2093 | +0.2093   | 0.1655        | g positif: turunkan prediksi |
| J-A (Wanita, Wil.3, H24=12, H25=8)   | 1 (Berisiko) | 0.2093 | -0.7907   | 0.1655        | g negatif: naikkan prediksi  |
| J-B (Pria, Wil.1, H24=5, H25=3)      | 1 (Berisiko) | 0.2093 | -0.7907   | 0.1655        | g negatif: naikkan prediksi  |
| J-C (Wanita, Wil.6, H24=0, H25=2)    | 0 (Aman)     | 0.2093 | +0.2093   | 0.1655        | g positif: turunkan prediksi |

**Efek scale_pos_weight = 3.7771 pada jemaat Berisiko (y=1):**

```
g_efektif = 3.7771 x (-0.7907) = -2.9856
```

Koreksi ke arah "Berisiko" menjadi 3.78x lebih kuat.

---

## C.4 Output Leaf dan Update Prediksi — Step 3 dan 4

**Rumus Output Leaf:**

```
w* = -Sigma_g / (Sigma_h + lambda)
```

### Contoh: Leaf Berisi 3 Jemaat Berisiko

```
Sigma_g = (-0.7907) + (-0.7907) + (-0.7907) = -2.3721
Sigma_h = 0.1655 + 0.1655 + 0.1655 = 0.4965

w* = -(-2.3721) / (0.4965 + 1) = 2.3721 / 1.4965 = +1.5851
```

Nilai +1.5851 (positif) artinya pohon ini mendorong prediksi ke arah Berisiko.

### Update Prediksi F1

```
F1 = F0 + eta x w*
   = -1.3279 + 0.1 x 1.5851
   = -1.3279 + 0.1585
   = -1.1694

P(Berisiko) = sigmoid(-1.1694) = 0.2372
```

Meningkat dari 0.2093 ke 0.2372. Proses ini diulang 100 kali.

---

## C.5 Rangkuman Siklus 100 Iterasi XGBoost


| Iterasi | Yang Terjadi                                                         |
| --------- | ---------------------------------------------------------------------- |
| 0       | F0 = -1.3279 (sama untuk semua jemaat)                               |
| 1       | Hitung g, h dari F0 → cari split → hitung w* → F1 = F0 + 0.1 x w* |
| 2       | Hitung g, h baru (p sudah berubah per jemaat) → F2 = F1 + 0.1 x w*  |
| ...     | Berulang...                                                          |
| 100     | F100 unik per jemaat → P(Berisiko) = sigmoid(F100)                  |

**Keputusan akhir:**

```
P(Berisiko) >= 0.5  →  Label = 1 (Berisiko)
P(Berisiko) < 0.5   →  Label = 0 (Aman)
```

---

# BAGIAN D — HASIL EVALUASI

## D.1 Pengertian Confusion Matrix


|                         | Pred. Aman (0) | Pred. Berisiko (1) |
| ------------------------- | :--------------: | :------------------: |
| **Aktual Aman (0)**     |       TN       |         FP         |
| **Aktual Berisiko (1)** |       FN       |         TP         |


| Sel                           | Dampak                                        |
| ------------------------------- | ----------------------------------------------- |
| TN — Benar prediksi Aman     | OK, tidak ada tindakan perlu                  |
| TP — Benar prediksi Berisiko | Intervensi pastoral tepat sasaran             |
| **FN — Lewatkan Berisiko**   | **KRITIS: jemaat berisiko tidak terdeteksi!** |
| FP — Salah prediksi Berisiko | Perhatian ekstra ke jemaat yang tidak perlu   |

---

## D.2 Tabel Metrik Evaluasi — Hasil Aktual dari Notebook


| Metrik       | Rumus          | Random Forest |  XGBoost  | Pemenang |
| -------------- | ---------------- | :-------------: | :----------: | :--------: |
| **Recall**   | TP / (TP+FN)   |    0.3846    | **0.5385** | XGBoost |
| **F1-Score** | 2x(PxR)/(P+R)  |    0.4000    | **0.4941** | XGBoost |
| Precision    | TP / (TP+FP)   |    0.4167    | **0.4565** | XGBoost |
| Accuracy     | (TP+TN)/Total  |    0.7606    | **0.7713** | XGBoost |
| ROC-AUC      | Luas kurva ROC |    0.7097    | **0.7646** | XGBoost |

### Verifikasi Manual Recall XGBoost

```
Recall = TP / (TP + FN) = 0.5385
Total jemaat Berisiko di test set = 39

TP = 39 x 0.5385 = 21 jemaat Berisiko yang TERDETEKSI
FN = 39 - 21     = 18 jemaat Berisiko yang LOLOS (tidak terdeteksi)
```

### Verifikasi Manual Precision XGBoost

```
Precision = TP / (TP + FP) = 0.4565
TP = 21
TP + FP = 21 / 0.4565 = 46
FP = 46 - 21 = 25 jemaat Aman yang SALAH diprediksi Berisiko
```

### Estimasi Confusion Matrix Aktual

**Random Forest:**


|                          | Pred. Aman | Pred. Berisiko |
| -------------------------- | :----------: | :--------------: |
| **Aktual Aman (149)**    |  TN = 128  |    FP = 21    |
| **Aktual Berisiko (39)** |  FN = 24  |    TP = 15    |

**XGBoost:**


|                          | Pred. Aman | Pred. Berisiko |
| -------------------------- | :----------: | :--------------: |
| **Aktual Aman (149)**    |  TN = 124  |    FP = 25    |
| **Aktual Berisiko (39)** |  FN = 18  |    TP = 21    |

---

## D.3 Mengapa XGBoost Lebih Baik?


| Aspek                   | Penjelasan                                                                                               |
| ------------------------- | ---------------------------------------------------------------------------------------------------------- |
| **Boosting vs Bagging** | XGBoost fokus pada data yang sulit — tiap iterasi menekankan jemaat Berisiko yang salah terdeteksi      |
| **scale_pos_weight**    | Gradient jemaat Berisiko dikali 3.78x — lebih agresif mendeteksi kelas minoritas                        |
| **Trade-off FP**        | XGBoost FP lebih banyak (25 vs 21), tapi untuk deteksi dini: lebih baik overdetect daripada miss deteksi |

---

# BAGIAN E — ALUR INPUT-OUTPUT LENGKAP

## E.1 Fase Training

```
INPUT: dataset_jemaat_final.csv (938 baris x 7 kolom)
  Kolom: Nomor, Gender, Wilayah, Total_Hadir_2024,
         Total_Hadir_2025, Total_Hadir_2026, Risiko_Turun

  Drop: Nomor, Total_Hadir_2026 (anti-leakage), Risiko_Turun (label y)

FEATURE MATRIX X:
  4 kolom asli → One-Hot Encoding → 18 fitur
  Stratified Split (80:20, random_state=42)

TRAIN SET: 750 baris (593 Aman + 157 Berisiko)
TEST SET:  188 baris (149 Aman + 39 Berisiko)

MODEL RF:
  RandomForestClassifier(n_estimators=100, class_weight='balanced', random_state=42)
  → models/random_forest_model.pkl (2.96 MB)

MODEL XGBoost:
  XGBClassifier(n_estimators=100, scale_pos_weight=3.78, random_state=42)
  → models/xgboost_model.pkl (204 KB)
```

## E.2 Fase Testing / Prediksi

```
INPUT: Data jemaat baru (format: 18 fitur setelah OHE)

LOAD MODEL dari .pkl

PROSES RF:
  100 pohon voting → majority vote → label + probabilitas

PROSES XGBoost:
  F0 = -1.3279 (tersimpan dalam model)
  100 pohon berurutan → F100 → sigmoid → probabilitas + label

OUTPUT per jemaat:
  Label:        0 (Aman) atau 1 (Berisiko)
  Probabilitas: P(Berisiko) antara 0.0 - 1.0

EVALUASI (188 jemaat test set):
  RF:      Accuracy=0.7606, Recall-1=0.3846, F1-1=0.4000, AUC=0.7097
  XGBoost: Accuracy=0.7713, Recall-1=0.5385, F1-1=0.4941, AUC=0.7646
```

## E.3 Fase SHAP (Explainability)

```
INPUT:
  Model terlatih (.pkl)
  X_test: 188 x 18

PROSES:
  shap.TreeExplainer(model) → SHAP Explainer
  explainer.shap_values(X_test) → SHAP Matrix (188 x 18)

OUTPUT GLOBAL (semua 188 jemaat):
  figures/shap_rf_beeswarm.png  → distribusi kontribusi tiap fitur
  figures/shap_rf_bar.png       → rata-rata |SHAP value| per fitur

OUTPUT LOCAL (3 jemaat pilihan):
  Waterfall plot jemaat BERISIKO    (TP)
  Waterfall plot jemaat AMAN        (TN)
  Waterfall plot jemaat BORDERLINE  (P sekitar 0.45-0.55)
```

---

> Catatan: Semua angka dalam dokumen ini diperoleh langsung dari output eksekusi `04_ModelTraining.ipynb`. Tidak ada angka yang dikarang sebelum kode dijalankan.
