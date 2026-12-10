@echo off
setlocal
cd /d "%~dp0.."
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
"%PY%" scripts\comparar_arquiteturas.py --subset check --max-images 0
if errorlevel 1 ( echo Verificacao nao realizada. Confira o congelamento da configuracao. & pause & exit /b 1 )
pause
