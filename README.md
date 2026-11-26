# AI-Based Smart Online Examination and Assessment System

## Windows quick start
1. Extract the ZIP.
2. Install Python 3.10 or newer.
3. Double-click `START.bat`.
4. Wait for packages to install and Streamlit to open in your browser.

## Manual start
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

## Included workspaces
### Knowledge Assessment
- Subject/topic-based test setup
- MCQ, Matching, Fill in the Blanks and True/False
- Difficulty selection and test timer
- Automatic submission, score, explanations and charts
- PDF, CSV and JSON result downloads

### Coding & Debugging Lab
- Python coding problems with multiple test cases
- Debugging exercises with intentional bugs
- Input/output based evaluation
- Pass/fail test-case report
- Hints, starter code and reset option

## Local operation
No API key field is shown. The app runs locally with its built-in question bank, smart templates and coding challenge library. The performance suggestions are rule-based.

## Safety
The coding runner executes submitted Python code locally with a short timeout. It is intended for trusted, local educational use only. It is not a secure sandbox; do not run unknown or malicious code.
