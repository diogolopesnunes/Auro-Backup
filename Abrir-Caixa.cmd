@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" local\iniciar.py iniciar
if errorlevel 1 pause
