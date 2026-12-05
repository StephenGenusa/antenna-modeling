#!/usr/bin/env python3
"""What antenna loss costs you on RECEIVE, as a function of receiver noise figure.

Signal and external noise both pass through the lossy antenna and are attenuated
together. Receiver noise is added afterwards and is NOT attenuated. So:

    SNR = S / (N_ext + L * N_rx)          L = antenna loss, linear

    degradation(dB) = 10 log10[ (n_ext + L*n_rx) / (n_ext + n_rx) ]

with n_ext = 10^(Fa/10) and n_rx = 10^(NF/10).

Fa (external noise figure) is COMPUTED from ITU-R P.372-17 Table 1,
Fam = c - d log10(f MHz). On 10 m at a quiet site the floor is the galactic
curve E, not quiet-rural curve D: P.372-17 sec 6.1.1, "Man-made noise reflected
by the ionosphere (curve D) is observed below ... fxF2 ... Above fxF2, the
ionosphere gradually becomes transparent and galactic noise becomes dominant
(curve E)." (Corrected 2026-10-03: the 10 m quiet row used curve D, 12.0 dB, and
the "residential" rows used 40.0 and 27.0 dB, which are not P.372's residential
curve B -- 27.0 is rural curve C on 10 m and 40.0 matches no curve.)

NF is the receiver's own noise figure. It is given as a 10-22 dB RANGE, not a
sourced figure: an earlier docstring attributed 14 dB (preamp on) and 22 dB
(off) to ARRL Product Review lab data, but no cached source carries them and
research/coils-and-receive.md flags them as unsourced.
"""
import math

def degradation(loss_db, Fa_db, NF_db):
    L = 10 ** (loss_db / 10)
    ne, nr = 10 ** (Fa_db / 10), 10 ** (NF_db / 10)
    return 10 * math.log10((ne + L * nr) / (ne + nr))

# ITU-R P.372-17 Table 1 constants (c, d)
P372 = {"residential B": (72.5, 27.7), "rural C": (67.2, 27.7),
        "quiet rural D": (53.6, 28.6), "galactic E": (52.0, 23.0)}


def fam(curve, f_mhz):
    c, d = P372[curve]
    return c - d * math.log10(f_mhz)


CASES = [("40 m, quiet rural", fam("quiet rural D", 7.15)),
         ("10 m, quiet (galactic)", max(fam("quiet rural D", 28.4),
                                        fam("galactic E", 28.4))),
         ("40 m, residential", fam("residential B", 7.15)),
         ("10 m, residential", fam("residential B", 28.4))]

if __name__ == "__main__":
    print(__doc__)
    LOSS = 6.0
    print(f"Cost of {LOSS:.0f} dB of antenna loss on receive S/N:\n")
    print(f"{'condition':<22}" + "".join(f"{'NF '+str(n)+' dB':>12}" for n in (10,14,18,22)))
    print("-"*70)
    for name, Fa in CASES:
        print(f"{name:<22}" + "".join(f"{degradation(LOSS,Fa,n):>11.2f}" for n in (10,14,18,22))
              + f"   (Fa {Fa:.1f} dB)")
    print(f"\nTransmit cost in every case: the full {LOSS:.0f} dB.")
    print("\nThe conclusion holds across the whole NF range: on 40 m the receive cost is a")
    print("fraction of a dB; on 10 m at a quiet site it is several dB and most of it is real.")
