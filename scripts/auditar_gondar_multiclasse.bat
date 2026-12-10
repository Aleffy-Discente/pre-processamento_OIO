@echo off
setlocal
cd /d "%~dp0.."
if exist ".venv\Scripts\python.exe" (
    set "PY=.venv\Scripts\python.exe"
) else (
    echo Ambiente .venv nao encontrado. Ative/crie a .venv e instale requirements.txt.
    exit /b 1
)
"%PY%" scripts\gondar_multiclasse.py --auditar --checar-imagens %*
if errorlevel 1 (echo Auditoria nao concluida. & exit /b 1)
