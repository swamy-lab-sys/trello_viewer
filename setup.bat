@echo off
REM Quick setup script for Trello Ticket Viewer (Windows)

echo ==========================================
echo Trello Ticket Viewer - Quick Setup
echo ==========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed. Please install Python 3.8 or higher.
    exit /b 1
)

echo Step 1: Creating virtual environment...
python -m venv venv

echo.
echo Step 2: Activating virtual environment...
call venv\Scripts\activate.bat

echo.
echo Step 3: Installing dependencies...
pip install -r requirements.txt

echo.
echo Step 4: Running database migrations...
python manage.py migrate

echo.
echo Step 5: Creating superuser...
echo Please enter superuser credentials:
python manage.py createsuperuser

echo.
echo Step 6: Importing example data...
python manage.py import_trello --file=example_trello_export.json

echo.
echo ==========================================
echo Setup Complete!
echo ==========================================
echo.
echo To start the server, run:
echo   venv\Scripts\activate.bat
echo   python manage.py runserver
echo.
echo Then open your browser to:
echo   http://localhost:8000/
echo.
echo To import your own Trello data:
echo   python manage.py import_trello --file=your_export.json
echo.
echo ==========================================
pause
