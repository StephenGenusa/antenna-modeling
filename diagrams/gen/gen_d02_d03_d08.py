#!/usr/bin/env python3
"""D02 V/I distribution, D03 radial geometry (N6LF Table 4), D08 choke and shield surfaces."""
import math, os
PAPER="#fbfaf7"; INK="#1c1c1a"; INK_MID="#55534e"; INK_SOFT="#8a8781"
RULE="#d5d2cb"; ACCENT="#b0442a"; COOL="#2f5d78"; WARN="#9a6b1e"; GOOD="#4a6b3c"
FONT="DejaVu Sans, Liberation Sans, sans-serif"
OUT=os.path.join(os.path.dirname(__file__),"..")
def svg(W,H,title,sub):
    o=[];a=o.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">')
    a(f'<rect width="{W}" height="{H}" fill="{PAPER}"/>')
    a(f'<g font-family="{FONT}">')
    a(f'<text x="60" y="56" font-size="30" font-weight="700" fill="{INK}">{title}</text>')
    a(f'<text x="60" y="86" font-size="17" fill="{INK_MID}">{sub}</text>')
    return o,a
def ground(a,x0,x1,y,label=True):
    a(f'<line x1="{x0}" y1="{y}" x2="{x1}" y2="{y}" stroke="{INK}" stroke-width="2.5"/>')
    for x in range(int(x0),int(x1),16):
        a(f'<line x1="{x}" y1="{y}" x2="{x-8}" y2="{y+9}" stroke="{INK_SOFT}" stroke-width="1.2"/>')

# ============================== D03 ==============================
W,H=1400,830
o,a=svg(W,H,"Radial geometry: what each shape actually costs",
        "N6LF, QEX Mar/Apr 2009 Part 3, Table 4. Reference is four flat elevated radials at 48 in. Everything is relative to that.")
CFG=[("Flat, elevated 48 in","0 dB","39 + j6 &#937;",GOOD,"reference"),
     ("Base on the ground,\ntips raised to 48 in","&#8722;0.47 dB","36 + j6 &#937;",GOOD,"keeps ~90% of it"),
     ("Half-length elevated\n+ inductor","&#8722;0.36 dB","&#8212;",COOL,"half the wire"),
     ("Gullwing &#8212; steep at\nthe base, then flat","&#8722;0.65 dB","29 &#8722; j11 &#937;",WARN,"worst raised shape"),
     ("Four radials lying\non the ground","&#8722;5.19 dB","132 + j22 &#937;",ACCENT,"the real penalty")]
PW=258; PX=68; PY=190; PH=250
for i,(name,db,z,col,note) in enumerate(CFG):
    x=PX+i*PW; gy=PY+PH-56; cx=x+PW//2
    a(f'<rect x="{x}" y="{PY}" width="{PW-16}" height="{PH}" rx="6" fill="{col}" fill-opacity="0.07" stroke="{col}" stroke-width="2"/>')
    ground(a,x+16,x+PW-32,gy)
    mast_x=x+56
    if i==0:   fh, tip = 44, 44
    elif i==1: fh, tip = 4, 44
    elif i==2: fh, tip = 44, 44
    elif i==3: fh, tip = 6, 48      # gullwing: low base, steep rise, then flat
    else:      fh, tip = 3, 3
    a(f'<line x1="{mast_x}" y1="{gy-fh}" x2="{mast_x}" y2="{PY+34}" stroke="{INK}" stroke-width="3.5"/>')
    if i==3:
        a(f'<path d="M{mast_x},{gy-fh} L{mast_x+30},{gy-tip} L{x+PW-40},{gy-tip}" fill="none" stroke="{col}" stroke-width="3"/>')
        a(f'<text x="{mast_x+14}" y="{gy-fh-2}" font-size="11" fill="{col}">steep</text>')
    elif i==2:
        halfx=mast_x+(x+PW-40-mast_x)//2
        a(f'<line x1="{mast_x}" y1="{gy-fh}" x2="{halfx}" y2="{gy-tip}" stroke="{col}" stroke-width="3"/>')
        a(f'<circle cx="{halfx+8}" cy="{gy-tip}" r="8" fill="none" stroke="{col}" stroke-width="3"/>')
        a(f'<line x1="{mast_x}" y1="{gy-tip-26}" x2="{x+PW-40}" y2="{gy-tip-26}" stroke="{INK_SOFT}" stroke-width="1" stroke-dasharray="4 3"/>')
        a(f'<text x="{(mast_x+x+PW-40)//2}" y="{gy-tip-32}" font-size="11" fill="{INK_SOFT}" text-anchor="middle">full length</text>')
    else:
        a(f'<line x1="{mast_x}" y1="{gy-fh}" x2="{x+PW-40}" y2="{gy-tip}" stroke="{col}" stroke-width="3"/>')
    a(f'<circle cx="{mast_x}" cy="{gy-fh}" r="5" fill="{col}"/>')
    for j,l in enumerate(name.split("\n")):
        a(f'<text x="{cx-8}" y="{PY+PH+26+j*20}" font-size="15" font-weight="700" fill="{INK}" text-anchor="middle">{l}</text>')
    yy=PY+PH+26+len(name.split("\n"))*20+16
    a(f'<text x="{cx-8}" y="{yy}" font-size="26" font-weight="700" fill="{col}" text-anchor="middle">{db}</text>')
    a(f'<text x="{cx-8}" y="{yy+24}" font-size="14" fill="{INK_MID}" text-anchor="middle">{z}</text>')
    a(f'<text x="{cx-8}" y="{yy+46}" font-size="13" fill="{col}" text-anchor="middle">{note}</text>')
BY=636
a(f'<rect x="68" y="{BY}" width="1264" height="126" rx="6" fill="{COOL}" fill-opacity="0.08" stroke="{COOL}" stroke-width="2"/>')
a(f'<text x="90" y="{BY+30}" font-size="18" font-weight="700" fill="{COOL}">What this table is really telling you</text>')
for i,l in enumerate(["Getting the wire off the ground is worth ~5 dB. Which shape you use to do it is worth well under 1 dB &#8212; so choose the shape that suits your site.",
                      "Two corrections to how this table is usually quoted: &#8722;5.19 dB is FOUR radials on the ground, not &#8220;everything on the ground&#8221;.",
                      "And four elevated came within 0.2 dB of sixty-four on the ground."]):
    a(f'<text x="90" y="{BY+58+i*24}" font-size="15" fill="{INK_MID}">{l}</text>')
a(f'<text x="60" y="{H-18}" font-size="13" fill="{INK_SOFT}">Half-length + inductor (config 4) is the row the popular summaries leave out, and it is the most useful one for portable work.</text>')
a('</g></svg>')
open(os.path.join(OUT,"D03-radial-geometry.svg"),"w").write("\n".join(o))

# ============================== D02 ==============================
W,H=1400,800
o,a=svg(W,H,"Voltage peaks at the tip. That is why tip height matters most.",
        "Coupling to earth is driven by voltage, and voltage&#178; weighting puts about 82% of it in the outer half of the radial.")
X0,X1,MID,AMP=150,1230,470,200
HX=X0+(X1-X0)/2; QX=X0+(X1-X0)/4
a(f'<rect x="{HX}" y="{MID-AMP-10}" width="{X1-HX}" height="{AMP+10}" fill="{ACCENT}" fill-opacity="0.09"/>')
a(f'<line x1="{X0}" y1="{MID}" x2="{X1}" y2="{MID}" stroke="{INK}" stroke-width="3"/>')
N=160
v=[];i=[]
for k in range(N+1):
    t=k/N; x=X0+t*(X1-X0)
    v.append(f"{x:.1f},{MID-AMP*math.sin(t*math.pi/2):.1f}")
    i.append(f"{x:.1f},{MID-AMP*math.cos(t*math.pi/2):.1f}")
a(f'<polyline points="{" ".join(i)}" fill="none" stroke="{COOL}" stroke-width="3.5" stroke-dasharray="9 6"/>')
a(f'<polyline points="{" ".join(v)}" fill="none" stroke="{ACCENT}" stroke-width="4"/>')
a(f'<circle cx="{X0}" cy="{MID}" r="7" fill="{INK}"/>')
a(f'<text x="{X0}" y="{MID+30}" font-size="15" font-weight="700" fill="{INK}" text-anchor="middle">feedpoint</text>')
a(f'<text x="{X1}" y="{MID+30}" font-size="15" font-weight="700" fill="{INK}" text-anchor="middle">tip</text>')
a(f'<text x="{X1-10}" y="{MID-AMP-22}" font-size="18" font-weight="700" fill="{ACCENT}" text-anchor="end">voltage &#8212; peaks at the tip</text>')
a(f'<text x="{X0+16}" y="{MID-AMP-22}" font-size="18" font-weight="700" fill="{COOL}">current &#8212; peaks at the feedpoint</text>')
a(f'<line x1="{HX}" y1="{MID-AMP-10}" x2="{HX}" y2="{MID+50}" stroke="{ACCENT}" stroke-width="1.5" stroke-dasharray="6 4"/>')
a(f'<text x="{(HX+X1)/2:.0f}" y="{MID+74}" font-size="19" font-weight="700" fill="{ACCENT}" text-anchor="middle">outer half: 81.8% of the coupling to earth</text>')
a(f'<line x1="{QX}" y1="{MID}" x2="{QX}" y2="{MID+50}" stroke="{INK_SOFT}" stroke-width="1.5" stroke-dasharray="6 4"/>')
a(f'<text x="{(X0+QX)/2:.0f}" y="{MID+74}" font-size="16" fill="{INK_MID}" text-anchor="middle">inner quarter: 2.49%</text>')
a(f'<text x="{(X0+QX)/2:.0f}" y="{MID+96}" font-size="14" fill="{INK_SOFT}" text-anchor="middle">most current, least coupling</text>')
CY=610
for x,col,t,lines in ((90,ACCENT,"Raise the tip",["Kills the detuning. This is the height the","elevation chart is drawn for."]),
                      (500,COOL,"Raise the feedpoint",["Trims the residual loss &#8212; the last half dB.","As high as convenient, not as high as required."]),
                      (910,WARN,"Droop: safety, not loss",["Base high, tips drooping measured +0.10 dB","(ARRL T3.4 E) &#8212; but it lowers the kV tip."])):
    a(f'<rect x="{x}" y="{CY}" width="390" height="100" rx="6" fill="{col}" fill-opacity="0.10" stroke="{col}" stroke-width="2"/>')
    a(f'<text x="{x+18}" y="{CY+32}" font-size="18" font-weight="700" fill="{col}">{t}</text>')
    for k,l in enumerate(lines):
        a(f'<text x="{x+18}" y="{CY+60+k*21}" font-size="14" fill="{INK_MID}">{l}</text>')
a(f'<text x="60" y="{H-40}" font-size="13" fill="{INK_SOFT}">Standing-wave distributions on a quarter-wave radial: V &#8733; sin(kz), I &#8733; cos(kz), with coupling to earth weighted by V&#178;.</text>')
a(f'<text x="60" y="{H-18}" font-size="13" fill="{INK_SOFT}">The same weighting is why PVC is harmless at the feedpoint and a poor choice near the tip.</text>')
a('</g></svg>')
open(os.path.join(OUT,"D02-v-i-distribution.svg"),"w").write("\n".join(o))

# ============================== D08 ==============================
W,H=1400,900
o,a=svg(W,H,"A choke does not isolate your shield. It polices the outside of it.",
        "Skin effect makes the inside and outside of a coax shield electrically separate conductors. Only one of them is supposed to carry current.")
a(f'<text x="90" y="170" font-size="20" font-weight="700" fill="{ACCENT}">Without a choke</text>')
a(f'<text x="90" y="520" font-size="20" font-weight="700" fill="{GOOD}">With a choke at the feedpoint &#8212; and, optionally, a second at the radio</text>')
def run(y,choked):
    fx=980; gy=y+150
    ground(a,140,1300,gy)
    a(f'<line x1="{fx}" y1="{gy-70}" x2="{fx}" y2="{y-40}" stroke="{INK}" stroke-width="4"/>')
    a(f'<line x1="{fx}" y1="{gy-70}" x2="{fx+240}" y2="{gy-70}" stroke="{INK}" stroke-width="3"/>')
    a(f'<text x="{fx+250}" y="{gy-66}" font-size="14" fill="{INK_MID}">radial</text>')
    a(f'<text x="{fx}" y="{y-52}" font-size="14" font-weight="700" fill="{INK}" text-anchor="middle">radiator</text>')
    # coax: outer conductor drawn thick, inner shown as the light core
    a(f'<path d="M{fx},{gy-70} L{620},{gy-70} L{620},{gy-24} L{210},{gy-24}" fill="none" stroke="{INK}" stroke-width="8"/>')
    a(f'<path d="M{fx},{gy-70} L{620},{gy-70} L{620},{gy-24} L{210},{gy-24}" fill="none" stroke="{PAPER}" stroke-width="3"/>')
    a(f'<rect x="140" y="{gy-52}" width="72" height="56" rx="4" fill="{INK_SOFT}" fill-opacity="0.25" stroke="{INK}" stroke-width="2"/>')
    a(f'<text x="176" y="{gy-18}" font-size="13" fill="{INK}" text-anchor="middle">radio</text>')
    a(f'<circle cx="{fx}" cy="{gy-70}" r="5" fill="{INK}"/>')
    # inside surface - always present, always fine
    a(f'<text x="632" y="{gy-46}" font-size="14" font-weight="700" fill="{GOOD}">inside: the intended return current</text>')
    if not choked:
        a(f'<path d="M{930},{gy-96} L{660},{gy-96}" fill="none" stroke="{ACCENT}" stroke-width="3"/>')
        a(f'<path d="M{667},{gy-103} L{658},{gy-96} L{667},{gy-89}" fill="none" stroke="{ACCENT}" stroke-width="3"/>')
        a(f'<text x="632" y="{gy-112}" font-size="15" font-weight="700" fill="{ACCENT}">outside: current flows here too</text>')
        a(f'<text x="700" y="{gy+40}" font-size="15" fill="{ACCENT}" text-anchor="middle">your feedline is now radial #2: it radiates, and on receive it drags house noise back to you</text>')
    else:
        a(f'<rect x="{fx-92}" y="{gy-88}" width="56" height="36" rx="5" fill="{GOOD}" fill-opacity="0.3" stroke="{GOOD}" stroke-width="2.5"/>')
        a(f'<text x="{fx-64}" y="{gy-98}" font-size="14" font-weight="700" fill="{GOOD}" text-anchor="middle">choke &#8805;5 k&#937;</text>')
        a(f'<rect x="{300}" y="{gy-42}" width="56" height="36" rx="5" fill="{GOOD}" fill-opacity="0.3" stroke="{GOOD}" stroke-width="2.5"/>')
        a(f'<text x="{328}" y="{gy-52}" font-size="14" font-weight="700" fill="{GOOD}" text-anchor="middle">optional second choke</text>')
        a(f'<text x="700" y="{gy+40}" font-size="15" fill="{GOOD}" text-anchor="middle">outside current blocked: the antenna is now just the radiator and the radials &#8212; and the noise floor drops</text>')
run(210,False); run(560,True)
a(f'<text x="60" y="{H-18}" font-size="13" fill="{INK_SOFT}">The shield still connects to the radials &#8212; it must, that is the return path. What the choke stops is current on the shield&#8217;s OUTER surface.</text>')
a('</g></svg>')
open(os.path.join(OUT,"D08-choke-shield-surfaces.svg"),"w").write("\n".join(o))
print("D02, D03, D08 written")
