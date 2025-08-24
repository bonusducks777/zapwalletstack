@echo off
echo Starting TRON Payment Terminal API Server...
echo.
echo Installing dependencies...
pip install -r requirements.txt
echo.
echo Starting server on http://localhost:8000
echo Press Ctrl+C to stop the server
echo.
python start.py
