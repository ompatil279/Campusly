@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe py -3.12 -m venv .venv
if not exist .venv\Scripts\python.exe goto fail
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto fail
start "" /b powershell.exe -NoProfile -Command "for ($i=0;$i -lt 30;$i++){try{Invoke-WebRequest http://localhost:8000/options -UseBasicParsing -ErrorAction Stop | Out-Null; Start-Process http://localhost:8000; break}catch{Start-Sleep -Seconds 1}}"
.venv\Scripts\python.exe -m uvicorn server:app --port 8000 --no-access-log
exit /b
:fail
echo Install Python 3.12 with the Windows launcher and check your internet connection.
pause
