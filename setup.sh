#!/bin/bash
# Quick setup script for Trello Ticket Viewer

echo "=========================================="
echo "Trello Ticket Viewer - Quick Setup"
echo "=========================================="
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is not installed. Please install Python 3.8 or higher."
    exit 1
fi

echo "Step 1: Creating virtual environment..."
python3 -m venv venv

echo ""
echo "Step 2: Activating virtual environment..."
source venv/bin/activate

echo ""
echo "Step 3: Installing dependencies..."
pip install -r requirements.txt

echo ""
echo "Step 4: Running database migrations..."
python manage.py migrate

echo ""
echo "Step 5: Creating superuser..."
echo "Please enter superuser credentials:"
python manage.py createsuperuser

echo ""
echo "Step 6: Importing example data..."
python manage.py import_trello --file=example_trello_export.json

echo ""
echo "=========================================="
echo "Setup Complete!"
echo "=========================================="
echo ""
echo "To start the server, run:"
echo "  source venv/bin/activate"
echo "  python manage.py runserver"
echo ""
echo "Then open your browser to:"
echo "  http://localhost:8000/"
echo ""
echo "To import your own Trello data:"
echo "  python manage.py import_trello --file=your_export.json"
echo ""
echo "=========================================="
