@echo off
setlocal
cd /d "%~dp0"
set "PY=%~dp0.venv\Scripts\pythonw.exe"
set "APP=%~dp0desk_cleaner.py"
start "" "%PY%" "%APP%"
exit