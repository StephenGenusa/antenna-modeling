#!/usr/bin/env python3
"""Mechanical fact-checks across the whole package.

`verify_tables.py` proves every NUMBER reproduces from first principles.
This proves the things around the numbers:

  1 QUOTES        every quoted passage appears verbatim in a cached source
  2 REFERENCES    every internal section reference resolves to a real heading
  3 AGREEMENT     every number in the deck and cheatsheets exists in the document
  4 PROVENANCE    every table carries a source or calculation note
  5 CONVENTIONS   banned constants and stale conventions do not reappear

Run:  python3 tools/factcheck.py [--verbose]
Exit code 0 if clean, 1 if anything fails. Intended for a pre-commit hook.
"""
import os, re, sys, glob, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC  = os.path.join(ROOT, "portable-vertical-reference.md")
GEN  = [os.path.join(ROOT, "build_deck.py")] + glob.glob(os.path.join(ROOT, "diagrams/gen/gen_sheet_*.py"))
INDEX = os.path.join(ROOT, "research", ".sourceindex.txt")
SRC_GLOBS = ["research/booktext/*.txt", "research/sources/*.txt"]

# Quotes from these live outside the indexable repo (the user's Calibre library,
# or a vendor page not saved locally). Not-found is expected, not a defect.
EXTERNAL = ("buddipole", "versatee", "rf.guru", "k9yc", "w0arr",
            "gabil's own", "moxon", "g6xn", "qrp quarterly")

VERBOSE = "--verbose" in sys.argv
FAILS, WARNS = [], []

def norm(t):
    """Aggressively normalise so OCR and typography differences do not cause
    false failures: unify quotes/dashes, collapse whitespace, drop case."""
    t = unicodedata.normalize("NFKD", t)
    for a, b in (("‘","'"),("’","'"),("“",'"'),("”",'"'),
                 ("–","-"),("—","-"),("−","-"),(" "," "),
                 ("…","..."),("λ","l"),("Ω","ohm")):
        t = t.replace(a, b)
    t = re.sub(r"[^\w\s.%/-]", " ", t)
    return re.sub(r"\s+", " ", t).lower().strip()

def load_sources():
    """Prefer the prebuilt index (PDF + HTML + txt). Rebuild it with
    tools/build_source_index.sh when sources are added."""
    if os.path.exists(INDEX):
        txt = open(INDEX, encoding="utf-8", errors="replace").read()
        return norm(txt), f"index ({os.path.getsize(INDEX)//(1024*1024)} MB)"
    blob, files = [], 0
    for g in SRC_GLOBS:
        for p in glob.glob(os.path.join(ROOT, g)):
            try:
                blob.append(norm(open(p, encoding="utf-8", errors="replace").read())); files += 1
            except Exception: pass
    return " ||| ".join(blob), f"{files} txt files"

# ---------------------------------------------------------------- 1 QUOTES
# The quotations the cache could not match before 2026-10-25 (the first words of each, as the check normalises them).
KNOWN_UNMATCHED = (
    "i can hear them fine but they can t hear me", "unless the receiving antenna is extremely inefficient",
    "fits but not limited to rg-174 rg-188", "operators who carry qrp equipment may elect to use rg-174",
    "the resonance of the combination of the antenna and the feed line", "all combinations will provide a 1 1 match",
    "breaking through the native oxide film", "dipole half-length for resonance for different values",
    "the precise whip length will likely vary", "if you re not sure whether a plating is several skin depths",
    "hf is externally noise limited so efficiency", "a closer look at vertical antennas with elevated ground systems",
    # tails first checked 2026-10-25, when the whole quotation (not only its first 14 words) began to be checked:
    "based on nec2 are available but these do not properly model",   # N6LF QEX 2012 Pt 1: only its first sentence is cached
    "of nearby conductors or even variations in the soil under the fan",   # the cached text carries footnote marker 12 here
)
def check_quotes(doc, sources):
    """Long quoted passages must appear in a cached source."""
    pats = [r'\*"([^"]{45,})"\*', r'>\s*\*"([^"]{45,})"\*', r'\*“([^”]{45,})”\*',
            r'"([A-Z][^"]{55,})"', r'“([A-Z][^”]{55,})”']
    seen, checked, missing, external = set(), 0, [], []
    for p in pats:
        for m in re.finditer(p, doc):
            q = m.group(1)
            if q[:40] in seen:
                continue
            seen.add(q[:40])
            # a quote may be elided with ... -- check the longest clean fragment
            frags = [f for f in re.split(r"\.\.\.|…|\[|\]", q) if len(f.strip()) > 40]
            if not frags:
                continue
            frag = norm(max(frags, key=len))
            # trim to a searchable core; OCR mangles line ends
            core = " ".join(frag.split()[:14])
            checked += 1
            # review 3.4 M7: the WHOLE fragment is checked, in overlapping 14-word windows, not its first 14 words only
            # (a corrupted word late in a long quotation passed before)
            w = frag.rstrip(" .").split()              # a closing full stop is the document's, not the source's
            wins = [" ".join(w[i:i + 14]) for i in range(0, max(1, len(w) - 13), 7)] + [" ".join(w[-14:])]
            bad = [x for x in wins if x not in sources]
            if bad and core in sources:
                core = bad[0]
            if bad:
                ctx = doc[max(0, m.start()-400):m.start()+400].lower()
                (external if any(e in ctx for e in EXTERNAL) else missing).append(core[:86])
    print(f"  1 QUOTES        {checked} long quotes checked against {SRC_N} cached files")
    if external:
        print(f"      {len(external)} from sources outside the repo index (expected)")
    # Review 3.4 M7: a quotation not found in the cache is a FAILURE unless it is one of the pre-existing misses recorded
    # below (each predates 2026-10-25 and sits in a source whose cached text has an OCR gap, a paraphrase or no copy).
    # A new misquotation therefore turns the gate red; a recorded miss that is now found is reported so it can be removed.
    known = [q for q in missing if any(q.startswith(k) for k in KNOWN_UNMATCHED)]
    new = [q for q in missing if q not in known]
    for q in known:
        WARNS.append(("quote not found in cache (recorded pre-existing miss)", q))
        print(f"      ? not found (recorded): …{q}…")
    for q in new:
        FAILS.append(("quotation not found verbatim in any cached source", q))
        print(f"      MISQUOTED OR UNSOURCED: …{q}…")
    stale = [k for k in KNOWN_UNMATCHED if not any(q.startswith(k) for q in missing)]
    for k in stale:
        WARNS.append(("recorded quote miss now found or gone; remove it from KNOWN_UNMATCHED", k))
    if not missing:
        print(f"      all {checked-len(external)} indexable quotes located verbatim")

# ---------------------------------------------------------------- 2 REFERENCES
SEC = r"\d+[a-z]?\.\d+[a-z]?|\d+[a-z]?"      # 3.1, 6.1a, and since 2026-10-25 a lettered top-level section: 3a, 3a.4
def ref_targets(doc):
    heads = set(re.findall(rf"^#{{2,4}}\s+({SEC})[.\s]", doc, re.M))
    heads |= set(re.findall(r"^#{2,3}\s+Appendix\s+([A-Z])", doc, re.M))
    body  = re.sub(r"verify_tables\.py[^)\n]*?§\d+", " ", doc)   # checker groups, not sections
    body  = re.sub(r"tools/\w+\.py\s*§\d+", " ", body)
    refs  = set(re.findall(rf"§({SEC})\b", body))
    return heads, refs

def check_refs(doc):
    # the extended pattern must still see a dangling lettered reference (proved on a synthetic document)
    _h, _r = ref_targets("## 3a. X\n### 3a.1 Y\nSee §3a.1 and §3a.12 and §3.2.\n## 3. Z\n### 3.2 W\n")
    if sorted(r for r in _r if r not in _h) != ["3a.12"]:
        FAILS.append(("reference check cannot fail", "a dangling §3a.12 in a synthetic document was not seen"))
    heads = set(re.findall(rf"^#{{2,4}}\s+({SEC})[.\s]", doc, re.M))
    heads |= set(re.findall(r"^#{2,3}\s+Appendix\s+([A-Z])", doc, re.M))
    body  = re.sub(r"verify_tables\.py[^)\n]*?§\d+", " ", doc)   # checker groups, not sections
    body  = re.sub(r"tools/\w+\.py\s*§\d+", " ", body)
    refs  = set(re.findall(rf"§({SEC})\b", body))
    # external-standard references that are not internal sections
    allow = {"2.3","2.10","2.1"} if "ARRL" in doc else set()
    bad = sorted(r for r in refs if r not in heads and r not in allow)
    print(f"  2 REFERENCES    {len(refs)} internal refs against {len(heads)} headings")
    if bad:
        for b in bad: FAILS.append(("dangling reference", f"§{b}"))
        print(f"      DANGLING: {', '.join('§'+b for b in bad)}")
    else:
        print("      all resolve")

# ---------------------------------------------------------------- 3 AGREEMENT
def check_agreement(doc):
    """Numbers shown to a reader in the deck or on a cheatsheet must also be in
    the document -- the document is the single source of truth."""
    docnums = set(re.findall(r"\d+(?:\.\d+)?", doc))
    total, orphan = 0, []
    for path in GEN:
        src = open(path, encoding="utf-8").read()
        # only strings a reader sees, not coordinates: take quoted display text
        src_nonotes = re.sub(r"notes\(s,.*?\)\n", " ", src, flags=re.S)
        src_nonotes = re.sub(r",\s*\d+\.\d+\s*(?=[,)])", ",", src_nonotes)   # font sizes
        cells  = re.findall(r'\["([^"]*)"[^\]]*\]', src_nonotes)
        quoted = [q for q in re.findall(r'"([^"]{3,})"', src_nonotes)
                  if re.search(r"[A-Za-z\u00b7\u2013\u2014]", q) and "=" not in q]
        shown = " ".join(cells + quoted)
        shown = re.sub(r"&#\d+;|\\u[0-9a-f]{4}", " ", shown)
        for n in set(re.findall(r"\d+\.\d+", shown)):      # decimals only: integers are too noisy
            if len(n) < 3: continue
            total += 1
            if n not in docnums:
                orphan.append((os.path.basename(path), n))
    print(f"  3 AGREEMENT     {total} decimal figures in deck/sheets checked against the document")
    if orphan:
        for f, n in orphan[:14]:
            WARNS.append(("figure not in document", f"{f}: {n}"))
            print(f"      ? {f}: {n}")
    else:
        print("      every figure traces to the document")

# ---------------------------------------------------------------- 4 PROVENANCE
def check_provenance(doc):
    """Every markdown table should have a source/calculation note within a few
    lines of it, or a provenance tag."""
    lines = doc.split("\n")
    MARK = re.compile(r"tools/|\[MATH\]|\[MEASURED\]|\[MODELLED\]|\[STANDARD\]|\[DERIVED\]|"
                      r"ARRL|N6LF|QEX|QST|RSGB|Sevick|Hallas|Maxwell|author calc|Author calc|"
                      r"KJ6ER|Buddipole|Fridman|Paul|datasheet|Shieldex|Chameleon|Wolf River|"
                      r"per the vendor|as listed|hookandloop|Gabil|EZNEC|Fig |Table |"
                      r"IARU|arithmetic|§\d|DXE|Hustler|Formufit|Everbilt|Wheeler|"
                      r"pure circuit theory|first principles|computed by|Clayton|Laport", re.I)
    tables, bare = 0, []
    i = 0
    while i < len(lines):
        if re.match(r"^\|[^|]+\|", lines[i]) and i+1 < len(lines) and re.match(r"^\|[\s:-]+\|", lines[i+1]):
            tables += 1
            j = i
            while j < len(lines) and lines[j].startswith("|"): j += 1
            window = "\n".join(lines[max(0,i-10):min(len(lines), j+10)])
            if not MARK.search(window):
                bare.append(i+1)
            i = j
        i += 1
    print(f"  4 PROVENANCE    {tables} tables checked for a nearby source note")
    if bare:
        for ln in bare:
            WARNS.append(("table without provenance", f"line {ln}"))
            print(f"      ? line {ln}: no source marker within 10 lines")
    else:
        print("      every table has provenance nearby")

# ---------------------------------------------------------------- 5 CONVENTIONS
# The convention ban originally scanned only the document and the deck/sheet
# generators. Retired wording that lived in the designer or the exporter was
# therefore unbannable -- which is how "publishes no R_ground..." survived in
# three files. These are scanned for retired conventions only.
# Second escape, same defect: README.md carried BOTH the retired 983.6 constant
# and the retired 14.47 MHz figure -- the latter inside the very sentence that
# boasts of having caught it -- because the list below is hand-enumerated and
# nobody added the README. Enumerating a third time would just move the hole,
# so root-level prose is now GLOBBED. Anything reader-facing added later is
# scanned by default rather than by remembering.
CONV_EXTRA = [os.path.join(ROOT, p) for p in (
    "designer/model.js", "designer/view.js", "designer/app.js",
    "tools/export_designer_data.py")]
CONV_EXTRA += [p for p in glob.glob(os.path.join(ROOT, "*.md")) if p != DOC]
# Third hole, found by the same sweep: the D12 caption PRINTED "983.6/f" on a
# chart the document introduces with "984/f" seven lines earlier. GEN globs only
# gen_sheet_*, so every gen_d*.py was unscanned. Conventions-only, because GEN
# also feeds the quote check at line 113 and these are not quote-bearing files.
CONV_EXTRA += glob.glob(os.path.join(ROOT, "diagrams/gen/gen_d*.py"))
CONV_EXTRA += glob.glob(os.path.join(ROOT, "diagrams/*.svg"))
CONV_EXTRA = [p for p in CONV_EXTRA if os.path.exists(p)]

BANNED = [
    (r"983\.6",       "free-space wavelength constant: use 984/f for distances, 246/f for elevated whip/radial lengths"),
    (r"\b13\.8\s*(MHz|megahertz)", "17 ft whip resonance over PERFECT ground (234/17); over this package's elevated radials it is ~14.4 MHz (NEC), 246/17 = 14.47"),
    (r"234 over f; expect|Take 234/f and expect|Set the whip to 234/f", "234/f whip advice: over elevated radials the whip lands at 246/f (doc §3.1)"),
    (r"helical inductance", "wrong rationale for the fold-back twist warning (source says capacitance)"),
    (r"marginal contact\b(?!s)", "deflating framing replaced by the stacked/power-ratio argument"),
    (r"publishes no R_ground|publishes none for a given radial",
     "false premise: N6LF QEX 2009 Pt 3 Table 1 gives measured feed-point Z per radial count "
     "and per height, from which R_ground IS derivable"),
]
# Retired by the radiator-contrast expansion (spec Q-C3, master §3a, 2026-10-19/25). Each pattern carries the variants
# it must catch, and check_conventions proves every one of them matches before it trusts the pattern (a string ban
# catches one phrasing: test the variants).
RETIRED_3A = [
    (r"(?i)(nearly|almost|essentially|virtually|practically|close\s+to)[\s-]+loss[\s-]*(less|free)",
     "the EFHW is not 'nearly lossless': its loss moves to the transformer and the soil under the wire (master §3a.4)",
     ["The EFHW is nearly lossless", "an almost-lossless half wave", "essentially lossless, with no ground system",
      "practically lossless", "nearly loss-free", "almost loss-less", "close to lossless"]),
    (r"(?i)no\s+external\s+(?:\w+[\s-]+){0,3}(?:source|figure|model|measurement)s?\s+(?:\w+\s+){0,3}(?:confirm|exist)"
     r"|no\s+external\s+real-soil\s+(?:figure|model|source)s?\s*(?:\.|$|exists?)|nothing\s+external\s+(?:\w+\s+){0,2}confirm",
     "false absence claim (#3): W8JI's VHF real-soil model and the sweep exist (spec Q-C3(c))",
     ["no external source confirms a real-soil figure", "No external real-soil figure exists",
      "no external HF source confirms it", "There is no external real-soil model.", "no external source has confirmed it",
      "nothing external confirms it"]),
    (r"(?i)net\s+(?:dB\s+)?loss\s+(?:over|on|with)\s+(?:a\s+)?(?:sparse|few|two|one|2|1)\s+(?:radial|counterpoise)"
     r"|can\s+be\s+a\s+net\s+loss|(?:loses|lose|losing)\s+net\s+(?:gain|dB)\s+(?:over|on|with)\s+(?:sparse|few)",
     "misapplied: W8JI's and N6LF's conditions do not give a 5/8 lambda net loss over sparse radials (spec Q-C3(c))",
     ["a net loss over sparse radials", "net dB loss on sparse radials", "net loss with few radials",
      "a net loss over two radials", "net loss over a sparse radial field", "It can be a net loss.",
      "loses net gain over sparse radials"]),
    (r"(?i)(?:choke[^.\n]{0,40}(?:against|vs\.?|versus|compared\s+(?:with|to))\s+(?:an\s+)?ideal(?!\s+transformer))"
     r"|(?:(?:20|17|15)[–-]10\s*m[^.\n]{0,60}(?:against|vs\.?|versus|compared\s+(?:with|to))\s+(?:an\s+)?ideal)",
     "the 20-10 m 'ideal choke' column is the coax shield's presence, not choke impedance (choke-fix review §H.1)",
     ["the K9YC choke against ideal costs 1.7 dB", "20–10 m: the choke vs ideal −0.1 to +1.7", "choke versus an ideal one",
      "the choke compared with ideal", "20-10 m: K9YC vs ideal"]),
    (r"(?i)recommend\w*\s+(?:a\s+|the\s+)?\d+(?:\.\d+)?\s*ft|\d+(?:\.\d+)?\s*ft\s+(?:of\s+)?(?:counterpoise\s+)?(?:that\s+)?"
     r"(?:the\s+section\s+|§3a\.\d\s+)?recommends|recommended\s+\d+(?:\.\d+)?\s*ft|choke's\s+job\s+is\s+done|"
     r"\d+(?:\.\d+)?\s*ft\s+does\s+the\s+job|\buse\s+(?:a\s+)?\d+(?:\.\d+)?\s*ft\b(?!\s+(?:feed|mast|riser|whip|of\s+coax))|"
     r"(?:right|correct|best|required|optimum)\s+length\s+is\s+\d|\d+(?:\.\d+)?\s*ft\s+(?:is|are)\s+(?:required|needed|right|best|correct)\b|"
     r"cut\s+the\s+counterpoise\s+to\s+\d|\d+(?:\.\d+)?\s*ft\s+counterpoise\s+is\s+(?:right|best|correct|required)",
     "only three counterpoise lengths were modelled (3.5, 7, 13 ft): write 'the best of the three lengths modelled', "
     "never a recommended or required length (lead, 2026-10-25; recurring mistake #1)",
     ["the 7 ft counterpoise the section recommends", "§3a.4 recommends 7 ft", "the recommended 7 ft counterpoise",
      "the lengths §3a.4 recommends 13 ft", "The length at which the choke's job is done is about 13 ft", "7 ft does the job instead",
      "we recommend a 13 ft wire", "use 7 ft on 15 and 10 m", "the right length is 7 ft", "13 ft is required on 40 m",
      "cut the counterpoise to 7 ft", "a 7 ft counterpoise is right for 10 m", "a 7 ft counterpoise is best for 15 m"]),
    # review 3.4 B2 remnant: the EFHW's near-field soil loss "untouched" by the return is not what GEN:qb0 prints
    (r"(?i)(?:no\s+)?counterpoise\s+(?:does\s+not|doesn't|cannot|can't|never)\s+touch|no\s+counterpoise\s+touches|"
     r"return\s+(?:barely|hardly|does\s+not|doesn't)\s+(?:changes?|touch(?:es)?|affects?)\s+(?:it|the\s+(?:near-field|soil))|"
     r"(?:untouched|unaffected|unchanged)\s+by\s+(?:the\s+|a\s+)?(?:counterpoise|return)",
     "GEN:qb0: on 20-10 m R1's soil share within 0.5 lambda is below R4's; state the per-band partition (review 3.4 B2)",
     ["a counterpoise does not touch it", "which no counterpoise touches", "the return barely changes it",
      "the return does not change the near-field loss", "untouched by the counterpoise", "a counterpoise cannot touch it"]),
    (r"(?i)\$\s*60\W{0,6}(?:and\s+)?12\s*(?:oz|ounces)\b",
     "unnamed EFHW kit, withdrawn: the station's EFHW is the 4010 at 38 oz and $135.92-$163.99 VENDOR (master §9.2)",
     ["roughly $60 and 12 oz", "about $60 and 12oz", "$60, 12 oz", "about $60 and 12 ounces"]),
]
# what the bans must NOT catch (legitimate sentences in the package), so a widened pattern cannot drift into noise
RETIRED_3A_CLEAN = ["the vendor's recommended set-up", "use a 5 ft feed", "of the three lengths modelled, 7 ft is the only one",
                    "the return moves the soil's share within 0.5 λ", "the 25 ft whip", "Use 13 turns of RG400", "the best of the three lengths modelled (3.5, 7, 13 ft)",
                    "No external HF real-soil measurement or model of 5/8 λ against λ/4 is held locally",
                    "through an ideal transformer and a lossless line", "with a lossless coil over a good elevated system",
                    "No external source quantifies that case", "a system whose losses are negligible"]
# Review 3.4 M6: the retired phrasings came from the levers files, so the bans (these, not the older conventions) scan them.
LEVERS = [p for p in glob.glob(os.path.join(ROOT, "docs/levers/*.md")) + [os.path.join(ROOT, "docs/antenna-efficiency-levers.md")]
          if os.path.exists(p)]
BANNED += [(p, w) for p, w, _ in RETIRED_3A]
def check_conventions(doc):
    print(f"  5 CONVENTIONS   {len(BANNED)} retired conventions checked")
    hits = 0
    for pat, why, examples in RETIRED_3A:          # the guard must be able to fail, on every variant it names
        for ex in examples:
            if not re.search(pat, ex):
                FAILS.append(("retired-phrase ban cannot fail", f"/{pat}/ misses its own variant {ex!r}"))
                print(f"      GUARD MISSES: /{pat}/ does not match {ex!r}")
        for ok in RETIRED_3A_CLEAN:
            if re.search(pat, ok):
                FAILS.append(("retired-phrase ban too wide", f"/{pat}/ matches the legitimate {ok!r}"))
    if not LEVERS:
        FAILS.append(("retired-phrase scope missing", "docs/levers/*.md not found: a missing input fails, it does not skip"))
    retired3a = {p for p, _, _ in RETIRED_3A}
    for pat, why in BANNED:
        for path in [DOC] + GEN + CONV_EXTRA + (LEVERS if pat in retired3a else []):
            txt = open(path, encoding="utf-8").read()
            live = "\n".join(l for l in txt.split("\n")
                             if not re.search(r"earlier edition|previously|was my gloss|"
                                              r"attributed the effect|CORRECTED|retired", l, re.I))
            if re.search(pat, live):
                hits += 1
                FAILS.append(("retired convention", f"{os.path.basename(path)}: {pat} -- {why}"))
                print(f"      RETIRED: {os.path.basename(path)} contains /{pat}/ -- {why}")
    if not hits:
        print("      none reappeared")

# ---------------------------------------------------------------- main
if __name__ == "__main__":
    doc = open(DOC, encoding="utf-8").read()
    sources, SRC_N = load_sources()
    print(f"\nFACT CHECK -- {os.path.basename(DOC)} and {len(GEN)} generators\n")
    check_quotes(doc, sources)
    check_refs(doc)
    check_agreement(doc)
    check_provenance(doc)
    check_conventions(doc)
    print()
    if FAILS:
        print(f"{len(FAILS)} FAILURE(S):")
        for k, v in FAILS: print(f"  {k}: {v}")
    if WARNS:
        print(f"{len(WARNS)} item(s) needing a human look "
              f"(OCR gaps and paraphrases land here legitimately)")
    if not FAILS and not WARNS:
        print("Clean.")
    sys.exit(1 if FAILS else 0)
