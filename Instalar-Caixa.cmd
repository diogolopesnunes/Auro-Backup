@echo off
cd /d "%~dp0"
py -3 -m venv .venv || goto :erro
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :erro
".venv\Scripts\python.exe" local\iniciar.py instalar || goto :erro
echo Para abrir o sistema, execute Abrir-Caixa.cmd.
pause
exit /b
:erro
echo Confira a mensagem acima.
pause
exit /b 1
