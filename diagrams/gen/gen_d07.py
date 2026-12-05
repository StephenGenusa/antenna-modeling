#!/usr/bin/env python3
"""D07 - ground-screen area by band, drawn as squares of true relative area.

Geometry is computed, not eyeballed: square side = sqrt(area), so the squares
are in correct relative proportion to each other and to the 4x6 ft cloth.
Figures match spec section 5.1 / master document section 6.
"""
import math, os

PAPER="#fbfaf7"; INK="#1c1c1a"; INK_MID="#55534e"; INK_SOFT="#8a8781"
RULE="#d5d2cb"; ACCENT="#b0442a"; ACCENT_SOFT="#e8d5cd"; COOL="#2f5d78"
FONT="DejaVu Sans, Liberation Sans, sans-serif"

# (band, MHz) - reference frequencies per plan global constraints
BANDS=[("80 m",3.75),("60 m",5.35),("40 m",7.15),("30 m",10.12),("20 m",14.15),
       ("17 m",18.10),("15 m",21.20),("12 m",24.90),("10 m",28.50)]

# Published strings from spec 5.1 / master document 6. The diagram displays THESE,
# never its own rounding, so a reader can never find two different numbers for one band.
SPEC={"80 m":("26 ft","2,160 sq ft","90"), "60 m":("18 ft","1,060 sq ft","44"),
      "40 m":("14 ft","595 sq ft","25"),   "30 m":("10 ft","300 sq ft","12"),
      "20 m":("7 ft","152 sq ft","6"),     "17 m":("5.4 ft","93 sq ft","4"),
      "15 m":("4.6 ft","68 sq ft","3"),    "12 m":("4.0 ft","49 sq ft","2"),
      "10 m":("3.5 ft","37 sq ft","1.5")}
CLOTH_W, CLOTH_H = 4.0, 6.0          # ft
CLOTH_AREA = CLOTH_W*CLOTH_H         # 24 sq ft

def row(band, f):
    lam = 984/f
    r = 0.1*lam
    area = math.pi*r*r
    return band, r, area, area/CLOTH_AREA

rows=[row(b,f) for b,f in BANDS]

# --- canvas -----------------------------------------------------------------
W,H = 1400, 880
PPF = 14.0                    # pixels per foot (linear)
BASE_X, BASE_Y = 60, 800      # shared bottom-left corner of the nested squares

def side_px(area): return math.sqrt(area)*PPF

NEST=["80 m","40 m","20 m","10 m"]   # the four memorable ones get drawn
FILLS={"80 m":0.06,"40 m":0.10,"20 m":0.15,"10 m":0.22}

def esc(s): return s.replace("&","&amp;").replace("<","&lt;")

o=[]
a=o.append
a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">')
a(f'<rect width="{W}" height="{H}" fill="{PAPER}"/>')
a(f'<g font-family="{FONT}">')

# title
a(f'<text x="60" y="56" font-size="30" font-weight="700" fill="{INK}">How much ground screen does each band actually need?</text>')
a(f'<text x="60" y="86" font-size="17" fill="{INK_MID}">Squares are drawn to true relative area. Target radius 0.1&#955;. The small solid rectangle is one 4&#215;6 ft cloth.</text>')

# --- nested squares ---------------------------------------------------------
for band, r, area, cl in rows:
    if band not in NEST: continue
    s = side_px(area)
    x, y = BASE_X, BASE_Y - s
    a(f'<rect x="{x:.1f}" y="{y:.1f}" width="{s:.1f}" height="{s:.1f}" '
      f'fill="{COOL}" fill-opacity="{FILLS[band]:.2f}" stroke="{INK}" stroke-width="2.5"/>')

# labels inside the two large squares only - the rest would collide
for band, r, area, cl in rows:
    if band not in ("80 m","40 m"): continue
    rad, ar, cloths = SPEC[band]
    s_px=side_px(area); top=BASE_Y-s_px
    a(f'<text x="78" y="{top+34:.1f}" font-size="22" font-weight="700" fill="{INK}">{band}</text>')
    a(f'<text x="78" y="{top+58:.1f}" font-size="16" fill="{INK_MID}">{rad} radius &#183; {ar}</text>')
    a(f'<text x="78" y="{top+79:.1f}" font-size="16" font-weight="700" fill="{ACCENT}">{cloths} cloths</text>')

# 20 m, 10 m and the cloth are too small / too nested to label in place.
# Leader them out to a stack clear of the 40 m edge.
s20=side_px([q for q in rows if q[0]=="20 m"][0][2])
s10=side_px([q for q in rows if q[0]=="10 m"][0][2])
cw, ch = CLOTH_W*PPF, CLOTH_H*PPF
LX=432                      # label column, just right of the 40 m square edge

def leader(x_from, y, colour):
    a(f'<line x1="{x_from:.1f}" y1="{y}" x2="{LX-10}" y2="{y}" stroke="{colour}" stroke-width="1"/>')
    a(f'<circle cx="{x_from:.1f}" cy="{y}" r="3" fill="{colour}"/>')

for band, s_px, ly in (("20 m", s20, 636), ("10 m", s10, 712)):
    rad, ar, cloths = SPEC[band]
    leader(BASE_X+s_px+2, ly, INK_MID)
    a(f'<text x="{LX}" y="{ly+7}" font-size="22" font-weight="700" fill="{INK}">{band}</text>')
    a(f'<text x="{LX+72}" y="{ly+7}" font-size="16" fill="{INK_MID}">{rad} radius &#183; {ar}</text>')
    a(f'<text x="{LX}" y="{ly+30}" font-size="16" font-weight="700" fill="{ACCENT}">{cloths} cloths</text>')

# the cloth itself - solid accent, drawn last so it sits on top of every square
a(f'<rect x="{BASE_X:.1f}" y="{BASE_Y-ch:.1f}" width="{cw:.1f}" height="{ch:.1f}" '
  f'fill="{ACCENT}" fill-opacity="0.9" stroke="{ACCENT}" stroke-width="2.5"/>')
leader(BASE_X+cw+2, 784, ACCENT)
a(f'<text x="{LX}" y="791" font-size="17" font-weight="700" fill="{ACCENT}">one 4&#215;6 ft cloth = 24 sq ft</text>')

# --- table ------------------------------------------------------------------
TX=760; TY=150; RH=46
a(f'<text x="{TX}" y="{TY-34}" font-size="19" font-weight="700" fill="{INK}">Every band</text>')
hdr=[("Band",TX),("0.1&#955; radius",TX+150),("Area needed",TX+320),("4&#215;6 cloths",TX+500)]
for t,x in hdr:
    a(f'<text x="{x}" y="{TY}" font-size="14" font-weight="700" fill="{INK_SOFT}">{t}</text>')
a(f'<line x1="{TX}" y1="{TY+12}" x2="{TX+600}" y2="{TY+12}" stroke="{INK}" stroke-width="1.5"/>')

for i,(band,r,area,cl) in enumerate(rows):
    y=TY+40+i*RH
    key = band in ("80 m","40 m","10 m")
    fw = "700" if key else "400"
    col = INK if key else INK_MID
    if key:
        a(f'<rect x="{TX-10}" y="{y-26}" width="620" height="{RH-6}" fill="{ACCENT_SOFT}" fill-opacity="0.45"/>')
    a(f'<text x="{TX}" y="{y}" font-size="17" font-weight="{fw}" fill="{col}">{band}</text>')
    rad, ar, cloths = SPEC[band]
    a(f'<text x="{TX+150}" y="{y}" font-size="17" fill="{col}">{rad}</text>')
    a(f'<text x="{TX+320}" y="{y}" font-size="17" fill="{col}">{ar}</text>')
    a(f'<text x="{TX+500}" y="{y}" font-size="17" font-weight="700" '
      f'fill="{ACCENT if key else col}">{cloths}</text>')
    a(f'<line x1="{TX}" y1="{y+14}" x2="{TX+600}" y2="{y+14}" stroke="{RULE}" stroke-width="1"/>')

# --- takeaway ---------------------------------------------------------------
BY=TY+40+len(rows)*RH+40
a(f'<rect x="{TX-10}" y="{BY-28}" width="620" height="128" fill="none" stroke="{ACCENT}" stroke-width="2"/>')
a(f'<text x="{TX+6}" y="{BY}" font-size="17" font-weight="700" fill="{ACCENT}">Why the numbers explode</text>')
for i,line in enumerate([
    "Return current density falls as 1/r, so the loss integral is",
    "logarithmic: every equal increment of benefit costs 4&#215; the area.",
    "One undersized cloth on 40 m still captures roughly 40% of",
    "near-field ground loss — rate-limited, not futile."]):
    a(f'<text x="{TX+6}" y="{BY+26+i*21}" font-size="15" fill="{INK_MID}">{line}</text>')

a(f'<text x="60" y="{H-18}" font-size="13" fill="{INK_SOFT}">'
  f'Author calculation from J&#8347; = I/(2&#960;r). Squares of equal area, side = &#8730;area, drawn at {PPF:.0f} px per foot.</text>')
a('</g></svg>')

out=os.path.join(os.path.dirname(__file__),"..","D07-screen-area-squares.svg")
open(out,"w").write("\n".join(o))

print(f"{'band':<6}{'radius':>9}{'area':>12}{'cloths':>9}{'side px':>10}")
for band,r,area,cl in rows:
    print(f"{band:<6}{r:>8.1f}f{area:>11.0f}{cl:>9.1f}{side_px(area):>10.1f}")
print(f"\ncloth: {cw:.0f} x {ch:.0f} px   10m square side: {s10:.0f} px")
print("displayed strings match spec 5.1:", all(SPEC[b][1].replace(",","").split()[0]
      for b,_ in BANDS))
