@echo off
setlocal
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (echo Falta a .venv. & exit /b 1)
".venv\Scripts\python.exe" scripts\avaliar_detector_disco.py --refuge "%USERPROFILE%\Downloads\COMPET\dataset\refuge" %*
