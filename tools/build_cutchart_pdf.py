#!/usr/bin/env python3
"""Build PortVert_MO3JPC350.pdf from PortVert_MO3JPC350.md (pandoc to HTML, headless Chromium to PDF).

Why a script and not the two-line recipe the README used to carry (plan item 1.7):
  * pandoc 2.9 does not parse a footnote reference inside another footnote's body (it printed "[^9]"
    literally), and it emits a separate, identical note for every reference to the same label (the
    old PDF had 13 notes for 9 definitions). Preprocessing here: a nested `[^label]` becomes "(note N)",
    N being the number pandoc gives that note (the order of first reference in the main text), and a
    repeated reference becomes a superscript link to the note its first reference created. The
    Markdown source is left as it is (both are valid Markdown).
  * The PDF carries the source's SHA-256 on its last line, so `tools/check_cutchart_pdf.py` can fail
    the gate when the chart is edited and the PDF is not rebuilt (recurring mistake #15).

Run with an interpreter that can import playwright (pyenv's python3 here, not .venv):

    python3 tools/build_cutchart_pdf.py
"""
import hashlib
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MD = os.path.join(ROOT, "PortVert_MO3JPC350.md")
PDF = os.path.join(ROOT, "PortVert_MO3JPC350.pdf")
TITLE = "Portable vertical — cut and setup chart"
REF = re.compile(r"\[\^(\w+)\]")
DEF = re.compile(r"^\[\^(\w+)\]:")


def source_hash(text_bytes):
    return hashlib.sha256(text_bytes).hexdigest()[:16]


def preprocess(md):
    """Nested footnote references replaced by '(note N)'; the source hash appended."""
    lines = md.split("\n")
    # footnote definition blocks: a '[^x]:' line and its indented or blank continuation lines
    in_def, body_idx, main_idx = False, [], []
    for i, line in enumerate(lines):
        if DEF.match(line):
            in_def = True
            body_idx.append(i)
        elif in_def and (line.startswith("    ") or line.startswith("\t") or line.strip() == ""):
            body_idx.append(i)
        else:
            in_def = False
            main_idx.append(i)
    order, number = [], {}
    for i in main_idx:
        for lab in REF.findall(lines[i]):
            if lab not in number:
                number[lab] = len(order) + 1
                order.append(lab)
    # pandoc 2.9 emits a new note for EVERY reference to a label (fn7/fn9/fn12 of the old PDF were one
    # footnote referenced three times), so a repeated reference becomes a plain superscript link to the
    # note its first reference created
    seen, repeated = set(), 0

    def main_sub(m):
        nonlocal repeated
        lab = m.group(1)
        if lab in seen:
            repeated += 1
            return f'<sup><a href="#fn{number[lab]}">{number[lab]}</a></sup>'
        seen.add(lab)
        return m.group(0)
    for i in main_idx:
        lines[i] = REF.sub(main_sub, lines[i])
    nested = 0
    for i in body_idx:
        line = lines[i]
        head = DEF.match(line)
        start = head.end() if head else 0

        def sub(m):
            nonlocal nested
            lab = m.group(1)
            if lab not in number:
                sys.exit(f"footnote [^{lab}] is referenced only inside another footnote; pandoc would drop it")
            nested += 1
            # already inside parentheses, "([^1]: ...)": no second pair
            return f"note {number[lab]}" if m.string[max(0, m.start() - 1):m.start()] == "(" else f"(note {number[lab]})"
        lines[i] = line[:start] + REF.sub(sub, line[start:])
    out = "\n".join(lines).rstrip("\n")
    out += (f"\n\n---\n\n*Built from `PortVert_MO3JPC350.md`, source sha256 {source_hash(md.encode('utf-8'))}, "
            f"by `tools/build_cutchart_pdf.py`.*\n")
    return out, nested + repeated, len(order)


def main():
    md = open(MD, encoding="utf-8").read()
    text, nested, n_notes = preprocess(md)
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, "cutchart.md")
        html = os.path.join(d, "cutchart.html")
        open(src, "w", encoding="utf-8").write(text)
        css = os.path.join(d, "head.html")
        # the band table has eleven columns: keep each cell on one line so a length such as
        # "16 ft 11 in" is not wrapped (the old PDF broke it across two lines)
        open(css, "w").write("<style>table{font-size:88%;border-collapse:collapse}td,th{white-space:nowrap;"
                             "padding:2px 5px;border-bottom:1px solid #ccc}</style>\n")
        # pagetitle, not title: the chart carries its own H1, and a title block printed it twice
        subprocess.run(["pandoc", src, "-s", "-H", css, "--metadata", f"pagetitle={TITLE}", "-o", html], check=True)
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            sys.exit("playwright is not importable by this interpreter; run with pyenv's python3")
        with sync_playwright() as p:
            b = p.chromium.launch()
            g = b.new_page()
            g.goto("file://" + html)
            g.pdf(path=PDF, format="Letter", print_background=True,
                  margin={"top": "0.6in", "bottom": "0.6in", "left": "0.6in", "right": "0.6in"})
            b.close()
    print(f"wrote {os.path.relpath(PDF, ROOT)}: {n_notes} footnotes, {nested} nested or repeated reference(s) rewritten, "
          f"source sha256 {source_hash(md.encode('utf-8'))}")


if __name__ == "__main__":
    main()
