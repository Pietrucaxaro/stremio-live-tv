@echo off
cd /d "%~dp0"
py -3 -B preview.py --open
if errorlevel 1 pause
