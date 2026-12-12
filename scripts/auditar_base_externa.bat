@echo off
setlocal
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (echo Ambiente .venv nao encontrado. & exit /b 1)
".venv\Scripts\python.exe" scripts\auditar_base_externa.py %*
if errorlevel 1 (echo Manifesto externo invalido. & exit /b 1)
