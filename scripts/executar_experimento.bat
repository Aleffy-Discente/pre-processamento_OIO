@echo off
setlocal
cd /d "%~dp0.."
if exist ".venv\Scripts\python.exe" (
  set "PY=.venv\Scripts\python.exe"
) else (
  set "PY=python"
)
"%PY%" -m unittest discover -s tests -v
if errorlevel 1 (
  echo Testes falharam. Experimento nao executado.
  pause
  exit /b 1
)
"%PY%" scripts\run_paired.py --subset exploration --max-images 8 --preview
if errorlevel 1 (
  echo Falha no experimento. Confira dados e dependencias.
  pause
  exit /b 1
)
echo.
echo Finalizado. Consulte results\gondar\paired\exploration\RELATORIO.md
pause
