@echo off
setlocal
cd /d "%~dp0.."
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
"%PY%" scripts\congelar_arquiteturas.py
if errorlevel 1 ( echo Nao foi possivel congelar. Confira a exploracao completa. & pause & exit /b 1 )
pause
