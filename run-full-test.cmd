@echo off
cd /d "%~dp0"
echo This starts up to 168 real Qwen4-Max API requests.
echo Keep provider free-tier-only mode enabled.
echo Resume skips completed requests. Close this window or press Ctrl+C to interrupt.
echo.
pause
".venv\Scripts\python.exe" -m vme run runs\qwen-full-demo-01 --execute --max-new-calls 168
if errorlevel 1 (
  echo The run stopped with an error. Keep the output and ask for help.
) else (
  echo Results: runs\qwen-full-demo-01\reports\report.html
)
pause
