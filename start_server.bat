@echo off
echo Installing requirements...
pip install -r requirements.txt
echo.
echo Starting Photo Broadcast Server...
echo ==================================================
echo Host URL (Your PC): http://localhost:5000/?admin=true
echo.
echo Share the IP address shown below with others.
echo ==================================================
echo.
python broadcast_photos.py
pause
