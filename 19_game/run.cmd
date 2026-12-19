@echo off
cd /d "%~dp0"
"..\.venv\Scripts\python.exe" -X utf8 project.py --model
pause
