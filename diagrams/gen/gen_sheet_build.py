#!/usr/bin/env python3
"""Build Bench cheatsheet - US Letter portrait, one side. Boxes are sized from content."""
import os
PAPER="#ffffff"; INK="#141413"; INK_MID="#4a4845"; INK_SOFT="#7d7a75"
RULE="#c9c6bf"; ACCENT="#a83a22"; COOL="#27536b"; WARN="#8a5e12"; GOOD="#3f5f33"
FONT="DejaVu Sans, Liberation Sans, sans-serif"
W,H=816,1056; M=30; CW=366; L=M; R=M+CW+24
o=[];a=o.append

def esc(t): return t
def section(x, y, title, tcol, items):
    """items: list of ('h',text) header row | ('r',[(text,width,size)]) | ('t',text,size,colour,bold) | ('rule',) | ('gap',px)"""
    a(f'<text x="{x}" y="{y}" font-size="12" font-weight="700" fill="{tcol}">{title}</text>')
    top=y+6; cy=top+15
    ops=[]
    for it in items:
        k=it[0]
        if k=='rule': ops.append(('rule',cy-9)); cy+=6
        elif k=='gap': cy+=it[1]
        elif k=='r':
            ops.append(('r',cy,it[1],it[2] if len(it)>2 else False)); cy+=14
        else:
            _,txt,sz,col,bold=it
            ops.append(('t',cy,txt,sz,col,bold)); cy+=sz+5.2
    hgt=cy-top+2
    a(f'<rect x="{x}" y="{top}" width="{CW}" height="{hgt:.0f}" rx="3" fill="{tcol}" fill-opacity="0.06" stroke="{tcol}" stroke-width="1.3"/>')
    for op in ops:
        if op[0]=='rule':
            a(f'<line x1="{x+8}" y1="{op[1]}" x2="{x+CW-8}" y2="{op[1]}" stroke="{RULE}" stroke-width="1"/>')
        elif op[0]=='r':
            cx=x+8
            for (t,wd,sz) in op[2]:
                a(f'<text x="{cx}" y="{op[1]}" font-size="{sz}" fill="{INK if op[3] else INK_MID}" font-weight="{"700" if op[3] else "400"}">{t}</text>')
                cx+=wd
        else:
            _,yy,txt,sz,col,bold=op
            a(f'<text x="{x+8}" y="{yy}" font-size="{sz}" fill="{col}" font-weight="{"700" if bold else "400"}">{txt}</text>')
    return top+hgt+13

a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">')
a(f'<rect width="{W}" height="{H}" fill="{PAPER}"/><g font-family="{FONT}">')
a(f'<text x="{M}" y="34" font-size="21" font-weight="700" fill="{INK}">PORTABLE HF ANTENNAS &#183; BUILD BENCH</text>')
a(f'<text x="{W-M}" y="34" font-size="10" fill="{INK_SOFT}" text-anchor="end">v2.0 &#183; &#955;/4, 5/8 &#955; &amp; EFHW &#183; decisions at home</text>')
a(f'<line x1="{M}" y1="42" x2="{W-M}" y2="42" stroke="{INK}" stroke-width="2"/>')

T=(lambda t,s=9.5,c=INK_MID,b=False:('t',t,s,c,b))
# ================= LEFT =================
y=60
y=section(L,y,"THREADS &#8212; check the pitch, not the look",ACCENT,[
 ('r',[("Thread",96,9),("Major &#8709;",64,9),("Pitch",56,9),("Where",120,9)],True),('rule',),
 ('r',[("3/8&#8221;-24 UNF",96,9.5),("0.3750&#8221;",64,9),("24 TPI",56,9),("US antenna standard",120,9)]),
 ('r',[("3/8&#8221;-16 UNC",96,9.5),("0.3750&#8221;",64,9),("16 TPI",56,9),("all-thread; tripod",120,9)]),
 ('r',[("M10&#215;1.0",96,9.5),("0.3937&#8221;",64,9),("1.0 mm",56,9),("Gabil, Japanese",120,9)]),
 ('r',[("M10&#215;1.5",96,9.5),("0.3937&#8221;",64,9),("1.5 mm",56,9),("China-made whips",120,9)]),
 ('gap',4),
 T("Cross-threading pairs: 3/8-24 vs 3/8-16 &#183; 3/8-24 vs M10&#215;1.0",9,ACCENT,True),
 T("&#183; M10&#215;1.0 vs M10&#215;1.5 (Gabil warns about this one by name)",9,ACCENT,True),
 T("M10&#215;1.25 is not used in ham gear. &#8220;M10&#8221; with no pitch is the hazard.",9),
 T("The thread belongs to the PART, not the brand. Gabil ships 3/8-24, M10,",9,ACCENT,True),
 T("and products with BOTH (GRA-RPG: 3/8-24 mount + M10 whip). Count adapters.",9,ACCENT,True),
])
y=section(L,y,"RISER STIFFNESS &#8212; 5 ft section",COOL,[
 ('r',[("Material",176,9),("E&#183;I lb&#183;in&#178;",78,9),("Weight",50,9),("RF",40,9)],True),('rule',),
 ('r',[("1&#8221; Sch40 PVC",176,9.5),("34,900",78,9.5),("1.6 lb",50,9.5),("clear",40,8.5)]),
 ('r',[("1-1/4&#8221; Sch40 PVC",176,9.5),("77,900",78,9.5),("2.0 lb",50,9.5),("clear",40,8.5)]),
 ('r',[("1-1/2&#8221; furniture PVC",176,9.5),("124,000",78,9.5),("2.5 lb",50,9.5),("clear",40,8.5)],True),
 ('r',[("2&#8221; Sch40 PVC",176,9.5),("266,300",78,9.5),("3.3 lb",50,9.5),("clear",40,8.5)]),
 ('r',[("1&#8221; OD 1/16&#8221; alu",176,9.5),("203,100",78,9.5),("1.1 lb",50,9.5),("CONDUCTOR",40,8)],True),
 ('r',[("1&#8221; OD 1/8&#8221; fibreglass",176,9.5),("134,200",78,9.5),("1.3 lb",50,9.5),("clear",40,8.5)]),
 ('gap',4),
 T("1-1/2&#8221; is 3.55&#215; stiffer than 1&#8221; for 0.9 lb.",9.5,COOL,True),
 T("GUY IT FIRST &#8212; one guy set beats any material upgrade, and weighs nothing.",9,COOL),
])
y=section(L,y,"CHOKE RECIPE &#8212; K9YC 2018 Cookbook",GOOD,[
 T("2.4&#8221; (61 mm) Fair-Rite #31 toroid, p/n 2631803802",10.5,INK,True),
 T("13 turns RG400 &#8594; &#8805;5 k&#937; on 80 / 40 / 30 / 20 m",11,GOOD,True),
 T("Single band: 160m 18t &#183; 80m 16t &#183; 40m 14t &#183; 30m 14t",9),
 T("20m 13t &#183; 15m 11t &#183; 10m 10t",9),
 T("#31 not #43 for HF. Toroid, not beads &#8212; impedance goes as turns&#178;.",9),
 T("Target 5 k&#937;, not 500 &#937;. Every doubling of Z = 6 dB less feedline noise.",9),
 T("Feedpoint choke is mandatory on verticals &#8212; keeps coax from",9,GOOD,True),
 T("becoming radial #2. EFHW: choke where counterpoise ends (13 ft",9,GOOD,True),
 T("40/20 m, 7 ft 15/10 m) &#8212; NEVER choke at box with NO wire.",9,ACCENT,True),
])
y=section(L,y,"MOUNT REINFORCEMENT &#8212; ranked",WARN,[
 T("1.&#160; Hardwood plug in the pipe end, stud THROUGH it &#8212; best",9.5,INK,True),
 T("2.&#160; Aluminium sleeve epoxied into the top 6&#8221;",9.5),
 T("3.&#160; End cap + large fender washers or backing plates",9.5),
 T("4.&#160; Plate mount clamped AROUND the pipe, not bolted through it",9.5),
 ('gap',3),
 T("One bolt on one hole = 0.07 in&#178; of bearing. A plug spreads it over square inches.",9,WARN),
])
# ================= RIGHT =================
y2=60
y2=section(R,y2,"RADIALS &#8212; more and shorter beats fewer and longer",COOL,[
 T("ELEVATED: 4 is plenty &#8212; within 0.2 dB of 64 on the ground.",10.5,INK,True),
 T("1 radial costs 0.77 dB toward it, 3.34 dB off the back",9.5),
 T("(QEX 3/2009 T3). ON THE GROUND is the fallback case:",9.5),
 T("then 8-16 short radials, per QST 3/2010 T1.",9.5),
 T("33 ft radials are &#189;&#955; on 20 m &#8212; cut a 20 m set (17.4 ft flat).",9.5,ACCENT,True),
 T("Wire #20&#8211;#24 stranded insulated. Gauge barely matters; count does.",9.5),
 T("Separate winders, not one bundle &#8212; you will thank yourself.",9.5),
 ('gap',3),
 T("Do NOT run a wire from the radial junction to a ground stake:",9,ACCENT,True),
 T("modelled 0.5 dB WORSE (NEC), and it increases current asymmetry.",9,ACCENT),
])
y2=section(R,y2,"ELEVATED RADIAL TIP HEIGHT",GOOD,[
 ('r',[("Band",56,9),("0.03&#955; min",84,9),("0.05&#955; rec.",84,9),("0.1&#955; best",70,9)],True),('rule',),
 ('r',[("160 m",56,9.5),("16 ft",84,9.5),("27 ft",84,9.5),("53 ft",70,9.5)]),
 ('r',[("80 m",56,9.5),("7.9",84,9.5),("13",84,9.5),("26",70,9.5)]),
 ('r',[("60 m",56,9.5),("5.5",84,9.5),("9.2",84,9.5),("18",70,9.5)]),
 ('r',[("40 m",56,9.5),("4.1",84,9.5),("6.9",84,9.5),("14",70,9.5)],True),
 ('r',[("30 m",56,9.5),("2.9",84,9.5),("4.9",84,9.5),("9.7",70,9.5)]),
 ('r',[("20 m",56,9.5),("2.1",84,9.5),("3.5",84,9.5),("7.0",70,9.5)],True),
 ('r',[("17 m",56,9.5),("1.6",84,9.5),("2.7",84,9.5),("5.4",70,9.5)]),
 ('r',[("15 m",56,9.5),("1.4",84,9.5),("2.3",84,9.5),("4.6",70,9.5)]),
 ('r',[("12 m",56,9.5),("1.2",84,9.5),("2.0",84,9.5),("4.0",70,9.5)]),
 ('r',[("10 m",56,9.5),("1.0",84,9.5),("1.7",84,9.5),("3.5",70,9.5)]),
 ('gap',3),
 T("Tip height decouples you. Feedpoint height is worth ~0.5 dB.",9),
 T("Single radial? Use the 0.1&#955; column. Multiband? Size for the lowest band.",9),
])
y2=section(R,y2,"LOADING COIL",WARN,[
 T("R_coil = X_L / Q.   On 40 m the whip needs about +j400 &#937;:",10,INK,True),
 T("Q = 100 &#8594; 4.0 &#937; of loss      Q = 300 &#8594; 1.3 &#937;",10,INK,True),
 T("High Q = large diameter, air-wound, heavy gauge, spaced turns.",9.5),
 T("ARRL: 8.6 &#181;H = 16 turns of #14 on a 2&#8221; form, 2&#8221; long.",9.5),
 T("R_rad at ~19 ft (Sevick QST 3/1973, measured):",9.5,INK,True),
 T("base 7.5 &#937; &#183; midpoint 16.5 &#183; 3/4-point 22 &#183; TOP HAT 23.5 &#937;",9.5,GOOD,True),
 ('gap',3),
 T("Tripling Q buys 1.4 dB over perfect ground &#8212; but only 0.35 dB",9,ACCENT,True),
 T("over a poor one. Fix the ground before you buy the better coil.",9,ACCENT),
 ('gap',2),
 T("Above 20 m: collapse whip, or 12/10 m 5/8 &#955; (24.7/21.8 ft) + base coil.",9,WARN,True),
])
y2=section(R,y2,"CUT AND TRIM",ACCENT,[
 T("Cut 2&#8211;3% LONG. Deploy at final geometry. Then fold to resonance.",10,INK,True),
 T("Fold back parallel, 1&#8211;2 cm clear, secured so spacing cannot change.",9.5),
 T("Do NOT twist it around the wire. NEVER coil it &#8212; that is an inductor.",9.5),
 T("Tuned in the folded configuration only. Unfold it and the tuning goes.",9.5),
 ('gap',3),
 T("Per inch off EVERY radial, 40 m:  1 radial &#8776; 9 kHz  &#183;  2 &#8776; 6  &#183;  4 &#8776; 3",9.5,INK,True),
])
# ================= FULL WIDTH: PARTS =================
yb=max(y,y2)
a(f'<text x="{L}" y="{yb}" font-size="12" font-weight="700" fill="{INK}">PARTS &#8212; verified, including two that are commonly mis-listed</text>')
top=yb+6; cy=top+15
rows=[("Formufit 1-1/2&#8221; &#215; 5 ft furniture-grade PVC","1.900&#8221; OD, 1.610&#8221; ID. UV-stabilised, no printed lettering.",INK_MID),
      ("Everbilt 3/8&#8221; &#215; 3 ft FINE threaded rod","24 TPI confirmed by derivation (3/8&#8221; UNF is 24 TPI). Home Depot blocks price checks.",INK_MID),
      ("Coil riser: Hustler MO-3 $54.99, or ER1B $29.99","MO-3 = 54&#8221; alu, 5.9 oz, non-folding (MO-1/MO-2 FOLD). ER1B = 12&#8221; stackable. Both 3/8&#8221;-24 male.",GOOD),
      ("Fair-Rite #31 toroid, p/n 2631803802","The choke core. One is enough for 80 through 20 m.",GOOD),
      ("CamJam XT aluminium &#8212; ASIN B00KSKY0KS","WLL 280 lb. NOT B082YS61HB: that is the plastic 4-pack with no rated WLL.",ACCENT),
      ("SO-239 stud mount, 3/8&#8221;-24","NOT B0785MC7VH: that ASIN is a Workman QRCS3 mirror mount, about $28.",ACCENT)]
hgt=15+len(rows)*14+14
a(f'<rect x="{L}" y="{top}" width="{W-2*M}" height="{hgt}" rx="3" fill="{INK}" fill-opacity="0.05" stroke="{INK}" stroke-width="1.3"/>')
a(f'<text x="{L+8}" y="{cy}" font-size="9" font-weight="700" fill="{INK}">Part</text>')
a(f'<text x="{L+306}" y="{cy}" font-size="9" font-weight="700" fill="{INK}">Note</text>')
a(f'<line x1="{L+8}" y1="{cy+5}" x2="{W-M-8}" y2="{cy+5}" stroke="{RULE}" stroke-width="1"/>')
cy+=19
for pt,nt,col in rows:
    a(f'<text x="{L+8}" y="{cy}" font-size="9.5" fill="{col}">{pt}</text>')
    a(f'<text x="{L+306}" y="{cy}" font-size="9" fill="{col}">{nt}</text>')
    cy+=14
# ---------- LEDGER ----------
ly=cy+10
a(f'<text x="{L}" y="{ly}" font-size="12" font-weight="700" fill="{ACCENT}">WHERE TO SPEND YOUR NEXT OUNCE AND YOUR NEXT DOLLAR</text>')
lt=ly+4; ry=lt+14
led=[("GET THE RADIALS OFF THE GROUND","+5.19 dB","0","0","2 min",True),
     ("&#8230;or only the tips (base on the ground), INSTEAD","+4.7 dB","0","0","2 min",True),
     ("1 &#8594; 4 ELEVATED radials (NEC, by direction)","+0.77 to +3.34 dB","+2 oz","wire","3 min",True),
     ("Feedpoint choke","+0.25&#8211;0.5 TX, more on RX","4&#8211;8 oz","$15&#8211;30","1 min",False),
     ("Coil Q 100 &#8594; 300 over PERFECT / GOOD / POOR ground","+1.4 / +0.63 / +0.35 dB","&#8212;","$$","0",False),
     ("Aluminium coil riser instead of steel all-thread","+0.1 to +0.65 dB","&#8722;10.5 oz","$55","0",False)]
lh=15+len(led)*13+8
a(f'<rect x="{L}" y="{lt}" width="{W-2*M}" height="{lh}" rx="3" fill="{ACCENT}" fill-opacity="0.05" stroke="{ACCENT}" stroke-width="1.3"/>')
for t,x in (("Choice",8),("dB",330),("Ounces",470),("Dollars",560),("Minutes",650)):
    a(f'<text x="{L+x}" y="{ry}" font-size="9" font-weight="700" fill="{INK}">{t}</text>')
a(f'<line x1="{L+8}" y1="{ry+5}" x2="{W-M-8}" y2="{ry+5}" stroke="{RULE}" stroke-width="1"/>')
ry+=18
for nm,db,oz,dl,mn,hl in led:
    c=INK if hl else INK_MID; fw="700" if hl else "400"
    for t,x in ((nm,8),(db,330),(oz,470),(dl,560),(mn,650)):
        a(f'<text x="{L+x}" y="{ry}" font-size="9" fill="{c}" font-weight="{fw}">{t}</text>')
    ry+=13
a(f'<text x="{L}" y="{ry+8}" font-size="9" font-weight="700" fill="{ACCENT}">The cheapest, lightest and fastest interventions are also the biggest &#8212; and all three are in the ground system.</text>')

a(f'<line x1="{M}" y1="{H-46}" x2="{W-M}" y2="{H-46}" stroke="{INK}" stroke-width="1.5"/>')
a(f'<text x="{M}" y="{H-30}" font-size="10" font-weight="700" fill="{ACCENT}">The shorter your antenna, the more the ground system IS the antenna &#8212; which is a statement about CONFIG B.</text>')
a(f'<text x="{M}" y="{H-16}" font-size="8.5" fill="{INK_SOFT}">CONFIG A (20/15/10 m, whip at &#955;/4, no coil): R_rad 36.6 &#937;, 10 &#937; ground loss costs 1.05 dB. CONFIG B (40/80 m, loaded): R_rad 5.8 &#937;, the same 10 &#937; costs 4.35 dB.</text>')
a(f'<text x="{W-M}" y="{H-16}" font-size="8.5" fill="{INK_SOFT}" text-anchor="end">Field card is the companion sheet</text>')
a('</g></svg>')
open(os.path.join(os.path.dirname(__file__),"..","..","cheatsheet-build-bench.svg"),"w").write("\n".join(o))
bottom = ry + 8
limit  = H - 46 - 6
print(f"left col {y:.0f} | right col {y2:.0f} | parts block {cy:.0f} | "
      f"ledger bottom {bottom:.0f} | must clear {limit}")
assert bottom <= limit, f"BUILD SHEET OVERFLOWS: ledger bottom {bottom:.0f} > {limit} (over by {bottom-limit:.0f}px)"
print("fits")
