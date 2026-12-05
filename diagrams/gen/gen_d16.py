#!/usr/bin/env python3
"""D16 - a simulated S-meter, so decibels stop being abstract.

Three needle positions on one dial, with the S-unit and dB scales drawn beneath
it, and the package's own interventions marked against that scale.

One S-unit = 6 dB (IARU Region 1 Technical Recommendation R.1). Every needle
position and every tick below is COMPUTED from that definition, not drawn by eye.
"""
import math, os

PAPER="#fbfaf7"; INK="#1c1c1a"; INK_MID="#55534e"; INK_SOFT="#8a8781"
RULE="#d5d2cb"; ACCENT="#b0442a"; COOL="#2f5d78"; WARN="#9a6b1e"; GOOD="#4a6b3c"
DIAL="#f4f1ea"
FONT="DejaVu Sans, Liberation Sans, sans-serif"

DB_PER_S = 6.0                     # IARU R.1
S_MIN, S_MAX = 1, 9                # S1..S9 on the arc, then +dB over S9
OVER = 40                          # dB over S9 shown

W, H = 1400, 1150
CX, CY = 700, 600                  # needle pivot
R_OUT, R_IN = 385, 268             # arc radii
A0, A1 = 150.0, 30.0               # degrees, math convention; arc sweeps over the top

o=[]; a=o.append
def esc(t): return t.replace("&","&amp;").replace("<","&lt;")

def pt(frac, r):
    """frac 0..1 across the sweep -> x,y"""
    ang = math.radians(A0 + (A1 - A0) * frac)
    return CX + r*math.cos(ang), CY - r*math.sin(ang)

# scale: S1 at frac 0, S9 at frac 0.62, +40 dB at frac 1.0  (typical radio dial)
S9_FRAC = 0.62
def frac_of_s(s):      return (s - S_MIN)/(S_MAX - S_MIN) * S9_FRAC
def frac_of_over(db):  return S9_FRAC + (db/OVER)*(1 - S9_FRAC)
def frac_of_db(db):
    """absolute dB above S1 -> dial fraction"""
    s = S_MIN + db/DB_PER_S
    return frac_of_s(s) if s <= S_MAX else frac_of_over(db - (S_MAX-S_MIN)*DB_PER_S)

a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">')
a(f'<rect width="{W}" height="{H}" fill="{PAPER}"/><g font-family="{FONT}">')
a(f'<text x="{W//2}" y="58" font-size="30" font-weight="700" fill="{INK}" text-anchor="middle">'
  f'What a decibel actually looks like</text>')
a(f'<text x="{W//2}" y="92" font-size="17" fill="{INK_MID}" text-anchor="middle">'
  f'One S-unit = 6 dB (IARU Region 1 Rec. R.1). Every tick and needle below is computed from that.</text>')

# ---- dial face
d0=pt(0,R_OUT); d1=pt(1,R_OUT); i0=pt(0,R_IN); i1=pt(1,R_IN)
a(f'<path d="M {d0[0]:.1f} {d0[1]:.1f} A {R_OUT} {R_OUT} 0 0 1 {d1[0]:.1f} {d1[1]:.1f} '
  f'L {i1[0]:.1f} {i1[1]:.1f} A {R_IN} {R_IN} 0 0 0 {i0[0]:.1f} {i0[1]:.1f} Z" '
  f'fill="{DIAL}" stroke="{RULE}" stroke-width="2"/>')

# S1..S9 ticks
for s in range(S_MIN, S_MAX+1):
    f = frac_of_s(s); x0,y0 = pt(f, R_IN); x1,y1 = pt(f, R_OUT)
    major = (s % 2 == 1) or s == S_MAX
    a(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" '
      f'stroke="{INK if major else INK_SOFT}" stroke-width="{3 if major else 1.6}"/>')
    if major:
        tx,ty = pt(f, R_OUT+34)
        a(f'<text x="{tx:.1f}" y="{ty+8:.1f}" font-size="26" font-weight="700" fill="{INK}" '
          f'text-anchor="middle">{s}</text>')
# over-S9 ticks, red
for db in (10,20,30,40):
    f = frac_of_over(db); x0,y0 = pt(f, R_IN); x1,y1 = pt(f, R_OUT)
    a(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="{ACCENT}" stroke-width="3"/>')
    tx,ty = pt(f, R_OUT+34)
    a(f'<text x="{tx:.1f}" y="{ty+8:.1f}" font-size="22" font-weight="700" fill="{ACCENT}" '
      f'text-anchor="middle">+{db}</text>')
lx,ly = pt(S9_FRAC+0.19, R_OUT+74)
a(f'<text x="{lx:.1f}" y="{ly:.1f}" font-size="19" font-weight="700" fill="{ACCENT}" text-anchor="middle">dB over S9</text>')

# ---- needles: three positions telling the package's story
NEEDLES=[(frac_of_s(4.0), INK_SOFT, "S4"),
         (frac_of_s(4.0+1.8/DB_PER_S), COOL, "S4 + 1.8 dB"),
         (frac_of_s(4.0+5.2/DB_PER_S), GOOD, "S4 + 5.2 dB")]
for f,col,_ in NEEDLES:
    x,y = pt(f, R_OUT-18)
    a(f'<line x1="{CX}" y1="{CY}" x2="{x:.1f}" y2="{y:.1f}" stroke="{col}" stroke-width="5" '
      f'stroke-linecap="round" opacity="0.95"/>')
a(f'<circle cx="{CX}" cy="{CY}" r="16" fill="{INK}"/>')

# legend
ly0=672
for i,(f,col,lab) in enumerate(NEEDLES):
    y=ly0+i*30
    a(f'<line x1="{CX-330}" y1="{y-5}" x2="{CX-292}" y2="{y-5}" stroke="{col}" stroke-width="5" stroke-linecap="round"/>')
    a(f'<text x="{CX-280}" y="{y}" font-size="19" fill="{INK if i else INK_MID}" '
      f'font-weight="{"700" if i else "400"}">{lab}</text>')
a(f'<text x="{CX-40}" y="{ly0+30}" font-size="18" fill="{COOL}">'
  f'radials off the ground, worst case &#8212; barely a third of an S-unit</text>')
a(f'<text x="{CX-40}" y="{ly0+60}" font-size="18" fill="{GOOD}" font-weight="700">'
  f'radials off the ground, best case &#8212; still under ONE S-unit</text>')

# ---- linear dB ruler beneath, with the package's interventions marked
RX0, RX1, RY = 150, 1250, 812
DBMAX = 12.0
a(f'<line x1="{RX0}" y1="{RY}" x2="{RX1}" y2="{RY}" stroke="{INK}" stroke-width="2.5"/>')
for db in range(0, int(DBMAX)+1):
    x = RX0 + (RX1-RX0)*db/DBMAX
    big = db % 6 == 0
    a(f'<line x1="{x:.1f}" y1="{RY}" x2="{x:.1f}" y2="{RY+(16 if big else 9)}" '
      f'stroke="{INK if big else INK_SOFT}" stroke-width="{2.5 if big else 1.4}"/>')
    a(f'<text x="{x:.1f}" y="{RY+40}" font-size="17" fill="{INK_MID}" text-anchor="middle">{db}</text>')
    if big:
        a(f'<text x="{x:.1f}" y="{RY+64}" font-size="17" font-weight="700" fill="{ACCENT}" '
          f'text-anchor="middle">{db//6} S-unit{"s" if db//6!=1 else ""}</text>')
a(f'<text x="{RX0}" y="{RY-18}" font-size="17" font-weight="700" fill="{INK}">dB</text>')

ITEMS=[(5.2,"radials off the ground (best case)",GOOD),
       (3.34,"1 &#8594; 4 elevated radials (worst direction)",GOOD),
       (2.6,"0 &#8594; 64 radials, full-size &#955;/4",COOL),
       (1.2,"50 ft RG-58 on 10 m",WARN),
       (1.05,"10 &#937; of ground loss on a &#955;/4 whip",COOL),
       (0.65,"45&#176; gullwing radials vs flat",INK_SOFT)]
yy=RY+96
for db,lab,col in ITEMS:
    x = RX0 + (RX1-RX0)*db/DBMAX
    a(f'<line x1="{x:.1f}" y1="{RY-10}" x2="{x:.1f}" y2="{yy+4}" stroke="{col}" '
      f'stroke-width="1.6" stroke-dasharray="3,4" opacity="0.75"/>')
    a(f'<circle cx="{x:.1f}" cy="{RY}" r="5.5" fill="{col}"/>')
    a(f'<text x="{x+10:.1f}" y="{yy+10}" font-size="16.5" fill="{col}" font-weight="700">{lab}</text>')
    yy += 26

a(f'<text x="{W//2}" y="{H-34}" font-size="16.5" fill="{INK}" text-anchor="middle" font-weight="700">'
  f'No SINGLE move here reaches a full S-unit \u2014 but they stack.</text>')
a(f'<text x="{W//2}" y="{H-13}" font-size="16" fill="{ACCENT}" text-anchor="middle">'
  f'Careless vs considered deployment stacks to at most ~6.6 dB — a power ratio of about 4.6. A considered 5 W station performs like a careless 23 W one.</text>')
a('</g></svg>')

out=os.path.join(os.path.dirname(__file__),"..","D16-s-meter.svg")
open(out,"w").write("\n".join(o))
print(f"D16 written. S9 at frac {S9_FRAC}; +1.8 dB = {1.8/DB_PER_S:.2f} S-units, "
      f"+5.2 dB = {5.2/DB_PER_S:.2f} S-units.")
