#!/usr/bin/env python3
"""Page-aware phrase search over the local antenna library.

    tools/bookgrep.py --build                 extract every PDF in research/sources/books
                                              to research/booktext/pages/<book>.txt (form feed
                                              between pages, as pdftotext emits it)
    tools/bookgrep.py 'end-fed half' ...      case-insensitive regex search, one or more patterns
                                              (a hit must match ALL of them on one page)
    tools/bookgrep.py -b 'ARRL.*Volume 2' 'counterpoise'      restrict to books whose file
                                              name matches the regex
    tools/bookgrep.py -c 'phrase'             counts per book only
    tools/bookgrep.py --page 'ARRL.*Volume 1' 105             print one whole PDF page

Every hit is reported as:  book | pdf p.N | printed p.M? | line of context
PDF page is 1-based and exact (the count of form feeds before the hit plus one). The printed
page is a heuristic: a bare number on one of the first or last three lines of that page. Cite
both, and open the page with --page before quoting it. Books whose PDF has no text layer
show 0 pages after --build; they need OCR and are listed by --build.
"""
import argparse, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOKS = os.path.join(ROOT, "research", "sources", "books")
CACHE = os.path.join(ROOT, "research", "booktext", "pages")


def build():
    os.makedirs(CACHE, exist_ok=True)
    empty = []
    for name in sorted(os.listdir(BOOKS)):
        if not name.lower().endswith(".pdf"):
            continue
        src = os.path.join(BOOKS, name)
        dst = os.path.join(CACHE, name[:-4] + ".txt")
        if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src):
            continue
        subprocess.run(["pdftotext", "-q", src, dst], check=False)
        try:
            n = open(dst, encoding="utf-8", errors="replace").read()
        except FileNotFoundError:
            n = ""
        words = len(n.split())
        if words < 200:
            empty.append(name)
        print(f"{words:>9} words  {name}")
    if empty:
        print("\nNo usable text layer (need OCR):")
        for e in empty:
            print("  ", e)


def books(filter_re):
    if not os.path.isdir(CACHE):
        sys.exit("cache missing: run tools/bookgrep.py --build")
    out = []
    for name in sorted(os.listdir(CACHE)):
        if name.endswith(".txt") and (not filter_re or re.search(filter_re, name, re.I)):
            out.append(name)
    return out


def printed_page(page_text):
    """Heuristic only: a bare number, or a chapter-page token such as 2-14 or 11.24, on one
    of the first or last five non-empty lines. '?' when nothing qualifies."""
    lines = [l.strip() for l in page_text.strip().splitlines() if l.strip()]
    for l in lines[:5] + lines[-5:]:
        if re.fullmatch(r"\d{1,4}", l):
            return l
        m = re.fullmatch(r"(?:.*?\s)?(\d{1,2}[-.]\d{1,3})(?:\s.*)?", l)
        if m and len(l) < 60:
            return m.group(1)
        m = re.match(r"^(\d{1,4})\s+\S|\S.*\s(\d{1,4})$", l)
        if m and len(l) < 60 and not re.search(r"\d\s*(MHz|kHz|Ω|dB|ft|m|%)", l):
            return m.group(1) or m.group(2)
    return "?"


def search(patterns, filter_re, count_only, context):
    regs = [re.compile(p, re.I) for p in patterns]
    total = 0
    for name in books(filter_re):
        text = open(os.path.join(CACHE, name), encoding="utf-8", errors="replace").read()
        pages = text.split("\f")
        hits = []
        for i, pg in enumerate(pages, 1):
            if all(r.search(pg) for r in regs):
                hits.append((i, pg))
        if not hits:
            continue
        total += len(hits)
        title = name[:-4]
        if count_only:
            print(f"{len(hits):>5}  {title}")
            continue
        for i, pg in hits:
            pp = printed_page(pg)
            lines = pg.splitlines()
            for j, l in enumerate(lines):
                if regs[0].search(l):
                    lo, hi = max(0, j - context), min(len(lines), j + context + 1)
                    snippet = " ".join(s.strip() for s in lines[lo:hi])
                    print(f"{title} | pdf p.{i} | printed p.{pp} | {snippet[:400]}")
                    break
    print(f"\n{total} page hit(s)", file=sys.stderr)


def show_page(filter_re, n):
    names = books(filter_re)
    if len(names) != 1:
        sys.exit("book filter matched %d files: %s" % (len(names), names[:5]))
    text = open(os.path.join(CACHE, names[0]), encoding="utf-8", errors="replace").read()
    pages = text.split("\f")
    if not 1 <= n <= len(pages):
        sys.exit(f"{names[0]} has {len(pages)} pages")
    print(f"=== {names[0][:-4]} | pdf p.{n} | printed p.{printed_page(pages[n-1])} ===")
    print(pages[n - 1])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("patterns", nargs="*")
    ap.add_argument("--build", action="store_true")
    ap.add_argument("-b", "--book", help="regex on the book file name")
    ap.add_argument("-c", "--count", action="store_true")
    ap.add_argument("-C", "--context", type=int, default=1, help="lines of context either side")
    ap.add_argument("--page", nargs=2, metavar=("BOOK_RE", "N"))
    a = ap.parse_args()
    if a.build:
        build()
    elif a.page:
        show_page(a.page[0], int(a.page[1]))
    elif a.patterns:
        search(a.patterns, a.book, a.count, a.context)
    else:
        ap.print_help()
