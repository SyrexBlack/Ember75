@cd /d "%~dp0"
@"%~dp0..\.venv\Scripts\python.exe" -B "%~dp0src\radio.py" --live
@if errorlevel 1 pause
