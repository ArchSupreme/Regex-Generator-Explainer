# Project Report

**RegexLab — AI Regex Generator & Explainer**

**Course:** Implementing GEN AI Tools in Python — Group Project  
**API:** Google Gemini (free tier)  
**Framework:** Python + Streamlit

| Name | Student ID | Role |
|------|------------|------|
| Muhammad Uzain | 100385184 | Back-end / engine (API + logic) |
| Chetanbir Singh | 100442356 | Back-end / engine (API + logic) |
| Sarthak Narang | 100446252 | Front-end / UI |
| Sepher Zolfaghari | 100423483 | Front-end / UI |

---

## 1. Introduction

Regular expressions are powerful, but they are hard to write and even harder to read. This project is a small web app that lets a user describe a text pattern in plain English. Google Gemini then returns a regular expression and a part-by-part explanation. The app does not stop there: it runs the generated pattern in Python against the user’s own sample strings, so the result can be checked instead of trusted blindly.

The product name in the interface is **RegexLab**. The working title of the assignment is **Regex Generator & Explainer**.

## 2. Problem and goal

Generative AI can produce a regex quickly, but models are often confidently wrong. A pattern that “looks right” may fail on real input, or it may be invalid Python regex syntax.

The goal of this project was to build a complete Generative AI application that:

- accepts user input
- calls a real Generative AI API
- shows a clear generated response
- explains the output
- validates input and handles errors without crashing
- verifies the AI output with meaningful test cases
- keeps the API key off GitHub

Those points match the assignment requirements and are the reason the app is split into an interface layer and an engine layer.

## 3. What the application does

The user works through three steps on one page:

1. **Describe the pattern** in plain English (for example, “Match a valid email address”).
2. **Add sample strings**, one per line, to test against.
3. **Read the AI result**: the generated regex, a plain-English breakdown of each piece, and live match / no-match results.

Extra functions added to make the workspace more useful:

- example chips (email, date, postal code, password) that fill both the description and starter test strings
- match mode: find the pattern inside text, or require a full-string match
- ignore-case toggle
- highlighted match text inside each test string
- “Suggest sample strings”, which asks Gemini for examples that should match and examples that should fail
- download of the generated pattern as a `.txt` file
- a short in-session history of recent patterns

## 4. How it works

The important design idea is: **generate with AI, verify with Python**.

```text
User description
        │
        ▼
   Gemini API  ──►  JSON { pattern, explanation }
        │
        ▼
 Python `re` module
        │
        ▼
 Match / no-match results (independent of the AI)
```

1. The UI collects a description and optional test strings.
2. `regex_logic.py` sends a strict prompt to Gemini asking for **JSON only**, in a fixed shape: a `pattern` string and an `explanation` list of `{part, meaning}` objects.
3. The engine strips markdown fences if the model wraps the JSON, then parses it.
4. The pattern is compiled with Python’s `re` module. If compilation fails, the user sees a clear error instead of a crash.
5. Each test string is checked with `re.search()` or `re.fullmatch()`, depending on the selected match mode. The highlighted span is taken from the match object.

Because the test step uses Python, a wrong or over-confident model answer still gets caught on screen.

## 5. Architecture and files

The team split the work so the interface and the engine could be built in parallel.

| File | Responsibility |
|------|----------------|
| `app.py` | Streamlit UI: layout, input, results, history, styling |
| `regex_logic.py` | Gemini calls, JSON parsing, sample-string suggestions, regex testing |
| `mock_logic.py` | Fake engine with the same function shapes, used to build the UI without an API key |
| `styles.css` | Dark RegexLab theme (lime accents, cards, test pills) |
| `requirements.txt` | `streamlit`, `google-genai`, `python-dotenv` |
| `.env` | Local `GEMINI_API_KEY` (never committed) |
| `.env.example` | Placeholder showing what `.env` must contain |
| `.gitignore` | Ignores `.env`, virtual environments, and Python cache files |

`app.py` imports the engine as `logic`. Switching between the real API and mock mode is one commented line:

```python
import regex_logic as logic
# import mock_logic as logic
```

## 6. Generative AI integration

**Provider:** Google Gemini, free tier, using the official `google-genai` Python SDK.

**Prompt design:** the prompt tells the model it is a regex expert, asks for Python `re` syntax, and demands a single JSON object with no markdown. That makes the reply machine-readable.

**Model choice:** the app tries several Flash models in order, starting with lighter models that usually have more free-tier capacity:

- `gemini-3.5-flash-lite`
- `gemini-3.1-flash-lite`
- `gemini-flash-lite-latest`
- `gemini-3.5-flash`
- `gemini-3.6-flash`

If a model returns a temporary overload or rate-limit error (503 / 429 / high demand), the engine waits briefly and tries the next model. The user sees a short message such as “The AI is busy right now,” not a raw JSON error dump.

Gemini is used twice:

- `generate_regex(description)` — pattern + explanation
- `suggest_samples(description, pattern)` — example strings that should match and should not match

## 7. User interface

The UI is a Streamlit app restyled to match a dark “RegexLab” layout:

- top bar with brand and Gemini status
- hero section explaining the product
- two-column workspace: description on the left, tests on the right
- full-width result panel underneath
- a four-step workflow section for the video walkthrough (Describe → Generate → Verify → Learn)

Input is validated before any API call. An empty description shows a warning and does not contact Gemini. API, JSON, and invalid-pattern failures are shown as friendly messages inside the result card.

## 8. Test cases

Because Gemini does not return the exact same pattern every time, success is judged by **behaviour**, not by matching a single expected regex string.

| # | Description | Should match | Should not match |
|---|-------------|--------------|------------------|
| 1 | an email address | `john@example.com` | `not-an-email` |
| 2 | a phone number like 123-456-7890 | `123-456-7890` | `1234567890` |
| 3 | a date like 31/12/2025 | `31/12/2025` | `2025-12-31` |

The example chips also load ready-made samples for email, `DD/MM/YYYY`, Canadian postal codes, and passwords, so a demo can start without typing.

## 9. Error handling

The engine never lets an exception crash the page. Typical cases:

| Situation | What the user sees |
|-----------|-------------------|
| Empty description | “Please enter a description first.” |
| Missing `.env` key | “API key not found…” |
| Model overloaded / 503 | “The AI is busy right now. Please try again in a moment.” |
| Reply is not JSON | “The AI's reply was not valid JSON…” |
| Pattern is invalid Python regex | “Invalid pattern: …” next to the test row |
| Network / other API failure | “Could not reach the AI service. Please try again.” |

## 10. Security

- The Gemini API key is read from a local `.env` file with `python-dotenv`.
- The key is never hard-coded in Python or in the browser.
- `.gitignore` excludes `.env`, so it is not pushed to GitHub.
- Only `.env.example` (a dummy value) is kept in the repository.

This follows the required pattern: **UI → Python backend → Gemini API**.

## 11. How to run

From the project folder:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Create `.env` with:

```text
GEMINI_API_KEY=your_api_key_here
```

Then:

```bash
streamlit run app.py
```

The app opens at `http://localhost:8501`.

## 12. Limitations and future work

- Free-tier Gemini models can still return 503 when demand is high. Fallbacks reduce this, but they cannot remove it completely.
- The model sometimes wraps JSON in markdown fences; the parser strips those, but a badly shaped reply still needs a retry.
- Match highlighting shows the first match only.
- History is kept in the current browser session only; it is not saved to a database.
- The app targets Python regex syntax, not every flavour (JavaScript, PCRE, and so on).

Useful next steps would be saved test suites, a second “explain this regex” mode, and more precise group highlighting.

## 13. Conclusion

RegexLab is a complete Generative AI project: a user describes a pattern, Gemini writes and explains a regular expression, and Python independently proves whether that pattern works. The interface, error handling, and test workflow were built so the app can be demonstrated without crashing, without exposing the API key, and without treating the model as the final authority.

That combination — **plain-English input, a real Gemini API call, structured output, and local verification** — is the core of the assignment.
