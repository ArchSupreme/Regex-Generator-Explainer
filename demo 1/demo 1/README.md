# RegexLab Frontend

A creative frontend prototype for a Generative AI project that generates, explains, and tests regular expressions.

## Files

- `index.html` — page structure
- `styles.css` — responsive visual design
- `script.js` — interactions, demo regex generation, input validation, regex testing

## Run locally

You can open `index.html` directly in a browser.

For a better development setup, use VS Code + the Live Server extension.

## Current demo mode

The frontend currently uses built-in demo responses so the interface works without exposing any API key.

Inside `script.js`:

```js
const useDemoMode = true;
```

When your backend is ready, change it to:

```js
const useDemoMode = false;
```

The frontend will then send a POST request to:

```text
/api/generate-regex
```

Example request:

```json
{
  "description": "Match a valid email address",
  "flavor": "JavaScript",
  "mode": "full"
}
```

Expected response:

```json
{
  "regex": "^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$",
  "explanation": [
    {
      "token": "^",
      "meaning": "Starts matching at the beginning of the string."
    }
  ]
}
```

## Important security note

Do not place your Gemini API key inside `script.js` or commit it to GitHub.

Use:

Frontend -> Backend -> Gemini API

Store the Gemini key in a backend environment variable such as `.env`.

## Project requirements supported by this UI

- accepts user input
- basic input validation
- clear generated output
- regex explanation
- multiple meaningful test cases
- regex verification
- basic error handling
- responsive web interface
- clear project workflow for your video walkthrough
