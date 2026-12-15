@echo off
REM GeoPulse: run the whole local project in one go (Windows).
REM Steps: generate mock data, run the pipeline, radius sensitivity check, footfall chart, unit tests.
REM Run from the project root:  run_all.bat

echo [1/5] Generating mock pings...
python data_gen\generate_pings.py --devices 3000 --days 5 --out data_mock
if errorlevel 1 goto :fail

echo [2/5] Running catchment join, footfall and cannibalization...
python -c "from local_pipeline.local_pipeline import main; main('data_mock','output_mock')"
if errorlevel 1 goto :fail

echo [3/5] Radius sensitivity check...
python local_pipeline\radius_sensitivity.py data_mock output_mock
if errorlevel 1 goto :fail

echo [4/5] Drawing the hourly footfall chart...
python plot_footfall.py output_mock
if errorlevel 1 goto :fail

echo [5/5] Running unit tests...
python -m pytest tests -q
if errorlevel 1 goto :fail

echo.
echo Done. Results are in output_mock\ (summary.md, footfall_by_hour.png, radius_sensitivity.csv).
exit /b 0

:fail
echo.
echo A step failed. Read the message above, fix it, and run again.
exit /b 1
