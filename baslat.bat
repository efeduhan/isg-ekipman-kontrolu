@echo off
setlocal
title ISG ekipman kontrolu
cd /d "%~dp0"
if exist "app.py" goto klasor_tamam
echo app.py bulunamadi. Once zip dosyasina sag tiklayip "Tumunu ayikla" de,
echo sonra cikan klasordeki baslat.bat dosyasini calistir.
goto bitir

:klasor_tamam
set "VPY=.venv\Scripts\python.exe"
if not exist "%VPY%" goto python_bul
"%VPY%" -c "import sys, importlib.util as u; sys.exit(0 if all(u.find_spec(m) for m in ('streamlit', 'ultralytics', 'torch', 'torchvision')) else 1)" >nul 2>&1
if not errorlevel 1 goto calistir

:python_bul
set "PY="
call :surum_dene 3.13
if not defined PY call :surum_dene 3.12
if not defined PY call :surum_dene 3.11
if defined PY goto kur
python -c "import sys; sys.exit(0 if (3, 10) <= sys.version_info[:2] <= (3, 13) else 1)" >nul 2>&1
if not errorlevel 1 set "PY=python"
if defined PY goto kur
echo Uygun bir Python bulunamadi.
echo 1. https://www.python.org/downloads/ adresinden Python 3.13 kur.
echo 2. Ilk ekranda "Add python.exe to PATH" kutusunu isaretle.
echo 3. Bu dosyayi yeniden calistir.
goto bitir

:kur
echo Ilk kurulum yapiliyor. Internet gerekir ve birkac dakika surer.
echo Donmus gibi gorunse de bu pencereyi kapatma.
%PY% -m venv .venv
if errorlevel 1 goto hata
"%VPY%" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto hata

:calistir
echo Uygulama aciliyor, bu pencereyi kapatma...
echo Tarayici acilmazsa: http://localhost:8501
"%VPY%" -m streamlit run app.py --server.showEmailPrompt false
goto bitir

:hata
echo.
echo Kurulum tamamlanamadi. Interneti kontrol edip yeniden dene.
echo Yine olmazsa bu pencerenin ekran goruntusunu al.

:bitir
pause
exit /b

:surum_dene
py -%1 -c "import sys" >nul 2>&1
if errorlevel 1 exit /b
set "PY=py -%1"
exit /b
