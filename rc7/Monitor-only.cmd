@cd /d "%~dp0"
@"%~dp0..\.venv\Scripts\python.exe" -B "%~dp0src\radio.py" --live --monitor-only
@if errorlevel 1 pause
