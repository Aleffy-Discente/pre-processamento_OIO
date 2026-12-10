@echo off
setlocal
cd /d "%~dp0.."
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
if exist ".venv312\Scripts\python.exe" if not exist ".venv\Scripts\python.exe" set "PY=.venv312\Scripts\python.exe"
"%PY%" -c "import cv2, numpy, pandas, psutil, skimage" >nul 2>&1
if errorlevel 1 (
 echo Dependencias ausentes no Python utilizado.
 echo Ative seu ambiente virtual e rode: python -m pip install -r requirements.txt
 pause
 exit /b 1
)
"%PY%" -m unittest discover -s tests -v
if errorlevel 1 ( echo Testes falharam. & pause & exit /b 1 )
"%PY%" scripts\comparar_arquiteturas.py --subset exploration --max-images 4
if errorlevel 1 ( echo Falha ao executar. & pause & exit /b 1 )
echo Arquivos em results\gondar\architectures\exploration
pause
