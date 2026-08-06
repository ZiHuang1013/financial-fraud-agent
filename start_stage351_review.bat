@echo off
cd /d "%~dp0"
C:\Users\86135\anaconda3\python.exe -m src.self_play.stage351_review_data --prepare
if errorlevel 1 pause & exit /b 1
C:\Users\86135\anaconda3\python.exe -m src.self_play.stage351_review_app
pause
