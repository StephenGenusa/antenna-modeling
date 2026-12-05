import math
mu0=4e-7*math.pi
def delta(rho,mur,f): return math.sqrt(rho/(math.pi*f*mu0*mur))
def Rs(rho,mur,f): return rho/delta(rho,mur,f)
f=7.1e6
mats=[("Copper (annealed)",1.724e-8,1),("Aluminium 6061-T6",4.01e-8,1),("Aluminium 6063-T832",3.32e-8,1),
      ("Zinc",5.9e-8,1),("Stainless 304 (non-magnetic)",7.2e-7,1),
      ("Mild/low-carbon steel mu_r=50",1.6e-7,50),("Mild/low-carbon steel mu_r=100",1.6e-7,100),
      ("Mild/low-carbon steel mu_r=200",1.6e-7,200),("Mild/low-carbon steel mu_r=500",1.6e-7,500)]
print(f"=== At {f/1e6} MHz ===")
print(f"{'material':34s}{'rho(ohm-m)':>12s}{'mu_r':>6s}{'delta(um)':>11s}{'Rs(mohm/sq)':>13s}{'xAl6061':>9s}")
al=Rs(4.01e-8,1,f)
for n,rho,mur in mats:
    print(f"{n:34s}{rho:12.3e}{mur:6d}{delta(rho,mur,f)*1e6:11.2f}{Rs(rho,mur,f)*1e3:13.4f}{Rs(rho,mur,f)/al:9.1f}")

print()
print("=== R per foot for real sections at 7.1 MHz (R = Rs/(2*pi*a)) ===")
secs=[("3/8-16 threaded rod, steel mu_r=100",0.375,1.6e-7,100),
      ("3/8-16 threaded rod, steel mu_r=200",0.375,1.6e-7,200),
      ("1/4-20 threaded rod, steel mu_r=100",0.250,1.6e-7,100),
      ("1/2-13 threaded rod, steel mu_r=100",0.500,1.6e-7,100),
      ("3/8 in stainless 304 rod (mu_r=1)",0.375,7.2e-7,1),
      ("3/8 in aluminium rod",0.375,4.01e-8,1),
      ("1 in aluminium tube",1.000,4.01e-8,1),
      ("3/4 in aluminium tube",0.750,4.01e-8,1),
      ("1-1/4 in aluminium tube",1.250,4.01e-8,1)]
for n,dia_in,rho,mur in secs:
    a=dia_in*0.0254/2
    R_m=Rs(rho,mur,f)/(2*math.pi*a)
    print(f"{n:38s} R = {R_m:8.5f} ohm/m = {R_m*0.3048:8.5f} ohm/ft")

print()
print("=== dB cost of substituting steel rod for Al tube in lower section ===")
def Rft(dia_in,rho,mur):
    a=dia_in*0.0254/2
    return Rs(rho,mur,f)/(2*math.pi*a)*0.3048
steel=Rft(0.375,1.6e-7,100); alu=Rft(1.0,4.01e-8,1)
print(f"3/8 steel rod {steel:.4f} ohm/ft ; 1in Al tube {alu:.4f} ohm/ft ; ratio {steel/alu:.0f}x")
for L in [1,2,3,4,6]:
    dR=(steel-alu)*L
    for base in [(8,4,5,"Rrad8 Q100coil4 Rg5 => 17"),(8,4,10,"Rrad8 Q100coil4 Rg10 => 22"),(8,1.33,2,"Rrad8 Q300coil1.3 Rg2 => 11.3")]:
        rr,rc,rg,lbl=base
        tot=rr+rc+rg
        print(f"  {L} ft rod: +{dR:.3f} ohm -> {lbl}: loss {10*math.log10((tot+dR)/tot):.3f} dB")
    print()

print("=== Zinc plating: is it thick enough to carry the current? ===")
for fr in [1.8e6,3.6e6,7.1e6,14.2e6,28.5e6]:
    d=delta(5.9e-8,1,fr)*1e6
    print(f" f={fr/1e6:5.2f} MHz  zinc skin depth = {d:6.2f} um ; ASTM B633 Fe/Zn 5 = 5um = {5/d:.2f} delta, Fe/Zn 8 = {8/d:.2f} delta, Fe/Zn 25 = {25/d:.2f} delta")
