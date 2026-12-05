#!/usr/bin/env python3
"""D13 troubleshooting tree and D15 siting tree - shared renderer."""
import os, textwrap
PAPER="#fbfaf7"; INK="#1c1c1a"; INK_MID="#55534e"; INK_SOFT="#8a8781"
RULE="#d5d2cb"; ACCENT="#b0442a"; COOL="#2f5d78"; WARN="#9a6b1e"; GOOD="#4a6b3c"
FONT="DejaVu Sans, Liberation Sans, sans-serif"
OUT=os.path.join(os.path.dirname(__file__),"..")

def box(a,x,y,w,h,fill,stroke,title,lines,tsize=17,lsize=14,tcol=None):
    a(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{fill}" fill-opacity="0.12" stroke="{stroke}" stroke-width="2.5"/>')
    a(f'<text x="{x+16}" y="{y+28}" font-size="{tsize}" font-weight="700" fill="{tcol or stroke}">{title}</text>')
    for i,l in enumerate(lines):
        a(f'<text x="{x+16}" y="{y+52+i*20}" font-size="{lsize}" fill="{INK_MID}">{l}</text>')

def elbow(a,x1,y1,x2,y2,col,label=None,lx=0,ly=0):
    a(f'<path d="M{x1},{y1} L{(x1+x2)/2:.0f},{y1} L{(x1+x2)/2:.0f},{y2} L{x2},{y2}" fill="none" stroke="{col}" stroke-width="2"/>')
    if label: a(f'<text x="{lx}" y="{ly}" font-size="14" font-weight="700" fill="{col}">{label}</text>')

def arrow(a,x1,y1,x2,y2,col):
    a(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{col}" stroke-width="2"/>')
    a(f'<path d="M{x2-5},{y2-9} L{x2},{y2} L{x2+5},{y2-9}" fill="none" stroke="{col}" stroke-width="2"/>')

def head(a,W,title,sub):
    a(f'<text x="60" y="56" font-size="30" font-weight="700" fill="{INK}">{title}</text>')
    a(f'<text x="60" y="86" font-size="17" fill="{INK_MID}">{sub}</text>')

def svg(W,H):
    o=[];a=o.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">')
    a(f'<rect width="{W}" height="{H}" fill="{PAPER}"/>')
    a(f'<g font-family="{FONT}">')
    return o,a

# ------------------------------------------------------------------ D13
W,H=1400,1020
o,a=svg(W,H)
head(a,W,"Your SWR is misbehaving. Work down this list.",
     "Do these in order &#8212; each test rules out one cause, and they are ordered quickest first.")
SX,SW=90,470; RX,RW=640,690
tests=[("1 &#183; Move the coax. Does the SWR shift?",
        ["Walk the feedline a few feet, or lift it","off the ground. Watch the analyser."],
        "Common-mode current on the shield",
        ["The outside of your coax is acting as an extra radial.",
         "Fit a choke of &#8805;5 k&#937; at the feedpoint. Add a second",
         "at the radio only if chasing receive noise (K9YC).",
         "This also lowers your receive noise floor."], ACCENT),
       ("2 &#183; Touch or move one radial. Does it shift?",
        ["Nudge a single radial with a dry stick.","Any change at all counts."],
        "Too few radials, or one is doing all the work",
        ["With few radials there is nothing to average the coupling out.",
         "Add more &#8212; and make them SHORTER, not longer:",
         "N6LF measured +3.08 dB going from four 33 ft radials",
         "to four 21 ft, using 36% less wire."], WARN),
       ("3 &#183; Is the SWR dip broad and shallow?",
        ["A short loaded vertical should be sharp.","Broad and flat is a symptom, not a success."],
        "You are looking at loss, not a good match",
        ["Resistive loss damps the resonance and flattens the curve.",
         "A 1.2:1 that never rises is often a worse antenna than",
         "a 2:1 that climbs steeply either side.",
         "A tuner at the radio will hide this, not fix it."], COOL),
       ("4 &#183; Needing far more coil than expected?",
        ["More turns than the band should want,","to reach resonance at all."],
        "Possibly an inadequate ground system",
        ["Plausible, and widely repeated &#8212; but the physical argument",
         "is weaker than it looks and no source measures it.",
         "Treat as a hint that something is wrong, never as a diagnosis.",
         "Confirm with tests 1 and 2 before acting."], INK_SOFT)]
y=150
for i,(t,tl,d,dl,col) in enumerate(tests):
    th=52+len(tl)*20; dh=52+len(dl)*20
    box(a,SX,y,SW,th,col,col,t,tl,tsize=16)
    box(a,RX,y,RW,dh,col,col,d,dl,tsize=16)
    a(f'<line x1="{SX+SW}" y1="{y+th/2:.0f}" x2="{RX}" y2="{y+th/2:.0f}" stroke="{col}" stroke-width="2"/>')
    a(f'<path d="M{RX-11},{y+th/2-6:.0f} L{RX},{y+th/2:.0f} L{RX-11},{y+th/2+6:.0f}" fill="none" stroke="{col}" stroke-width="2"/>')
    a(f'<text x="{(SX+SW+RX)/2:.0f}" y="{y+th/2-9:.0f}" font-size="14" font-weight="700" fill="{col}" text-anchor="middle">YES</text>')
    nxt=y+max(th,dh)+42
    if i<len(tests)-1:
        arrow(a,SX+SW/2,y+th,SX+SW/2,nxt,INK_SOFT)
        a(f'<text x="{SX+SW/2+12:.0f}" y="{y+th+26:.0f}" font-size="14" font-weight="700" fill="{INK_SOFT}">NO</text>')
    y=nxt
a(f'<rect x="{SX}" y="{y}" width="{SW}" height="76" rx="6" fill="{GOOD}" fill-opacity="0.12" stroke="{GOOD}" stroke-width="2.5"/>')
a(f'<text x="{SX+16}" y="{y+30}" font-size="16" font-weight="700" fill="{GOOD}">All four clean?</text>')
a(f'<text x="{SX+16}" y="{y+56}" font-size="14" fill="{INK_MID}">Then trim to resonance and go operate.</text>')
a(f'<text x="60" y="{H-20}" font-size="13" fill="{INK_SOFT}">Test 4 is included because it is widely repeated, and flagged because it is not sourced. Everything else here traces to N6LF, K9YC or ARRL &#8212; see the reference document.</text>')
a('</g></svg>')
open(os.path.join(OUT,"D13-troubleshooting-tree.svg"),"w").write("\n".join(o))

# ------------------------------------------------------------------ D15
W,H=1400,940
o,a=svg(W,H)
head(a,W,"Before you set up: what does this site actually allow?",
     "Rules vary per park unit, not per agency &#8212; Zion and Great Smoky Mountains give opposite answers. Check the specific park.")

# root
RCX,RY,RW2,RH=700,140,470,104
box(a,RCX-RW2//2,RY,RW2,RH,COOL,COOL,"Does the site have usable trees?",
    ["Height you do not have to carry is the","cheapest gain available to you."],tsize=18)

# three outcomes on one rank
kids=[(70,420,GOOD,"Yes &#8212; attaching permitted",
       ["On 40 m, put a wire up: signals arrive at","45&#8211;90&#176;, a wire&#8217;s best and a vertical&#8217;s null.","On 20 m a wire still wins broadside above ~12&#176;;","the vertical buys all-round and low-angle reach."]),
      (510,380,WARN,"Yes &#8212; attaching prohibited",
       ["Common in state parks. Zion bans it and","names guy lines; Rock Creek bans staking","too. Free-standing mast, or a vertical."]),
      (910,420,ACCENT,"No usable trees",
       ["Prairie, beach, alpine, parking lot.","This is where a vertical stops being a","compromise and starts being the answer."])]
KY,KH=330,132
BUS=286
a(f'<line x1="{RCX}" y1="{RY+RH}" x2="{RCX}" y2="{BUS}" stroke="{INK_SOFT}" stroke-width="2"/>')
for x,w,col,t,lines in kids:
    cx=x+w//2
    a(f'<line x1="{cx}" y1="{BUS}" x2="{cx}" y2="{KY}" stroke="{col}" stroke-width="2"/>')
    a(f'<path d="M{cx-5},{KY-9} L{cx},{KY} L{cx+5},{KY-9}" fill="none" stroke="{col}" stroke-width="2"/>')
    box(a,x,KY,w,KH,col,col,t,lines,tsize=17)
a(f'<line x1="{kids[0][0]+kids[0][1]//2}" y1="{BUS}" x2="{kids[2][0]+kids[2][1]//2}" y2="{BUS}" stroke="{INK_SOFT}" stroke-width="2"/>')

# second rank - how you support it
SY,SH=530,132
box(a,90,SY,600,SH,COOL,COOL,"Vehicle with you?",
    ["Drive-on mount, hitch mount, or a picnic-table clamp.","The car is a mast support you already carried in, and a",
     "drive-on mount doubles as the ground connection if you","bond it deliberately."],tsize=17)
box(a,740,SY,560,SH,COOL,COOL,"On foot?",
    ["Telescoping fibreglass mast, or a vertical on a short","riser with radials. Budget the weight: three more radials",
     "cost about 2 oz and buy 0.8&#8211;3.3 dB; a stiffer mast costs","a pound and buys nothing electrical."],tsize=17)
for x,w,col,t,l in kids[1:]:
    cx=x+w//2
    a(f'<line x1="{cx}" y1="{KY+KH}" x2="{cx}" y2="{SY-24}" stroke="{INK_SOFT}" stroke-width="2" stroke-dasharray="5 4"/>')
a(f'<line x1="{kids[1][0]+kids[1][1]//2}" y1="{SY-24}" x2="{kids[2][0]+kids[2][1]//2}" y2="{SY-24}" stroke="{INK_SOFT}" stroke-width="2" stroke-dasharray="5 4"/>')
for cx in (390,1020):
    a(f'<line x1="{cx}" y1="{SY-24}" x2="{cx}" y2="{SY}" stroke="{INK_SOFT}" stroke-width="2" stroke-dasharray="5 4"/>')
    a(f'<path d="M{cx-5},{SY-9} L{cx},{SY} L{cx+5},{SY-9}" fill="none" stroke="{INK_SOFT}" stroke-width="2"/>')

# gotchas
GY=712
a(f'<rect x="90" y="{GY}" width="1210" height="140" rx="6" fill="{ACCENT}" fill-opacity="0.07" stroke="{ACCENT}" stroke-width="2"/>')
a(f'<text x="112" y="{GY+30}" font-size="18" font-weight="700" fill="{ACCENT}">Three rules that are easy to miss</text>')
for i,l in enumerate(["POTA itself has no antenna, tree, stake or footprint rule at all &#8212; it defers entirely to the land manager.",
                      "Ground stakes are frequently banned separately from tree attachment. Being allowed to hang a wire does not mean you may drive a peg.",
                      "36 CFR 2.1(a)(3) prohibits throwing objects down hillsides, which reaches arborist throw weights on summits."]):
    a(f'<text x="112" y="{GY+60+i*26}" font-size="15" fill="{INK_MID}">&#8226;&#160;&#160;{l}</text>')
a(f'<text x="60" y="{H-16}" font-size="13" fill="{INK_SOFT}">Sourced to the POTA rules, 36 CFR, and the Superintendent&#8217;s Compendium mechanism. Always check the specific unit &#8212; the same agency gives opposite answers.</text>')
a('</g></svg>')
open(os.path.join(OUT,"D15-siting-tree.svg"),"w").write("\n".join(o))
print("D13 and D15 written")
