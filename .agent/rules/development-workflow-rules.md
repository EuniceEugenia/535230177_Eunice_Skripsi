---
trigger: always_on
---

# Development Workflow & Hygiene Rules for Anti-Gravity AI Agent
## Context
- **Mahasiswa**: Eunice Eugenia Karta (NPM: 535230177)
- **Topik Skripsi**: Prediksi Risiko Penurunan Keaktifan Jemaat Menggunakan Random Forest dan XGBoost pada Gereja Kristus Bogor
- **Repositori**: Full-stack Machine Learning & Web Dashboard (FastAPI + React/Vite)

## 1. Implementation Plan & Verification Standards
- **Format Artifact**: Setiap kali pengguna meminta suatu **"Implementation Plan"** (atau rencana implementasi perubahan fitur, arsitektur, maupun refactoring), AI WAJIB menyusun dan menyajikannya dalam bentuk **Artifact Markdown** khusus.
- **Manual Verification Guide**: Setiap implementation plan WAJIB menyertakan panduan verifikasi manual (*Manual Testing & Verification Steps*) yang jelas dan detail:
  - Langkah-langkah uji manual konkret sebelum dan sesudah perubahan.
  - Perintah eksekusi atau skenario pengujian UI / endpoint API untuk memvalidasi bahwa sistem berfungsi sesuai ekspektasi tanpa menyebabkan regresi (*side effects*).
- **Standar Commit Message**: Implementation plan dan setiap siklus penyelesaian tugas wajib menyertakan rekomendasi commit message yang konsisten dan terstruktur dengan prefix baku (Conventional Commits):
  - `feat(...)`: Fitur atau kapabilitas baru (pipeline, endpoint, UI).
  - `fix(...)`: Perbaikan bug, inkonsistensi data, atau kalkulasi metrik.
  - `docs(...)`: Pembaruan dokumentasi (`README.md`, laporan `report/`, guide).
  - `refactor(...)`: Restrukturisasi atau pembersihan kode tanpa mengubah fungsionalitas.
  - `test(...)`: Penambahan atau pembaruan script audit/testing.
  - `chore(...)`: Pembersihan file sementara, konfigurasi dependensi, atau pemeliharaan repositori.

## 2. Sinkronisasi Dokumentasi (README.md & report/)
- **Penyelarasan Berkala**: Selalu selaraskan pembaruan pada `README.md` dan dokumen di dalam folder `report/` setiap kali terdapat penyesuaian pada pipeline, arsitektur data, parameter model, metrik evaluasi, atau dependensi sistem.
- **Verifikasi Sebelum Update**: DILARANG memperbarui dokumentasi secara asumtif. Wajib lakukan verifikasi eksekusi kode terlebih dahulu (memastikan script selesai dieksekusi, metrik benar-benar valid, dan hasil output tercatat nyata) sebelum menyelaraskan dokumentasi.

## 3. Pre-Commit Quality, Linting, & Clean Repository (Zero Debt)
- **Lint & Clean Code**: Sebelum melakukan commit atau menyelesaikan tugas, pastikan kode telah diperiksa dan dijalankan *linting* (Python/PEP 8 dan JS/ESLint jika relevan) agar selalu mematuhi standar *clean code* dan *best practice*.
- **Zero Error Guarantee**: Pastikan tidak ada syntax error, runtime error, broken endpoints, atau broken imports sebelum melakukan commit.
- **Kebersihan Repositori**: Hapus file-file sementara (temporary scratch scripts, file dump eksperimen ad-hoc yang tidak lagi relevan) yang tidak akan digunakan ke depannya. Jaga agar struktur repositori tetap bersih, rapi, dan sesuai dengan standar skripsi.
