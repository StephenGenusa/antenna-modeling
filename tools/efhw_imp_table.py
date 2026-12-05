#!/usr/bin/env python3
"""D1 (docs/project-mandate.md): the EFHW feed impedance across the band and against wire length, for the designer's
SWR and trimming read-outs. From table imp of sweep/efhw_matrix.sqlite (sweep/efhw_imp.py), current producer code only.
Writes tools/efhw_imp_table.json (committed).

    .venv/bin/python tools/efhw_imp_table.py            # write
    .venv/bin/python tools/efhw_imp_table.py --check    # exit 1 if the file is not what the database gives

Per model, keyed by its matrix label (band, geometry, return, coax, soil, as in tools/efhw_table.json):
  [wire_ft, sweep R, sweep X, offset R, offset X]
  sweep    11 frequencies across the band (meta.sweep_f_mhz[band]), wire as modelled
  offset   wire length -2 ... +2 % (single-band wires -6 ... +6 %) at the model frequency, centre (0 %) included
           (meta.offset_pct["<band> multiband" | "<band> single-band"])
Raw NEC feed impedance at the transformer's antenna side, ohm, rounded to 1 ohm (the transformer's side is about
2,800 ohm); not AGT-corrected. A length the geometry could not place is null.
"""
import argparse, json, os, sqlite3, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "efhw_imp_table.json")
DB = os.path.join(ROOT, "sweep", "efhw_matrix.sqlite")


def r0(v):
    return None if v is None else int(round(v))


def extract():
    sys.path.insert(0, os.path.join(ROOT, "sweep"))
    import efhw_imp as I
    h = I.code_hash()
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    stale = con.execute("select count(*) from imp where code_hash != ?", (h,)).fetchone()[0]
    if stale:
        raise SystemExit(f"{stale} imp rows were not made by the current code (efhw_imp.code_hash): the table would be stale")
    models, freqs, pcts, bad = {}, {}, {}, 0
    for label, out, status in con.execute("select label, out_json, status from imp order by label"):
        if status != "ok":
            bad += 1
            continue
        band = label.split("|")[1].strip()
        pts = json.loads(out)["points"]
        sw = sorted((p for p in pts if p[0] == "sweep"), key=lambda p: p[1])
        w0 = [p for p in pts if p[0] == "centre"][0][2]
        of = sorted((p for p in pts if p[0] in ("offset", "centre")), key=lambda p: p[2])
        f = [round(p[1], 4) for p in sw]
        pc = [round(100 * (p[2] / w0 - 1), 1) for p in of]
        if freqs.setdefault(band, f) != f:
            raise SystemExit(f"{label}: sweep frequencies differ from the band's")
        fam = "single-band" if "single-band" in label else "multiband"
        if pcts.setdefault(f"{band} {fam}", pc) != pc:
            raise SystemExit(f"{label}: wire offsets differ from the family's")
        z = lambda p: p[3] if p[3] is not None else (None, None)
        models[label] = [w0, [r0(z(p)[0]) for p in sw], [r0(z(p)[1]) for p in sw], [r0(z(p)[0]) for p in of],
                         [r0(z(p)[1]) for p in of]]
    return {"meta": {"what": "EFHW feed impedance across the band and against wire length", "source": "sweep/efhw_matrix.sqlite imp",
                     "code_hash": h, "models": len(models), "not ok": bad, "sweep_f_mhz": freqs, "offset_pct": pcts,
                     "model": ["wire_ft", "sweep R", "sweep X", "offset R", "offset X"]},
            "models": models}


def dump(t):
    return json.dumps(t, separators=(",", ":"), sort_keys=True) + "\n"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--check", action="store_true"); a = ap.parse_args()
    s = dump(extract())
    if a.check:
        if not os.path.exists(OUT) or open(OUT).read() != s:
            raise SystemExit("tools/efhw_imp_table.json is not what the database gives: run tools/efhw_imp_table.py")
        print("tools/efhw_imp_table.json matches the database"); return
    open(OUT, "w").write(s)
    m = json.loads(s)["meta"]
    print(f"{m['models']} models, {len(s) / 1024:.0f} kB; not ok {m['not ok']}")


if __name__ == "__main__":
    main()
