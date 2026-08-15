"""
mock_logic.py  -  a FAKE engine for building the UI.
Same functions as regex_logic.py, same return shapes, but it returns
hard-coded data instantly. No API key needed.

To switch between fake and real, change ONE line at the top of app.py:
    import regex_logic as logic      # real engine
    # import mock_logic as logic     # fake engine
"""

import re
import time

client = None


def generate_regex(description):
    time.sleep(1)  # pretend the network took a moment, to show the spinner

    if not description.strip():
        return {
            "success": False,
            "pattern": None,
            "explanation": None,
            "error": "Please describe the pattern you want.",
        }

    return {
        "success": True,
        "pattern": r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
        "explanation": [
            {"part": "[A-Za-z0-9._%+-]+", "meaning": "the name before the @"},
            {"part": "@", "meaning": "a literal @ symbol"},
            {"part": "[A-Za-z0-9.-]+", "meaning": "the domain name"},
            {"part": r"\.", "meaning": "a literal dot"},
            {"part": "[A-Za-z]{2,}", "meaning": "the extension, e.g. com"},
        ],
        "error": None,
    }


def suggest_samples(description, pattern):
    return {
        "success": True,
        "lines": [
            "john@example.com",
            "student@kpu.ca",
            "not-an-email",
            "hello world",
        ],
        "error": None,
    }


def test_regex(pattern, test_strings, mode="search", ignore_case=False):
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
