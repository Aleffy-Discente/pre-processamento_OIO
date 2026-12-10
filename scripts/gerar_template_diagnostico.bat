@echo off
setlocal
cd /d "%~dp0.."
set "PY=python"
if defined VIRTUAL_ENV if exist "%VIRTUAL_ENV%\Scripts\python.exe" set "PY=%VIRTUAL_ENV%\Scripts\python.exe"
if not defined VIRTUAL_ENV if exist ".venv312\Scripts\python.exe" set "PY=.venv312\Scripts\python.exe"
if not defined VIRTUAL_ENV if not exist ".venv312\Scripts\python.exe" if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
"%PY%" scripts\criar_template_diagnostico.py
if errorlevel 1 (echo Falha ao criar template. & exit /b 1)
endlocal
