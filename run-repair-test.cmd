@echo off
cd /d "%~dp0"
echo Retest two repaired items: up to 14 real API requests.
echo Existing 168 raw results are retained unchanged.
echo Keep provider free-tier-only mode enabled.
pause
".venv\Scripts\python.exe" -m vme run runs\qwen-repair-01 --execute --max-new-calls 14
pause
