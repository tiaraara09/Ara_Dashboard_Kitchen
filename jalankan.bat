@echo off
cd /d "%~dp0"
echo Memasang library yang dibutuhkan...
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo.
  echo Gagal memasang library. Pastikan Python terpasang dan internet aktif.
  pause
  exit /b 1
)
echo.
echo Menjalankan dashboard di http://localhost:8501 ... (tutup jendela ini untuk berhenti)
python -m streamlit run app.py
pause
