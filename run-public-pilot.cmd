@echo off
cd /d "%~dp0"
echo MathVista public pilot: 20 items, up to 80 real Qwen4-Max requests.
echo Original / blank / shuffled / one option permutation.
echo No unverified counterfactual images are included.
echo Keep provider free-tier-only mode enabled.
pause
".venv\Scripts\python.exe" -m vme run runs\qwen-mathvista-pilot-01 --execute --max-new-calls 80
if errorlevel 1 (
  echo Stopped with an error. Keep the terminal output for diagnosis.
) else (
  echo Report: runs\qwen-mathvista-pilot-01\reports\report.html
)
pause
