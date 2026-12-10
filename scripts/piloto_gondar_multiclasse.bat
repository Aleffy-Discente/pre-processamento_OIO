@echo off
setlocal
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (echo Falta a .venv. & exit /b 1)
".venv\Scripts\python.exe" scripts\gondar_multiclasse.py --piloto --epochs 2 %*
if errorlevel 1 (echo Falha no estudo piloto. & exit /b 1)
