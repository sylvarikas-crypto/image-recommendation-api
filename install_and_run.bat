@echo off
echo Installing dependencies...
pip install -r simple_requirements.txt

echo.
echo Creating images folder...
if not exist "images" mkdir images

echo.
echo Starting the system...
python simple_start.py

pause
