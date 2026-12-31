@echo off
rem Trains a larger forecasting model on an NVIDIA GPU (written for an RTX 5060 with 8 GB; not yet run on one).
rem Double-click it, or run it from a terminal in the project folder. Takes a few hours, mostly making data on the CPU.
cd /d "%~dp0\.."
if not exist .venv-gpu ( py -3.12 -m venv .venv-gpu || python -m venv .venv-gpu || goto :fail )
call .venv-gpu\Scripts\activate.bat
rem RTX 50-series cards need a CUDA 12.8 or newer build of PyTorch
pip install torch --index-url https://download.pytorch.org/whl/cu128 || goto :fail
pip install -e ".[dev,experiments]" || goto :fail
python -c "import torch,sys; ok=torch.cuda.is_available(); print('GPU:', torch.cuda.get_device_name(0) if ok else 'not found'); sys.exit(0 if ok else 1)" || goto :nogpu
rem keep the shipped models and results so the two versions can be compared
if not exist models_cpu xcopy /e /i /q models models_cpu >nul
copy /y results\forecast_comparison.json results\forecast_comparison_cpu.json >nul
python -m stationtwin.forecast.dataset --train 2100 --calib 210 --test 210 --shift 56 || goto :fail
python -m stationtwin.forecast.train --hidden 256 --layers 5 --epochs 60 --batch 512 || goto :fail
echo.
echo Done. Compare results\forecast_comparison.json with results\forecast_comparison_cpu.json.
echo The policies were tuned with the old forecaster. To redo every experiment with the new one, delete
echo every results\*.csv file and results\tuned.json, then run: python -m stationtwin.experiments
pause
exit /b 0
:nogpu
echo PyTorch cannot see an NVIDIA GPU. Update the NVIDIA driver, then run this again.
pause
exit /b 1
:fail
echo Something failed. The last lines above say what.
pause
exit /b 1
