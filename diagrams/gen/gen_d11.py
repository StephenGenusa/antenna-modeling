#!/usr/bin/env python3
"""D11 - what coil Q actually buys you, and why it depends on the ground.

Worked case: base-loaded 17 ft whip on 40 m. R_rad = 5.8 ohms (ARRL Vol 3 formula),
loading reactance +j400, so R_coil = 400/Q. Efficiency = R_rad/(R_rad+R_coil+R_gnd).
Curve is computed; the two cited findings are annotations, not plotted data.
"""
import math, os
PAPER="#fbfaf7"; INK="#1c1c1a"; INK_MID="#55534e"; INK_SOFT="#8a8781"
RULE="#d5d2cb"; ACCENT="#b0442a"; COOL="#2f5d78"; WARN="#9a6b1e"; GOOD="#4a6b3c"
FONT="DejaVu Sans, Liberation Sans, sans-serif"

R_RAD=5.8; X_L=400.0
def rc(Q): return X_L/Q
def eff_db(Q,rg): return 10*math.log10(R_RAD/(R_RAD+rc(Q)+rg))
def gain_db(rg): return eff_db(300,rg)-eff_db(100,rg)

W,H=1400,900
o=[];a=o.append
a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">')
a(f'<rect width="{W}" height="{H}" fill="{PAPER}"/>')
a(f'<g font-family="{FONT}">')
a(f'<text x="60" y="56" font-size="30" font-weight="700" fill="{INK}">What a better loading coil actually buys you</text>')
a(f'<text x="60" y="86" font-size="17" fill="{INK_MID}">Base-loaded 17 ft whip on 40 m: R<tspan baseline-shift="sub" font-size="12">rad</tspan> = 5.8 &#937;, loading +j400 &#937;, so a coil of quality Q adds 400/Q &#937; of loss in series.</text>')

# ---------------- left: where the ohms go ----------------
BX,BY=90,600; BW=76; GAP=34; SCALE=9.5
groups=[(0,"perfect ground"),(10,"good radial field"),(25,"a few radials on dry dirt")]
a(f'<text x="{BX}" y="150" font-size="19" font-weight="700" fill="{INK}">Where the ohms go</text>')
a(f'<text x="{BX}" y="174" font-size="14" fill="{INK_SOFT}">bar height = total series resistance; only the dark part radiates</text>')
x=BX
for rg,label in groups:
    gx=x
    for Q in (100,300):
        segs=[(R_RAD,ACCENT,"Rrad"),(rc(Q),WARN,"coil"),(rg,INK_SOFT,"ground")]
        yb=BY
        for val,col,nm in segs:
            if val<=0: continue
            h=val*SCALE
            a(f'<rect x="{x}" y="{yb-h:.1f}" width="{BW}" height="{h:.1f}" fill="{col}" fill-opacity="0.85" stroke="{PAPER}" stroke-width="1.5"/>')
            if h>22:
                a(f'<text x="{x+BW/2}" y="{yb-h/2+5:.1f}" font-size="13" fill="{PAPER}" text-anchor="middle" font-weight="700">{val:.1f}</text>')
            yb-=h
        a(f'<text x="{x+BW/2}" y="{BY+22}" font-size="14" font-weight="700" fill="{INK}" text-anchor="middle">Q={Q}</text>')
        a(f'<text x="{x+BW/2}" y="{yb-12:.1f}" font-size="15" font-weight="700" fill="{INK}" text-anchor="middle">{eff_db(Q,rg):.1f} dB</text>')
        x+=BW+6
    a(f'<text x="{gx+BW+3}" y="{BY+46}" font-size="14" fill="{INK_MID}" text-anchor="middle">{label}</text>')
    a(f'<text x="{gx+BW+3}" y="{BY+66}" font-size="14" font-weight="700" fill="{ACCENT}" text-anchor="middle">Q pays {gain_db(rg):.2f} dB</text>')
    x+=GAP
a(f'<line x1="{BX-14}" y1="{BY}" x2="{x-GAP+10}" y2="{BY}" stroke="{INK}" stroke-width="1.5"/>')
for i,(col,nm) in enumerate(((ACCENT,"radiation resistance &#8212; the only useful ohms"),(WARN,"coil loss = 400/Q"),(INK_SOFT,"ground loss"))):
    a(f'<rect x="{BX}" y="{BY+86+i*24}" width="18" height="14" fill="{col}" fill-opacity="0.85"/>')
    a(f'<text x="{BX+26}" y="{BY+98+i*24}" font-size="14" fill="{INK_MID}">{nm}</text>')

# ---------------- right: gain vs ground loss ----------------
PX0,PX1,PY0,PY1=800,1310,220,560
def px(rg): return PX0+(rg/26.0)*(PX1-PX0)
def py(g):  return PY1-(g/1.6)*(PY1-PY0)
a(f'<text x="{PX0}" y="150" font-size="19" font-weight="700" fill="{INK}">What tripling Q (100 &#8594; 300) is worth</text>')
a(f'<text x="{PX0}" y="174" font-size="14" fill="{INK_SOFT}">the worse your ground, the less a good coil can do for you</text>')
for g in (0,0.5,1.0,1.5):
    y=py(g)
    a(f'<line x1="{PX0}" y1="{y:.1f}" x2="{PX1}" y2="{y:.1f}" stroke="{RULE}" stroke-width="1"/>')
    a(f'<text x="{PX0-12}" y="{y+5:.1f}" font-size="14" fill="{INK_SOFT}" text-anchor="end">{g:.1f}</text>')
for rg in (0,5,10,15,20,25):
    a(f'<text x="{px(rg):.1f}" y="{PY1+26}" font-size="14" fill="{INK_SOFT}" text-anchor="middle">{rg}</text>')
a(f'<text x="{(PX0+PX1)/2:.0f}" y="{PY1+52}" font-size="15" fill="{INK_MID}" text-anchor="middle">ground loss resistance (&#937;)</text>')
a(f'<text x="{PX0-56}" y="{(PY0+PY1)/2:.0f}" font-size="15" fill="{INK_MID}" text-anchor="middle" transform="rotate(-90 {PX0-56} {(PY0+PY1)/2:.0f})">dB gained</text>')
pts=[(px(r/2.0),py(gain_db(r/2.0))) for r in range(0,53)]
a('<path d="'+" ".join(f"{'M' if i==0 else 'L'}{X:.1f},{Y:.1f}" for i,(X,Y) in enumerate(pts))+f'" fill="none" stroke="{ACCENT}" stroke-width="3.5"/>')
for rg in (0,10,25):
    a(f'<circle cx="{px(rg):.1f}" cy="{py(gain_db(rg)):.1f}" r="6" fill="{ACCENT}"/>')
    a(f'<text x="{px(rg)+10:.1f}" y="{py(gain_db(rg))-10:.1f}" font-size="14" font-weight="700" fill="{ACCENT}">{gain_db(rg):.2f} dB</text>')

# ---------------- the two cited findings ----------------
CY=690
a(f'<rect x="{PX0-10}" y="{CY-30}" width="520" height="130" fill="none" stroke="{COOL}" stroke-width="2"/>')
a(f'<text x="{PX0+6}" y="{CY}" font-size="16" font-weight="700" fill="{COOL}">Two published findings that point the same way</text>')
for i,l in enumerate(["W8JI: doubling coil Q gains 2.8 dB over perfect ground,",
                      "but only 0.8 dB over poor ground.",
                      "Raising the coil runs the other way — on this whip ~0.1 dB",
                      "over perfect ground, ~1 dB over poor (NEC). Both roads end at the radials."]):
    a(f'<text x="{PX0+6}" y="{CY+24+i*20}" font-size="14" fill="{INK_MID}">{l}</text>')

a(f'<rect x="60" y="{H-118}" width="700" height="72" fill="{ACCENT}" fill-opacity="0.07" stroke="{ACCENT}" stroke-width="2"/>')
a(f'<text x="78" y="{H-90}" font-size="17" font-weight="700" fill="{ACCENT}">Fix the ground first, then buy the better coil.</text>')
a(f'<text x="78" y="{H-66}" font-size="15" fill="{INK_MID}">A high-Q coil over a bad ground system is money spent on the wrong 0.3 dB.</text>')
a(f'<text x="60" y="{H-18}" font-size="13" fill="{INK_SOFT}">Curve is author calculation from the worked example. The two boxed findings are cited, not computed &#8212; see the reference document.</text>')
a('</g></svg>')
open(os.path.join(os.path.dirname(__file__),"..","D11-coil-q.svg"),"w").write("\n".join(o))
print(f"{'Rgnd':>6}{'Q=100':>9}{'Q=300':>9}{'gain':>8}")
for rg in (0,10,25): print(f"{rg:>6}{eff_db(100,rg):>9.2f}{eff_db(300,rg):>9.2f}{gain_db(rg):>8.2f}")
