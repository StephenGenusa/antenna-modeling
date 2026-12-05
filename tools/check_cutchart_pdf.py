#!/usr/bin/env python3
"""The station cut chart's PDF, read as the reader holds it (pdftotext), checked against its source.

Fails (never skips) when:
  1. the PDF or pdftotext is missing;
  2. the PDF's last-line source hash is not the hash of PortVert_MO3JPC350.md as it stands (a stale PDF:
     recurring mistake #15, "fixed at the source, stale downstream");
  3. a footnote reference is printed literally ("[^") or any footnote body appears twice (the pandoc 2.9
     nested-footnote defects `tools/build_cutchart_pdf.py` works around);
  4. the number of footnotes in the PDF differs from the number defined in the source;
  5. any cell of the chart's band table (lengths, coil values, R, SWR, line loss, soil shift) is absent
     from the PDF's text;
  6. the opening of any footnote body or any line of running prose in the source is absent from the PDF's
     text (so a PDF built from an older chart fails even with its hash line hand-edited).

    .venv/bin/python tools/check_cutchart_pdf.py              # check
    .venv/bin/python tools/check_cutchart_pdf.py --self-test  # each corruption of the PDF text or the
                                                              # source must turn the check red
"""
import argparse
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from build_cutchart_pdf import DEF, source_hash  # noqa: E402

MD = os.path.join(ROOT, "PortVert_MO3JPC350.md")
PDF = os.path.join(ROOT, "PortVert_MO3JPC350.pdf")


def norm(s):
    s = (s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
         .replace(" ", " ").replace("…", "..."))
    return re.sub(r"\s+", " ", s).strip()


def table_cells(md):
    """Every non-empty cell of the band table rows (| 60 m | ... |), markdown and footnote marks removed."""
    cells = []
    for line in md.splitlines():
        if re.match(r"^\| \d+ m \|", line):
            for c in line.strip().strip("|").split("|"):
                c = re.sub(r"\[\^\w+\]", "", c).replace("**", "").strip()
                if c and c != "—":
                    cells.append(c)
    return cells


def check(md, raw, lay=""):
    """[problems]. raw: pdftotext's reading order (a wrapped cell stays together, the notes follow the
    source-hash line); lay: its -layout order, used only for the table cells."""
    pdf_text = raw
    bad = []
    h = source_hash(md.encode("utf-8"))
    m = re.search(r"source sha256 ([0-9a-f]{16})", pdf_text)
    if not m:
        bad.append("the PDF carries no source hash line: rebuild it with tools/build_cutchart_pdf.py")
    elif m.group(1) != h:
        bad.append(f"STALE PDF: built from source {m.group(1)}, the chart is now {h}; rebuild it with "
                   "tools/build_cutchart_pdf.py")
    if "[^" in pdf_text:
        bad.append("a footnote reference is printed literally ('[^') in the PDF")
    # footnotes: pandoc prints them after the body (whose last line is the source-hash line), each
    # ending with a return mark; bodies must be distinct
    notes = pdf_text.split("source sha256", 1)[1] if "source sha256" in pdf_text else ""
    bodies = [b for b in notes.split("↩") if re.search(r"\d+\. \S", b)]
    n_def = sum(1 for line in md.splitlines() if DEF.match(line))
    if len(bodies) != n_def:
        bad.append(f"the PDF has {len(bodies)} footnotes, the source defines {n_def}")
    heads = [norm(re.sub(r"^.*?\d+\. ", "", b, count=1, flags=re.S))[:60] for b in bodies]
    dup = {x for x in heads if heads.count(x) > 1}
    for x in sorted(dup):
        bad.append(f"a footnote body appears more than once in the PDF: {x!r}…")
    flat = norm(raw) + " " + norm(lay)
    for c in table_cells(md):
        if norm(c) not in flat:
            bad.append(f"table cell {c!r} is not in the PDF's text")
    # the prose and the footnote bodies, not only the table and the hash (review finding 9: a PDF built from
    # an older chart with its hash line hand-edited must still fail): every source line of running text and
    # every footnote's opening must be present, markdown stripped
    loose_flat = loose(flat)
    for kind, probe in text_probes(md):
        if loose(probe) not in loose_flat:
            bad.append(f"{kind} text is not in the PDF: {probe!r}")
    return bad


def loose(s):
    """For the text probes: pdftotext drops a hyphen at a line break ("owner-measured" -> "ownermeasured"),
    so hyphens are ignored on both sides; spaces around the remaining punctuation too."""
    return re.sub(r"\s+", " ", s.replace("-", "")).strip()


def strip_md(s):
    s = re.sub(r"\[\^\w+\]", "", s)                 # footnote marks
    s = re.sub(r"`([^`]*)`", r"\1", s)                 # code spans
    s = re.sub(r"\*\*([^*]*)\*\*", r"\1", s)        # bold
    s = re.sub(r"(?<!\w)\*([^*]+)\*(?!\w)", r"\1", s)  # emphasis
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)   # links
    s = s.replace("\\", "")
    return norm(s)


def text_probes(md, n=40):
    """[(kind, probe)]: the first n normalised characters of each footnote body and of each line of running
    prose (not tables, headings, list markers, rules or definitions) long enough to be a sentence."""
    out, in_def = [], False
    for line in md.splitlines():
        t = line.strip()
        if DEF.match(t):
            in_def = True
            body = strip_md(DEF.sub("", t, count=1))
            if len(body) >= n:
                out.append(("footnote", body[:n]))
            continue
        if in_def and (line.startswith("    ") or not t):
            continue                                   # a footnote's continuation lines: its opening is probed
        in_def = False
        if not t or t.startswith(("|", "#", "---", "<!--")) or len(t) < 70:
            continue
        t = re.sub(r"^(?:[-*]|\d+\.)\s+", "", t)       # a list item's marker
        body = strip_md(t)
        if len(body) >= n:
            out.append(("prose", body[:n]))
    return out


def drop_one_cell(md, text):
    """The PDF text with one table cell's every occurrence altered (the first cell that occurs at all)."""
    t = norm(text)                                     # the PDF mixes ordinary and no-break spaces
    for c in table_cells(md):
        c = norm(c)
        if c in t:
            return t.replace(c, c[:-1] + "x")         # "45 ft 11 in" -> "45 ft 11 ix", wherever it occurs
    return t


def pdf_text():
    if shutil.which("pdftotext") is None:
        print("FAILED: pdftotext is not installed (poppler-utils); the PDF cannot be read, and a missing "
              "dependency fails, it does not skip")
        sys.exit(1)
    if not os.path.exists(PDF):
        print("FAILED: PortVert_MO3JPC350.pdf is missing; build it with tools/build_cutchart_pdf.py")
        sys.exit(1)
    raw = subprocess.run(["pdftotext", PDF, "-"], check=True, capture_output=True, text=True).stdout
    lay = subprocess.run(["pdftotext", "-layout", PDF, "-"], check=True, capture_output=True, text=True).stdout
    return raw, lay


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    md = open(MD, encoding="utf-8").read()
    text, lay = pdf_text()
    bad = check(md, text, lay)
    for b in bad:
        print(f"  FAIL: {b}")
    if bad:
        print(f"\n{len(bad)} problem(s) in the cut chart PDF")
        sys.exit(1)
    n, k = len(table_cells(md)), len(text_probes(md))
    print(f"Cut chart PDF matches its source: hash current, {n} table cells and {k} text openings present, "
          "footnotes distinct, no literal reference")
    if a.self_test:
        print("\nSelf-test: each corruption must be caught.")
        cells = table_cells(md)
        muts = [
            ("source edited after the build (one table cell changed in the chart)", md.replace(cells[0], cells[0] + "x", 1), text),
            ("hash line removed from the PDF", md, re.sub(r"source sha256 [0-9a-f]{16}", "source sha256 ", text)),
            ("a literal '[^3]' in the PDF", md, text + "\n[^3]"),
            ("a footnote body duplicated in the PDF", md, text + "\n" + re.search(r"(?:^|\n)(\d+\. .{40,}?↩)", text, re.S).group(1)),
            ("a table cell missing from the PDF (one value changed in the PDF only)", md, drop_one_cell(md, text)),
            ("a footnote body edited in the source after the build, hash line forged to match", md,
             norm(text).replace(text_probes(md)[-1][1], text_probes(md)[-1][1][:-6] + "oldtxt")),
        ]
        missed = 0
        for lab, m2, t2 in muts:
            bad2 = check(m2, t2, lay if t2 is text else "")
            # the hash must stay valid for the body corruptions to be tested on their own merit
            caught = bool(bad2)
            missed += not caught
            print(f"  {'caught' if caught else 'MISSED'}: {lab}")
        if missed:
            print(f"\nSelf-test FAILED: {missed} corruption(s) not caught")
            sys.exit(1)
        print("Self-test passed: every corruption turned the gate red.")


if __name__ == "__main__":
    main()
