#!/usr/bin/env python3
"""D06 - antenna thread pitches drawn to true scale.

Every diameter and pitch is computed from the standard, so the near-identical
pairs look near-identical on the page. That resemblance is the hazard.
"""
import os
PAPER="#fbfaf7"; INK="#1c1c1a"; INK_MID="#55534e"; INK_SOFT="#8a8781"
RULE="#d5d2cb"; ACCENT="#b0442a"; COOL="#2f5d78"; WARN="#9a6b1e"; GOOD="#4a6b3c"
FONT="DejaVu Sans, Liberation Sans, sans-serif"
PPI=520.0                      # pixels per inch
MM=1/25.4

# name, major dia (in), pitch (in), colour, where you meet it
THREADS=[
 ("3/8\"-24 UNF", 0.375, 1/24.0, GOOD,
  "The US antenna standard", "Whips, stud mounts, Hustler masts, mobile gear"),
 ("3/8\"-16 UNC", 0.375, 1/16.0, ACCENT,
  "The hardware-store trap", "All-thread on the same rack &#8212; and the larger camera-tripod thread (ISO 1222)"),
 ("M10&#215;1.0", 10*MM, 1.0*MM, COOL,
  "Gabil, Japanese whips", "Gabil GRA-7350T/TC, GRA-AT330T, GRA-RPG, GRA-M105"),
 ("M10&#215;1.5", 10*MM, 1.5*MM, WARN,
  "China-made telescopic whips", "Gabil&#8217;s own warning: &#8220;M10-1.0 &#8800; M10-1.5&#8221;"),
]

W,H=1400,1140
o=[];a=o.append
a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">')
a(f'<rect width="{W}" height="{H}" fill="{PAPER}"/>')
a(f'<g font-family="{FONT}">')
a(f'<text x="60" y="56" font-size="30" font-weight="700" fill="{INK}">Four threads that look the same and are not</text>')
a(f'<text x="60" y="86" font-size="17" fill="{INK_MID}">Drawn to true scale. If you cannot tell these apart on the page, you cannot tell them apart in a parking lot at dawn either.</text>')

RUN=0.62                       # inches of thread drawn
def cell(cx, cy, name, dia, pitch, col, role, where):
    d=dia*PPI; L=RUN*PPI; p=pitch*PPI
    x0=cx; ytop=cy-d/2; ybot=cy+d/2
    a(f'<text x="{x0}" y="{ytop-58:.1f}" font-size="23" font-weight="700" fill="{col}">{name}</text>')
    a(f'<text x="{x0}" y="{ytop-34:.1f}" font-size="15" font-weight="700" fill="{INK}">{role}</text>')
    a(f'<text x="{x0}" y="{ytop-14:.1f}" font-size="13" fill="{INK_SOFT}">{where}</text>')
    a(f'<rect x="{x0}" y="{ytop:.1f}" width="{L:.1f}" height="{d:.1f}" fill="{col}" fill-opacity="0.10" stroke="none"/>')
    n=int(L/p)
    for edge in (ytop, ybot):
        pts=[]
        for i in range(n+1):
            xx=x0+i*p
            pts.append(f"{xx:.1f},{edge:.1f}")
            pts.append(f"{xx+p/2:.1f},{edge + (7 if edge==ytop else -7):.1f}")
        a(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{col}" stroke-width="2.5"/>')
    a(f'<line x1="{x0}" y1="{ytop:.1f}" x2="{x0}" y2="{ybot:.1f}" stroke="{col}" stroke-width="2.5"/>')
    # pitch caliper
    a(f'<line x1="{x0+2*p:.1f}" y1="{ybot+22:.1f}" x2="{x0+3*p:.1f}" y2="{ybot+22:.1f}" stroke="{INK}" stroke-width="1.5"/>')
    for xx in (x0+2*p, x0+3*p):
        a(f'<line x1="{xx:.1f}" y1="{ybot+16:.1f}" x2="{xx:.1f}" y2="{ybot+28:.1f}" stroke="{INK}" stroke-width="1.5"/>')
    tpi=1.0/pitch
    lbl=f'{tpi:.0f} TPI &#183; pitch {pitch:.4f}&#8221;' if "UN" in name.replace("&#215;","") else f'pitch {pitch*25.4:.1f} mm &#183; {tpi:.1f} TPI'
    a(f'<text x="{x0+3*p+12:.1f}" y="{ybot+27:.1f}" font-size="14" fill="{INK_MID}">{lbl}</text>')
    a(f'<text x="{x0:.1f}" y="{ybot+50:.1f}" font-size="14" fill="{INK_MID}">major &#8709; {dia:.4f}&#8221; ({dia*25.4:.2f} mm) &#183; {n} threads shown in {RUN}&#8221;</text>')

for i,(nm,dia,p,col,role,where) in enumerate(THREADS):
    cell(90 + (i%2)*680, 330 + (i//2)*330, nm, dia, p, col, role, where)

# ---- the dangerous pairs ----
BY=880
a(f'<line x1="60" y1="{BY-40}" x2="{W-60}" y2="{BY-40}" stroke="{RULE}" stroke-width="1"/>')
a(f'<text x="60" y="{BY}" font-size="20" font-weight="700" fill="{ACCENT}">The three pairs that will cross-thread and ruin a mount</text>')
pairs=[("3/8\"-24  vs  3/8\"-16","Identical diameter. Starts by hand, jams two turns in, then takes the threads with it.","Both sit on the same hardware-store rack. Read the label, not the shelf."),
       ("3/8\"-24  vs  M10&#215;1.0","Diameters differ by 5%, pitches by 6%. The closest and most deceptive pair here.","An M10&#215;1.0 whip will bite into a 3/8\"-24 mount far enough to feel right."),
       ("M10&#215;1.0  vs  M10&#215;1.5","Same diameter, pitch differs 1.5&#215;. This is the one Gabil puts a warning banner on.","&#8220;Adapters A and C may look identical but use different thread pitches.&#8221;")]
for i,(h,b,c) in enumerate(pairs):
    y=BY+34+i*66
    a(f'<text x="60" y="{y}" font-size="17" font-weight="700" fill="{INK}">{h}</text>')
    a(f'<text x="420" y="{y}" font-size="15" fill="{INK_MID}">{b}</text>')
    a(f'<text x="420" y="{y+21}" font-size="14" fill="{INK_SOFT}">{c}</text>')

a(f'<text x="60" y="{H-20}" font-size="13" fill="{INK_SOFT}">Diameters and pitches computed from the Unified and ISO metric standards and drawn at {PPI:.0f} px per inch. M10&#215;1.25 is a real ISO pitch but no antenna vendor documents it &#8212; it is not shown.</text>')
a('</g></svg>')
open(os.path.join(os.path.dirname(__file__),"..","D06-thread-pitch.svg"),"w").write("\n".join(o))
for nm,d,p,_,_,_ in THREADS: print(f"{nm:<16} dia {d:.4f}in  pitch {p:.4f}in  {1/p:.1f} TPI  {int(RUN*PPI/(p*PPI))} threads/{RUN}in")
