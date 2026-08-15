"""
app.py  -  the Streamlit user interface.
Run it from the project folder with:   streamlit run app.py
"""

import html
from pathlib import Path

import streamlit as st

# The engine. While building the UI, comment the first line and use the
# second so you do not need an API key.

import regex_logic as logic
# import mock_logic as logic


EXAMPLES = {
    "Email address": "Match a valid email address",
    "DD/MM/YYYY": "Find dates in DD/MM/YYYY format",
    "Postal code": "Match Canadian postal codes",
    "Password": (
        "Match a password with at least 8 characters, one uppercase letter, "
        "one number, and one special character"
    ),
}

EXAMPLE_TESTS = {
    "Email address": "john@example.com\nstudent@kpu.ca\nnot-an-email",
    "DD/MM/YYYY": "15/08/2026\n2026-08-15\n32/13/2026",
    "Postal code": "V3W 1J8\nV3W1J8\n12345",
    "Password": "Abcdef1!\npassword\nShort1!",
}


def load_css():
    css = Path("styles.css").read_text(encoding="utf-8")
    st.html(f"<style>{css}</style>")


def apply_example(label):
    st.session_state.description = EXAMPLES[label]
    st.session_state.test_input = EXAMPLE_TESTS[label]


def restore_history(index):
    item = st.session_state.history[index]
    st.session_state.description = item["description"]
    st.session_state.result = {
        "success": True,
        "pattern": item["pattern"],
        "explanation": item["explanation"],
        "error": None,
    }


def highlight_text(text, span):
    if not span:
        return html.escape(text)
    start, end = span
    return (
        html.escape(text[:start])
        + '<mark class="hit">'
        + html.escape(text[start:end])
        + "</mark>"
        + html.escape(text[end:])
    )


def render_explanation(explanation):
    items = []
    for item in explanation or []:
        if isinstance(item, dict):
            part = html.escape(str(item.get("part") or item.get("token") or ""))
            meaning = html.escape(str(item.get("meaning") or ""))
        else:
            part = ""
            meaning = html.escape(str(item))
        items.append(
            f'<div class="explanation-item"><span class="token">{part}</span>'
            f"<div><p>{meaning}</p></div></div>"
        )
    return "\n".join(items)


# ---- Page setup ------------------------------------------------------
st.set_page_config(
    page_title="RegexLab — AI Regex Generator & Explainer",
    page_icon=":mag:",
    layout="wide",
)

load_css()

if "result" not in st.session_state:
    st.session_state.result = None
if "description" not in st.session_state:
    st.session_state.description = ""
if "test_input" not in st.session_state:
    st.session_state.test_input = ""
if "validation_message" not in st.session_state:
    st.session_state.validation_message = ""
if "sample_message" not in st.session_state:
    st.session_state.sample_message = ""
if "history" not in st.session_state:
    st.session_state.history = []
if "match_mode" not in st.session_state:
    st.session_state.match_mode = "Find inside text"
if "ignore_case" not in st.session_state:
    st.session_state.ignore_case = False

gemini_ready = getattr(logic, "client", None) is not None
status_label = "Gemini ready" if gemini_ready else "Add API key"
mode_value = "full" if st.session_state.match_mode == "Full string only" else "search"


# ---- Top bar + hero --------------------------------------------------
st.html(
    f"""
    <div class="topbar">
      <div class="brand">
        <div class="brand-icon">.*</div>
        <div>
          <div class="brand-name">RegexLab</div>
          <div class="brand-tag">AI Pattern Studio</div>
        </div>
      </div>
      <span class="status-pill"><span class="status-dot"></span> {status_label}</span>
    </div>
    <section class="hero">
      <div class="eyebrow">GENERATIVE AI • REGEX • TESTING</div>
      <h1>Describe the pattern.<br><span>We build the regex.</span></h1>
      <p class="hero-copy">
        Turn plain English into a working regular expression, understand every symbol,
        and test it instantly — all in one clean workspace.
      </p>
    </section>
    """
)

with st.container(key="example_chips"):
    chip_cols = st.columns([0.6, 1.3, 1.2, 1.2, 1.2, 2])
    with chip_cols[0]:
        st.html('<div class="try-label">Try:</div>')
    for col, label in zip(chip_cols[1:5], EXAMPLES):
        with col:
            st.button(label, on_click=apply_example, args=(label,), use_container_width=True)


# ---- Workspace: describe + test strings ------------------------------
left, right = st.columns(2, gap="medium")

with left:
    with st.container(key="input_panel"):
        st.html(
            """
            <div class="panel-head">
              <div>
                <span class="step">01</span>
                <h2>Describe your pattern</h2>
              </div>
              <span class="panel-meta">Plain English</span>
            </div>
            <label class="field-label">What should the regex match?</label>
            """
        )
        st.text_area(
            "What should the regex match?",
            key="description",
            max_chars=500,
            height=170,
            placeholder="Example: Match a username containing 3–16 letters, numbers, or underscores...",
            label_visibility="collapsed",
        )
        with st.container(key="generate_btn"):
            generate_clicked = st.button("✦  Generate Regex  →", type="primary", use_container_width=True)
        if st.session_state.validation_message:
            st.html(
                f'<p class="validation-message">{html.escape(st.session_state.validation_message)}</p>'
            )

with right:
    with st.container(key="tester_panel"):
        st.html(
            """
            <div class="panel-head">
              <div>
                <span class="step">02</span>
                <h2>Test the regex</h2>
              </div>
              <span class="panel-meta">Sample strings</span>
            </div>
            <label class="field-label">Add one test string per line</label>
            """
        )
        st.text_area(
            "Test strings (one per line)",
            key="test_input",
            height=140,
            placeholder="john@example.com\nnot-an-email\nhello@world.co",
            label_visibility="collapsed",
        )

        option_left, option_right = st.columns(2)
        with option_left:
            st.selectbox(
                "Match mode",
                ["Find inside text", "Full string only"],
                key="match_mode",
            )
        with option_right:
            st.toggle("Ignore case", key="ignore_case")

        with st.container(key="suggest_btn"):
            suggest_clicked = st.button("Suggest sample strings", use_container_width=True)
        if st.session_state.sample_message:
            st.html(
                f'<p class="validation-message">{html.escape(st.session_state.sample_message)}</p>'
            )

        result = st.session_state.result
        test_strings = [ln for ln in st.session_state.test_input.splitlines() if ln.strip()]
        mode_value = "full" if st.session_state.match_mode == "Full string only" else "search"

        if result and result.get("success") and test_strings:
            st.html(
                '<div class="test-table-head"><span>TEST STRING</span><span>RESULT</span></div>'
            )
            checks = logic.test_regex(
                result["pattern"],
                test_strings,
                mode=mode_value,
                ignore_case=st.session_state.ignore_case,
            )
            passed = 0
            rows = []
            for check in checks:
                shown = highlight_text(check["text"], check.get("span"))
                if check.get("error"):
                    pill = f'<span class="result-pill fail">{html.escape(check["error"])}</span>'
                elif check["matches"]:
                    passed += 1
                    pill = '<span class="result-pill pass">Match</span>'
                else:
                    pill = '<span class="result-pill fail">No match</span>'
                rows.append(
                    f'<div class="test-row"><span class="test-text">{shown}</span>{pill}</div>'
                )
            st.html("\n".join(rows))
            total = len(checks)
            score_label = "All tests passed" if passed == total else "Some strings did not match"
            st.html(
                f"""
                <div class="score-wrap">
                  <div class="score-ring">{passed}/{total}</div>
                  <div>
                    <strong>{score_label}</strong>
                    <span>Python verified these results with the generated pattern.</span>
                  </div>
                </div>
                """
            )
        else:
            st.html(
                """
                <div class="score-wrap">
                  <div class="score-ring">0/0</div>
                  <div>
                    <strong>No tests yet</strong>
                    <span>Add sample strings, then generate a regex to see match results.</span>
                  </div>
                </div>
                """
            )


# ---- Handle generate / sample suggestions ----------------------------
if generate_clicked:
    if not st.session_state.description.strip():
        st.session_state.validation_message = "Please enter a description first."
        st.session_state.result = None
        st.rerun()
    else:
        st.session_state.validation_message = ""
        with st.spinner("Asking the AI..."):
            generated = logic.generate_regex(st.session_state.description)
        st.session_state.result = generated
        if generated.get("success"):
            entry = {
                "description": st.session_state.description,
                "pattern": generated["pattern"],
                "explanation": generated.get("explanation") or [],
            }
            st.session_state.history = [entry] + [
                item
                for item in st.session_state.history
                if item["pattern"] != entry["pattern"]
            ]
            st.session_state.history = st.session_state.history[:5]
        st.rerun()

if suggest_clicked:
    current = st.session_state.result
    if not (current and current.get("success")):
        st.session_state.sample_message = "Generate a regex first, then suggest samples."
        st.rerun()
    else:
        st.session_state.sample_message = ""
        with st.spinner("Asking the AI for sample strings..."):
            suggestion = logic.suggest_samples(
                st.session_state.description,
                current["pattern"],
            )
        if suggestion["success"]:
            st.session_state.test_input = "\n".join(suggestion["lines"])
        else:
            st.session_state.sample_message = suggestion["error"]
        st.rerun()


# ---- AI result (below) -----------------------------------------------
st.html('<div class="tester-section-space"></div>')

with st.container(key="output_panel"):
    result = st.session_state.result
    badges = ""
    if result and result.get("success"):
        badges = """
          <div class="output-badges">
            <span class="mini-badge">Structured output</span>
            <span class="mini-badge success">Validated</span>
          </div>
        """
    st.html(
        f"""
        <div class="panel-head">
          <div>
            <span class="step">03</span>
            <h2>AI result</h2>
          </div>
          {badges}
        </div>
        """
    )

    if result is None:
        st.html(
            """
            <div class="empty-state">
              <div class="empty-code">
                <span>/</span><span class="pulse-token">...</span><span>/g</span>
              </div>
              <h3>Your regex will appear here</h3>
              <p>Enter a description and let Gemini translate your intent into a pattern.</p>
            </div>
            """
        )
    elif not result["success"]:
        st.html(
            f"""
            <div class="note-card error-card">
              <span class="note-icon">!</span>
              <p>{html.escape(result["error"])}</p>
            </div>
            """
        )
    else:
        pattern = html.escape(str(result["pattern"]))
        explanation_html = render_explanation(result.get("explanation"))
        st.html(
            f"""
            <div class="regex-card">
              <span class="tiny-label">GENERATED REGEX</span>
              <div class="regex-value">{pattern}</div>
              <div class="confidence-row">
                <span>AI output received</span>
                <span class="confidence-value">Ready to test</span>
              </div>
            </div>
            """
        )
        st.download_button(
            "Download regex",
            data=str(result["pattern"]),
            file_name="regex-pattern.txt",
            mime="text/plain",
            use_container_width=True,
        )
        st.html(
            f"""
            <div class="explanation-card">
              <div class="section-title-row">
                <h3>How it works</h3>
                <span class="mini-badge">Plain English</span>
              </div>
              <div class="explanation-list">{explanation_html}</div>
            </div>
            <div class="note-card">
              <span class="note-icon">i</span>
              <p>AI-generated patterns can have edge cases. Test your regex with realistic data before using it in production.</p>
            </div>
            """
        )

    if st.session_state.history:
        st.html('<div class="tiny-label">RECENT PATTERNS</div>')
        for index, item in enumerate(st.session_state.history):
            label = item["description"].strip().replace("\n", " ")
            if len(label) > 42:
                label = label[:42] + "…"
            st.button(
                label or item["pattern"],
                key=f"history_{index}",
                on_click=restore_history,
                args=(index,),
                use_container_width=True,
            )


# ---- How it works + footer -------------------------------------------
st.html(
    """
    <section class="flow-section">
      <div class="flow-copy">
        <div class="eyebrow">HOW THE PROJECT WORKS</div>
        <h2>A simple, focused Generative AI workflow.</h2>
        <p>
          The interface is designed around your assignment requirements: user input, Generative AI API,
          generated response, clear output, validation, error handling, and meaningful test cases.
        </p>
      </div>
      <div class="flow-grid">
        <div class="flow-card"><span>1</span><strong>Describe</strong><p>User explains the pattern in plain English.</p></div>
        <div class="flow-line"></div>
        <div class="flow-card"><span>2</span><strong>Generate</strong><p>Gemini returns regex + explanation.</p></div>
        <div class="flow-line"></div>
        <div class="flow-card"><span>3</span><strong>Verify</strong><p>App runs the regex against test strings.</p></div>
        <div class="flow-line"></div>
        <div class="flow-card"><span>4</span><strong>Learn</strong><p>User sees exactly what each section does.</p></div>
      </div>
    </section>
    <footer class="app-footer">
      <div class="footer-brand"><span class="brand-icon small">.*</span> RegexLab</div>
      <p>Built for a Generative AI API project</p>
    </footer>
    """
)
