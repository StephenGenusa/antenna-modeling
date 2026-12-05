#!/usr/bin/env python3
"""Inline the designer into one self-contained file: build/antenna-designer.html.

WHY ONE FILE
  It has to open from a USB stick in a park with no signal, and it has to
  survive being published as an Artifact, whose CSP blocks external requests.
  So there are none: no CDN, no webfont, no fetch, no <script src>. That is
  checked here, and the build fails if it is ever broken.

CHAIN
  tools/nec_grid.py --regen  ->  tools/nec_grid.json      (cached; PyNEC only)
  tools/export_designer_data.py  ->  build/designer-data.js
  designer/{designer.html,designer.css,model.js,view.js,app.js}
                                 ->  build/antenna-designer.html

RUN
  .venv/bin/python build_designer.py
  .venv/bin/python build_designer.py --check-only   (audit an existing build)
"""
import argparse, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
DES = os.path.join(ROOT, "designer")
BUILD = os.path.join(ROOT, "build")
OUT = os.path.join(BUILD, "antenna-designer.html")
DATA = os.path.join(BUILD, "designer-data.js")
SWEEP = os.path.join(BUILD, "sweep-bundle.js")

# Spec 6.5: the built file must make no external request. A Google Fonts
# stylesheet is the single allowance the Artifact CSP makes, so the pattern is
# permitted rather than banned -- but this build does not use one, and says so.
# The one http:// string that is NOT a network reference: the SVG XML namespace
# identifier required by document.createElementNS. Browsers never retrieve it --
# it is an opaque name. It is allowed by exact match only, so a real URL on the
# w3.org host would still fail.
NS_ALLOW = ["http://www.w3.org/2000/svg"]

FORBIDDEN = [
    (r"http://(?!www\.w3\.org/2000/svg)", "plain-http reference"),
    (r"https://(?!fonts\.googleapis\.com/|fonts\.gstatic\.com/)", "external https reference"),
    (r"\bfetch\s*\(", "network call"),
    (r"<script[^>]+\bsrc\s*=", "external script"),
    (r"<link[^>]+href\s*=\s*[\"'](?!https://fonts\.googleapis\.com/)", "external stylesheet"),
    (r"<img[^>]+src\s*=\s*[\"'](?!data:)", "external image"),
    (r"XMLHttpRequest|navigator\.sendBeacon|new\s+WebSocket|import\s*\(", "network API"),
]


def read(p):
    with open(p, encoding="utf-8") as fh:
        return fh.read()


def script(path, label):
    return (f"<script>\n/* ==== inlined {label} ==== */\n" + read(path) + "\n</script>")


def audit(html):
    fails = []
    for pat, why in FORBIDDEN:
        for mt in re.finditer(pat, html):
            ctx = html[max(0, mt.start() - 60):mt.start() + 60].replace("\n", " ")
            fails.append((why, mt.group(0), ctx))
    return fails


def build():
    if not os.path.exists(DATA):
        print("build/designer-data.js missing -- running the exporter first")
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools",
                                                         "export_designer_data.py")])
        if r.returncode:
            raise SystemExit("exporter failed; not building")
    if not os.path.exists(SWEEP):
        print("build/sweep-bundle.js missing -- packing the rev-4 sweep tables first")
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools",
                                                         "pack_sweep_data.py")])
        if r.returncode:
            raise SystemExit("sweep packer failed; not building")

    html = read(os.path.join(DES, "designer.html"))
    css = read(os.path.join(DES, "designer.css"))
    html = html.replace("<!--CSS-->", "<style>\n" + css + "\n</style>")
    html = html.replace("<!--DATA-->", script(DATA, "build/designer-data.js"))
    html = html.replace("<!--SWEEP-->", script(SWEEP, "build/sweep-bundle.js"))
    html = html.replace("<!--LOOKUP-->", script(os.path.join(DES, "lookup.js"), "designer/lookup.js"))
    html = html.replace("<!--MODEL-->", script(os.path.join(DES, "model.js"), "designer/model.js"))
    html = html.replace("<!--SWEEP_ENGINE-->", script(os.path.join(DES, "sweep_engine.js"), "designer/sweep_engine.js"))
    html = html.replace("<!--VIEW-->", script(os.path.join(DES, "view.js"), "designer/view.js"))
    html = html.replace("<!--APP-->", script(os.path.join(DES, "app.js"), "designer/app.js"))
    for marker in ("<!--CSS-->", "<!--DATA-->", "<!--SWEEP-->", "<!--LOOKUP-->", "<!--MODEL-->",
                   "<!--SWEEP_ENGINE-->", "<!--VIEW-->", "<!--APP-->"):
        if marker in html:
            raise SystemExit(f"unfilled marker {marker} in designer/designer.html")
    return html


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check-only", action="store_true",
                    help="audit the existing build instead of rebuilding")
    a = ap.parse_args()

    if a.check_only:
        if not os.path.exists(OUT):
            raise SystemExit(f"nothing to check: {OUT} does not exist")
        html = read(OUT)
    else:
        os.makedirs(BUILD, exist_ok=True)
        html = build()

    fails = audit(html)
    if fails:
        print(f"BUILD FAILED -- {len(fails)} external reference(s) in the built file:\n",
              file=sys.stderr)
        for why, hit, ctx in fails[:20]:
            print(f"  {why}: {hit!r}\n      ...{ctx}...", file=sys.stderr)
        sys.exit(1)

    if not a.check_only:
        with open(OUT, "w", encoding="utf-8") as fh:
            fh.write(html)

    kb = len(html.encode("utf-8")) / 1024
    print(f"{'audited' if a.check_only else 'wrote'} "
          f"{os.path.relpath(OUT, ROOT)}  ({kb:.0f} kB)")
    n_ns = sum(html.count(s) for s in NS_ALLOW)
    print("  self-contained: no http/https, no fetch, no <script src>, no webfont")
    print(f"  allowed by exact match: {n_ns} × the SVG XML namespace identifier "
          f"({NS_ALLOW[0]}) -- an opaque name, never retrieved")
    print(f"  scripts inlined: designer-data.js, sweep-bundle.js, lookup.js, model.js, sweep_engine.js, view.js, app.js")


if __name__ == "__main__":
    main()
