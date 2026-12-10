@echo off
setlocal
cd /d "%~dp0.."
set "PY=python"
if defined VIRTUAL_ENV if exist "%VIRTUAL_ENV%\Scripts\python.exe" set "PY=%VIRTUAL_ENV%\Scripts\python.exe"
if not defined VIRTUAL_ENV if exist ".venv312\Scripts\python.exe" set "PY=.venv312\Scripts\python.exe"
if not defined VIRTUAL_ENV if not exist ".venv312\Scripts\python.exe" if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import cv2, pandas" >nul 2>&1
if errorlevel 1 (
 echo Faltam dependencias no Python utilizado.
 echo Instale requirements.txt no ambiente Python selecionado.
 exit /b 1
)
"%PY%" scripts\treinar_diagnostico.py %*
if errorlevel 1 (echo Falha no treino ou manifesto invalido. & exit /b 1)
endlocal
