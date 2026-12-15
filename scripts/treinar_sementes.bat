@echo off
setlocal
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (echo Falta a .venv. & exit /b 1)
rem Reaproveita a semente 42 ja treinada e treina 43 e 44 com o MESMO split e parametros.
rem Ao final consolida todas as sementes em results\gondar\multiclass_v1\RELATORIO_SEMENTES.md
".venv\Scripts\python.exe" scripts\gondar_multiclasse.py --seeds 42 43 44 %*
if errorlevel 1 (echo Falha no treino das sementes. & exit /b 1)
