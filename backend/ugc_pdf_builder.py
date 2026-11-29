"""
Shared HTML + KaTeX -> Headless Chrome PDF Builder for UGC NET Question Booklets.
Generates clean, publication-grade NTA UGC NET Paper-II question papers with:
- Exact Exam Metadata Header (100 Questions / 200 Marks / 2 Hours / No Negative Marking)
- Properly aligned List-I / List-II Match-the-Following HTML tables
- Native KaTeX rendering for physics, chemistry, and mathematical LaTeX formulas
- Zero header/footer text leakage into questions
- Structured Answer Key table + Detailed Faculty Explanations at the end
"""
import html
import os
import re
import subprocess
import tempfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_KATEX_DIR = BASE_DIR.parent / "frontend" / "node_modules" / "katex" / "dist"


def _find_browser_executable() -> str:
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    raise FileNotFoundError("Neither Chrome nor Edge headless browser executable was found.")


def _format_inline_markup_to_html(text: str) -> str:
    """
    Safely renders KaTeX delimiters ($...$ / $$...$$) alongside **bold**, ***bold-italic***,
    *italic*, and `code` spans — including bold/italic wrappers that contain inline math.
    """
    if not text:
        return ""
    math_tokens: list[str] = []

    def _stash_math(match: re.Match) -> str:
        idx = len(math_tokens)
        math_tokens.append(html.escape(match.group(0)))
        return f"\uE000KMATH_{idx}\uE001"

    tokenized = re.sub(r"\$\$[\s\S]*?\$\$|\$[^\$]+?\$", _stash_math, text)
    esc = html.escape(tokenized)
    esc = re.sub(r"\*\*\*([^*\n]+?)\*\*\*", r"<strong><em>\1</em></strong>", esc)
    esc = re.sub(r"\*\*([^*\n]+?)\*\*", r"<strong>\1</strong>", esc)
    esc = re.sub(r"\*([^*\n]+?)\*", r"<em>\1</em>", esc)
    esc = re.sub(r"`([^`\n]+?)`", r"<code class='inline-code'>\1</code>", esc)
    esc = esc.replace("\n", "<br/>")

    for idx, math_html in enumerate(math_tokens):
        esc = esc.replace(f"\uE000KMATH_{idx}\uE001", math_html)
    return esc


def _render_stem_html(stem: str) -> str:
    """
    Detects structured Match List-I / List-II blocks inside a question stem and renders them
    as clean 2-column HTML tables; renders regular prose & Assertion/Reason with clean breaks.
    """
    lines = stem.split("\n")
    # Check if stem contains a pipe-delimited table block written by our formatter
    table_lines = [ln for ln in lines if " | " in ln]
    if len(table_lines) >= 3:
        before = []
        rows = []
        after = []
        in_table = False
        table_done = False
        for ln in lines:
            if " | " in ln and not table_done:
                in_table = True
                cols = [c.strip() for c in ln.split("|", 1)]
                rows.append(cols)
            else:
                if in_table:
                    table_done = True
                if not table_done:
                    before.append(ln)
                else:
                    after.append(ln)

        parts = []
        if before:
            parts.append(f"<div class='stem-prose'>{_format_inline_markup_to_html(chr(10).join(before))}</div>")

        table_html = ["<table class='match-table'>"]
        for idx, cols in enumerate(rows):
            left = _format_inline_markup_to_html(cols[0])
            right = _format_inline_markup_to_html(cols[1] if len(cols) > 1 else "")
            if idx == 0 and ("List" in cols[0] or "LIST" in cols[0]):
                table_html.append(f"<thead><tr><th>{left}</th><th>{right}</th></tr></thead><tbody>")
            else:
                if idx == 0:
                    table_html.append("<tbody>")
                table_html.append(f"<tr><td>{left}</td><td>{right}</td></tr>")
        table_html.append("</tbody></table>")
        parts.append("".join(table_html))

        if after:
            parts.append(f"<div class='stem-after'>{_format_inline_markup_to_html(chr(10).join(after))}</div>")
        return "".join(parts)

    return f"<div class='stem-prose'>{_format_inline_markup_to_html(stem)}</div>"


def balance_question_options(qnum: int, opts: list[str], correct_letter: str) -> tuple[list[str], str]:
    """
    Deterministically distributes option positions (A/B/C/D) across newly authored MCQs
    to mirror real NTA UGC NET answer-key distribution while preserving canonical
    Assertion-Reason choice ordering.
    """
    if len(opts) != 4:
        return opts, correct_letter
    joined = " ".join(opts).lower()
    if "both (a) and (r)" in joined or "all of the above" in joined or "none of the above" in joined:
        return opts, correct_letter

    letters = ["A", "B", "C", "D"]
    orig_idx = letters.index(correct_letter.upper()) if correct_letter.upper() in letters else 0
    target_pattern = [1, 2, 0, 3, 2, 1, 3, 0, 3, 1, 2, 0, 2, 3, 1, 0]
    target_idx = target_pattern[(qnum - 1) % len(target_pattern)]
    shift = (target_idx - orig_idx) % 4
    new_opts = [opts[(i - shift) % 4] for i in range(4)]
    return new_opts, letters[target_idx]


def generate_ugc_net_pdf(
    output_pdf_path: str,
    subject_name: str,
    subject_code: str,
    paper_subtitle: str,
    duration_label: str,
    questions: list[dict],
):
    """
    Generates an NTA UGC NET Paper-II standard PDF booklet with Answer Key & Explanations.
    Each item in `questions` must have:
      question_number, question_text, option_a, option_b, option_c, option_d, correct_answer, explanation
    """
    total_q = len(questions)
    max_marks = total_q * 2

    katex_css_uri = (FRONTEND_KATEX_DIR / "katex.min.css").as_uri()
    katex_js_uri = (FRONTEND_KATEX_DIR / "katex.min.js").as_uri()
    autorender_js_uri = (FRONTEND_KATEX_DIR / "contrib" / "auto-render.min.js").as_uri()

    question_cards = []
    answer_rows = []
    explanation_cards = []

    letter_to_num = {"A": "(1)", "B": "(2)", "C": "(3)", "D": "(4)"}

    for q in questions:
        qnum = q["question_number"]
        stem_html = _render_stem_html(q["question_text"])
        opts = [
            ("(1)", q["option_a"]),
            ("(2)", q["option_b"]),
            ("(3)", q["option_c"]),
            ("(4)", q["option_d"]),
        ]
        # Compact 2-col grid if all options are short, otherwise single column list
        max_opt_len = max(len(re.sub(r"\$[^\$]*\$", "XXXX", o[1])) for o in opts)
        grid_cls = "opts-grid" if max_opt_len <= 34 else "opts-stack"

        opts_html = "".join(
            f"<div class='opt-item'><span class='opt-num'>{lbl}</span> <span class='opt-text'>{_format_inline_markup_to_html(txt)}</span></div>"
            for lbl, txt in opts
        )

        question_cards.append(f"""
        <div class="q-block">
          <div class="q-header"><span class="q-num">Q{qnum}.</span></div>
          <div class="q-body">
            {stem_html}
            <div class="{grid_cls}">{opts_html}</div>
          </div>
        </div>
        """)

        ans_code = letter_to_num.get(str(q.get("correct_answer", "A")).upper(), "(1)")
        answer_rows.append((qnum, ans_code))

        exp_html = _format_inline_markup_to_html(q.get("explanation", ""))
        explanation_cards.append(f"""
        <div class="exp-block">
          <div class="exp-title">Q{qnum}. Correct Option: <span class="ans-pill">{ans_code}</span></div>
          <div class="exp-body">{exp_html}</div>
        </div>
        """)

    # Format Answer Key in compact 5-pair columns (20 rows x 5 columns = 100 answers)
    cols = 5
    rows_per_col = (len(answer_rows) + cols - 1) // cols
    key_table_rows = []
    for r in range(rows_per_col):
        cells = []
        for c in range(cols):
            idx = c * rows_per_col + r
            if idx < len(answer_rows):
                qn, ac = answer_rows[idx]
                cells.append(f"<td class='ak-q'>Q{qn}</td><td class='ak-a'>{ac}</td>")
            else:
                cells.append("<td></td><td></td>")
        key_table_rows.append("<tr>" + "".join(cells) + "</tr>")

    key_headers = "".join("<th>Q.No</th><th>Ans</th>" for _ in range(cols))

    full_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>UGC NET {html.escape(subject_name)} (Code {html.escape(subject_code)}) - {html.escape(paper_subtitle)}</title>
<link rel="stylesheet" href="{katex_css_uri}" />
<script src="{katex_js_uri}"></script>
<script src="{autorender_js_uri}"></script>
<style>
  @page {{
    size: A4;
    margin: 16mm 14mm 16mm 14mm;
  }}
  * {{
    box-sizing: border-box;
  }}
  body {{
    font-family: "Georgia", "Times New Roman", serif;
    font-size: 10.2pt;
    line-height: 1.45;
    color: #111827;
    margin: 0;
    padding: 0;
  }}
  .cover-banner {{
    border: 2px solid #0F4336;
    border-radius: 6px;
    padding: 14px 18px;
    margin-bottom: 14px;
    background: #FAF9F5;
  }}
  .cover-top {{
    display: flex;
    justify-content: space-between;
    font-family: Arial, sans-serif;
    font-size: 8.5pt;
    font-weight: 700;
    color: #0F4336;
    text-transform: uppercase;
    letter-spacing: 0.6px;
    border-bottom: 1px solid #D1D5DB;
    padding-bottom: 6px;
    margin-bottom: 8px;
  }}
  .cover-title {{
    text-align: center;
    font-size: 15pt;
    font-weight: 700;
    color: #0B192C;
    margin: 4px 0;
  }}
  .cover-sub {{
    text-align: center;
    font-family: Arial, sans-serif;
    font-size: 9.5pt;
    font-weight: 600;
    color: #4B5563;
    margin-bottom: 10px;
  }}
  .meta-bar {{
    display: flex;
    justify-content: space-between;
    font-family: Arial, sans-serif;
    font-size: 8.8pt;
    font-weight: 700;
    background: #0F4336;
    color: #FFFFFF;
    padding: 6px 12px;
    border-radius: 4px;
  }}
  .instructions {{
    border: 1px solid #CBD5E1;
    border-radius: 4px;
    padding: 9px 14px;
    margin-bottom: 14px;
    font-family: Arial, sans-serif;
    font-size: 8.6pt;
    background: #FFFFFF;
  }}
  .instructions h4 {{
    margin: 0 0 4px 0;
    font-size: 9pt;
    color: #0B192C;
    text-transform: uppercase;
    letter-spacing: 0.4px;
  }}
  .instructions ol {{
    margin: 0;
    padding-left: 16px;
  }}
  .q-block {{
    display: flex;
    gap: 8px;
    margin-bottom: 11px;
    padding-bottom: 8px;
    border-bottom: 1px dashed #E5E7EB;
    break-inside: avoid;
    page-break-inside: avoid;
  }}
  .q-num {{
    font-family: Arial, sans-serif;
    font-weight: 700;
    font-size: 9.8pt;
    color: #0B192C;
    min-width: 28px;
    display: inline-block;
  }}
  .q-body {{
    flex: 1;
  }}
  .stem-prose {{
    margin-bottom: 5px;
  }}
  .stem-after {{
    margin-top: 4px;
    margin-bottom: 5px;
    font-style: italic;
  }}
  .match-table {{
    width: 100%;
    border-collapse: collapse;
    margin: 6px 0 6px 0;
    font-size: 9.2pt;
  }}
  .match-table th, .match-table td {{
    border: 1px solid #CBD5E1;
    padding: 4px 8px;
    text-align: left;
    vertical-align: top;
    width: 50%;
  }}
  .match-table th {{
    background: #F1F5F9;
    font-family: Arial, sans-serif;
    font-weight: 700;
    font-size: 8.6pt;
    color: #0B192C;
  }}
  .opts-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 4px 14px;
    margin-top: 4px;
  }}
  .opts-stack {{
    display: flex;
    flex-direction: column;
    gap: 3px;
    margin-top: 4px;
  }}
  .opt-item {{
    display: flex;
    gap: 5px;
    align-items: baseline;
  }}
  .opt-num {{
    font-family: Arial, sans-serif;
    font-weight: 700;
    font-size: 9.2pt;
    color: #374151;
    flex-shrink: 0;
  }}
  .page-break {{
    page-break-before: always;
    break-before: page;
  }}
  .section-heading {{
    font-family: Arial, sans-serif;
    font-size: 12pt;
    font-weight: 700;
    color: #0F4336;
    border-bottom: 2px solid #0F4336;
    padding-bottom: 5px;
    margin: 0 0 12px 0;
    text-transform: uppercase;
  }}
  .ak-table {{
    width: 100%;
    border-collapse: collapse;
    font-family: Arial, sans-serif;
    font-size: 8.6pt;
    margin-bottom: 18px;
  }}
  .ak-table th, .ak-table td {{
    border: 1px solid #94A3B8;
    padding: 4px 6px;
    text-align: center;
  }}
  .ak-table th {{
    background: #0B192C;
    color: #FFFFFF;
  }}
  .ak-q {{
    font-weight: 700;
    background: #F8FAFC;
  }}
  .ak-a {{
    font-weight: 700;
    color: #0F4336;
  }}
  .exp-block {{
    margin-bottom: 9px;
    padding: 6px 10px;
    background: #F8FAFC;
    border-left: 3px solid #C5A059;
    border-radius: 3px;
    break-inside: avoid;
    page-break-inside: avoid;
  }}
  .exp-title {{
    font-family: Arial, sans-serif;
    font-size: 9.2pt;
    font-weight: 700;
    color: #0B192C;
    margin-bottom: 3px;
  }}
  .ans-pill {{
    color: #0F4336;
    font-weight: 800;
  }}
  .exp-body {{
    font-size: 9.2pt;
    color: #334155;
  }}
  .inline-code {{
    font-family: Arial, sans-serif;
    font-size: 0.9em;
    font-weight: 600;
    background: #E2E8F0;
    color: #0F172A;
    padding: 0 3px;
    border-radius: 3px;
  }}
  .katex {{
    font-size: 1.0em !important;
  }}
</style>
</head>
<body>
  <div class="cover-banner">
    <div class="cover-top">
      <span>NTA UGC NET / JRF · PAPER-II</span>
      <span>SUBJECT CODE: {html.escape(subject_code)}</span>
      <span>SIMS ACADEMIC PRESS</span>
    </div>
    <div class="cover-title">{html.escape(subject_name.upper())} — PAPER II</div>
    <div class="cover-sub">{html.escape(paper_subtitle)}</div>
    <div class="meta-bar">
      <span>Total Questions: {total_q}</span>
      <span>Maximum Marks: {max_marks}</span>
      <span>Time Allowed: {html.escape(duration_label)}</span>
      <span>Negative Marking: None</span>
    </div>
  </div>

  <div class="instructions">
    <h4>Instructions for Candidates (Standard NTA UGC NET Pattern)</h4>
    <ol>
      <li>This question paper contains <strong>{total_q} compulsory Multiple Choice Questions (MCQs)</strong> covering Units I through X of Subject Code {html.escape(subject_code)}.</li>
      <li>Each question carries <strong>2 marks</strong> (Maximum Marks: <strong>{max_marks}</strong>). There is <strong>NO negative marking</strong> for incorrect responses.</li>
      <li>Each question has four alternative responses marked (1), (2), (3), and (4). Select the single most appropriate alternative.</li>
      <li>Verified Official Answer Key &amp; Detailed Faculty Solutions are appended cleanly at the end of this paper.</li>
    </ol>
  </div>

  <div class="questions-container">
    {"".join(question_cards)}
  </div>

  <div class="page-break"></div>
  <h2 class="section-heading">Official Answer Key — {html.escape(subject_name)} ({html.escape(paper_subtitle)})</h2>
  <table class="ak-table">
    <thead><tr>{key_headers}</tr></thead>
    <tbody>{"".join(key_table_rows)}</tbody>
  </table>

  <h2 class="section-heading">Detailed Faculty Solutions &amp; Analytical Explanations</h2>
  <div class="explanations-container">
    {"".join(explanation_cards)}
  </div>

  <script>
    document.addEventListener("DOMContentLoaded", function() {{
      if (typeof renderMathInElement === "function") {{
        renderMathInElement(document.body, {{
          delimiters: [
            {{left: "$$", right: "$$", display: true}},
            {{left: "$", right: "$", display: false}}
          ],
          throwOnError: false
        }});
      }}
    }});
  </script>
</body>
</html>
"""

    browser_exe = _find_browser_executable()
    os.makedirs(os.path.dirname(os.path.abspath(output_pdf_path)), exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tmp:
        tmp.write(full_html)
        tmp_path = tmp.name

    try:
        html_uri = Path(tmp_path).as_uri()
        cmd = [
            browser_exe,
            "--headless",
            "--disable-gpu",
            "--no-sandbox",
            "--no-pdf-header-footer",
            "--virtual-time-budget=5000",
            f"--print-to-pdf={os.path.abspath(output_pdf_path)}",
            html_uri,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if not os.path.exists(output_pdf_path):
            raise RuntimeError(f"PDF generation failed: {res.stderr}")
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
