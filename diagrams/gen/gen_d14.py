#!/usr/bin/env python3
"""D14 - riser stiffness vs weight.

Everything is computed from tube geometry and material properties so the numbers
are auditable:  I = pi(D^4 - d^4)/64,  stiffness = E*I,  weight = area * density * length.
"""
import math, os

PAPER="#fbfaf7"; INK="#1c1c1a"; INK_MID="#55534e"; INK_SOFT="#8a8781"
RULE="#d5d2cb"; ACCENT="#b0442a"; COOL="#2f5d78"; GOOD="#4a6b3c"
FONT="DejaVu Sans, Liberation Sans, sans-serif"
LEN_FT=5.0

# name, OD in, ID in, E psi, density lb/in^3, RF-transparent?
MATS=[
 ("1\" Sch40 PVC",          1.315,1.049, 400_000, 0.0511, True),
 ("1-1/4\" Sch40 PVC",      1.660,1.380, 400_000, 0.0511, True),
 ("1-1/2\" Sch40 PVC",      1.900,1.610, 400_000, 0.0511, True),
 ("2\" Sch40 PVC",          2.375,2.067, 400_000, 0.0511, True),
 ("1\" OD 1/16\" 6061 alu", 1.000,0.875, 10_000_000, 0.0975, False),
 ("1\" OD 1/8\" fiberglass",1.000,0.750, 4_000_000, 0.0650, True),
]

def props(od,idd,E,rho):
    I = math.pi*(od**4 - idd**4)/64.0
    area = math.pi/4.0*(od**2 - idd**2)
    return E*I, area*rho*LEN_FT*12.0, I

rows=[(n,)+props(od,idd,E,rho)+(clear,) for n,od,idd,E,rho,clear in MATS]

W,H=1400,880
X0,X1,Y0,Y1=180,1080,150,700
wmax, smax = 3.8, 290_000
def px(w): return X0+(w/wmax)*(X1-X0)
def py(s): return Y1-(s/smax)*(Y1-Y0)

o=[];a=o.append
a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">')
a(f'<rect width="{W}" height="{H}" fill="{PAPER}"/>')
a(f'<g font-family="{FONT}">')
a(f'<text x="60" y="56" font-size="30" font-weight="700" fill="{INK}">Riser stiffness against weight</text>')
a(f'<text x="60" y="86" font-size="17" fill="{INK_MID}">Five-foot section. Up and to the left is better: stiffer for less weight. PVC only competes by being fat.</text>')

a(f'<rect x="{X0}" y="{Y0}" width="{px(1.6)-X0:.0f}" height="{py(150_000)-Y0:.0f}" fill="{GOOD}" fill-opacity="0.10"/>')
a(f'<text x="{X0+16}" y="{Y0+28}" font-size="15" font-weight="700" fill="{GOOD}">stiff and light</text>')

for w in (0,1,2,3):
    x=px(w)
    a(f'<line x1="{x:.1f}" y1="{Y0}" x2="{x:.1f}" y2="{Y1}" stroke="{RULE}" stroke-width="1"/>')
    a(f'<text x="{x:.1f}" y="{Y1+28}" font-size="15" fill="{INK_SOFT}" text-anchor="middle">{w} lb</text>')
for s in (0,50_000,100_000,150_000,200_000,250_000):
    y=py(s)
    a(f'<line x1="{X0}" y1="{y:.1f}" x2="{X1}" y2="{y:.1f}" stroke="{RULE}" stroke-width="1"/>')
    a(f'<text x="{X0-14}" y="{y+5:.1f}" font-size="15" fill="{INK_SOFT}" text-anchor="end">{s//1000}k</text>')
a(f'<text x="{(X0+X1)/2:.0f}" y="{Y1+58}" font-size="16" fill="{INK_MID}" text-anchor="middle">weight of a 5 ft section (lb)</text>')
a(f'<text x="34" y="{(Y0+Y1)/2:.0f}" font-size="16" fill="{INK_MID}" text-anchor="middle" transform="rotate(-90 34 {(Y0+Y1)/2:.0f})">bending stiffness E&#183;I (lb&#183;in&#178;)</text>')

# label offsets tuned so nothing overlaps
OFF={"1\" Sch40 PVC":(14,34),"1-1/4\" Sch40 PVC":(14,34),"1-1/2\" Sch40 PVC":(16,6),
     "2\" Sch40 PVC":(-16,6),"1\" OD 1/16\" 6061 alu":(16,-14),"1\" OD 1/8\" fiberglass":(16,-14)}
for name,stiff,wt,I,clear in rows:
    x,y=px(wt),py(stiff)
    key = name.startswith("1\" OD 1/16") or name.startswith("1-1/2")
    col = ACCENT if key else (COOL if clear else INK)
    if clear:
        a(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="11" fill="{col}" fill-opacity="0.85" stroke="{col}" stroke-width="2.5"/>')
    else:
        a(f'<rect x="{x-10:.1f}" y="{y-10:.1f}" width="20" height="20" fill="{col}" fill-opacity="0.85" stroke="{col}" stroke-width="2.5"/>')
    dx,dy=OFF[name]
    anch="end" if dx<0 else "start"
    a(f'<text x="{x+dx:.1f}" y="{y+dy:.1f}" font-size="16" font-weight="700" fill="{INK}" text-anchor="{anch}">{name}</text>')
    a(f'<text x="{x+dx:.1f}" y="{y+dy+20:.1f}" font-size="14" fill="{INK_MID}" text-anchor="{anch}">'
      f'{stiff:,.0f} &#183; {wt:.1f} lb</text>')

# arrow: 1" -> 1-1/2" PVC, the 3.4x that matters
p1=[r for r in rows if r[0].startswith('1" Sch40')][0]
p2=[r for r in rows if r[0].startswith('1-1/2')][0]
a(f'<line x1="{px(p1[2]):.1f}" y1="{py(p1[1]):.1f}" x2="{px(p2[2]):.1f}" y2="{py(p2[1]):.1f}" '
  f'stroke="{ACCENT}" stroke-width="2" stroke-dasharray="6 5"/>')
a(f'<text x="{px(p1[2])-16:.0f}" y="{(py(p1[1])+py(p2[1]))/2+34:.0f}" font-size="16" font-weight="700" fill="{ACCENT}" text-anchor="end">'
  f'{p2[1]/p1[1]:.1f}&#215; stiffer</text>')
a(f'<text x="{px(p1[2])-16:.0f}" y="{(py(p1[1])+py(p2[1]))/2+54:.0f}" font-size="14" fill="{INK_MID}" text-anchor="end">'
  f'for 0.9 lb more</text>')

# key
a(f'<text x="1128" y="158" font-size="14" font-weight="700" fill="{INK_SOFT}">shape shows RF behaviour</text>')
a(f'<circle cx="1140" cy="184" r="11" fill="{INK_SOFT}" fill-opacity="0.5" stroke="{INK_MID}" stroke-width="2.5"/>')
a(f'<text x="1164" y="190" font-size="15" fill="{INK_MID}">RF-transparent</text>')
a(f'<rect x="1130" y="212" width="20" height="20" fill="{INK_SOFT}" fill-opacity="0.5" stroke="{INK_MID}" stroke-width="2.5"/>')
a(f'<text x="1164" y="228" font-size="15" fill="{INK_MID}">conductor</text>')

a(f'<rect x="1120" y="270" width="240" height="290" fill="none" stroke="{ACCENT}" stroke-width="2"/>')
a(f'<text x="1138" y="302" font-size="16" font-weight="700" fill="{ACCENT}">Before you buy stiffer</text>')
for i,l in enumerate(["Guy it. One guy set at the","riser top turns a cantilever","into a strut — what is left",
                      "of the sway is guy stretch,","not pipe bending, and base","bending largely goes.","",
                      "Then shorten it. Tip height","decouples; feedpoint height","buys the last half dB. A 4 ft",
                      "riser halves the moment arm."]):
    a(f'<text x="1138" y="{330+i*21}" font-size="14" fill="{INK_MID}">{l}</text>')

a(f'<text x="60" y="{H-42}" font-size="13" fill="{INK_SOFT}">'
  f'Author calculation. I = &#960;(D&#8308;&#8722;d&#8308;)/64; E = 400 ksi PVC, 10 Msi 6061 aluminium, 4 Msi pultruded fiberglass.</text>')
a(f'<text x="60" y="{H-20}" font-size="13" fill="{INK_SOFT}">'
  f'An aluminium riser below the feedpoint is a conductor in your near field — a tradeoff to weigh, not an error.</text>')
a('</g></svg>')

open(os.path.join(os.path.dirname(__file__),"..","D14-riser-stiffness.svg"),"w").write("\n".join(o))
print(f"{'riser':<26}{'E*I lb-in2':>13}{'lb/5ft':>9}{'I in^4':>10}")
for n,s,w,I,c in rows: print(f"{n:<26}{s:>13,.0f}{w:>9.2f}{I:>10.4f}")
print(f"\n1-1/2\" vs 1\" PVC stiffness ratio: {p2[1]/p1[1]:.2f}x")
