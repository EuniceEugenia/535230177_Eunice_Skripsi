# REACT + FASTAPI MIGRATION PLAN
**GKB Attendance Risk Dashboard**

## 1. Current Architecture (Streamlit)
- **Framework:** Streamlit (Python 100%)
- **Data Flow:** Melakukan *load* dataset pre-computed (`dashboard_data.csv`) dan SHAP values yang telah di-generate sebelumnya (`shap_values_rf.pkl`, `shap_values_xgb.pkl`).
- **UI Rendering:** Dirender di sisi server (SSR) menggunakan widget native Streamlit dengan kustomisasi via injeksi CSS (`app/style.css`).
- **Limitation:** Kustomisasi layout dan reaktivitas komponen yang kaku (tidak sefleksibel aplikasi web modern layaknya desain Stitch).

## 2. Target Architecture
Arsitektur dipisah menjadi dua lapisan yang independen (Decoupled):
- **Backend (Python / FastAPI):**
  - Bertugas melayani *data retrieval* dan logika bisnis model.
  - Membaca artifact pre-computed atau menjalankan inferensi dari `.pkl` artifacts.
- **Frontend (Node.js / React + Vite):**
  - Bertugas menangani presentasi visual 100% mengikuti *Stitch Design System*.
  - Menggunakan **Tailwind CSS** untuk mereplikasi warna, *spacing*, dan *cards*.
  - Menggunakan **Plotly.js / Recharts** untuk visualisasi SHAP dan metrik.

## 3. File Migration Map
| Fungsi Streamlit Saat Ini | Tujuan di Arsitektur Baru |
|---------------------------|--------------------------|
| Load `dashboard_data.csv` | Backend: `data_service.py` -> API `/api/members` |
| Load `shap_values_*.pkl` | Backend: `shap_service.py` -> API `/api/members/{nomor}/shap` |
| Threshold Logic & Model Info | Backend: `prediction_service.py` & API `/api/models` |
| UI Sidebar & Pages | Frontend: `src/components/Sidebar.jsx`, React Router |
| `st.dataframe` Priority List | Frontend: `src/pages/PriorityJemaat.jsx` (HTML Table / DataGrid) |
| `st.plotly_chart` (SHAP) | Frontend: `src/components/ShapChart.jsx` (Plotly.js) |
| `app/style.css` | Frontend: `tailwind.config.js` & `index.css` |

## 4. API Endpoint Proposal
1. `GET /api/health` - Cek status backend.
2. `GET /api/members` - Mengambil daftar jemaat (untuk Overview dan Priority Table). Mendukung query params `?wilayah=` atau `?risk_class=`.
3. `GET /api/members/{nomor}` - Mengambil detail profil jemaat spesifik beserta probabilitas 2 kandidat model.
4. `GET /api/members/{nomor}/shap` - Mengambil nilai kontribusi SHAP RF dan XGBoost untuk rendering chart.
5. `GET /api/models` - Mengembalikan informasi global terkait model (Threshold, Acc, F1, dll).

## 5. Data Contract Proposal
Contoh response `GET /api/members/111`:
```json
{
  "nomor": "111",
  "gender": "Wanita",
  "wilayah": "6",
  "features": {
    "Total_Hadir_2024": 2,
    "Total_Hadir_2025": 41,
    "Active_Months_2025": 12,
    "Variability_2025": 1.1873,
    "Trend_H2_H1_2025": 3.0
  },
  "predictions": {
    "random_forest": {
      "probability": 0.0717,
      "class": "Aman",
      "threshold": 0.45
    },
    "xgboost": {
      "probability": 0.0995,
      "class": "Aman",
      "threshold": 0.55
    }
  }
}
```

Contoh response `GET /api/members/111/shap`:
```json
{
  "nomor": "111",
  "features": ["Total_Hadir_2025", "Wilayah", "Total_Hadir_2024", ...],
  "random_forest_shap": [0.15, -0.02, ...],
  "xgboost_shap": [0.18, -0.01, ...]
}
```

## 6. React Page & Component Proposal
**Pages:**
- `Overview.jsx`: Menampilkan 4 KPI Cards dan Pie Chart distribusi risiko.
- `PriorityJemaat.jsx`: Menampilkan tabel list jemaat dengan fungsi search/filter murni dari frontend (atau backend search).
- `MemberDetail.jsx`: Layout Stitch-like berisi 2 kolom (Demografi, Prediksi), dan tab SHAP Explanation.
- `ModelInfo.jsx`: Perbandingan statis RF dan XGBoost.

**Components:**
- `Sidebar.jsx`: Navigasi halaman.
- `KpiCard.jsx`: Reusable card UI.
- `RiskBadge.jsx`: Pill-shaped status indikator (Aman/Berisiko).
- `ShapPlotly.jsx`: Wrapper chart SHAP.

## 7. Dependency Changes
- **Backend (Python):** 
  - *Add:* `fastapi`, `uvicorn`.
  - *Keep:* `pandas`, `joblib`, `scikit-learn`, `xgboost`.
- **Frontend (Node.js):** 
  - *Add:* `react`, `react-dom`, `react-router-dom`, `tailwindcss`, `axios`, `plotly.js`, `react-plotly.js`.

## 8. Golden-Test Strategy
- **Backend Test:** Endpoint API akan diverifikasi terhadap `test_golden.py` yang sebelumnya ada di scratch, memastikan payload JSON `GET /api/members/111`, `144`, dan `145` menghasilkan output probabilitas presisi sesuai artifacts.
- **Frontend Test:** UI akan diverifikasi manual menggunakan `REACT_MANUAL_VERIFICATION_GUIDE.md` untuk mengecek rendering probabilitas, badge warna, dan akurasi chart SHAP di layar browser.

## 9. Migration Risks
1. **Scope Creep Frontend:** Risiko menghabiskan waktu berlebihan pada *pixel-perfect styling* Tailwind, melupakan validitas data.
2. **CORS & Latency:** Karena backend & frontend terpisah, dapat timbul masalah CORS pada environment dev dan *fetch latency*.
3. **Data Types Mismatch:** Konversi dari *Pandas DataFrame / Numpy float32* ke *Native JSON (Float)* di FastAPI kerap menghasilkan error validasi Pydantic jika terdapat `NaN`.
4. **SHAP Array Dimensionality:** Seperti *bug* Streamlit sebelumnya, pengolahan *3D array* RF SHAP harus hati-hati saat dijadikan list JSON.

## 10. Rollback Strategy
Aplikasi Streamlit (`app/dashboard.py`) **TIDAK AKAN DIHAPUS**. Aplikasi ini akan tetap berjalan sebagai *failsafe*. Jika integrasi React gagal sebelum sidang, *Streamlit Dashboard* dapat langsung digunakan karena UI-nya sudah diadaptasi dengan CSS bergaya Stitch.

## 11. Implementation Phases
Sesuai arahan Master Prompt:
- **PHASE 1:** FastAPI skeleton (Setup `main.py`, CORS, Router).
- **PHASE 2:** Load existing artifacts (Menyambungkan `pandas`, `joblib` untuk `.pkl` dan `.csv`).
- **PHASE 3:** Prediction & SHAP endpoints (Implementasi endpoint `/api/members` dan `/api/models`).
- **PHASE 4:** Golden-test API verification (Memastikan JSON API akurat secara nilai untuk ID 111, 144, 145).
- **PHASE 5:** React skeleton (Setup `npm create vite@latest`, install Tailwind, React Router).
- **PHASE 6:** Connect Overview (Fetch data agregat dan KPI Cards).
- **PHASE 7:** Connect Priority (Tabel jemaat, filter, navigasi).
- **PHASE 8:** Connect Member Detail (Render data probabilitas dan profil).
- **PHASE 9:** Connect SHAP (Integrasi Plotly.js).
- **PHASE 10:** Stitch visual implementation (Refinement warna, bayangan, radius dengan class Tailwind).
- **PHASE 11:** Responsive refinement (Menyesuaikan layout flex/grid untuk mobile/desktop minimal).
- **PHASE 12:** Manual verification (Uji silang dengan Verification Guide baru).
- **PHASE 13:** Repository cleanup (Membersihkan log/tmp file instalasi).
