import os
import re
import json
import time

from google import genai
from dotenv import load_dotenv

# Load the variables written in the .env file into the environment.
load_dotenv()

# Read the key from the environment. NEVER hard-code the key here.
API_KEY = os.getenv("GEMINI_API_KEY")

# Lite models first: they usually have more free-tier capacity than
# "latest" aliases, which often return 503 high-demand errors.
MODEL_NAMES = [
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-flash-lite-latest",
    "gemini-3.5-flash",
    "gemini-3.6-flash",
]

BUSY_MESSAGE = "The AI is busy right now. Please try again in a moment."
REACH_MESSAGE = "Could not reach the AI service. Please try again."


def _is_retryable(error):
    """True for overload / rate-limit style failures we can try again."""
    parts = [str(error), repr(error)]
    for attr in ("code", "status", "message"):
        parts.append(str(getattr(error, attr, "")))
    text = " ".join(parts).lower()
    tokens = (
        "503",
        "429",
        "500",
        "unavailable",
        "high demand",
        "overloaded",
        "resource_exhausted",
        "try again",
        "capacity",
    )
    return any(token in text for token in tokens)

# Create the client once. If the key is missing we keep it as None and
# report that clearly inside generate_regex (instead of crashing).
client = genai.Client(api_key=API_KEY) if API_KEY else None


def _strip_json_fences(raw):
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        if raw.lstrip().lower().startswith("json"):
            raw = raw.lstrip()[4:]
        raw = raw.strip()
    return raw


def _ask_gemini(prompt):
    """Call Gemini with model fallbacks. Returns (text, error_message)."""
    if client is None:
        return None, "API key not found. Add GEMINI_API_KEY to your .env file."

    last_error = None
    for model_name in MODEL_NAMES:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
            )
            return response.text.strip(), None
        except Exception as error:
            last_error = error
            if _is_retryable(error):
                time.sleep(0.6)
                continue
            break

    if last_error and _is_retryable(last_error):
        return None, BUSY_MESSAGE
    return None, REACH_MESSAGE


def generate_regex(description):
    """Turn a plain-English description into a regex + explanation."""

    # Guard 1: was the API key actually loaded?
    if client is None:
        return {
            "success": False,
            "pattern": None,
            "explanation": None,
            "error": "API key not found. Add GEMINI_API_KEY to your .env file.",
        }

    # Build the prompt. We insist on JSON ONLY, in a fixed shape, so the
    # program can read the fields reliably.
    prompt = (
        "You are a regular-expression expert.\n"
        "The user will describe, in plain English, a text pattern they "
        "want to match.\n"
        "Return ONE regular expression in Python re syntax that matches "
        "it, plus a breakdown of each part.\n\n"
        'User description: "' + description + '"\n\n'
        "Respond with ONLY a JSON object. No markdown, no backticks, no "
        "text before or after. Use exactly this shape:\n"
        "{\n"
        '  "pattern": "the regex as a string",\n'
        '  "explanation": [\n'
        '    {"part": "a piece of the pattern", "meaning": "what it does"}\n'
        "  ]\n"
        "}\n"
    )

    raw, error = _ask_gemini(prompt)
    if error:
        return {
            "success": False,
            "pattern": None,
            "explanation": None,
            "error": error,
        }

    try:
        data = json.loads(_strip_json_fences(raw))
        pattern = data.get("pattern")
        explanation = data.get("explanation", [])
        if not pattern:
            return {
                "success": False,
                "pattern": None,
                "explanation": None,
                "error": "The AI did not return a pattern. Try rephrasing.",
            }
        return {
            "success": True,
            "pattern": pattern,
            "explanation": explanation,
            "error": None,
        }
    except json.JSONDecodeError:
        return {
            "success": False,
            "pattern": None,
            "explanation": None,
            "error": "The AI's reply was not valid JSON. Please try again.",
        }
    except Exception:
        return {
            "success": False,
            "pattern": None,
            "explanation": None,
            "error": REACH_MESSAGE,
        }


def suggest_samples(description, pattern):
    """Ask Gemini for a few strings that should match and a few that should not."""
    prompt = (
        "You write test strings for a regular expression.\n"
        "Description: " + description + "\n"
        "Pattern: " + pattern + "\n\n"
        "Respond with ONLY a JSON object. No markdown. Use this shape:\n"
        "{\n"
        '  "should_match": ["example that matches", "another match"],\n'
        '  "should_not_match": ["example that fails", "another fail"]\n'
        "}\n"
        "Give 3 of each. Keep each string short."
    )
    raw, error = _ask_gemini(prompt)
    if error:
        return {"success": False, "lines": [], "error": error}

    try:
        data = json.loads(_strip_json_fences(raw))
        matches = [str(s) for s in data.get("should_match", []) if str(s).strip()]
        fails = [str(s) for s in data.get("should_not_match", []) if str(s).strip()]
        lines = matches + fails
        if not lines:
            return {
                "success": False,
                "lines": [],
                "error": "The AI did not return any sample strings.",
            }
        return {"success": True, "lines": lines, "error": None}
    except json.JSONDecodeError:
        return {
            "success": False,
            "lines": [],
            "error": "The AI's reply was not valid JSON. Please try again.",
        }


def test_regex(pattern, test_strings, mode="search", ignore_case=False):
    """Run pattern against each test string; report match / no match."""
    flags = re.IGNORECASE if ignore_case else 0

    try:
        compiled = re.compile(pattern, flags)
    except re.error as error:
        return [
            {
                "text": s,
                "matches": False,
                "span": None,
                "matched_text": None,
                "error": "Invalid pattern: " + str(error),
            }
            for s in test_strings
        ]

    results = []
    for s in test_strings:
        found = compiled.fullmatch(s) if mode == "full" else compiled.search(s)
        results.append(
            {
                "text": s,
                "matches": found is not None,
                "span": found.span() if found else None,
                "matched_text": found.group(0) if found else None,
                "error": None,
            }
        )
    return results