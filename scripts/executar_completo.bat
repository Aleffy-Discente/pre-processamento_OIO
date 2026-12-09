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
  echo Os testes falharam. Nao foi iniciado o experimento completo.
  pause
  exit /b 1
)
"%PY%" scripts\run_paired.py --subset exploration --max-images 0 --preview
if errorlevel 1 (
  echo O experimento falhou. Confira as mensagens de erro.
  pause
  exit /b 1
)
echo Relatorio: results\gondar\paired\exploration\RELATORIO.md
pause
