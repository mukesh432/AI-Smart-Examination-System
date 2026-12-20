"""Google Gemini API integration using the official google-genai SDK."""

from __future__ import annotations

import time
from typing import Any

from config.settings import (
    GEMINI_MAX_RETRIES,
    GEMINI_TIMEOUT_SECONDS,
    get_gemini_api_key,
    get_gemini_model_name,
)
from utils.helpers import get_logger, safe_json_loads

logger = get_logger(__name__)

# Simple in-memory TTL cache for identical non-unique requests
_CACHE: dict[str, tuple[float, Any]] = {}
_CACHE_TTL_SECONDS = 300


class GeminiServiceError(Exception):
    """Raised when Gemini API is unconfigured, rate-limited, or returns invalid data."""


def is_gemini_configured() -> bool:
    """Return True if a non-placeholder Gemini API key is configured."""
    return get_gemini_api_key() is not None


def _get_client():
    api_key = get_gemini_api_key()
    if not api_key:
        raise GeminiServiceError(
            "Gemini API key is not configured. Add your key to `.streamlit/secrets.toml` "
            "or set the `GEMINI_API_KEY` environment variable."
        )
    try:
        from google import genai
        from google.genai import types

        return genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=GEMINI_TIMEOUT_SECONDS * 1000),
        )
    except ImportError as exc:
        raise GeminiServiceError(
            "The `google-genai` package is not installed. Run `pip install google-genai`."
        ) from exc


def _call_gemini_json(prompt: str, cache_key: str | None = None) -> Any:
    """Call Gemini with retries, exponential backoff, and structured JSON parsing."""
    if cache_key and cache_key in _CACHE:
        ts, cached_val = _CACHE[cache_key]
        if time.time() - ts < _CACHE_TTL_SECONDS:
            return cached_val

    from google.genai import types

    client = _get_client()
    model_name = get_gemini_model_name()
    last_error: Exception | None = None

    for attempt in range(1, GEMINI_MAX_RETRIES + 1):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.7,
                ),
            )
            raw_text = getattr(response, "text", None) or ""
            if not raw_text.strip():
                raise GeminiServiceError("Gemini returned an empty response.")
            parsed = safe_json_loads(raw_text)
            if cache_key:
                _CACHE[cache_key] = (time.time(), parsed)
            return parsed
        except GeminiServiceError:
            raise
        except Exception as exc:
            last_error = exc
            msg = str(exc).lower()
            logger.warning("Gemini attempt %d/%d failed: %s", attempt, GEMINI_MAX_RETRIES, exc)
            if "api_key" in msg or "permission" in msg or "unauthorized" in msg or "403" in msg or "401" in msg:
                raise GeminiServiceError(
                    "Gemini authentication failed. Please verify your GEMINI_API_KEY."
                ) from exc
            if attempt < GEMINI_MAX_RETRIES:
                backoff = 1.5 * (2 ** (attempt - 1))
                time.sleep(backoff)

    err_str = str(last_error or "Unknown error")
    if "429" in err_str or "quota" in err_str or "rate" in err_str:
        raise GeminiServiceError(
            "Gemini API rate limit or quota exceeded. Please wait a moment and try again."
        )
    raise GeminiServiceError(f"Gemini request failed after {GEMINI_MAX_RETRIES} attempts: {err_str}")


def generate_assessment_questions(
    subject: str,
    chapter: str,
    topic: str,
    difficulty: str,
    count: int,
    formats: list[str],
    exclude_questions: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Generate structured Knowledge Assessment questions via Gemini."""
    avoid_block = ""
    if exclude_questions:
        sample_avoid = exclude_questions[:25]
        avoid_block = (
            "\nDo NOT repeat or closely paraphrase any of these existing questions:\n- "
            + "\n- ".join(sample_avoid)
        )

    prompt = f"""You are an expert university examiner creating a rigorous assessment.
Generate exactly {count} high-quality questions with the following parameters:
- Subject: {subject}
- Chapter: {chapter}
- Topic: {topic}
- Difficulty: {difficulty}
- Allowed Question Formats: {", ".join(formats)} (distribute evenly across the allowed formats)

Return ONLY a valid JSON array of objects. Each object MUST follow the exact schema for its `type`:
1. If `type` is "MCQ":
   {{"type": "MCQ", "subject": "{subject}", "chapter": "{chapter}", "topic": "{topic}", "difficulty": "{difficulty}", "question": "...", "options": ["opt1", "opt2", "opt3", "opt4"], "answer": "exact matching string from options", "explanation": "..."}}
2. If `type` is "True / False":
   {{"type": "True / False", "subject": "{subject}", "chapter": "{chapter}", "topic": "{topic}", "difficulty": "{difficulty}", "question": "...", "options": ["True", "False"], "answer": "True" or "False", "explanation": "..."}}
3. If `type` is "Fill in the blank":
   {{"type": "Fill in the blank", "subject": "{subject}", "chapter": "{chapter}", "topic": "{topic}", "difficulty": "{difficulty}", "question": "Sentence with _____ blank", "options": [], "answer": "concise exact word or phrase", "explanation": "..."}}
4. If `type` is "Matching":
   {{"type": "Matching", "subject": "{subject}", "chapter": "{chapter}", "topic": "{topic}", "difficulty": "{difficulty}", "question": "Match each item on the left with its correct pair.", "pairs": [["term1", "desc1"], ["term2", "desc2"], ["term3", "desc3"], ["term4", "desc4"]], "answer": {{"term1": "desc1", "term2": "desc2", "term3": "desc3", "term4": "desc4"}}, "explanation": "..."}}
5. If `type` is "Short Answer" or "Conceptual":
   {{"type": "Short Answer" or "Conceptual", "subject": "{subject}", "chapter": "{chapter}", "topic": "{topic}", "difficulty": "{difficulty}", "question": "...", "options": [], "answer": "clear model answer", "keywords": ["kw1", "kw2", "kw3", "kw4"], "explanation": "..."}}

Rules:
- Never generate generic filler or meta-learning questions like "What is a good first step when learning...".
- Every question must test concrete technical/academic knowledge of {subject} -> {topic}.
{avoid_block}
"""
    data = _call_gemini_json(prompt)
    if not isinstance(data, list):
        raise GeminiServiceError("Gemini returned unexpected JSON structure (expected a list of questions).")
    return data


def generate_coding_problem(
    language: str,
    topic: str,
    challenge_type: str,
    difficulty: str,
    exclude_titles: list[str] | None = None,
) -> dict[str, Any]:
    """Generate a structured Coding & Debugging Lab problem via Gemini."""
    avoid = ""
    if exclude_titles:
        avoid = "\nAvoid these previously generated titles: " + ", ".join(exclude_titles[:15])

    prompt = f"""You are a senior software engineering interviewer and competitive programming author.
Create ONE complete coding challenge with these specifications:
- Programming Language: {language}
- Topic: {topic}
- Challenge Type: {challenge_type}
- Difficulty: {difficulty}
{avoid}

Return ONLY a single valid JSON object with these exact keys:
{{
  "title": "Concise problem title",
  "language": "{language}",
  "topic": "{topic}",
  "challenge_type": "{challenge_type}",
  "difficulty": "{difficulty}",
  "statement": "Detailed problem description. If Challenge Type is 'Debug the code', describe the buggy behavior and ask the student to fix the starter code. If 'Predict the output', provide the snippet and ask them to write a program that outputs the exact result or explain.",
  "input_format": "Clear stdin input specification (or SQL schema/setup if SQL)",
  "output_format": "Clear stdout output specification",
  "constraints": "Time/space/value constraints",
  "sample_input": "Example stdin input",
  "sample_output": "Exact expected stdout output for sample_input",
  "starter_code": "Clean starter code in {language} that reads from stdin and prints to stdout (or buggy code if Debug the code)",
  "hidden_test_cases": [
    {{"input": "test1 stdin", "expected_output": "exact stdout 1"}},
    {{"input": "test2 stdin", "expected_output": "exact stdout 2"}},
    {{"input": "test3 stdin", "expected_output": "exact stdout 3"}},
    {{"input": "edge case stdin", "expected_output": "exact stdout 4"}}
  ],
  "reference_solution": "Complete working solution in {language}",
  "hints": ["Hint 1", "Hint 2"],
  "explanation": "Clear explanation of the optimal approach and complexity."
}}

Ensure `sample_output` and every `expected_output` match exact stdout (trimmed) when `reference_solution` is executed with the corresponding input.
"""
    data = _call_gemini_json(prompt)
    if not isinstance(data, dict):
        raise GeminiServiceError("Gemini returned unexpected JSON structure (expected a coding problem object).")
    return data


def analyze_student_code(
    problem: dict[str, Any],
    student_code: str,
    sample_only: bool = False,
) -> dict[str, Any]:
    """Analyze student-submitted code using Gemini AI reasoning (no host execution)."""
    language = problem.get("language", "Python")
    test_cases = (
        [{"input": problem.get("sample_input", ""), "expected_output": problem.get("sample_output", "")}]
        if sample_only
        else problem.get("hidden_test_cases", [])
    )

    prompt = f"""You are a senior software engineer, compiler expert, and computer science tutor.
Analyze the student's {language} solution for the following problem WITHOUT executing it.

Problem Title: {problem.get("title")}
Challenge Type: {problem.get("challenge_type")}
Difficulty: {problem.get("difficulty")}
Problem Statement: {problem.get("statement")}
Input Format: {problem.get("input_format")}
Output Format: {problem.get("output_format")}
Constraints: {problem.get("constraints")}
Sample Input: {problem.get("sample_input", "")}
Sample Output: {problem.get("sample_output", "")}

Test Cases to Reason About:
{test_cases}

Student Submitted Code ({language}):
```
{student_code}
```

Return ONLY a valid JSON object with these exact keys:
{{
  "status": "Correct" | "Needs Improvement" | "Incorrect",
  "score": 0 to 100 (integer),
  "passed_cases": integer count of test cases the code would satisfy,
  "total_cases": {len(test_cases)},
  "predicted_output": "Exact AI-estimated output for the sample input (or first test case)",
  "syntax_errors": ["list of syntax errors if any, else empty list"],
  "logical_mistakes": ["list of logical or edge-case mistakes if any, else empty list"],
  "time_complexity": "Big-O time complexity e.g. O(n)",
  "space_complexity": "Big-O space complexity e.g. O(1)",
  "concept_explanation": "Clear explanation of the core programming/algorithmic/SQL concepts",
  "corrected_code": "Clean, corrected {language} code",
  "strengths": ["what the student did well"],
  "weaknesses": ["areas needing work"],
  "improvement_suggestions": ["actionable next steps"],
  "sql_notes": "If language is SQL, provide query optimization and schema/clause analysis; otherwise empty string",
  "test_case_analysis": [
    {{"case": 1, "passed": true or false, "ai_assessment": "brief reasoning for this test case"}}
  ]
}}
"""
    data = _call_gemini_json(prompt)
    if not isinstance(data, dict):
        raise GeminiServiceError("Gemini returned unexpected JSON structure for code analysis.")
    return data


def evaluate_predict_output_answer(
    problem: dict[str, Any],
    student_output: str,
) -> dict[str, Any]:
    """Evaluate a student's predicted output for a Predict-the-Output challenge via Gemini."""
    language = problem.get("language", "Python")
    code_snippet = problem.get("starter_code", "")
    expected_output = problem.get("sample_output", "")

    prompt = f"""You are a computer science examiner evaluating a "Predict the Output" question WITHOUT compiling or executing code.

Problem Title: {problem.get("title")}
Programming Language: {language}
Difficulty: {problem.get("difficulty")}
Problem Statement: {problem.get("statement")}
Sample Input (if any): {problem.get("sample_input", "")}
Code Snippet:
```
{code_snippet}
```
Stored Reference Expected Output:
```
{expected_output}
```
Student's Submitted Output:
```
{student_output}
```

Evaluation Rules:
1. Ignore harmless leading/trailing whitespace differences where appropriate.
2. Handle multiline outputs accurately (line order and values matter).
3. Do NOT treat different numerical values as equal.
4. Evaluate output formatting when formatting (e.g. brackets, commas, spacing between tokens) is part of the output.
5. Award 10 marks for Correct, 1-9 marks for Partially Correct, and 0 marks for Incorrect.

Return ONLY a valid JSON object with these exact keys:
{{
  "status": "Correct" | "Partially Correct" | "Incorrect",
  "marks": integer 0 to 10,
  "max_marks": 10,
  "expected_output": "Exact expected output of the program",
  "explanation": "Short explanation of why the student's answer is correct, partially correct, or incorrect",
  "step_by_step_reasoning": ["Step 1: ...", "Step 2: ...", "Step 3: ..."],
  "common_mistakes": ["Common mistake 1", "Common mistake 2"]
}}
"""
    data = _call_gemini_json(prompt)
    if not isinstance(data, dict):
        raise GeminiServiceError("Gemini returned unexpected JSON structure for output prediction evaluation.")
    return data
