const description = document.getElementById("patternDescription");
const charCount = document.getElementById("charCount");
const generateButton = document.getElementById("generateButton");
const validationMessage = document.getElementById("validationMessage");
const emptyState = document.getElementById("emptyState");
const resultState = document.getElementById("resultState");
const regexValue = document.getElementById("regexValue");
const explanationList = document.getElementById("explanationList");
const copyButton = document.getElementById("copyButton");
const toast = document.getElementById("toast");
const addTestButton = document.getElementById("addTestButton");
const runTestsButton = document.getElementById("runTestsButton");
const testRows = document.getElementById("testRows");
const scoreRing = document.getElementById("scoreRing");
const scoreText = document.getElementById("scoreText");
const matchMode = document.getElementById("matchMode");
const themeButton = document.getElementById("themeButton");

let currentRegex = "";
let testCounter = 0;

description.addEventListener("input", () => {
  charCount.textContent = description.value.length;
  validationMessage.textContent = "";
});

document.querySelectorAll(".example-chip").forEach((button) => {
  button.addEventListener("click", () => {
    description.value = button.dataset.example;
    charCount.textContent = description.value.length;
    description.focus();
  });
});

themeButton.addEventListener("click", () => {
  document.body.classList.toggle("light");
  themeButton.textContent = document.body.classList.contains("light") ? "☾" : "☼";
});

function showToast(message) {
  toast.textContent = message;
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 1800);
}

function escapeHtml(str) {
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}

function renderExplanation(parts) {
  explanationList.innerHTML = parts.map(part => `
    <div class="explanation-item">
      <div class="token">${escapeHtml(part.token)}</div>
      <p>${escapeHtml(part.meaning)}</p>
    </div>
  `).join("");
}

const demoPatterns = [
  {
    test: text => /email/i.test(text),
    regex: "^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$",
    explanation: [
      { token: "^", meaning: "Starts matching at the beginning of the string." },
      { token: "[^\\s@]+", meaning: "Matches one or more characters that are not spaces or @." },
      { token: "@", meaning: "Requires the @ symbol." },
      { token: "[^\\s@]+", meaning: "Matches the email domain name." },
      { token: "\\.", meaning: "Requires a literal dot before the extension." },
      { token: "[^\\s@]+$", meaning: "Matches the extension and requires the string to end there." }
    ]
  },
  {
    test: text => /date|dd\/mm|dd-mm/i.test(text),
    regex: "^(0[1-9]|[12]\\d|3[01])\\/(0[1-9]|1[0-2])\\/\\d{4}$",
    explanation: [
      { token: "^", meaning: "Starts at the beginning of the string." },
      { token: "(0[1-9]|[12]\\d|3[01])", meaning: "Matches a day from 01 to 31." },
      { token: "\\/", meaning: "Matches the / separator." },
      { token: "(0[1-9]|1[0-2])", meaning: "Matches a month from 01 to 12." },
      { token: "\\d{4}", meaning: "Matches exactly four digits for the year." },
      { token: "$", meaning: "Requires the string to end after the year." }
    ]
  },
  {
    test: text => /postal|canadian/i.test(text),
    regex: "^[A-Za-z]\\d[A-Za-z][ -]?\\d[A-Za-z]\\d$",
    explanation: [
      { token: "^[A-Za-z]", meaning: "The code must begin with a letter." },
      { token: "\\d", meaning: "Then it requires a digit." },
      { token: "[A-Za-z]", meaning: "Then another letter." },
      { token: "[ -]?", meaning: "Allows an optional space or hyphen." },
      { token: "\\d[A-Za-z]\\d$", meaning: "Finishes with digit-letter-digit." }
    ]
  },
  {
    test: text => /password|uppercase|special/i.test(text),
    regex: "^(?=.*[A-Z])(?=.*\\d)(?=.*[^A-Za-z0-9]).{8,}$",
    explanation: [
      { token: "(?=.*[A-Z])", meaning: "Requires at least one uppercase letter." },
      { token: "(?=.*\\d)", meaning: "Requires at least one number." },
      { token: "(?=.*[^A-Za-z0-9])", meaning: "Requires at least one special character." },
      { token: ".{8,}", meaning: "Requires at least eight total characters." },
      { token: "^ ... $", meaning: "Checks the entire password from start to end." }
    ]
  }
];

function fallbackGenerate(userText) {
  const found = demoPatterns.find(item => item.test(userText));
  if (found) return found;

  return {
    regex: "^[A-Za-z0-9_-]+$",
    explanation: [
      { token: "^", meaning: "Starts matching at the beginning." },
      { token: "[A-Za-z0-9_-]+", meaning: "Matches one or more letters, numbers, underscores, or hyphens." },
      { token: "$", meaning: "Requires the match to continue until the end." }
    ]
  };
}

/*
  BACKEND CONNECTION
  ------------------
  For your final project, do NOT put the Gemini API key in this file.

  Recommended flow:
      frontend -> your backend -> Gemini API

  Your backend endpoint can return:
  {
    "regex": "^[...]$",
    "explanation": [
      {"token": "^", "meaning": "Starts at beginning"}
    ]
  }

  Then replace `useDemoMode = true` with false.
*/
const useDemoMode = true;
const API_ENDPOINT = "/api/generate-regex";

async function requestRegexFromBackend(userText) {
  const response = await fetch(API_ENDPOINT, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      description: userText,
      flavor: document.getElementById("regexFlavor").value,
      mode: matchMode.value
    })
  });

  if (!response.ok) {
    throw new Error("The AI service returned an error.");
  }

  return await response.json();
}

generateButton.addEventListener("click", async () => {
  const userText = description.value.trim();

  if (!userText) {
    validationMessage.textContent = "Please describe the pattern you want to match.";
    description.focus();
    return;
  }

  if (userText.length < 5) {
    validationMessage.textContent = "Please give a little more detail so the AI can understand the pattern.";
    description.focus();
    return;
  }

  generateButton.classList.add("loading");
  generateButton.querySelector("span:nth-child(2)").textContent = "Generating...";
  validationMessage.textContent = "";

  try {
    await new Promise(resolve => setTimeout(resolve, 700));

    const data = useDemoMode
      ? fallbackGenerate(userText)
      : await requestRegexFromBackend(userText);

    if (!data.regex || !Array.isArray(data.explanation)) {
      throw new Error("The AI response was missing required fields.");
    }

    currentRegex = data.regex;
    regexValue.textContent = currentRegex;
    renderExplanation(data.explanation);
    emptyState.classList.add("hidden");
    resultState.classList.remove("hidden");
    showToast("Regex generated");
  } catch (error) {
    validationMessage.textContent = error.message || "Something went wrong. Please try again.";
  } finally {
    generateButton.classList.remove("loading");
    generateButton.querySelector("span:nth-child(2)").textContent = "Generate Regex";
  }
});

copyButton.addEventListener("click", async () => {
  if (!currentRegex) return;

  try {
    await navigator.clipboard.writeText(currentRegex);
    showToast("Regex copied");
  } catch {
    showToast("Copy failed");
  }
});

function addTestRow(value = "", expected = "match") {
  testCounter += 1;
  const row = document.createElement("div");
  row.className = "test-row";
  row.dataset.id = testCounter;

  row.innerHTML = `
    <input class="test-input" type="text" value="${escapeHtml(value)}" placeholder="Enter a sample string..." />
    <select class="expect-select">
      <option value="match" ${expected === "match" ? "selected" : ""}>Should match</option>
      <option value="no-match" ${expected === "no-match" ? "selected" : ""}>Should not match</option>
    </select>
    <span class="result-pill">Not tested</span>
    <button class="remove-test" aria-label="Remove test">×</button>
  `;

  row.querySelector(".remove-test").addEventListener("click", () => {
    row.remove();
    updateScore(0, testRows.children.length);
  });

  testRows.appendChild(row);
}

addTestButton.addEventListener("click", () => addTestRow());

function buildRegExp() {
  if (!currentRegex) return null;

  let source = currentRegex;

  if (matchMode.value === "search") {
    source = source.replace(/^\^/, "").replace(/\$$/, "");
  }

  return new RegExp(source);
}

function updateScore(pass, total) {
  scoreRing.textContent = `${pass}/${total}`;

  if (!total) {
    scoreText.textContent = "No tests yet";
  } else if (pass === total) {
    scoreText.textContent = "All tests passed";
  } else {
    scoreText.textContent = `${pass} of ${total} tests passed`;
  }
}

runTestsButton.addEventListener("click", () => {
  if (!currentRegex) {
    validationMessage.textContent = "Generate a regex before running tests.";
    window.scrollTo({ top: document.querySelector(".workspace").offsetTop - 20, behavior: "smooth" });
    return;
  }

  const rows = [...testRows.querySelectorAll(".test-row")];

  if (!rows.length) {
    addTestRow();
    return;
  }

  let regex;
  try {
    regex = buildRegExp();
  } catch {
    showToast("The generated regex is invalid");
    return;
  }

  let passed = 0;

  rows.forEach(row => {
    const input = row.querySelector(".test-input").value;
    const expected = row.querySelector(".expect-select").value;
    const resultPill = row.querySelector(".result-pill");

    const didMatch = regex.test(input);
    const isCorrect = expected === "match" ? didMatch : !didMatch;

    resultPill.textContent = didMatch ? "Match" : "No match";
    resultPill.classList.remove("pass", "fail");
    resultPill.classList.add(isCorrect ? "pass" : "fail");

    if (isCorrect) passed += 1;
  });

  updateScore(passed, rows.length);
});

addTestRow("student@example.com", "match");
addTestRow("not-an-email", "no-match");
