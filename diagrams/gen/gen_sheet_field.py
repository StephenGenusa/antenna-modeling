#!/usr/bin/env python3
"""Field Deploy card - two 5.5x8.5 in panels = one Letter sheet landscape, cut down the middle."""
import os
PAPER="#ffffff"; INK="#141413"; INK_MID="#46443f"; INK_SOFT="#78756f"
RULE="#c9c6bf"; ACCENT="#a83a22"; COOL="#27536b"; WARN="#8a5e12"; GOOD="#3f5f33"
FONT="DejaVu Sans, Liberation Sans, sans-serif"
PW,PH=528,816; W,H=PW*2,PH
o=[];a=o.append
a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">')
a(f'<rect width="{W}" height="{H}" fill="{PAPER}"/><g font-family="{FONT}">')
a(f'<line x1="{PW}" y1="0" x2="{PW}" y2="{H}" stroke="{RULE}" stroke-width="1" stroke-dasharray="6 5"/>')

def sec(ox,y,title,col,items,w=None):
    w = w or (PW-40)
    a(f'<text x="{ox+20}" y="{y}" font-size="14.4" font-weight="700" fill="{col}">{title}</text>')
    top=y+6; cy=top+15; ops=[]
    for it in items:
        k=it[0]
        if k=='rule': ops.append(('rule',cy-9)); cy+=6
        elif k=='gap': cy+=it[1]
        elif k=='r': ops.append(('r',cy,it[1],it[2] if len(it)>2 else False)); cy+=15.4
        else: ops.append(('t',cy,it[1],it[2],it[3],it[4])); cy+=it[2]+5.6
    hgt=cy-top+2
    a(f'<rect x="{ox+20}" y="{top}" width="{w}" height="{hgt:.0f}" rx="3" fill="{col}" fill-opacity="0.06" stroke="{col}" stroke-width="1.3"/>')
    for op in ops:
        if op[0]=='rule': a(f'<line x1="{ox+27}" y1="{op[1]}" x2="{ox+13+w}" y2="{op[1]}" stroke="{RULE}" stroke-width="1"/>')
        elif op[0]=='r':
            cx=ox+27
            for (t,wd,sz) in op[2]:
                a(f'<text x="{cx}" y="{op[1]}" font-size="{sz}" fill="{INK if op[3] else INK_MID}" font-weight="{"700" if op[3] else "400"}">{t}</text>'); cx+=wd
        else:
            _,yy,txt,sz,col2,bold=op
            a(f'<text x="{ox+27}" y="{yy}" font-size="{sz}" fill="{col2}" font-weight="{"700" if bold else "400"}">{txt}</text>')
    return top+hgt+14
T=lambda t,s=10.4,c=INK_MID,b=False:('t',t,s,c,b)

# ============ FRONT: DEPLOY ============
O=0
a(f'<text x="{O+20}" y="30" font-size="19.0" font-weight="700" fill="{INK}">FIELD DEPLOY</text>')
a(f'<text x="{O+PW-20}" y="30" font-size="9.8" fill="{INK_SOFT}" text-anchor="end">FRONT &#183; how to put it up</text>')
a(f'<line x1="{O+20}" y1="37" x2="{O+PW-20}" y2="37" stroke="{INK}" stroke-width="2"/>')
y=56
y=sec(O,y,"SEQUENCE &#8212; the order is the trick",ACCENT,[
 T("1.  Pick the spot. Check what THIS park allows.",10.9,INK,True),
 T("2.  GROUND SYSTEM FIRST &#8212; before anything else.",10.9,ACCENT,True),
 T("3.  Riser up. Guy it.",10.9,INK,True),
 T("4.  Whip, coil, feedpoint. Check thread pitch.",10.9,INK,True),
 T("5.  Choke at feedpoint. Coax away perpendicular.",10.9,INK,True),
 T("6.  NOW tune. Cut long, fold back.",10.9,ACCENT,True),
 ('gap',3),
])
y=sec(O,y,"RADIAL TIP HEIGHT (ft)",GOOD,[
 ('r',[("Band",59,9.8),("0.03&#955;",77,9.8),("0.05&#955;",77,9.8),("0.1&#955;",70,9.8)],True),('rule',),
 ('r',[("80 m",59,10.3),("7.9",77,10.3),("13",77,10.3),("26",70,10.3)]),
 ('r',[("40 m",59,10.3),("4.1",77,10.3),("6.9",77,10.3),("14",70,10.3)],True),
 ('r',[("20 m",59,10.3),("2.1",77,10.3),("3.5",77,10.3),("7.0",70,10.3)],True),
 ('r',[("15 m",59,10.3),("1.4",77,10.3),("2.3",77,10.3),("4.6",70,10.3)]),
 ('r',[("10 m",59,10.3),("1.0",77,10.3),("1.7",77,10.3),("3.5",70,10.3)]),
 ('gap',3),
 T("Tip height decouples you. Single radial &#8594; use 0.1&#955;.",9.6),
])
y=sec(O,y,"RADIALS",COOL,[
 T("ELEVATE THEM. 4 elevated &#8776; 64 on the ground.",10.9,ACCENT,True),
 T("1 radial: 0.77 dB toward it, 3.34 dB OFF THE BACK.",10.1),
 T("Only TWO? Put them OPPOSITE, not at 90&#176; &#8212; in line they cancel.",10.3,GOOD,True),
 T("PRECUT radials per band. TUNE WITH THE WHIP, not the radials.",10.1,GOOD,True),
 T("Radial ft: 40m 33 &#183; 30m 23.5 &#183; 20m 16.5 &#183; 17m 12.5 &#183; 15m 10.2 &#183; 10m 6.4",9.8,COOL),
 T("Those are ends SLOPED to ~20 in. FLAT at 5 ft: 246/f (10 m = 8.7 ft).",9.4,INK_SOFT),
 T("Write down the whip length per band &#8212; next time is a recall, not a tune.",9.6,COOL,True),
 T("PEAK gain barely moves; loss is BEHIND you. 1 radial = 4x as twitchy.",9.6,ACCENT,True),
 T("40 m radials are a HALF WAVE on 20 m &#8212; carry a 20 m set (16.5 / 17.4 flat).",10.0,ACCENT,True),
 T("No ground stake at the junction &#8212; 0.5 dB WORSE (NEC).",10.1,ACCENT,True),
])
y=sec(O,y,"GROUND SCREEN OR CLOTH &#8212; 4&#215;6 ft panels",WARN,[
 ('r',[("Band",62,9.8),("0.1&#955; radius",101,9.8),("Area",88,9.8),("Cloths",66,9.8)],True),('rule',),
 ('r',[("20 m",62,10.3),("7 ft",101,10.3),("152 ft&#178;",88,10.3),("6",66,10.3)]),
 ('r',[("10 m",62,10.3),("3.5 ft",101,10.3),("37 ft&#178;",88,10.3),("1.5",66,10.3)],True),
 ('gap',3),
 T("What a cloth BUYS (ARRL V1 Fig 3.19): 1 panel = +1.2 dB on 10 m,",9.6,WARN,True),
 T("+0.8 on 20 m, +0.0 on 80 m. Max any screen can give a &#955;/4 whip: 2.8 dB.",9.6,WARN,True),
 T("Bond every 6&#8211;12&#8221;. One hook-and-loop closure = 35x the cloth.",9.4),
])
y=sec(O,y,"GEOMETRY &#8212; shape matters far less than height",COOL,[
 T("Base at ground, tips raised 48&#8221;:  &#8722;0.47 dB",10.4,INK,True),
 T("Half-length radials + inductor:  &#8722;0.36 dB",10.4,INK,True),
 T("Four radials lying ON the ground:  &#8722;5.19 dB",10.4,ACCENT,True),
 T("Off the ground ~5 dB. Shape under 1 dB.",9.4,COOL,True),
])
a(f'<text x="{O+20}" y="{PH-16}" font-size="9.2" fill="{INK_SOFT}">Ground system first. Tune last. Count your stakes before you leave.</text>')

yf=y
# ============ BACK: DECIDE AND FIX ============
O=PW
a(f'<text x="{O+20}" y="30" font-size="19.0" font-weight="700" fill="{INK}">FIELD DEPLOY</text>')
a(f'<text x="{O+PW-20}" y="30" font-size="9.8" fill="{INK_SOFT}" text-anchor="end">BACK &#183; should I, and why is it wrong</text>')
a(f'<line x1="{O+20}" y1="37" x2="{O+PW-20}" y2="37" stroke="{INK}" stroke-width="2"/>')
y=56
y=sec(O,y,"WHICH RADIATOR? (&#955;/4 &#183; 5/8 &#955; &#183; EFHW)",COOL,[
 T("40 m + tree/mast &#8594; EFHW/wire wins high angles (45&#8211;90&#176;).",10.1,GOOD,True),
 T("No tree: &#955;/4 whip (80&#8211;6 m); 5/8 &#955; on 12/10 m (24.7/21.8 ft).",10.1,COOL,True),
 T("EFHW choke rule: choke at box ONLY with counterpoise",9.9,ACCENT,True),
 T("(13 ft 40/20 m, 7 ft 15/10 m); NEVER choke at box alone.",9.9,ACCENT,True),
 T("POTA has NO antenna rule. Stakes governed separately.",9.5,INK_MID),
])
y=sec(O,y,"SWR MISBEHAVING? IN THIS ORDER",ACCENT,[
 T("1.  Move the coax. Does SWR shift?",10.9,INK,True),
 T("     &#8594; common-mode. Choke at the FEEDPOINT.",9.8,ACCENT),
 T("2.  Touch one radial. Does it shift?",10.9,INK,True),
 T("     &#8594; too few radials. Add more, shorter.",9.8,ACCENT),
 T("3.  Is the dip broad and shallow?",10.9,INK,True),
 T("     &#8594; that is LOSS, not a good match.",9.8,ACCENT),
 T("4.  Using a tuner? FEEL IT after a long transmission.",10.9,INK,True),
 T("     &#8594; warm = watts. Ten tunings of ONE load all read 1:1,",9.8,ACCENT),
 T("     spanning 0.17&#8211;8.5 dB. Use the SMALLEST inductance.",9.6,ACCENT),
])
y=sec(O,y,"TRIMMING &#8212; FOLD, DO NOT CUT",GOOD,[
 T("Fold the tail back PARALLEL, 1&#8211;2 cm clear, secured.",10.9,INK,True),
 T("Do NOT twist it around the wire. NEVER coil it.",10.9,ACCENT,True),
 T("Per inch off EVERY radial, 40 m: 1 &#8776; 9 kHz &#183; 2 &#8776; 6 &#183; 4 &#8776; 3",10.3),
 T("Tuned in the folded configuration ONLY.",10.3),
 T("Retune if you move the ground system or the height.",10.3),
])
y=sec(O,y,"SAFETY &#8212; RADIAL TIP VOLTAGE (V RMS)",ACCENT,[
 ('r',[("Radials",68,9.8),("5 W",64,9.8),("100 W",72,9.8),("1 kW",60,9.8)],True),('rule',),
 ('r',[("1",68,10.3),("416",64,10.3),("1,860",72,10.3),("5,880",60,10.3)],True),
 ('r',[("2",68,10.3),("208",64,10.3),("930",72,10.3),("2,940",60,10.3)]),
 ('r',[("3",68,10.3),("139",64,10.3),("620",72,10.3),("1,960",60,10.3)]),
 ('r',[("4",68,10.3),("104",64,10.3),("465",72,10.3),("1,470",60,10.3)]),
 ('gap',3),
 T("ONE radial at 100 W &#8776; FOUR at legal limit. QRP is not safe.",9.8,ACCENT,True),
 T("Sounds high? A half-wave DIPOLE at 5 W is ~200 V at its tips.",9.4),
 T("Insulator at every tip. Solder ball over the end. Rope it off.",9.8,ACCENT),
 T("A folded tail makes the FOLD the high-voltage end. Flag guys.",10.1),
 T("Look UP before extending a 17 ft whip. POWER LINES.",10.3,ACCENT,True),
])
y=sec(O,y,"PACK CHECK",COOL,[
 T("COAX % power lost, 25/50 ft, on 20 m: LMR-400 3/5 &#183; RG-213 4/8 &#183;",9.3,ACCENT,True),
 T("RG-8X 8/15 &#183; RG-58 9/18 &#183; RG-174 16/30. On 10 m roughly double.",9.3,ACCENT,True),
 T("Length: choke first, then SHORT. 28&#8211;30 ft clears &#955;/2 on all bands",9.3,GOOD,True),
 T("(free-space &#955;, no VF); 25 and 50 ft both sit near one.",9.3,GOOD,True),
 T("Radials on winders &#183; screen/cloth &#183; stakes &#183; riser &#183; guys &#183; tensioners",9.6),
 T("Whip &#183; coil &#183; thread adapters &#183; insulators &#183; choke &#183; coax &#183; analyser",9.6),
])
a(f'<text x="{O+20}" y="{PH-16}" font-size="9.2" fill="{INK_SOFT}">CONFIG A = &#955;/4 whip on 20/15/10, no coil. CONFIG B = loaded, 40/80.</text>')
a('</g></svg>')
open(os.path.join(os.path.dirname(__file__),"..","..","cheatsheet-field-deploy.svg"),"w").write("\n".join(o))
print(f"front ends {yf:.0f}, back ends {y:.0f}, panel height {PH}  -> {'FITS' if max(yf,y)<PH-20 else 'OVERFLOW'}")
