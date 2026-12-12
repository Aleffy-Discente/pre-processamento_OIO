@echo off
setlocal
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (echo Ambiente .venv nao encontrado. & exit /b 1)
".venv\Scripts\python.exe" scripts\treinar_gondar_512.py %*
if errorlevel 1 (echo Falha no estudo de resolucao 512. & exit /b 1)
