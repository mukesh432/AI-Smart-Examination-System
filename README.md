# AI-Based Smart Online Examination and Assessment System

A modular, AI-powered online examination, code analysis, and analytics platform built with **Streamlit**, **SQLite**, and **Google Gemini (`google-genai`)**. Users land directly on the examination dashboard with no login or additional system-level setup required.

---

## 1. Project Overview

- **Dashboard**: Direct-access overview with live metrics and quick-launch cards for all workspaces.
- **Knowledge Assessment**: Dynamic AI-generated or bank-backed exams supporting MCQ, True/False, Fill in the Blank, Matching, Short Answer, and Conceptual questions with partial marking, one-question-at-a-time navigation, a live question palette, non-disruptive countdown timer, auto-submit, and PDF/CSV/JSON exports.
- **Coding & Debugging Lab**: Separate split-pane workspace supporting Python, Java, C, C++, and SQL across Write-a-Program, Debug-the-Code, Predict-the-Output, Algorithmic, and SQL challenges. Powered by Gemini AI for syntax/logical error detection, complexity analysis, SQL query analysis, and **AI-Predicted Output — Not Executed** reasoning (no Docker, WSL, or host code execution required).
- **Question Bank & Analytics**: Question bank management, JSON import/export, exam scheduling with optional access codes, and platform-wide Plotly analytics.

---

## 2. Project Architecture

```text
AI-Smart-Examination-System-main/
├── app.py                          # Main Streamlit entrypoint & direct dashboard
├── requirements.txt                # Production & test dependencies
├── START.bat                       # Windows venv setup & launcher
├── .gitignore
├── .streamlit/
│   ├── config.toml                 # Deep Navy dark theme configuration
│   └── secrets.toml.example        # Template for Gemini API key
├── assets/
│   └── css/style.css               # Deep Navy UI design system CSS
├── config/
│   └── settings.py                 # Paths, constants, & Gemini settings
├── database/
│   ├── schema.sql                  # SQLite schema
│   ├── db.py                       # Connection manager, init_db, seed loader
│   └── models.py                   # Parameterized CRUD operations
├── services/
│   ├── gemini_service.py           # Official google-genai SDK integration
│   ├── question_service.py         # Question validation, shuffling, generation
│   ├── duplicate_service.py        # Normalized + Jaccard duplicate detection
│   ├── evaluation_service.py       # Grading, partial credit, analytics
│   ├── coding_service.py           # Gemini AI coding challenge & code analysis
│   └── report_service.py           # Safe PDF, CSV, and JSON report exports
├── modules/
│   ├── knowledge_assessment/       # Dashboard, test builder, exam engine, results
│   ├── coding_lab/                 # Dashboard, generator, split-pane editor, runner
│   └── admin/                      # Question bank, scheduling, analytics
├── data/
│   ├── questions/seed_bank.json    # Starter verified MCQs
│   └── reports/
└── tests/                          # Automated pytest suite
```

---

## 3. Installation & Setup

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Or double-click `START.bat` on Windows.

---

## 4. Gemini API Key Setup

1. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`:
   ```toml
   GEMINI_API_KEY = "PASTE_YOUR_GEMINI_API_KEY_HERE"
   GEMINI_MODEL = "gemini-3.5-flash-lite"
   ```
2. Replace `PASTE_YOUR_GEMINI_API_KEY_HERE` with your actual Google Gemini API key.
3. Alternatively, set the `GEMINI_API_KEY` environment variable before running Streamlit.
4. Never commit `.streamlit/secrets.toml` to GitHub (it is listed in `.gitignore`).

---

## 5. Running the Application & Tests

```powershell
.\venv\Scripts\Activate.ps1
streamlit run app.py
```

Run the automated test suite:
```powershell
.\venv\Scripts\pytest.exe -v
```
