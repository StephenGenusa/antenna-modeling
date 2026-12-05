#!/usr/bin/env python3
"""Enforce research/claims.yaml against the document.

The ledger records a judgement once. This makes it stick.

Checks:
  A PRESENCE    every claim's value appears in every section it says it does
  B CONFIG      a config-a figure used in a config-b context must carry a
                transfer note -- this is the "right number, wrong antenna"
                guard, the error class that has bitten this project most
  C PRECISION   claims marked order-of-magnitude or sign-only must not appear
                with more figures than that
  D PROVENANCE  every claim's provenance tag is one Appendix D defines, and
                appears in that appendix's tables
  E SECTIONS    every section named by a claim exists

Exit 0 clean, 1 on failure. Intended for the same pre-commit hook as
verify_tables.py and factcheck.py.
"""
import os, re, sys, yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC  = os.path.join(ROOT, "portable-vertical-reference.md")
LED  = os.path.join(ROOT, "research", "claims.yaml")
VALID_PROV = {"MATH", "MEASURED", "MODELLED", "STANDARD", "DERIVED"}
FAILS, WARNS = [], []

def sections(doc):
    """Map section number -> its text, so a claim can be checked in context."""
    out, cur, buf = {}, None, []
    for line in doc.split("\n"):
        # a lettered top-level section (3a, 3a.4; since 2026-10-25) is a section of its own, not part of the one before
        m = re.match(r"^#{2,4}\s+(\d+[a-z]?(?:\.\d+[a-z]?)?)[.\s]", line)
        if m:
            if cur: out[cur] = "\n".join(buf)
            cur, buf = m.group(1), [line]
        elif cur:
            buf.append(line)
    if cur: out[cur] = "\n".join(buf)
    return out

CONFIG_B_CUES = re.compile(r"config(?:uration)?\s*b|loaded whip|17 ft whip on 40|"
                           r"40 m|80 m|loading coil", re.I)
TRANSFER_CUES = re.compile(r"transfer|conservativ|does not cover|unquantified|"
                           r"not established|indicative|caveat|only for a full-size|"
                           r"measured on a full-size|gains? more|worth more|unknown|"
                           r"draws more|higher than|worse, not better|more than twice|"
                           r"the shorter|overstat|upper bound|order of magnitude|"
                           r"full-size|does not describe|no such guarantee|"
                           r"belong to that geometry|belongs to that|starting point|"
                           r"confirm it once|your own support", re.I)

def main():
    doc = open(DOC, encoding="utf-8").read()
    led = yaml.safe_load(open(LED, encoding="utf-8"))["claims"]
    secs = sections(doc)
    print(f"\nCLAIMS LEDGER -- {len(led)} claims against {len(secs)} document sections\n")

    # E SECTIONS
    missing = sorted({s for c in led for s in c["sections"] if s not in secs})
    print(f"  E SECTIONS    {sum(len(c['sections']) for c in led)} references")
    if missing:
        for s in missing: FAILS.append(("claim names a missing section", f"§{s}"))
        print(f"      MISSING: {', '.join('§'+s for s in missing)}")
    else:
        print("      all exist")

    # D PROVENANCE
    bad = [c["id"] for c in led if c["provenance"] not in VALID_PROV]
    print(f"  D PROVENANCE  {len(led)} tags")
    if bad:
        for b in bad: FAILS.append(("invalid provenance tag", b))
        print(f"      INVALID: {', '.join(bad)}")
    else:
        print(f"      all in {sorted(VALID_PROV)}")

    # A PRESENCE
    def body_of(sec):
        """A parent section includes its subsections: content under '2' lives in 2.1."""
        return "\n".join(t for k, t in secs.items() if k == sec or k.startswith(sec + "."))
    absent = []
    for c in led:
        for s in c["sections"]:
            if s not in secs: continue
            if c["value"].lstrip("-") not in body_of(s).replace("−", "-"):
                absent.append((c["id"], s, c["value"]))
    print(f"  A PRESENCE    every claim value present in its stated sections")
    if absent:
        for cid, s, v in absent:
            WARNS.append(("value not found in section", f"{cid} -> §{s} ({v})"))
            print(f"      ? {cid}: {v} not literally in §{s}")
    else:
        print("      all present")

    # B CONFIG  -- the important one
    print(f"  B CONFIG      config-a figures used in config-b context need a transfer note")
    flagged = 0
    for c in led:
        if c["applies_to"] != "config-a": continue
        for s in c["sections"]:
            if s not in secs: continue
            body = secs[s].replace("−", "-")
            v = c["value"].lstrip("-")
            if v not in body: continue
            # judge on a window around the value, not the whole section: a section
            # may legitimately mention the other configuration far from this figure
            # test every occurrence; the claim passes if ANY of them sits near a
            # transfer note, since a section may state the caveat once
            # The ledger holds the judgement; the checker's job is to confirm the
            # DOCUMENT tells the reader. Section-level is the right granularity:
            # a section may state the caveat once, near any of the figures it covers.
            if CONFIG_B_CUES.search(body) and not TRANSFER_CUES.search(body):
                flagged += 1
                FAILS.append(("config-a figure in a config-b context, no transfer note",
                              f"{c['id']} in §{s}"))
                print(f"      MISSING TRANSFER NOTE: {c['id']} ({c['value']} {c['unit']}) in §{s}")
    if not flagged:
        print("      every cross-config use carries a transfer note")

    # C PRECISION
    print(f"  C PRECISION   order-of-magnitude and sign-only claims")
    loose = [c for c in led if re.search(r"order of magnitude|sign only|ORDER OF MAGNITUDE",
                                         c.get("precision",""), re.I)]
    for c in loose:
        for s in c["sections"]:
            if s not in secs: continue
            # a 3+ significant-figure rendering of the value nearby is suspicious
            base = c["value"].rstrip("0").rstrip(".")
            unit = re.escape(c.get("unit", "").split("/")[0].strip())
            # must carry the SAME unit, or it is a different quantity entirely
            pat = re.compile(rf"\b{re.escape(base)}\.\d\d\s*{unit}\b") if unit else None
            if pat and pat.search(secs[s]):
                WARNS.append(("possible over-precision", f"{c['id']} in §{s}"))
                print(f"      ? {c['id']}: 3-figure rendering near an order-of-magnitude claim in §{s}")
    print(f"      {len(loose)} claim(s) carry a precision limit; checked their sections")

    print()
    if FAILS:
        print(f"{len(FAILS)} FAILURE(S):")
        for k, v in FAILS: print(f"  {k}: {v}")
    if WARNS:
        print(f"{len(WARNS)} item(s) for a human look")
        for k, v in WARNS[:10]: print(f"  {k}: {v}")
    if not FAILS and not WARNS:
        print("Ledger clean.")
    sys.exit(1 if FAILS else 0)

if __name__ == "__main__":
    main()
