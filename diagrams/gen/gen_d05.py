#!/usr/bin/env python3
"""D05 - shortening a radial by folding the tip back. Three treatments, one correct."""
import os
PAPER="#fbfaf7"; INK="#1c1c1a"; INK_MID="#55534e"; INK_SOFT="#8a8781"
RULE="#d5d2cb"; ACCENT="#b0442a"; COOL="#2f5d78"; WARN="#9a6b1e"; GOOD="#4a6b3c"
FONT="DejaVu Sans, Liberation Sans, sans-serif"
W,H=1400,1160
o=[];a=o.append
a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">')
a(f'<rect width="{W}" height="{H}" fill="{PAPER}"/>')
a(f'<defs>')
a(f'<marker id="ar" markerWidth="9" markerHeight="9" refX="7" refY="3" orient="auto"><path d="M0,0 L7,3 L0,6 z" fill="{COOL}"/></marker>')
a(f'<marker id="ar2" markerWidth="9" markerHeight="9" refX="7" refY="3" orient="auto"><path d="M0,0 L7,3 L0,6 z" fill="{ACCENT}"/></marker>')
a('</defs>')
a(f'<g font-family="{FONT}">')
a(f'<text x="60" y="56" font-size="30" font-weight="700" fill="{INK}">Shortening a radial: fold the tip back, do not coil it</text>')
a(f'<text x="60" y="86" font-size="17" fill="{INK_MID}">Current does not stop at the bend — it flows on round and back down the tail. What collapses is</text>')
a(f'<text x="60" y="110" font-size="17" fill="{INK_MID}">the tail\'s <tspan font-style="italic">radiated</tspan> field, because the two runs carry opposing currents — so the radial behaves as though it ended near the fold.</text>')

X0,X1=180,860          # main wire run
def wire(y, end=None):
    e = X1 if end is None else end
    a(f'<line x1="{X0}" y1="{y}" x2="{e}" y2="{y}" stroke="{INK}" stroke-width="3.5"/>')
    a(f'<line x1="{X0+90}" y1="{y-22}" x2="{X0+230}" y2="{y-22}" stroke="{COOL}" stroke-width="2" marker-end="url(#ar)"/>')
    a(f'<text x="{X0+160}" y="{y-30}" font-size="14" fill="{COOL}" text-anchor="middle">current out</text>')
    a(f'<text x="{X0-14}" y="{y+6}" font-size="15" fill="{INK_SOFT}" text-anchor="end">to feedpoint</text>')

def verdict(y, head, body, col):
    a(f'<text x="960" y="{y-6}" font-size="19" font-weight="700" fill="{col}">{head}</text>')
    for i,l in enumerate(body):
        a(f'<text x="960" y="{y+20+i*22}" font-size="15" fill="{INK_MID}">{l}</text>')

def marknode(x,y,label):
    a(f'<circle cx="{x}" cy="{y}" r="9" fill="none" stroke="{ACCENT}" stroke-width="2.5"/>')
    a(f'<line x1="{x}" y1="{y-9}" x2="{x}" y2="{y-46}" stroke="{ACCENT}" stroke-width="1.5"/>')
    a(f'<text x="{x}" y="{y-54}" font-size="14" font-weight="700" fill="{ACCENT}" text-anchor="middle">{label}</text>')

# ---- 1. tight fold, correct -------------------------------------------------
Y=250
a(f'<text x="60" y="{Y-84}" font-size="20" font-weight="700" fill="{GOOD}">1 &#183; Folded back parallel, held 1&#8211;2 cm clear &#8212; the recommended method</text>')
wire(Y)
a(f'<path d="M{X1},{Y} q26,0 26,13 q0,13 -26,13 L{X1-190},{Y+26}" fill="none" stroke="{INK}" stroke-width="3.5"/>')
for i in range(5):
    x=X1-170+i*36
    a(f'<line x1="{x}" y1="{Y+2}" x2="{x}" y2="{Y+24}" stroke="{INK_SOFT}" stroke-width="1.5" stroke-dasharray="3 3"/>')
a(f'<text x="{X1-90}" y="{Y+20}" font-size="13" fill="{INK_SOFT}" text-anchor="middle">1&#8211;2 cm</text>')
a(f'<line x1="{X1-40}" y1="{Y+48}" x2="{X1-170}" y2="{Y+48}" stroke="{ACCENT}" stroke-width="2" marker-end="url(#ar2)"/>')
a(f'<text x="930" y="{Y+68}" font-size="14" fill="{ACCENT}" text-anchor="end">return current is anti-parallel &#8212; radiated fields largely cancel</text>')
marknode(X1,Y,"the radial behaves as if it ends near here")
verdict(Y, "Shortens by roughly the folded length",
        ["Fold a little more than you would cut.","Secure it so the spacing cannot change.",
         "Reversible, and it preserves the height","profile you worked to get.",
         "Workable to 5&#8211;10% of the radial; past","10&#8211;15% resonance gets unpredictable."], GOOD)

# ---- 2. loose fold ----------------------------------------------------------
Y=540
a(f'<text x="60" y="{Y-84}" font-size="20" font-weight="700" fill="{WARN}">2 &#183; Twisted tightly around the main wire &#8212; published guidance says avoid</text>')
wire(Y)
a(f'<path d="M{X1},{Y} q22,0 22,11 q0,11 -22,11 L{X1-200},{Y+22}" fill="none" stroke="{INK}" stroke-width="3.5"/>')
for i in range(9):
    x=X1-195+i*24
    a(f'<path d="M{x},{Y+26} q12,-13 24,0" fill="none" stroke="{INK_MID}" stroke-width="1.5"/>')
    a(f'<path d="M{x},{Y-4} q12,13 24,0" fill="none" stroke="{INK_MID}" stroke-width="1.5"/>')
a(f'<text x="930" y="{Y+58}" font-size="14" fill="{WARN}" text-anchor="end">tight wrap &#8212; more capacitance and coupling, locks the geometry</text>')
verdict(Y, "Shortens most per inch &#8212; but",
        ["Tighter spacing does cancel the tail&#8217;s","field better, so it shortens more.",
         "The cost: tighter spacing raises capacitance","and coupling, chafes insulation, and the antenna",
         "is then tuned <tspan font-style=\"italic\">only</tspan> in that geometry.","Refolding in the field becomes a job."], WARN)

# ---- 3. coiled, wrong -------------------------------------------------------
Y=830
a(f'<text x="60" y="{Y-84}" font-size="20" font-weight="700" fill="{ACCENT}">3 &#183; Wound into a little coil &#8212; wrong direction entirely</text>')
CE=X1-160
wire(Y, CE)
a(f'<path d="M{CE},{Y} ' + " ".join("a21,21 0 1,1 0.1,0 m30,0" for _ in range(4)) + f'" fill="none" stroke="{INK}" stroke-width="3.5"/>')
a(f'<text x="{CE+60}" y="{Y+62}" font-size="14" fill="{ACCENT}" text-anchor="middle">series inductance &#8212; adds electrical length</text>')
a(f'<circle cx="{CE+60}" cy="{Y-64}" r="26" fill="none" stroke="{ACCENT}" stroke-width="3.5"/>')
a(f'<line x1="{CE+42}" y1="{Y-82}" x2="{CE+78}" y2="{Y-46}" stroke="{ACCENT}" stroke-width="3.5"/>')
verdict(Y, "&#8776; 0, or electrically LONGER",
        ["A coiled tail is a series inductor. It moves","resonance the wrong way and behaves",
         "erratically.","","Whatever you do with the tail, keep it","running <tspan font-weight=\"700\">along</tspan> the wire &#8212; never around it,","and never wound into a lump."], ACCENT)

# footer facts
a(f'<line x1="60" y1="{H-150}" x2="{W-60}" y2="{H-150}" stroke="{RULE}" stroke-width="1"/>')
facts=[("How far it moves resonance","per inch off EVERY radial, 40 m: ~9 kHz (1 radial), 6 (2), 3 (4) &#8212; modelled"),
       ("Method","Cut the radial 2&#8211;3% long, deploy at final geometry, then fold to resonance with an analyser"),
       ("Watch out","Tuned in the folded configuration <tspan font-style=\"italic\">only</tspan> &#8212; unfold it later and the tuning goes with it"),
       ("Watch out","The fold region becomes the new high-voltage end &#8212; it inherits the tip-clearance and shock rules")]
for i,(h,b) in enumerate(facts):
    a(f'<text x="60" y="{H-112+i*24}" font-size="14" font-weight="700" fill="{INK}">{h}</text>')
    a(f'<text x="290" y="{H-112+i*24}" font-size="14" fill="{INK_MID}">{b}</text>')
a(f'<text x="60" y="{H-16}" font-size="13" fill="{INK_SOFT}">Practice guidance after RF.Guru, &#8220;Fold-Back Antenna Tuning&#8221;. Frequency shifts: NEC-2 over average soil, tools/radial_flat.py --fold (a radial is half the antenna, so &#916;f/f = &#916;L/L overstates it 2&#8211;5&#215;).</text>')
a('</g></svg>')
open(os.path.join(os.path.dirname(__file__),"..","D05-fold-back.svg"),"w").write("\n".join(o))
print("D05 written")
