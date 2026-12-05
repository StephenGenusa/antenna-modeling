#!/usr/bin/env python3
"""D01 anatomy, D04 pattern skew, D09 top assembly, D10 setup sequence."""
import math, os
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
def ground(a,x0,x1,y):
    a(f'<line x1="{x0}" y1="{y}" x2="{x1}" y2="{y}" stroke="{INK}" stroke-width="2.5"/>')
    for x in range(int(x0),int(x1),16):
        a(f'<line x1="{x}" y1="{y}" x2="{x-8}" y2="{y+9}" stroke="{INK_SOFT}" stroke-width="1.2"/>')
def callout(a,x,y,w,col,t,lines):
    a(f'<rect x="{x}" y="{y}" width="{w}" height="{40+len(lines)*21}" rx="6" fill="{col}" fill-opacity="0.10" stroke="{col}" stroke-width="2"/>')
    a(f'<text x="{x+15}" y="{y+26}" font-size="16" font-weight="700" fill="{col}">{t}</text>')
    for i,l in enumerate(lines):
        a(f'<text x="{x+15}" y="{y+50+i*21}" font-size="14" fill="{INK_MID}">{l}</text>')

# ============================== D01 anatomy
W,H=1400,950
o,a=svg(W,H,"Every vertical is two halves. Most people only build one.",
        "The radiator gets all the attention. The return path is the half that decides how much of your power actually leaves.")
GY=620; FX=620; FY=GY-120
ground(a,90,960,GY)
# riser below the feedpoint
a(f'<line x1="{FX}" y1="{FY}" x2="{FX}" y2="{GY}" stroke="{INK_SOFT}" stroke-width="7"/>')
a(f'<text x="{FX-18}" y="{GY-46}" font-size="14" fill="{INK_MID}" text-anchor="end">riser</text>')
# radials as a symmetric perspective fan, all at feedpoint height
RX,RY=290,30
for th in (30,150,210,330):
    rr=math.radians(th)
    a(f'<line x1="{FX}" y1="{FY}" x2="{FX+RX*math.cos(rr):.0f}" y2="{FY+RY*math.sin(rr):.0f}" stroke="{COOL}" stroke-width="3.5"/>')
a(f'<ellipse cx="{FX}" cy="{FY}" rx="{RX}" ry="{RY}" fill="none" stroke="{COOL}" stroke-width="1.2" stroke-dasharray="5 5"/>')
# radiator and coil
a(f'<line x1="{FX}" y1="{FY}" x2="{FX}" y2="180" stroke="{INK}" stroke-width="6"/>')
a(f'<rect x="{FX-24}" y="330" width="48" height="72" rx="8" fill="{WARN}" fill-opacity="0.28" stroke="{WARN}" stroke-width="2.5"/>')
for yy in range(340,398,10):
    a(f'<line x1="{FX-24}" y1="{yy}" x2="{FX+24}" y2="{yy}" stroke="{WARN}" stroke-width="2"/>')
a(f'<circle cx="{FX}" cy="{FY}" r="9" fill="{ACCENT}"/>')
# feedline down and away to the radio
a(f'<path d="M{FX},{FY} L{FX-30},{FY+40} L{FX-30},{GY-16} L{250},{GY-16}" fill="none" stroke="{INK}" stroke-width="5"/>')
a(f'<rect x="170" y="{GY-40}" width="78" height="48" rx="4" fill="{INK_SOFT}" fill-opacity="0.25" stroke="{INK}" stroke-width="2"/>')
a(f'<text x="209" y="{GY-12}" font-size="13" fill="{INK}" text-anchor="middle">radio</text>')
# leaders
a(f'<line x1="{FX+8}" y1="250" x2="1000" y2="250" stroke="{ACCENT}" stroke-width="1.2"/>')
a(f'<line x1="{FX+26}" y1="366" x2="1000" y2="462" stroke="{WARN}" stroke-width="1.2"/>')
a(f'<line x1="{FX+RX-24}" y1="{FY+16}" x2="1000" y2="702" stroke="{COOL}" stroke-width="1.2"/>')
a(f'<line x1="370" y1="{GY-16}" x2="370" y2="800" stroke="{COOL}" stroke-width="1.2"/>')
callout(a,1000,198,390,ACCENT,"1 &#183; The radiator",
        ["The whip, plus a loading coil if the band","needs one. This is the part people buy.",
         "On 40 m a 17 ft whip is only 0.12&#955; tall &#8212;","radiation resistance about 6 &#937;."])
callout(a,1000,412,390,WARN,"2 &#183; The loading coil",
        ["Resonates the whip. Adds 400/Q &#937; of loss.","Q = 100 costs you 4 &#937;; Q = 300 costs 1.3 &#937;.",
         "Wrong component above 20 m &#8212; there the","whip is too LONG and must be collapsed."])
callout(a,1000,652,390,COOL,"3 &#183; The return path",
        ["Radials, a screen, or conductive cloth.","Current that goes up the whip has to come",
         "back down something. If you do not give it","a good conductor, it uses the dirt."])
callout(a,90,140,560,ACCENT,"The number that reframes everything",
        ["With about 6 &#937; of radiation resistance, 10 &#937; of ground loss costs 4.4 dB.","The same 10 &#937; costs a full-size quarter wave only 1.1 dB.",
         "The shorter your antenna, the more the ground system IS the antenna."])
callout(a,90,800,600,COOL,"4 &#183; The feedline",
        ["Carries power in &#8212; and without a choke it also","becomes an unplanned third element, radiating",
         "on transmit and collecting house noise on receive."])
a('</g></svg>')
open(os.path.join(OUT,"D01-anatomy.svg"),"w").write("\n".join(o))

# ============================== D04 pattern skew
W,H=1400,800
o,a=svg(W,H,"One radial does not make a ground plane. It makes a bent dipole.",
        "N6LF, QEX Mar/Apr 2009 Part 3, Table 3 &#8212; radials elevated 48 in. One radial against four, by direction.")
def polar(cx,cy,R,skew,title,note,col,radials):
    for f in (1.0,0.66,0.33):
        a(f'<circle cx="{cx}" cy="{cy}" r="{R*f:.0f}" fill="none" stroke="{RULE}" stroke-width="1"/>')
    for ang in range(0,360,45):
        rr=math.radians(ang)
        a(f'<line x1="{cx}" y1="{cy}" x2="{cx+R*math.cos(rr):.0f}" y2="{cy+R*math.sin(rr):.0f}" stroke="{RULE}" stroke-width="1"/>')
    pts=[]
    for k in range(181):
        th=k*2*math.pi/180
        g=1.0-skew*(1-math.cos(th))/2
        pts.append(f"{cx+R*g*math.cos(th):.1f},{cy+R*g*math.sin(th):.1f}")
    a(f'<polygon points="{" ".join(pts)}" fill="{col}" fill-opacity="0.12" stroke="{col}" stroke-width="3.5"/>')
    for ang in radials:
        rr=math.radians(ang)
        a(f'<line x1="{cx}" y1="{cy}" x2="{cx+(R+34)*math.cos(rr):.0f}" y2="{cy+(R+34)*math.sin(rr):.0f}" stroke="{INK}" stroke-width="3"/>')
    a(f'<circle cx="{cx}" cy="{cy}" r="6" fill="{INK}"/>')
    a(f'<text x="{cx}" y="{cy+R+56}" font-size="20" font-weight="700" fill="{col}" text-anchor="middle">{title}</text>')
    a(f'<text x="{cx}" y="{cy+R+80}" font-size="15" fill="{INK_MID}" text-anchor="middle">{note}</text>')
polar(390,330,190,0.55,"One radial","&#8722;0.77 dB toward it, &#8722;3.34 dB off the back",ACCENT,[0])
polar(1010,330,190,0.02,"Four radials","reference case &#8212; opposing pairs cancel, pattern round",GOOD,[0,90,180,270])
callout(a,90,640,1210,COOL,"If you are committed to one radial",
        ["Going 1 &#8594; 4 elevated radials buys 0.77&#8211;3.34 dB depending on direction, for about two ounces of wire &#8212; the best-value row in the ledger.",
         "Expect the tuning to drift with soil moisture, and know your pattern: strongest toward the radial. A second radial 180&#176; opposite restores most of the symmetry."])
a('</g></svg>')
open(os.path.join(OUT,"D04-pattern-skew.svg"),"w").write("\n".join(o))
print("D01, D04 written")
