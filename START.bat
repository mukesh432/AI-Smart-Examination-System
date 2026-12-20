@echo off
title AI-Based Smart Online Examination and Assessment System
cd /d "%~dp0"

if not exist venv (
  echo Creating Python virtual environment...
  python -m venv venv
)

call venv\Scripts\activate
echo Installing required packages...
python -m pip install --upgrade pip
pip install -r requirements.txt

echo Starting AI-Based Smart Online Examination and Assessment System...
streamlit run app.py
pause
