import math
print("=== 17 ft whip: electrical length & short-monopole Rrad ===")
h_ft=17.0; h_in=204.0
for f in [7.1,10.125,14.2,18.1,21.3,24.94,28.5]:
    lam_ft=983.6/f
    frac=h_ft/lam_ft
    deg=frac*360
    Rr_arrl=273*(h_in*f)**2*1e-8
    Rr_tri=40*math.pi**2*frac**2
    # Zin reactance via transmission-line approx, a=0.008 m avg radius
    h_m=h_ft*0.3048; a=0.008
    Z0=60*(math.log(2*h_m/a)-1)
    X = -Z0/math.tan(math.radians(deg)) if deg<90 else Z0/math.tan(math.radians(180-deg))
    print(f"f={f:6.3f} lam={lam_ft:6.1f}ft frac={frac:.4f}lam deg={deg:5.1f} Rr_ARRL={Rr_arrl:6.2f} Rr_tri={Rr_tri:6.2f} Z0={Z0:.0f} X={X:8.1f}")

print()
print("=== ARRL Table1 8-ft whip: base vs center, efficiency & dB ===")
# f, base RR, base FeedR, center RR, center FeedR
rows=[(1.8,0.1,23,0.2,34),(3.8,0.35,16,0.8,22),(7.2,1.35,15,3.0,19),
      (10.1,2.8,12,5.8,18),(14.2,5.7,12,11.0,19),(18.1,10.0,14,19.0,22),(21.25,14.8,16,27.0,29)]
for f,br,bf,cr,cf in rows:
    eb=br/bf*100; ec=cr/cf*100
    print(f"{f:6.2f} MHz  Rr ratio C/B={cr/br:4.2f}x  eff base={eb:5.2f}% ({10*math.log10(eb/100):6.2f} dB)  eff ctr={ec:5.2f}% ({10*math.log10(ec/100):6.2f} dB)  net adv={10*math.log10(ec/eb):5.2f} dB")

print()
print("=== Worked example: Rrad=8, XL=+j400 ===")
for Q in [50,100,150,200,300,400]:
    Rc=400/Q
    for Rg in [0,5,10,25]:
        tot=8+Rc+Rg
        eff=8/tot
        print(f" Q={Q:3d} Rc={Rc:5.2f}  Rg={Rg:2d}  Rfeed={tot:6.2f}  eff={eff*100:5.1f}%  {10*math.log10(eff):6.2f} dB")
    print()

print("=== Required L for +j400 at 7.1 MHz ===")
print(f" L = {400/(2*math.pi*7.1e6)*1e6:.2f} uH")
for X in [350,370,400,750,800]:
    print(f" X={X} -> L={X/(2*math.pi*7.1e6)*1e6:.2f} uH")
