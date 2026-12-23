@echo off
cd /d "%~dp0"
if not exist "app.py" (
  echo Bu dosyayi isg-demo klasorunun icine, app.py dosyasinin yanina koy.
  pause
  exit /b
)
if not exist ".venv\Scripts\python.exe" (
  echo Kurulum bulunamadi: .venv klasoru bu klasorde yok.
  pause
  exit /b
)
echo Uygulama aciliyor, bu pencereyi kapatma...
".venv\Scripts\python.exe" -m streamlit run app.py
pause
