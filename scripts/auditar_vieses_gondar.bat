@echo off
setlocal
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (echo Ambiente .venv nao encontrado. & exit /b 1)
".venv\Scripts\python.exe" scripts\auditar_vieses_gondar.py %*
if errorlevel 1 (echo Falha na auditoria de vieses. & exit /b 1)
