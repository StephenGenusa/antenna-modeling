import math
log=math.log10
bands=[("80 m",3.6),("40 m",7.1),("30 m",10.125),("20 m",14.2),("17 m",18.1),("15 m",21.3),("12 m",24.94),("10 m",28.5)]
cats=[("City",76.8,27.7),("Residential",72.5,27.7),("Rural",67.2,27.7),("Quiet rural",53.6,28.6),("Galactic",52.0,23.0)]
print("Fam (dB above kT0b), ITU-R P.372-17 Table 1, Fam = c - d*log10(f_MHz)")
hdr="Band    f(MHz) "+"".join(f"{n:>13s}" for n,_,_ in cats)
print(hdr)
for b,f in bands:
    print(f"{b:7s} {f:6.2f} "+"".join(f"{c-d*log(f):13.1f}" for _,c,d in cats))

print()
print("=== S/N degradation from L dB of antenna loss, given external noise Fa and receiver NF ===")
def degr(Fa,NF,L):
    # noise at rx input: external attenuated by L (Fa-L) plus receiver NF. Signal down L.
    # SNR loss = 10log10( (10^((Fa-L)/10)+10^(NF/10)) / 10^((Fa-L)/10) )  ... relative to lossless case:
    n_lossy = 10**((Fa-L)/10)+10**(NF/10)
    n_ideal = 10**(Fa/10)+10**(NF/10)
    # signal down by L dB; noise ratio:
    return L - 10*log(n_ideal/n_lossy)
for NF in [10,13,17]:
    print(f"-- Receiver NF = {NF} dB --")
    for b,f in bands:
        for cname,c,d in [("Residential",72.5,27.7),("Rural",67.2,27.7),("Quiet rural",53.6,28.6)]:
            Fa=c-d*log(f)
            print(f"  {b:6s} {cname:12s} Fa={Fa:5.1f}  margin={Fa-NF:6.1f}  SNRloss@3dB={degr(Fa,NF,3):5.2f}  @6dB={degr(Fa,NF,6):5.2f}  @10dB={degr(Fa,NF,10):5.2f}")
    print()
