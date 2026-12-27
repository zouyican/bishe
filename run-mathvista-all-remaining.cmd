@echo off
setlocal
pushd "%~dp0"

echo Running Qwen4-Max on the 243 remaining MathVista items.
".venv\Scripts\python.exe" -m vme run "runs\qwen4-mathvista-4condition-full243-v2" --execute --max-new-calls 972
if errorlevel 1 (
  echo Qwen4 run stopped. Inspect its status before resuming.
  popd
  exit /b 1
)

echo Running Qwen3.7-Plus on the same 243 MathVista items.
".venv\Scripts\python.exe" -m vme run "runs\qwen37-mathvista-4condition-full243-v2" --execute --max-new-calls 972
if errorlevel 1 (
  echo Qwen3.7 run stopped. Inspect its status before resuming.
  popd
  exit /b 1
)

echo Exporting per-model reports.
".venv\Scripts\python.exe" -m vme report "runs\qwen4-mathvista-4condition-full243-v2"
if errorlevel 1 (
  echo Qwen4 report export failed.
  popd
  exit /b 1
)
".venv\Scripts\python.exe" -m vme report "runs\qwen37-mathvista-4condition-full243-v2"
if errorlevel 1 (
  echo Qwen3.7 report export failed.
  popd
  exit /b 1
)

echo Both full remaining-item runs and reports are complete.
popd
exit /b 0
