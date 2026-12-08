@echo off
setlocal
cd /d "%~dp0"

where pythonw >nul 2>nul
if %errorlevel%==0 (
    start "" pythonw "%~dp0main.py"
    exit /b 0
)

if exist "D:\anaconda\pythonw.exe" (
    start "" "D:\anaconda\pythonw.exe" "%~dp0main.py"
    exit /b 0
)

python "%~dp0main.py"
