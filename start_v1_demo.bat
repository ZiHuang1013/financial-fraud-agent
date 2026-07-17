@echo off
cd /d "%~dp0"
python app_v1.py
if errorlevel 1 (
  echo.
  echo 请在 Anaconda Prompt 中进入项目目录后执行 python app_v1.py
  pause
)
