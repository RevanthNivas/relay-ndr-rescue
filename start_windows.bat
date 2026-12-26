@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
    py -3 -m venv .venv || python -m venv .venv || goto problem
)
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto problem
echo Open http://127.0.0.1:8000 in your browser. Keep this window open.
.venv\Scripts\python.exe run.py
:problem
pause
