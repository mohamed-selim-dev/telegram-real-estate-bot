@echo off
cd /d "%~dp0"
if not exist config.json copy config.example.json config.json >nul
set PY=python
if exist "%USERPROFILE%\anaconda3\python.exe" set PY="%USERPROFILE%\anaconda3\python.exe"
%PY% bot.py
pause
