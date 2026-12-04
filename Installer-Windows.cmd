@echo off
cd /d "%~dp0"
py -3.12 -m venv .venv
if errorlevel 1 goto failed
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo Installation terminee. Ouvrez Demarrer-Windows.cmd.
pause
exit /b 0
:failed
echo Echec de l'installation. Verifiez Python 3.12 et votre connexion.
pause
exit /b 1
