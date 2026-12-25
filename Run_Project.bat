@echo off
title Online Library Management System - MCA Project
echo ========================================================
echo    Starting Online Library Management System Server
echo ========================================================
echo.
echo Project Directory: %~dp0
cd /d "%~dp0"

echo Opening browser in 3 seconds...
start "" "http://127.0.0.1:8000/"

echo Starting Django Development Server on port 8000...
python manage.py runserver 127.0.0.1:8000

pause

