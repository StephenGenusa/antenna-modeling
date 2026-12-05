#!/usr/bin/env python3
"""D09 top assembly (exploded), D10 five-minute setup sequence."""
import os
PAPER="#fbfaf7"; INK="#1c1c1a"; INK_MID="#55534e"; INK_SOFT="#8a8781"
RULE="#d5d2cb"; ACCENT="#b0442a"; COOL="#2f5d78"; WARN="#9a6b1e"; GOOD="#4a6b3c"
FONT="DejaVu Sans, Liberation Sans, sans-serif"
OUT=os.path.join(os.path.dirname(__file__),"..")
def svg(W,H,title,sub):
    o=[];a=o.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">')
    a(f'<rect width="{W}" height="{H}" fill="{PAPER}"/><g font-family="{FONT}">')
    a(f'<text x="60" y="56" font-size="30" font-weight="700" fill="{INK}">{title}</text>')
    a(f'<text x="60" y="86" font-size="17" fill="{INK_MID}">{sub}</text>')
    return o,a

# ===================== D09 =====================
W,H=1400,1080
o,a=svg(W,H,"The top assembly: where PVC risers actually break",
        "A single bolt through a thin PVC wall, levered by a whip in wind, is a stress concentration. Spread the load into the wall instead.")
CX=430
def lbl(y,t,lines,col):
    a(f'<line x1="{CX+120}" y1="{y}" x2="700" y2="{y}" stroke="{col}" stroke-width="1.2"/>')
    a(f'<text x="716" y="{y+5}" font-size="17" font-weight="700" fill="{col}">{t}</text>')
    for i,l in enumerate(lines):
        a(f'<text x="716" y="{y+29+i*20}" font-size="14" fill="{INK_MID}">{l}</text>')
# whip
a(f'<line x1="{CX}" y1="160" x2="{CX}" y2="250" stroke="{INK}" stroke-width="6"/>')
lbl(180,"Whip",["3/8&#8221;-24 female base &#8212; check the pitch, not the look."],INK)
# coil
a(f'<rect x="{CX-30}" y="270" width="60" height="76" rx="8" fill="{WARN}" fill-opacity="0.28" stroke="{WARN}" stroke-width="2.5"/>')
for yy in range(282,342,10): a(f'<line x1="{CX-30}" y1="{yy}" x2="{CX+30}" y2="{yy}" stroke="{WARN}" stroke-width="2"/>')
lbl(300,"Loading coil",["Raised, if you are centre-loading. See D11 for what","that is actually worth over your ground."],WARN)
# extension tube
a(f'<rect x="{CX-13}" y="370" width="26" height="110" fill="{COOL}" fill-opacity="0.30" stroke="{COOL}" stroke-width="2.5"/>')
lbl(420,"Extension: aluminium tube, not steel all-thread",
    ["Buy it, do not build it: Hustler MO-3, 3/8&#8221;-24 male both","ends, 0.500&#215;0.049 alu tube, 5.9 oz, $54.99. Or stack",
     "Super Antenna ER1B 12&#8221; sections at $29.99.","Against steel all-thread: 10.5 oz lighter, +0.1 to +0.65 dB."],COOL)
# stud mount + washers
a(f'<rect x="{CX-70}" y="506" width="140" height="18" fill="{INK_SOFT}" fill-opacity="0.45" stroke="{INK}" stroke-width="2"/>')
a(f'<rect x="{CX-46}" y="524" width="92" height="26" rx="3" fill="{INK_SOFT}" fill-opacity="0.3" stroke="{INK}" stroke-width="2"/>')
lbl(548,"SO-239 stud mount + large fender washers",
    ["Washers both sides, or a backing plate. Never a bare nut","against the wall &#8212; that is the crack that ends your day."],INK)
# the plug - the point of the diagram
a(f'<rect x="{CX-58}" y="560" width="116" height="136" rx="4" fill="{GOOD}" fill-opacity="0.30" stroke="{GOOD}" stroke-width="3"/>')
for yy in range(580,690,14): a(f'<line x1="{CX-58}" y1="{yy}" x2="{CX+58}" y2="{yy+8}" stroke="{GOOD}" stroke-width="1.2"/>')
lbl(618,"Hardwood plug &#8212; driven into the pipe end",
    ["The fix. The bending moment becomes a couple spread","over inches of wall &#8212; square inches of bearing, against",
     "0.07 in&#178; for one bolt on one hole. Stud passes THROUGH,","washer and nut underneath. Seal the plug with epoxy."],GOOD)
# pipe
a(f'<rect x="{CX-58}" y="700" width="116" height="230" fill="{INK_SOFT}" fill-opacity="0.16" stroke="{INK}" stroke-width="2.5"/>')
a(f'<line x1="{CX-40}" y1="700" x2="{CX-40}" y2="930" stroke="{INK_SOFT}" stroke-width="1.5"/>')
a(f'<line x1="{CX+40}" y1="700" x2="{CX+40}" y2="930" stroke="{INK_SOFT}" stroke-width="1.5"/>')
lbl(790,"1-1/2&#8221; furniture-grade PVC riser",
    ["Formufit 1-1/2&#8221; &#215; 5 ft: 1.900&#8221; OD, 1.610&#8221; ID.","3.55&#215; stiffer than 1&#8221; for 0.9 lb more.",
     "UV-stabilised, and no printed lettering on it."],INK_MID)
a(f'<rect x="716" y="{H-160}" width="616" height="126" rx="6" fill="{ACCENT}" fill-opacity="0.08" stroke="{ACCENT}" stroke-width="2"/>')
a(f'<text x="736" y="{H-130}" font-size="16" font-weight="700" fill="{ACCENT}">The other three fixes, weakest last</text>')
for i,l in enumerate(["Aluminium sleeve epoxied into the top 6&#8221;","Mount through a Formufit end cap, backing plates both sides",
                      "A plate-style mount clamped around the pipe, not bolted through"]):
    a(f'<text x="736" y="{H-102+i*24}" font-size="14" fill="{INK_MID}">{i+2}.&#160;&#160;{l}</text>')
a(f'<text x="60" y="{H-18}" font-size="13" fill="{INK_SOFT}">Exploded vertically; parts are not to relative scale.</text>')
a('</g></svg>')
open(os.path.join(OUT,"D09-top-assembly.svg"),"w").write("\n".join(o))

# ===================== D10 =====================
W,H=1400,860
o,a=svg(W,H,"Five minutes, in the order that matters",
        "The sequence is not arbitrary: the ground system changes your tuning, so it goes down before you touch the analyser.")
steps=[("1","Choose the spot",["Trees or no trees, and what the park allows.","Check stakes separately from tree attachment."],COOL),
       ("2","Ground system FIRST",["Radials, screen or cloth. Shorter and more beats","longer and fewer: 8 &#215; 12 ft over 4 &#215; 25 ft."],ACCENT),
       ("3","Riser up, and guy it",["One guy set turns a cantilever into a strut.","What is left of the sway is guy stretch."],GOOD),
       ("4","Whip, coil, feedpoint",["Check the thread pitch before you turn anything.","Hand tight then snug &#8212; load rides the shoulder."],WARN),
       ("5","Choke, then route coax away",["&#8805;5 k&#937; at the feedpoint. Run the coax away","perpendicular to the radial, not along it."],COOL),
       ("6","NOW tune",["Cut 2&#8211;3% long, fold back to resonance.","Fold, never coil. Retune if you move anything."],ACCENT)]
BW,BH,GX,GY=400,150,60,170
for i,(n,t,lines,col) in enumerate(steps):
    x=GX+(i%3)*450; y=GY+(i//3)*230
    a(f'<rect x="{x}" y="{y}" width="{BW}" height="{BH}" rx="8" fill="{col}" fill-opacity="0.09" stroke="{col}" stroke-width="2.5"/>')
    a(f'<circle cx="{x+40}" cy="{y+40}" r="24" fill="{col}"/>')
    a(f'<text x="{x+40}" y="{y+49}" font-size="24" font-weight="700" fill="{PAPER}" text-anchor="middle">{n}</text>')
    a(f'<text x="{x+78}" y="{y+48}" font-size="19" font-weight="700" fill="{col}">{t}</text>')
    for k,l in enumerate(lines):
        a(f'<text x="{x+20}" y="{y+90+k*22}" font-size="15" fill="{INK_MID}">{l}</text>')
    if i%3<2:
        a(f'<path d="M{x+BW+8},{y+BH/2} L{x+BW+34},{y+BH/2}" stroke="{INK_SOFT}" stroke-width="2"/>')
        a(f'<path d="M{x+BW+27},{y+BH/2-6} L{x+BW+35},{y+BH/2} L{x+BW+27},{y+BH/2+6}" fill="none" stroke="{INK_SOFT}" stroke-width="2"/>')
a(f'<rect x="60" y="640" width="1280" height="112" rx="6" fill="{ACCENT}" fill-opacity="0.08" stroke="{ACCENT}" stroke-width="2"/>')
a(f'<text x="82" y="672" font-size="19" font-weight="700" fill="{ACCENT}">Why the order is the whole trick</text>')
for i,l in enumerate(["Adding radials or a screen raises the antenna&#8217;s capacitance to a much better ground plane. That lowers feedpoint impedance and shifts resonance.",
                      "Tune before the ground system is down and you will tune twice. Tune after, and you tune once &#8212; then leave it alone."]):
    a(f'<text x="82" y="{702+i*24}" font-size="15" fill="{INK_MID}">{l}</text>')
a(f'<text x="60" y="{H-18}" font-size="13" fill="{INK_SOFT}">Pack-down is the same list backwards. Count your stakes before you leave &#8212; Leave No Trace includes the hardware.</text>')
a('</g></svg>')
open(os.path.join(OUT,"D10-setup-sequence.svg"),"w").write("\n".join(o))
print("D09, D10 written")
