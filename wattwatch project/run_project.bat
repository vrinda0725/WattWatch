@echo off
cd /d "%~dp0"
python -m pip install -r requirements.txt
if errorlevel 1 goto :fail
python src/pipeline.py
if errorlevel 1 goto :fail
start "" "%~dp0app\dashboard.html"
exit /b 0
:fail
echo Setup or execution failed. Check Python and README.
pause
exit /b 1
