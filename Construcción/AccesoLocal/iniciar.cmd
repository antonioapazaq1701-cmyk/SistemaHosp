@echo off
setlocal
if exist "%~dp0.local\venv\Scripts\python.exe" (
    "%~dp0.local\venv\Scripts\python.exe" -X utf8 "%~dp0acceso.py" servir
) else (
    python -X utf8 "%~dp0acceso.py" servir
)
