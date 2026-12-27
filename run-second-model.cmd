@echo off
cd /d "%~dp0"
echo Second model: qwen3.7-plus, same 20 MathVista items, up to 80 requests.
echo Current official pricing lists NO free quota for this model.
echo Check pay-as-you-go pricing and account balance before continuing.
echo Qwen4-Max free quota is not shared with qwen3.7-plus.
pause
".venv\Scripts\python.exe" -m vme run runs\qwen37-mathvista-pilot-01 --execute --max-new-calls 80
set "vmeRunCode=%errorlevel%"
".venv\Scripts\python.exe" -m vme compare runs\qwen-mathvista-pilot-01 runs\qwen37-mathvista-pilot-01 --errata configs\errata-mathvista.json --out artifacts\mathvista-model-comparison
if not "%vmeRunCode%"=="0" echo API run stopped with an error. Keep the terminal output.
echo Comparison: artifacts\mathvista-model-comparison\comparison.html
pause
