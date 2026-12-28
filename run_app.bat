@echo off
setlocal EnableExtensions
cd /d "%~dp0"

echo ============================================================================
echo  GKB Attendance Risk Dashboard - Peluncur Aplikasi Lokal (FastAPI + React)
echo  Skripsi Perancangan - Eunice Eugenia Karta (NPM: 535230177)
echo ============================================================================
echo.

REM 1. Pilih interpreter Python (prioritaskan venv hasil install.bat)
set "PY_EXE="
if exist "%~dp0venv\Scripts\python.exe" (
    set "PY_EXE=%~dp0venv\Scripts\python.exe"
) else (
    where python >nul 2>&1
    if not errorlevel 1 set "PY_EXE=python"
)

if not defined PY_EXE (
    echo [ERROR] Python tidak ditemukan. Silakan jalankan "install.bat" terlebih dahulu.
    goto :fail
)

REM 2. Pastikan dependensi frontend telah terinstal
if not exist "%~dp0frontend\node_modules" (
    echo [ERROR] Direktori frontend\node_modules belum ditemukan.
    echo         Silakan jalankan "install.bat" terlebih dahulu.
    goto :fail
)

REM 3. Peringatan jika .env masih berisi placeholder dari .env.example
if exist "%~dp0.env" (
    findstr /C:"REPLACE_WITH_YOUR_BCRYPT_HASH" "%~dp0.env" >nul 2>&1
    if not errorlevel 1 (
        echo [PERINGATAN] Berkas .env masih berisi placeholder REPLACE_WITH_YOUR_BCRYPT_HASH.
        echo              Hapus .env lalu jalankan install.bat, atau isi bcrypt hash yang valid agar login berhasil.
        echo.
    )
)

echo [1/2] Menjalankan Backend API ^(FastAPI^) pada http://127.0.0.1:8000 ...
start "GKB Backend API (FastAPI - Port 8000)" cmd /k "cd /d "%~dp0" && "%PY_EXE%" -m uvicorn backend.main:app --host 127.0.0.1 --port 8000"

echo [2/2] Menjalankan Frontend Dashboard ^(React/Vite^) pada http://localhost:5173 ...
start "GKB Frontend WebApp (React/Vite - Port 5173)" cmd /k "cd /d "%~dp0frontend" && npm run dev -- --port 5173"

echo.
echo Menunggu server siap sebelum membuka peramban...
timeout /t 4 /nobreak >nul
start "" "http://localhost:5173"

echo.
echo ============================================================================
echo  Aplikasi telah diluncurkan!
echo  - Dashboard Web Lokal : http://localhost:5173
echo  - Dokumentasi API     : http://127.0.0.1:8000/docs
echo  - Pratinjau Daring    : https://535230177-eunice-skripsi-six.vercel.app/
echo  - Manual Pengguna PDF : frontend\public\docs\User_Manual_GKB_Attendance_Risk_Dashboard.pdf
echo ============================================================================
if /i not "%~1"=="--no-pause" pause
exit /b 0

:fail
if /i not "%~1"=="--no-pause" pause
exit /b 1
