@echo off
setlocal
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (echo Falta a .venv. & exit /b 1)
".venv\Scripts\python.exe" scripts\gondar_multiclasse.py %*
if errorlevel 1 (echo Falha no estudo exploratorio. & exit /b 1)
