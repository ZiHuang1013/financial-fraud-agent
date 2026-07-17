@echo off
cd /d "%~dp0"
python app.py
if errorlevel 1 (
  echo.
  echo 未找到 Python。请先安装 Python 3.10 或更高版本，并勾选 Add Python to PATH。
  pause
)
