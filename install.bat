@echo off
setlocal EnableExtensions
cd /d "%~dp0"

echo ============================================================================
echo  GKB Attendance Risk Dashboard - Skrip Instalasi Program (Windows)
echo  Skripsi Perancangan - Eunice Eugenia Karta (NPM: 535230177)
echo ============================================================================
echo.

REM 1. Verifikasi Python
where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python 3.10+ tidak ditemukan di PATH.
    echo         Silakan instal Python 3.10+ terlebih dahulu dari https://www.python.org/
    goto :fail
)
for /f "delims=" %%v in ('python --version 2^>^&1') do echo [OK] %%v terdeteksi.

REM 2. Verifikasi Node.js & npm
where node >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js 18+ tidak ditemukan di PATH.
    echo         Silakan instal Node.js LTS terlebih dahulu dari https://nodejs.org/
    goto :fail
)
for /f "delims=" %%v in ('node --version 2^>^&1') do echo [OK] Node.js %%v terdeteksi.

where npm >nul 2>&1
if errorlevel 1 (
    echo [ERROR] npm tidak ditemukan di PATH.
    goto :fail
)

REM 3. Buat / gunakan Python Virtual Environment
echo.
if not exist "%~dp0venv\Scripts\python.exe" (
    echo [1/3] Membuat virtual environment Python ^(venv^)...
    python -m venv "%~dp0venv"
    if errorlevel 1 (
        echo [ERROR] Gagal membuat virtual environment Python.
        goto :fail
    )
) else (
    echo [1/3] Virtual environment ^(venv^) sudah tersedia.
)

echo [1/3] Menginstal dependensi Python ^(requirements.txt^)...
"%~dp0venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto :fail
"%~dp0venv\Scripts\python.exe" -m pip install -r "%~dp0requirements.txt"
if errorlevel 1 (
    echo [ERROR] Gagal menginstal dependensi Python.
    goto :fail
)

REM 4. Instal dependensi Frontend (React / Vite)
echo.
echo [2/3] Menginstal dependensi Frontend ^(frontend/package.json^)...
pushd "%~dp0frontend"
call npm install
set "NPM_ERR=%ERRORLEVEL%"
popd
if not "%NPM_ERR%"=="0" (
    echo [ERROR] Gagal menjalankan npm install pada direktori frontend.
    goto :fail
)

REM 5. Inisialisasi berkas .env lokal secara aman (tidak menimpa .env yang sudah ada)
echo.
if exist "%~dp0.env" (
    echo [3/3] Berkas .env sudah tersedia ^(tidak ditimpa^).
) else (
    echo [3/3] Menyiapkan konfigurasi akun lokal ^(.env^)...
    set "LOCAL_PWD="
    set /p "LOCAL_PWD=Masukkan kata sandi admin lokal (atau tekan Enter untuk default 'gkb-local-demo'): "
    set "USED_DEFAULT=0"
    if not defined LOCAL_PWD (
        set "LOCAL_PWD=gkb-local-demo"
        set "USED_DEFAULT=1"
    )
    "%~dp0venv\Scripts\python.exe" -c "import os, secrets, bcrypt; pwd=os.environ['LOCAL_PWD']; h=bcrypt.hashpw(pwd.encode('utf-8'), bcrypt.gensalt()).decode('utf-8'); s=secrets.token_hex(32); open('.env','w',encoding='utf-8').write(f'DASHBOARD_ADMIN_EMAIL=admin@gkb-dashboard.local\nDASHBOARD_ADMIN_PASSWORD_HASH={h}\nDASHBOARD_SESSION_SECRET={s}\n')"
    if errorlevel 1 (
        echo [ERROR] Gagal membuat berkas .env lokal.
        goto :fail
    )
    echo [OK] Berkas .env lokal berhasil dibuat ^(diabaikan oleh .gitignore^).
    echo      Email Login Lokal : admin@gkb-dashboard.local
    if "%USED_DEFAULT%"=="1" (
        echo      Kata Sandi Lokal  : gkb-local-demo ^(default demo lokal^)
    ) else (
        echo      Kata Sandi Lokal  : ^(sesuai kata sandi yang baru Anda masukkan^)
    )
)

echo.
echo ============================================================================
echo  INSTALASI SELESAI!
echo  Jalankan "run_app.bat" untuk membuka aplikasi secara lokal.
echo  Atau akses pratinjau daring: https://535230177-eunice-skripsi-six.vercel.app/
echo ============================================================================
if /i not "%~1"=="--no-pause" pause
exit /b 0

:fail
echo.
echo [GAGAL] Instalasi dihentikan karena terjadi kesalahan di atas.
if /i not "%~1"=="--no-pause" pause
exit /b 1
