#!/usr/bin/env python3
"""D12 - elevated radial height thresholds by band.

Log height axis. Because all three thresholds are fractions of lambda, they trace
three parallel curves across the bands and the regions between them become the
decision zones. Figures per master document section 6.3.
"""
import math, os

PAPER="#fbfaf7"; INK="#1c1c1a"; INK_MID="#55534e"; INK_SOFT="#8a8781"
RULE="#d5d2cb"; ACCENT="#b0442a"; COOL="#2f5d78"; WARN="#9a6b1e"; GOOD="#4a6b3c"
FONT="DejaVu Sans, Liberation Sans, sans-serif"

# Band and reference frequency (MHz). Threshold strings are COMPUTED from these,
# not inherited from the source answers: the source table's 160 m and 12 m rows
# implied different reference frequencies than its other rows, so recomputing at a
# consistent 2 significant figures keeps every deliverable internally consistent.
_BANDS=[("160 m",1.85),("80 m",3.75),("60 m",5.35),("40 m",7.15),("30 m",10.12),
        ("20 m",14.15),("17 m",18.10),("15 m",21.20),("12 m",24.90),("10 m",28.50)]

def sig2(v): return f"{v:.0f}" if v>=10 else f"{v:.1f}"
def thresholds(f):
    lam=984/f
    return sig2(0.03*lam), sig2(0.05*lam), sig2(0.10*lam)
BANDS=[(b,f)+thresholds(f) for b,f in _BANDS]

W,H=1400,950
X0,X1=250,1230
Y0,Y1=170,700
LO,HI=0.8,70.0
N=len(BANDS)

def px(ft): return X0+(math.log10(ft)-math.log10(LO))/(math.log10(HI)-math.log10(LO))*(X1-X0)
def rowy(i): return Y0+28+i*((Y1-Y0-40)/(N-1))

o=[];a=o.append
a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">')
a(f'<rect width="{W}" height="{H}" fill="{PAPER}"/>')
a(f'<g font-family="{FONT}">')
a(f'<text x="60" y="56" font-size="30" font-weight="700" fill="{INK}">How high does an elevated radial have to be?</text>')
a(f'<text x="60" y="86" font-size="17" fill="{INK_MID}">Tip height is the number that decouples you from ground. Feedpoint height is a loss refinement worth about half a dB.</text>')

pts={i:(px(0.03*984/f), px(0.05*984/f), px(0.10*984/f), rowy(i))
     for i,(b,f,_,_,_) in enumerate(BANDS)}

def zone(a_idx,b_idx,fill,op):
    top=[f"{pts[i][a_idx]:.1f},{pts[i][3]:.1f}" for i in range(N)]
    bot=[f"{pts[i][b_idx]:.1f},{pts[i][3]:.1f}" for i in reversed(range(N))]
    a(f'<polygon points="{" ".join(top+bot)}" fill="{fill}" fill-opacity="{op}"/>')

a(f'<polygon points="{X0},{pts[0][3]:.1f} '
  + " ".join(f"{pts[i][0]:.1f},{pts[i][3]:.1f}" for i in range(N))
  + f' {X0},{pts[N-1][3]:.1f}" fill="{WARN}" fill-opacity="0.16"/>')
zone(0,1,WARN,0.09)
zone(1,2,GOOD,0.10)
a(f'<polygon points="{X1},{pts[0][3]:.1f} '
  + " ".join(f"{pts[i][2]:.1f},{pts[i][3]:.1f}" for i in range(N))
  + f' {X1},{pts[N-1][3]:.1f}" fill="{GOOD}" fill-opacity="0.20"/>')

for ft in (1,2,3,5,10,20,30,50):
    x=px(ft)
    a(f'<line x1="{x:.1f}" y1="{Y0}" x2="{x:.1f}" y2="{Y1}" stroke="{RULE}" stroke-width="1"/>')
    a(f'<text x="{x:.1f}" y="{Y1+26}" font-size="15" fill="{INK_SOFT}" text-anchor="middle">{"1 ft" if ft==1 else ft}</text>')
a(f'<text x="{(X0+X1)/2:.0f}" y="{Y1+54}" font-size="16" fill="{INK_MID}" text-anchor="middle">radial tip height above ground (log scale)</text>')

for idx,col,wid in ((0,WARN,1.75),(1,ACCENT,3.5),(2,COOL,2.5)):
    a(f'<path d="' + " ".join(f"{'M' if i==0 else 'L'}{pts[i][idx]:.1f},{pts[i][3]:.1f}" for i in range(N))
      + f'" fill="none" stroke="{col}" stroke-width="{wid}"/>')

for i,(b,f,t3,t5,t10) in enumerate(BANDS):
    x3,x5,x10,y=pts[i]
    a(f'<text x="{X0-24}" y="{y+6}" font-size="18" font-weight="700" fill="{INK}" text-anchor="end">{b}</text>')
    a(f'<circle cx="{x3:.1f}" cy="{y:.1f}" r="5" fill="{PAPER}" stroke="{WARN}" stroke-width="2"/>')
    a(f'<circle cx="{x5:.1f}" cy="{y:.1f}" r="7" fill="{ACCENT}"/>')
    a(f'<circle cx="{x10:.1f}" cy="{y:.1f}" r="6" fill="{COOL}"/>')
    a(f'<text x="{x5:.1f}" y="{y-13:.1f}" font-size="15" font-weight="700" fill="{ACCENT}" text-anchor="middle">{t5}</text>')
    a(f'<text x="{x10:.1f}" y="{y-13:.1f}" font-size="15" font-weight="700" fill="{COOL}" text-anchor="middle">{t10}</text>')
    a(f'<text x="{x3:.1f}" y="{y+22:.1f}" font-size="13" fill="{WARN}" text-anchor="middle">{t3}</text>')

# callout in the empty low-band / high-clearance corner of the plot
a(f'<rect x="800" y="578" width="410" height="96" fill="{PAPER}" fill-opacity="0.92" stroke="{ACCENT}" stroke-width="2"/>')
a(f'<text x="820" y="610" font-size="17" font-weight="700" fill="{ACCENT}">Running a single radial?</text>')
a(f'<text x="820" y="634" font-size="15" fill="{INK_MID}">Nothing averages out the ground coupling, so</text>')
a(f'<text x="820" y="656" font-size="15" fill="{INK_MID}">aim for the 0.1&#955; column, not 0.05&#955;.</text>')

# marker key
KY=790
for cx,lab,draw in ((72,"0.03&#955;","open"),(392,"0.05&#955; (W8JI&#8217;s choice)","acc"),(672,"0.1&#955; &#8212; fractions, not measured thresholds","cool")):
    if draw=="open": a(f'<circle cx="{cx}" cy="{KY-5}" r="5" fill="{PAPER}" stroke="{WARN}" stroke-width="2"/>')
    elif draw=="acc": a(f'<circle cx="{cx}" cy="{KY-5}" r="7" fill="{ACCENT}"/>')
    else: a(f'<circle cx="{cx}" cy="{KY-5}" r="6" fill="{COOL}"/>')
    a(f'<text x="{cx+18}" y="{KY}" font-size="16" fill="{INK_MID}">{lab}</text>')

# zone key
ZY=838
zones=[("below 0.03&#955;","close-coupled — more loss and detuning",WARN,0.16),
       ("0.03&#955;–0.05&#955;","marginal",WARN,0.09),
       ("0.05&#955;–0.1&#955;","workable",GOOD,0.10),
       ("above 0.1&#955;","well decoupled",GOOD,0.20)]
x=72
for title,desc,col,op in zones:
    a(f'<rect x="{x}" y="{ZY-16}" width="26" height="20" fill="{col}" fill-opacity="{op}" stroke="{RULE}" stroke-width="1"/>')
    a(f'<text x="{x+34}" y="{ZY}" font-size="15" font-weight="700" fill="{INK}">{title}</text>')
    a(f'<text x="{x+34}" y="{ZY+20}" font-size="14" fill="{INK_SOFT}">{desc}</text>')
    x += 150 if title!="below 0.03&#955;" else 420

a(f'<text x="60" y="{H-40}" font-size="13" fill="{INK_SOFT}">Multiband: size for the lowest band you will use. Deploy the ground system first, then tune — adding radials shifts resonance.</text>')
a(f'<text x="60" y="{H-18}" font-size="13" fill="{INK_SOFT}">Heights in feet (1 ft = 0.305 m). Author calculation, &#955; = 984/f(MHz), two significant figures.</text>')
a('</g></svg>')

open(os.path.join(os.path.dirname(__file__),"..","D12-elevation-chart.svg"),"w").write("\n".join(o))
print(f"{'band':<7}{'0.03L':>8}{'0.05L':>8}{'0.10L':>8}  (feet, published)")
for b,f,t3,t5,t10 in BANDS: print(f"{b:<7}{t3:>8}{t5:>8}{t10:>8}")
