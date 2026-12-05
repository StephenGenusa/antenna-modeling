# Portable HF Antennas: A Reference for Builders and Operators

**Version 2.0 · 2026-11-28**

## What this is, and what it is for

This document is the master reference in a package for amateur operators who put portable HF antennas
in the field: a self-contained offline interactive designer (`build/antenna-designer.html`) covering
three radiators as equals (**λ/4 vertical**, **5/8 λ vertical**, and **end-fed half wave**) across
80–6 m on one absolute horizon-gain scale, this master reference, a station cut chart
(`PortVert_MO3JPC350.md`/`.pdf`), a build-bench cheatsheet, a field-deployment card, seventeen
script-generated diagrams (`D01–D17`), and a talk for a club audience. Its thesis is that everything
about such an antenna is a tradeoff — you are chasing maximum efficiency on a system where something
must be given up simply to get on the air — and that the job is to make those trades knowingly
rather than by accident. The specific misconception it exists to correct is that a 1:1 SWR means a
good antenna, when a flat curve on a short vertical is more often a symptom of loss, a tuner can turn
one load into anything from 3.9% to 86% dissipation while reading 1:1 throughout, and a lossy
feedline quietly flatters the reading further. It treats the quarter-wave vertical as two distinct
regimes rather than blurring them — a telescoping whip set to a full quarter wave on 20, 15 and 10
metres, which needs no loading coil and is already a fairly efficient antenna, and a short loaded
whip for 40 and 80 metres, where radiation resistance collapses and the ground system genuinely
becomes the antenna — and in §3a extends the same energy accounting to the 5/8 λ vertical and the
end-fed half wave. Every number is either closed-form arithmetic a reader can check with a calculator,
a published measurement with a citation, or a tagged rev-4 NEC-2 model result, reproduced from first
principles by a verification suite (`tools/check_all.sh`) that fails the build if any published figure
drifts. Where the literature has a hole the document says so plainly instead of filling it with
something plausible, and where a claim turns out to be folklore — the "magic carpet" ground screen
reputed to be worth an S-unit — it is tested against published data and shown to be out of reach on
both configurations treated here, and plausible only on a much shorter whip. It distrusts any single
trick that promises an S-unit, because no individual change here reaches one, while insisting on what
the sum comes to: between an antenna thrown together from common practice and the same antenna
deployed deliberately lies **up to about 6.5 dB, a power ratio of four to five**, so that a
considered 5 W station performs like a careless 20 W one — bought with wire and attention rather than
an amplifier and a bigger battery. The point, in the end, is not to hand anyone a parts list but to
leave them able to look at any portable HF antenna — theirs or a vendor's — and say what it gives up,
what it gets back, and how they would know.

The research notes behind it, with 333 cached sources plus a 115-volume reference library, are in
`research/`; the calculations are in `tools/`, and `tools/verify_tables.py` recomputes every
published figure from first principles.

---

## 1. Should you even put up a vertical?

Start here, because sometimes the answer is no, and the two minutes it takes to decide will save
you an hour.

### 1.1 On 40 m a wire usually wins. On 20 m it usually does not.

Most "just put up a wire" advice is really an argument about 40 m, and it does not transfer.

**The reason is arrival angle, and it is a build decision, not a propagation lecture.** On 40 m,
signals arrive high — 45° to 90° — which is exactly where a wire 20–25 ft up is strongest and where
a vertical has its null. **On 20 m nothing arrives above about 45°**, and most of it is between 14°
and 45°. That is where a vertical lives, but it is not where a 20 m wire is weak: a half-wave wire
20–25 ft up is at or near its peak from 30° to 45° and only 6–7 dB down on that peak at 14°.
Modelled in absolute terms, broadside to the wire it beats a full-size quarter-wave vertical with
elevated radials at every angle above about 10–12° on 20 m, and the vertical wins only below that
(NEC-2 over average soil; §9 works the 40 m case).

> **The "wire in a tree" rule is strongest on 40 m, and it does not die on 20 m.** What the vertical
> buys on 20 m is coverage in every direction (a wire is weak off its ends), the lowest angles, and
> no need for a support. Those are real reasons, but they are not "more signal than the wire".

And 20 m is where the operating is: over the 30 days to 23 August 2026, POTA spots ran **20 m 63%,
40 m 23%**, with 17/15/30 m sharing most of the remainder ([W0ARR POTA
statistics](https://w0arr.com/pota-stats/), collected from the POTA app once a minute).

*(The single-hop geometry behind those angles — foF2 data, all-band tables, skip distance and the
model's limits — is in `docs/propagation-geometry.md`. It is not repeated here.)*

### 1.2 Are you actually allowed to?

**POTA has no antenna rule.** None. What it has is a disclaimer that pushes everything onto the land
manager: *"The conditions of your radio license, all local and federal laws, and regulations must be
followed; they supersede anything contained in these documents"* ([POTA
Rules](https://docs.pota.app/docs/rules.html)).

**So the answer varies by unit, not by agency** — within the National Park Service alone, per-park
rules are set through each Superintendent's Compendium under 36 CFR 1.5(a)(2), and different
superintendents have reached opposite conclusions on attaching to trees. Two things catch people
out: **stakes are governed separately from tree attachment**, so being allowed to hang a wire does
not mean you may drive a peg; and **throwing a line can itself be the violation** (36 CFR 2.1(a)(3)
prohibits tossing items down hillsides service-wide).

Check the specific unit before you go. That is the whole of what this document has to say about
rules — the regulatory detail, with citations, is in `docs/siting-and-rules.md`.

### 1.3 The decision, as a tree

**Does the site have usable trees?**

- **Yes, and attaching is permitted** → on 40 m, put a wire up: the arrival angles that band uses
  are where a low wire is strongest (§1.1). This beats a
  compromised vertical, and it is lighter, cheaper and faster. **That wire can be an end-fed half
  wave**: one 63 ft wire hung as a sloper, an inverted-L or horizontally from the limb covers 40, 20,
  15 and 10 m without a tuner (VENDOR). §3a.5 gives each shape against the vertical on every band (on
  40 m it wins in average gain and loses at low angles), and §3a.6 the counterpoise-and-choke rule
  for it.
- **Yes, but attaching is prohibited** → free-standing mast supporting a sloper or inverted-V, or
  a vertical. On the 10 m fibreglass mast the EFHW's shapes assume a usable 29 ft (§3a.3), and on
  17 m a home-cut λ/2 vertical wire fits on the mast.
- **No usable trees** — prairie, beach, alpine, parking lot → this is where a vertical stops being
  a compromise and starts being the right answer.

Then, how will you support it? **With a vehicle**, a drive-on mount, hitch mount or picnic-table
clamp — the car is a mast support you already carried in, and a drive-on mount doubles as part of
the ground system if you bond it deliberately. **On foot**, a telescoping fibreglass mast or a
vertical on a short riser, and now the weight budget in §2 starts to bite.

*See D15 (siting decision tree). D15 does not yet show the EFHW branch above; the diagram follows the review of §3a.*

---

## 2. The tradeoff ledger

### 2.1 First, what a decibel is worth

Every number in this document is in decibels, and decibels are easy to over-read. **One S-unit is
6 dB** by the IARU Region 1 Technical Recommendation R.1 definition, so before anything else, here
is the whole package measured against a real meter:

*See D16 (simulated S-meter).*

**No single change here is a miracle.** The largest one — getting the radials off the ground — is
worth 1.8 to 5.2 dB, which is under one S-unit. Any source promising you six decibels from one trick
is selling something, and §6.10 dismantles a popular example.

| Intervention | dB | S-units |
|---|---|---|
| Radials off the ground (best case) | 5.2 | 0.87 |
| 1 → 4 elevated radials (worst direction) | 3.34 | 0.56 |
| 0 → 64 radials, full-size λ/4 | 2.6 | 0.43 |
| 50 ft of RG-58 on 10 m | 1.2 | 0.20 |
| 10 Ω of ground loss, Configuration A | 1.05 | 0.17 |
| 45° gullwing radials vs flat | 0.65 | 0.11 |

*(dB ÷ 6, arithmetic on the IARU definition.)*

**But they stack, and one S-unit is the wrong yardstick anyway.** Nobody deploys a single
intervention, and nobody is choosing between "this trick" and "nothing" — the real comparison is
between an antenna thrown together from common practice and the same antenna deployed deliberately.
Take a genuinely careless Configuration B setup: a 17 ft base-loaded whip on 40 m with a cheap coil,
sitting on the ground, the kit's four quarter-wave radials lying on the ground, **no choke**, on
50 ft of RG-58. Now fix it, changing nothing you had to buy except wire:

| Change | Worth | Source |
|---|---|---|
| Four λ/4 radials on the ground → four elevated at 48 in | **5.19 dB** | N6LF *QEX* 3/2009 T4, measured |
| No feedpoint choke → choked | 0.25–0.50 dB | N6LF *QEX* 5/2012, modelled |
| Coil Q 100 → 300, over the good ground you now have | 0.63 dB | §5.2 |
| 50 ft → 25 ft of RG-58 | 0.30 dB | ARRL Vol 3 T23.4 |
| **Sum, at most** | **6.62 dB** | **1.1 S-units** |

*(`tools/verify_tables.py` §18.)*

**Read that total as an upper estimate, not a measurement.** The four rows come from different
experiments, each against its own reference, and relative figures from different experiments do not
strictly add (`docs/recurring-mistakes.md` #6). They also interact unfavourably (below). If the kit's
radials had been a sensible 21 ft rather than resonant 35 ft, the first row is 1.79 dB and the sum
is about 3 dB. *(An earlier edition also added 3.34 dB for "one radial or cloth → four, worst
direction" and reached 9.96 dB. That double-counted: the first row already ends at four elevated
radials, so a careless station had either a few radials on the ground or a single radial, not both,
and 3.34 dB is the worst azimuth. If yours was a single elevated radial, that step is worth 0.8–3.3 dB
by direction (§6.4) **instead of** the first row, not on top of it.)*

**"About one S-unit" undersells it, so here it is the other way round.** 6.6 dB is a **power ratio
of about 4.6**:

| You are running | Your considered antenna performs like a careless one at |
|---|---|
| **5 W** | **23 W** |
| 10 W | 46 W |
| 100 W | 459 W |

**At QRP that is the difference between a 5 W radio and a 20-odd watt one, obtained with wire and
attention rather than an amplifier and a bigger battery.** A badly set tuner can add to the gap:
Hallas computes up to 8.5 dB of tuner loss for one load across settings that all read 1:1 (§5.5),
though he notes that some of those settings would not be realisable at 3.7 MHz.

**One warning about adding these up: they interact, and not in your favour.** Upgrading the coil
from Q 100 to Q 300 is worth about 1.4 dB over perfect ground, 0.63 dB over a good radial field, and only
0.35 dB over a few radials on dry dirt (§5.2). **Fix the ground first and the coil upgrade is worth
less, not more** — because once ground loss is small, the coil is a larger share of what remains
only in proportion. Work down the ledger in order and each step is worth less than the table says in
isolation. That is not a reason to skip them; it is a reason not to buy the expensive coil first.

**Which contacts does this decide?** The ones you were going to lose. A station already booming in
will still boom in; a dead band stays dead. What moves is the contact that was not quite happening —
the operator who asks for a repeat instead of logging you, the one you call three times, the one you
never hear at all. **For an activation that needs ten contacts, those are not marginal contacts in
any meaningful sense. They are the activation.**

Everything in this document is a tradeoff. You are chasing maximum efficiency on a system where
you must give something up simply to get on the air, and the only honest way to compare options is
to score them the same way every time:

> **dB gained · ounces added · dollars · minutes of setup**

The ledger below starts empty. Every section from here on adds rows to it, and §8 closes it out
complete. The reason this device earns its place is visible immediately in one comparison that
recurs throughout the document:

| Choice | dB gained | Ounces added | Dollars | Minutes |
|---|---|---|---|---|
| *(sections 3–7 fill this in)* | | | | |

Consider two upgrades to the same antenna — and note carefully which antenna. This document is
about a vertical on a riser, so its radials are **elevated**, and the numbers that govern it are the
elevated ones, not the ground-mounted ones.

**One caveat that applies to both figures below.** N6LF obtained them on a **34 ft vertical at
7.2 MHz** — a full-size quarter wave, not a coil-loaded whip. Move 1 is measured; Move 2 is his NEC
model of the same antenna.

For **Move 1**, that transfers *conservatively*: it is a ground-loss figure, and N6LF's own finding
is that **"the shorter and more heavily loaded the antenna, the more you have to gain from an
aggressive ground system."** Your antenna should do at least this well and probably better — see
§6.3, where a λ/8 base-loaded vertical (the size of a 17 ft whip on 40 m) gains 3.4 dB and a 7.5 ft
mobile whip nearly 6 dB from a ground system, against 2.6 dB for a full-size quarter wave.

For **Move 2**, it does not. That figure is pattern asymmetry rather than ground loss, so the
argument above says nothing about it, and no measurement of how the asymmetry scales with radiator
length appears to exist. Take it as indicative rather than as a number for your whip (§8.4, note 1).

**Move 1 — get the radials off the ground.** N6LF, *QEX* Mar/Apr 2009 Part 3, Table 4 (measured,
34 ft vertical, 7.2 MHz). Two rows matter, and quoting only the first overstates the case:

| On-ground configuration | vs. four radials elevated at 48 in |
|---|---|
| Four **35 ft** radials on the ground | **−5.19 dB** |
| Four **21 ft** radials on the ground | **−1.79 dB** |

So elevating is worth about **5 dB against a badly-chosen ground system and about 1.8 dB against a
sensible one.** The 35 ft radials are near resonance and suffer for it (§6.2); the honest headline
is the smaller number. (N6LF notes the 21 ft row is from an earlier run under different ground
conditions, so the two are not perfectly comparable.)

**Move 2 — use more than one of them.** Same paper, Table 3 — this one is **NEC modelling**, not
measurement — one elevated radial against four:

| Direction | Cost of dropping to a single elevated radial |
|---|---|
| Toward the radial | −0.77 dB |
| Broadside | −1.51 dB |
| Away from the radial | **−3.34 dB** |

So going from one elevated radial to four buys roughly **1 to 3 dB depending on where the other
station is**, and costs three lengths of wire — a couple of ounces.

Against that, moving the loading coil three feet up the same 17 ft whip buys **about 0.1–0.2 dB over
a good ground and about 1 dB over a bad one** (§5.3, NEC), and costs about six ounces of mast section (§7.4's aluminium, not steel), $55 (§7.4, priced August 2026),
and a stiffer riser to carry it.

**Three ounces of wire, correctly placed, beats fifty-five dollars of hardware.** That is the
argument, and it is not a rhetorical trick — §5 and §6 arrive at it independently from the physics.

One thing this document is emphatically *not* telling you to do: the widely-quoted radial-count
tables — 8, 16, 32, 64 — are for radials **lying on the ground**, where the wires work by shorting
out lossy soil and you need enough copper to win that divider (§6.1). **Nobody should carry 32
radials to a park.** On a riser you are in the elevated case, where four radials come within 0.2 dB
of sixty-four on the ground (N6LF, *QST* Mar 2010, on a full-size quarter wave) and the count you
need is small.

---

### 2.2 The buy-it option, scored on the same four axes

There is nothing wrong with buying a kit. **You are buying somebody else's tradeoffs**, and the
purpose of this section is to let you see which ones. Every product below is scored on the same four
currencies used throughout this document — **dB, ounces, dollars, minutes** — and the dB column is
the one vendors never publish.

| | **Wolf River Silver Bullet / TIA** | **Chameleon MPAS Lite** | **Gabil GRA-1899T** |
|---|---|---|---|
| Radiator | 17 ft telescopic whip | modular whip / wire | 17 ft telescopic |
| Loading | tapped coil | modular, several modes | tapped coil at base |
| Ground system | 3 radials, on the ground | a designed part of the product | 4 radials, on the ground |
| Thread | 3/8-24 | 3/8-24 | **M10×1.0** — check adapters |
| **Setup** | ~5 min | ~5–8 min | ~4 min |
| **Weight** | heaviest of the three | middle | lightest |
| **Price** | *see note* | *see note* | *see note* |
| **The dB you are buying** | see below | see below | see below |

**What the dB column actually says, and it is the same for all three.** Every one of these ships
with **radials intended to lie on the ground**, and §6.8 measures that configuration at **−5.19 dB**
against the same four radials elevated 48 inches. **The single largest deficiency in all three kits
is a bag of wire you already own the fix for**: lift the radials. It costs nothing, adds no weight,
and no vendor will tell you to do it because it is not a part they sell.

Three further things the scoring makes visible:

- **All three ship 40 m-length radials.** On 20 m — where 63% of the operating is — 33 ft radials
  are a *half wave*, which is the trap in §6.5. This affects every kit equally.
- **Coil taps versus a slider is a real difference.** A tapped coil resonates in steps; a slider is
  continuous. Given §6.13 shows that a change of radial height between sites moves resonance by up
  to a few hundred kilohertz on 40 m, continuous adjustment is worth more in the field than it looks on a bench.
- **The Chameleon's ground system being part of the product is not marketing.** It is the only one
  of the three where the half of the antenna that decides your efficiency was designed rather than
  bagged.

**What you cannot buy** is the thing that matters most: §8.4's ledger is dominated by decisions —
elevate the radials, use two opposed rather than one, keep the coax short and choked — that cost
nothing and appear in no product description.

**Prices, as listed August 2026.** These were retrieved by rendering the vendors' own pages, not
from resellers or reviews.

| Item | Price | Source |
|---|---|---|
| Wolf River **Silver Bullet 1000** coil | **$75** | wolfrivercoils.com |
| Wolf River Silver Bullet Mini coil | $55 | " |
| Wolf River **Take It Along (TIA)** packages | **$175 – $270** | " — several configurations |
| Wolf River **radial kit, three 33 ft radials** | **$20 / set** | " |
| Wolf River whips: 213 in / 102 in / 78 in | $65 / $25 / $15 | " |
| **Chameleon MPAS Lite**, Micro or Mini base | **$360 – $390** | chameleonantenna.com |
| Chameleon **CHA SS25** whip alone, 25 ft | **$100.00** | dxengineering.com |
| Hustler **MO-3** aluminium mast, 54 in | **$54.99** | §7.4 |
| **Gabil GRA-7350TC** telescopic whip | **$139.99** | Gabil's Amazon brand store |

*(Wolf River's page interleaves product names and prices in a layout that makes some pairings
ambiguous; the coil and radial-kit prices are unambiguous, the TIA range spans the configurations
listed. Gabil's own site is at gabilradio.com — an earlier edition of this document reported it
unreachable, which was a wrong guess at the domain rather than a fact about the vendor.)*

**Two things fall out of that table that are worth more than the totals.**

**First — the Wolf River radial kit is three 33 ft radials.** That is the §6.5 half-wave trap sold
as an accessory: 33 ft is a quarter wave on 40 m and a **half wave on 20 m**, the band you use most.
For $20 you are buying the wire that stops working on your primary band.

**Second, and this is the best dB-per-dollar in this entire document:** the Chameleon MPAS Lite is
configurable with either the 17 ft CHA SS17 or the 25 ft CHA SS25 whip, and the difference is
**$5**. §9.1 puts that upgrade at **+1.6 to +3.0 dB on 40 m**, about 2.5 dB over a typical
elevated-radial system.

> **Five dollars for two to three decibels.** Nothing else you can buy in this package comes close —
> the best move of all is free (lift the radials). If you buy one of these systems, buy the long
> whip.

---

## 3. Where your watts go

### 3.1 Two configurations, and which one you are actually building

Almost every article about portable verticals silently assumes a loaded whip, and then reports
loaded-whip numbers as though they described the whole hobby. They do not. **A 17 ft telescoping
whip is within inches of a quarter wave on 20 m**: over this package's flat elevated radials it
resonates at about 14.4 MHz (NEC; 246 / 17 = 14.5), and over a large ground plane at about
13.9 MHz. Either way, on the band that carries most portable operating it needs no loading at all,
only a few inches of adjustment.

This document therefore deals with two distinct antennas. They have different radiation
resistances, different dominant losses, and different published evidence behind them. Read the one
you are building.

| | **Configuration A** | **Configuration B** |
|---|---|---|
| Bands | **20, 15, 10 m** | **40, 80 m** |
| Whip | telescoping, set to λ/4 | 17 ft, short for the band |
| Loading coil | **none** | required |
| R_rad | **≈ 36.6 Ω** | 5.8 Ω (40 m), 1.6 Ω (80 m) |
| Dominant loss | ground system | coil Q *and* ground system |
| Published data | **applies directly** | needs a transfer argument |

**That last row is the reason this split matters more than it looks.** Configuration A *is* a
full-size quarter-wave monopole — the same antenna class as N6LF's 34 ft test vertical and as
essentially all the ground-system literature. Its numbers transfer with no argument at all.
Configuration B is a different animal, and every figure borrowed for it carries a caveat.

**Whip length for Configuration A** — set the telescoping whip to a quarter wave and stop:

| Band | Quarter wave over flat elevated radials, 246/f | Notes |
|---|---|---|
| 20 m | **17.4 ft** | a 17 ft whip is a few inches short; a longer whip, extend it |
| 15 m | **11.6 ft** | collapse it |
| 10 m | **8.7 ft** | collapse it |

*(246/f is the free-space quarter wave, 984/4f. With radials flat at 5 ft — this package's
station, §6.13 Case 2 — NEC-2 over real soil puts the resonant whip at 246.3–246.6/f on these three
bands (`docs/audit/scripts/whip_elevated_vs_perfect.py`), and N6LF found the same for his own
elevated ground plane: *"H and L are actually closest to λ0"* (*QEX* Mar/Apr 2012 Part 1). **Not
234/f.** That is the traditional 5%-short rule — half of the dipole's 468/f, which ARRL Vol 1 §2
itself calls an approximation outside the 0.97–0.98 range typical of HF wire — and it fits only a
whip over a **large ground plane** (a car body, a dense radial field), where the whip resonates about
4% shorter than over elevated radials. Over elevated radials it leaves you about 5% short. Wolf
River's instruction sheet says "To operate 10 meters you will need to collapse the whip to about 80
inches" — 6.7 ft, shorter because of the mount, coil stub and tripod hardware below the whip, and the
ground system its kit is used with.)*

**Do not reach for a coil above 20 m.** At 17, 15, 12 and 10 m an extended 17 ft whip is *longer*
than a quarter wave and its base reactance is already inductive; adding a loading coil moves you
further from resonance, not closer. Left fully extended on 10 m the whip is 0.49 λ — near a half
wave, where feedpoint impedance is very high and difficult to match. **Collapse, do not load.**
Any radiation-resistance table for a 17 ft whip showing values above 36 Ω on the high bands is
reporting nonsense: 36.6 Ω is what a full-size λ/4 monopole presents over perfect ground, and a
17 ft whip cannot beat it. The short-monopole formula has been pushed past its validity limit.

**Treat 20 m as the hinge. Below it you are loading. Above it you are shortening.**

**Independent confirmation, from a third kind of evidence.** The claims above are closed-form
arithmetic plus ARRL's published radiation resistance. They can also be checked with a
method-of-moments solver, and doing so agrees:

| | NEC-2, perfect ground | This document |
|---|---|---|
| 17 ft on 40 m | **R = 6.8 Ω**, X strongly capacitive | 5.8 Ω (ARRL fit); Sevick **measured** 5.5–7.5 Ω |
| 17 ft on 20 m | R = 37.8 Ω, **X ≈ +10 Ω** | "already a quarter wave on 20 m" |
| 17 ft on 15 m | R ≈ 210–265 Ω, **X strongly inductive** | "already inductive — a coil moves you *away* from resonance" |
| 17 ft on 10 m | **R ≈ 930 Ω** | "0.49 λ, near a half wave, impedance very high" |
| Resonance, all bands | **101% of 234/f, R = 36.0 Ω** | 36.6 Ω anchor |

**Why the reactances are given as directions rather than numbers.** A telescoping whip is a
*tapered* element, and NEC-2 is known to be weak with stepped diameters. Our model uses a uniform
radius, so the sensitivity was tested: sweeping conductor radius over a 16:1 range moves the 40 m
resistance by **0.6%** (6.77 → 6.73 Ω) but the reactance by **60%** (−466 → −290 Ω). **The
resistances above are robust and the reactance signs are robust; the reactance magnitudes are
indicative only.** That is enough for every claim made here — all of them are about sign or order of
magnitude — but do not quote an X from this table as a design value.

*(`tools/nec_model.py`, PyNEC/NEC-2, perfectly conducting ground. Checked against the textbook
36.6 Ω figure to 1.7% before use — a consistency check, not a measurement. **[MODELLED]** — see
Appendix D.)*

**The boundary on this tool matters as much as the results, and it is drawn by the same author this
document leans on most.** N6LF, writing about his own elevated-radial work (*QEX* Mar/Apr 2012
Part 1): *"The use of NEC4D over real soils gives the correct interaction between ground and the
antenna. Excellent free programs based on NEC2 are available, but these do not properly model the
ground-antenna interaction."* He used NEC-4D; NEC-4 is licensed and export-controlled.

What that caution covers needs stating precisely, because an earlier edition stretched it. NEC-2
cannot model wires that are buried or lie on the ground; NEC-4 can, and that is most of what
separates them for ground systems. For wires *above* real ground, NEC-2's Sommerfeld/Norton ground
works, provided the library is free of the three Sommerfeld defects that `tools/pynec_pin.py`
guards against. This package checked that directly: its rebuilt NEC-2 reproduces N6LF's own NEC-4D
low-dipole curves (*QEX* Mar/Apr 2012 Fig 5) to within 0.4%, down to 6 in above the soil
(`tools/radial_flat.py --validate`). So NEC-2 is used here for antenna-side geometry over perfect
ground, for the *resonant length* of elevated radials over real soil (§6.13), and, in §3a, for
real-soil *comparisons and loss partitions* of the three radiators over elevated wires:
AGT-corrected absolute gains, and the soil loss divided by radius by a Poynting-flux tool that
closes the energy budget and states the closure row by row, refusing any row whose residual
exceeds 2 % (`tools/flux_partition.py`, `docs/audit/2026-10-19-flux-partition.md`). What
supports that use: a consistency check against N6LF's NEC-4D curves (0.4 %) and the flux tool's energy
closure on the λ/4 at the sweep's own geometry; neither is a measurement, and a NEC-2 result agreeing
with a NEC-4 curve is not validation (#10). **Nothing validates the 5/8 λ or the end-fed half wave on
the antenna side**: every such figure is MODELLED and unvalidated, and says so. **Every ground-system
*loss* figure in §6 stays a measurement**, and nothing here models on-ground or buried radials with
NEC-2.

**One practical refinement falls out of it, and it is the easiest thing in this document to get
wrong: the whip's resonant length depends on what it is working against.**

| Band | 234/f | Over perfect ground (NEC) | **Over flat radials at 5 ft (NEC)** | 246/f |
|---|---|---|---|---|
| 20 m | 16.5 ft | 16.7 ft | **17.4 ft** | 17.4 ft |
| 15 m | 11.0 ft | 11.1 ft | **11.6 ft** | 11.6 ft |
| 10 m | 8.2 ft | 8.3 ft | **8.7 ft** | 8.7 ft |

*(Perfect ground: `tools/nec_model.py`. Flat radials: two #18 radials cut to the §6.13 table, average
soil, `docs/audit/scripts/whip_elevated_vs_perfect.py`. Thin-wire whip in both; a real tapered
telescoping whip may want a few inches more — NEC-2 cannot model the stepped diameter.)*

Over perfect ground — which a car body or a dense radial field approximates — the whip lands about
1% longer than 234/f. Over the elevated radials this package uses, it lands on the free-space
quarter wave, about 5% longer than 234/f. **On a riser, set the whip to 246/f.** Do not start from
234/f and "trim down": you will be trimming the wrong way. Starting from 246/f, adjust in whichever
direction your analyser says — on a telescoping whip that is a fraction of one section, and it is
free. *(An earlier edition gave 234/f + 1% here as general advice. That was the perfect-ground
result applied to an antenna that is never over perfect ground.)*

### 3.2 Configuration A — the quarter-wave whip, where the ground system is the only variable

With no coil there is no coil loss, and the loss budget collapses to one term: the ground system.
A quarter-wave monopole over perfect ground has a radiation resistance of **36.6 Ω** (ARRL *Antenna
Book* Vol 1: *"the radiation resistance of a vertical monopole close to λ/4 resonance over a perfect
ground system is 36.6 Ω which is one-half of the 73.2 Ω for a resonant λ/2 dipole"*).

| Ground loss | Efficiency | Cost | In S-units |
|---|---|---|---|
| 2 Ω | 95% | −0.23 dB | 0.04 |
| 5 Ω | 88% | −0.56 dB | 0.09 |
| **10 Ω** | **79%** | **−1.05 dB** | **0.17** |
| 25 Ω | 59% | −2.26 dB | 0.38 |

*(η = R_rad/(R_rad + R_ground), pure circuit theory — `tools/configurations.py`. R_rad is ARRL's
figure, not a calculation.)*

**Be honest about what this says: Configuration A is already a fairly efficient antenna.** Ten ohms
of ground loss costs about a dB — a sixth of an S-unit. This is not the desperate case the
literature's loaded-whip framing implies. What the ground system buys you here is real but modest,
and N6LF measured it directly on exactly this antenna class: **+2.6 dB going from a single ground
stake to 64 radials** on a full-size λ/4 vertical (§6.3). Under half an S-unit, for a lot of wire.

The corollary matters for how you spend a weight budget: **on 20/15/10 m, feedline and connector
choices (§4.5) are the same order of magnitude as the ground system.** Fifty feet of RG-58 on 10 m
costs 1.2 dB; that is more than 10 Ω of ground loss costs this antenna.

**So what should you actually do for Configuration A?** In order, with what each costs:

| Decision | Worth | Weight | Cost | Time |
|---|---|---|---|---|
| Set the whip to 246/f for the band over elevated radials (§3.1), then adjust to the analyser | it *is* the antenna | 0 | 0 | 1 min |
| Get the radials off the ground | up to 5.19 dB | 0 | 0 | 0 |
| Four elevated radials rather than one | 0.8–3.3 dB by direction | 2–5 oz | ~$10 | 2 min |
| Cut the coax run to what actually reaches | up to 0.6 dB on 10 m | −4 oz | 0 | 0 |
| Feedpoint choke | 0.25–0.5 dB TX, more on RX | 4–8 oz | $15–30 | 1 min |
| Carry a per-band radial set, or one short set | avoids the §6.5 half-wave trap | +3 oz | ~$5 | 0 |

**Everything on that list is free or nearly free.** There is no coil to buy, no coil Q to worry
about, and no loading position to agonise over — those are all Configuration B problems. **On the
bands you use most, the whole game is the return path and the feedline**, and both are wire.

**What Configuration A gets wrong most often**, in order of how much it costs:

1. **Leaving the whip fully extended on 15 and 10 m.** It is then longer than λ/4 and inductive
   (§3.1) — collapse it. Fully extended on 10 m the feedpoint is near 1 kΩ.
2. **Reusing 40 m radials on 20 m.** They are a half wave and stop being a counterpoise (§6.5).
3. **Leaving the radials on the ground** because the kit came that way (§2.2).
4. **Fifty feet of coax because that is the reel it came on** (§4.5).

### 3.3 Configuration B — the loaded whip, where everything gets harder

Below 20 m a portable whip cannot be a quarter wave — that is 34 ft on 40 m and 66 ft on 80 m — so
it is short, and short means a collapsed radiation resistance.

| Band | λ/4 | 17 ft is | R_rad |
|---|---|---|---|
| 40 m | 34.4 ft | 0.124 λ | **5.8 Ω** |
| 80 m | 65.6 ft | 0.065 λ | **1.6 Ω** |

*(ARRL *Antenna Book* Vol 3, section 21.1.2 (mobile antennas), Rr = 273 (l·f)² × 10⁻⁸ with l in inches,
stated for l < 0.1 λ. It works out to 380 (h/λ)², 4% under the triangular-current theory value of
395 (h/λ)². The 40 m case is past that boundary at 0.124 λ, and there the formula reads low: NEC-2
gives 6.8 Ω for a uniform 17 ft whip and Sevick's measurements below bracket 6.2–6.5 Ω. Treat 5.8 Ω
as the low end of "about 6 Ω". The efficiency figures in this document that use it are therefore
slightly pessimistic.)*

That figure deserves care, because it is easy to find a more flattering one. Values in the 8–12 Ω
range are commonly quoted, and they are correct — for *centre* loading. Most commercial portable
kits load at the base.

It is **corroborated by measurement on the right antenna.** Jerry Sevick W2FMI measured
ground-mounted, base-loaded 40 m verticals over a 115-radial field — enough copper that earth loss
is negligible and what the bridge reads *is* the radiation resistance (*QST*, March 1973):

| Height, base-loaded | Measured R_rad |
|---|---|
| 24 ft 3 in | 14.5 Ω |
| 18 ft 9 in | **7.5 Ω** |
| 15 ft 7 in | **5.5 Ω** |
| 13 ft 0 in | 4 Ω |
| 8 ft 10 in | 2 Ω |

A 17 ft whip sits between his 15 ft 7 in and 18 ft 9 in rows, bracketing the 5.8 Ω figure.

**Now the same 10 Ω of ground loss under both configurations:**

| Configuration | R_rad | Efficiency | Cost | In S-units |
|---|---|---|---|---|
| **A** — λ/4 on 20/15/10 | 36.6 Ω | 79% | **−1.05 dB** | 0.17 |
| **B** — 17 ft loaded on 40 m | 5.8 Ω | 37% | **−4.35 dB** | 0.72 |

*(η = R_rad/(R_rad + R_ground) — `tools/configurations.py`.)*

**And Configuration B pays a second time, for the coil.** R_coil = X_L/Q, so with X_L ≈ 400 Ω on
40 m:

| Coil Q | R_coil | Loss against 5.8 Ω of R_rad |
|---|---|---|
| 100 | 4.00 Ω | −2.28 dB |
| 200 | 2.00 Ω | −1.29 dB |
| 300 | 1.33 Ω | −0.90 dB |

*(Both columns pure arithmetic — `tools/configurations.py`. §5 develops what coil Q is worth in
context, and §5.4 shows a top hat beating a coil outright.)*

> **The shorter your antenna, the more the ground system *is* the antenna.** That statement is about
> Configuration B. For Configuration A it overstates the case, and this document has said so too
> loudly in earlier editions.

*See D01 (anatomy of a vertical).*

### 3.4 The flat-SWR lie

Here is the trap that keeps people happy with bad antennas.

A short, efficient vertical has a **narrow, sharp** SWR curve — low radiation resistance and high
stored energy mean a high-Q system, and high-Q systems are frequency-selective. Add resistive loss
and the resonance damps: the dip gets shallower, broader and easier to hit.

So a beautifully flat 1.2:1 across a whole band, on a 17 ft whip on 40 m, is not a triumph. **It is
a symptom.** A 2:1 that climbs steeply either side of resonance is frequently the better antenna.

Two corollaries worth stating plainly:

- **A tuner at the radio hides this; it does not fix it.** The tuner makes your transmitter happy
  by transforming the impedance it sees. The loss is out at the antenna, and it is still there.
  §5.5 puts a number on what the tuner itself can cost.
- **Your feedline flatters your SWR, and the worse the feedline the better the reading.** The
  reflected wave travels the line twice, so it is attenuated twice — but that round trip is
  **2L dB of *return loss*, and return loss is 20 log|Γ|**, which makes the factor
  |Γ_radio| = |Γ_antenna| × 10^(−L/10), not 10^(−2L/10). Through 50 ft of RG-58 on 20 m (0.85 dB), a
  genuine 3:1 at the antenna reads **2.40:1** at the radio. Through 100 ft on 10 m (2.40 dB), a
  **10:1 reads 2.78:1**. Maxwell W2DU works the same relationship in *Reflections III*,
  Appendix 6 — a 3:1 load *"referred back to the line input through 0.5 dB of line attenuation
  results in a 2.61:1 mismatch"* — which this formula reproduces to 2.608:1, and the doubled-exponent
  version does not (it gives 2.32:1). In the limit,
  a sufficiently lossy line reads a perfect 1.00:1 no matter what is on the far end — which is
  exactly the dummy-load case, arrived at by a different route. **A good SWR reading is partly a
  report on how bad your coax is.**
- **Two antennas can show similar SWR and be several dB apart.** Worked on this document's own 17 ft
  whip on 40 m (R_rad 5.8 Ω, Q 100 coil, matched to 50 Ω only by its losses): over 25 Ω of ground
  loss it reads **1.44:1 at 7.8 dB of loss**; over 10 Ω it reads 2.5:1 at 5.3 dB; over a perfect
  ground 5.1:1 at 2.3 dB. The *better* antenna shows the worse SWR. SWR tells you about the match.
  It tells you nothing about efficiency.

**This is not a hypothetical error — it is in print, from a manufacturer.** In *Effects of Number of
Radials on Portable Vertical Antenna Performance*, Mark Forbes KC9C of The Ventenna Co. describes
choosing the radial count for a commercial portable vertical. The stated quality standard is a
match: *"The standard we have long used… is −20 dB return loss on a network analyzer, which is
equivalent to less than 1.2:1 VSWR. That seemed like a reasonable goal for the HFp antenna as
well."* Radial counts are then compared by return loss — one radial at −9.2 dB, two at −13 dB,
three at **−31.7 dB**, described as *"a whopping −31.7 dB return loss… This equates to a VSWR of
1.05:1!"* — and three radials is adopted because adding a fourth changed the match little.

Two things follow, and the second is the one that matters:

- The radials in those tests were **lying directly on the ground**, which §6.2 shows is the lossy
  fallback case. Ground loss is a resistance in series with the feedpoint, and adding resistance
  moves the match *toward* 50 Ω. A deepening return loss is therefore consistent with either a
  better ground system or a lossier one, and return loss alone cannot separate them.
- **Nothing in the comparison measures radiated field.** The conclusion may well be right for that
  product — three radials is a defensible portable compromise, and it is close to what §6.4
  recommends for different reasons. But it is right by a route that cannot demonstrate it. If you
  take one habit from this document, take this one: **when someone tells you an antenna is good,
  ask whether they measured the match or the signal.**

---

## 3a. Three radiators, three ground systems

§3 treats one radiator family, the quarter-wave vertical, full size or loaded, and its load-bearing
idea is that the shorter the radiator, the more the ground system *is* the antenna. This section
carries the same idea to two radiators **longer** than a quarter wave, the 5/8 λ vertical and the
end-fed half wave (EFHW), where the ground system's job shrinks and the loss moves somewhere else.
The three are treated as equals: the same soil, the same frequency, one stated support, and the same
three questions asked of each. **Where is the current, what must the ground system do, and where
does the loss go?** Where one of them wins on a band, in a geometry or on a support, the tables say
so; where none does, they say that too. The λ/4 is the arithmetic comparator, because it is the
antenna the rest of this document measures: every difference below is "against the λ/4 at the same
geometry and soil", and nothing about that makes it the baseline in rank.

The EFHW treated is this station's commercial unit, the MyAntennas EFHW-4010-1K-ICAS: about 63 ft of
16-gauge XLPE wire, resonant on 40 m and used on its harmonics on 20, 15 and 10 m, through a
transformer of "~56:1 (~2800:50 Ohms)", 38 oz, $135.92–$163.99 (all VENDOR, the vendor's product
page, `research/sources/myantennas-efhw-4010-1k-icas.txt`), plus one home-cut λ/2 vertical wire for
17 m on the same transformer. The 5/8 λ is the 25 ft whip of §9.1 collapsed to 5/8 λ, with the
JPC-350 moved to the feed as a series matching coil, on 12 and 10 m.

ARRL *Antenna Book* pages are cited by PDF page throughout, as the local copies number them. The bracketed question labels (Q-A2, Q-B0 and so on) are those of the expansion spec,
`docs/superpowers/specs/2026-10-18-radiator-contrast-expansion.md`, for traceability.

*See D17 (where the current is on each radiator, from NEC).*

### 3a.1 The three questions

| | λ/4 vertical | 5/8 λ vertical | End-fed half wave |
|---|---|---|---|
| **Where the feed current is** | at its maximum, at the base | near its maximum at the base; above it a current minimum, not a null, of 0.18–0.20 of the base current 5.0–5.5 ft up, then the maximum (1.12–1.14 of the base) 13.5–15.2 ft up, on 12 and 10 m | near a current *minimum*: the feed carries 0.18 of the wire's maximum current on the 17 m vertical wire (0.18 at the next grid) |
| **What the ground system must do** | carry the whole base current back; with elevated radials it is the only return path (§6.1) | the same job, at 0.70–0.73 of the base current per radiated watt of a λ/4 on an infinite perfect plane (Appendix A.7) | carry a small return current for the transformer, on a counterpoise or on the outside of the coax shield (§3a.4) |
| **Where the loss goes** | the return path: I²R in the ground system | first the base coil, which carries the full base current; then the return path, less than under the λ/4 (§3a.4) | the transformer (an average below 0.6 dB, VENDOR); the soil under the wire's own current maximum and near its high-voltage ends; and the coax shield when it is the only return, more so near resonance (§3a.4) |

*(The currents: **[MODELLED]** NEC-2, D17 (`diagrams/gen/d17_currents.py`, average soil) and the
results report's GEN:f58a1 block (`docs/audit/2026-10-19-efhw-results.md`: the owner's stepped whip at
0.625 λ over two radials flat at 5 ft or three at 12 ft, three soils, the 0.125 ft grid). The current
ratio is **[DERIVED]**, Appendix A.7. Unvalidated on the antenna side: no measured feed impedance
exists for either radiator.)*

**The 5/8 λ's high-angle lobe is not a loss.** It moves radiated power between elevation windows, and
the window gains in §3a.5 report where it went.

### 3a.2 One comparison framework

Every comparison in this section is made the same way.

- **Same soil, same frequency, same losses.** Good, average and poor soil as in the sweep, each band
  at the sweep's CW design frequency. Every comparison row carries the 25 ft coax shield, because
  the shield is part of an EFHW and it matters for a vertical with few radials; the choke is the K9YC
  model wherever the return has one (R4 has none), and the flux partitions of GEN:f58a3 have no coax
  at all (the flux tool refuses a grounded shield).
- **Absolute gain, on the antenna side.** Ga is the average gain over the upper hemisphere. Over real
  soil it includes far-field reflection loss, so a Ga difference is a difference in radiated fraction,
  not a near-field-loss difference. Beside it are the linear-mean gains over 5–20° (distance) and
  20–45° (regional) elevation. All are dBi over the stated soil, AGT-corrected, in the **mean
  azimuth**; the EFHW's best azimuth is printed beside it because slopers and inverted-Ls are
  directional. Every figure is per watt delivered to the antenna side: the coax line's own loss and
  the ATU sit outside every row alike. **The matching losses are inside**: the 5/8 λ's base coil and
  the 40 m whip's loading coil at the JPC-350's central Q of 47 with the 25 / 100 bracket beside it,
  and the EFHW's transformer as its VENDOR bound, an average below 0.6 dB over 3.5–30 MHz: every EFHW
  row prints its Ga after the transformer as a bracket from 0 to 0.6 dB below the antenna-side figure,
  and every EFHW verdict below is stated with that bracket.
- **One stated support per site class.** The comparison is the best of each radiator buildable under
  that support, not each at its ideal: no support; the 10 m fibreglass mast at its **ASSUMED usable
  height of 29 ft** (the top section is taken as unable to carry a wire end; 32.8 ft is shown where it
  changes a conclusion); a tree limb at 25–30 ft.
- **Deployable first.** §3a.3 decides what can be put up; only that is compared.
- **Provenance.** Every EFHW and 5/8 λ figure is **[MODELLED]** (NEC-2, the package's rebuilt PyNEC
  with FIXED Sommerfeld ground) and unvalidated on the antenna side: there is no measured 4010 feed
  sweep and no measured JPC-350 Q above 10 MHz. Every table row carries its flags (legend in §3a.5).

### 3a.3 What can actually be built from this kit

| Band | No support | The 10 m mast (29 ft usable, ASSUMED) | A tree at 25–30 ft |
|---|---|---|---|
| 40 m | the 25 ft whip on the MO-3, loaded (§3.3, §9.1) | the 4010 as a sloper (feed 5 ft, apex 29 ft), an inverted-L (29 ft up, the rest horizontal) or an inverted-V (apex 29 ft) | the 4010 as a sloper to 30 ft, horizontal at 25 ft, or fed high at 30 ft sloping down |
| 20 m | λ/4 whip (246/f, §3.1) | the 4010's shapes, on its second harmonic; a vertical λ/2 wire does not fit (a free-space half wave is 35.0 ft) | the 4010's shapes |
| 17 m | λ/4 whip | a home-cut λ/2 vertical wire on the 4010's transformer, bottom a few feet up (a free-space half wave is 27.2 ft) | not modelled |
| 15 m | λ/4 whip | the 4010's shapes, third harmonic; a 5/8 λ wire (29.1 ft) only with its feed within about 2 ft of the soil, not modelled here | the 4010's shapes |
| 12 m | λ/4 whip, or **5/8 λ whip, 24.7 ft** on the 25 ft whip (0.3 ft of margin) | the 4010 needs a tuner on the WARC bands (VENDOR); not modelled | — |
| 10 m | λ/4 whip, or **5/8 λ whip, 21.8 ft** | the 4010's shapes, fourth harmonic | the 4010's shapes |

*(Lengths **[MATH]**: λ/4 = 246/f, the elevated-radial resonance (§3.1); 5/8 λ = 615/f, 0.625 of the
free-space wavelength, since a 5/8 λ is not resonant and is cut by choice (§5.6); a free-space half
wave 492/f; f the sweep's CW frequency; `tools/verify_tables.py` §28. A 5/8 λ on 17 m (34.0 ft) or
20 m (43.7 ft) is out of reach of this kit. The EFHW geometries are the matrix's, at a 5 ft feed where
the transformer is at the low end.)*

### 3a.4 The physics of each radiator

**The λ/4.** §3.2 has it: 36.6 Ω of radiation resistance with the ground system's loss resistance in
series, so the whole base current flows through the return path and 10 Ω of it costs 1.05 dB.

**The 5/8 λ.** By NEC over the package's radials, the stepped 25 ft whip at 5/8 λ presents
68.9–71.0 Ω (R × AGT) with a capacitive reactance of 225–237 Ω at the feed on 12 and 10 m (finest grid,
three soils, both ground systems). R × AGT has settled at that grid; the reactance is still moving, from
−243 → −230 → −226 Ω over the three grids on 10 m (two radials, average soil), about 2 % in the last halving. It is not a resonant element, so it is matched by a series coil
at the feed, and the JPC-350 must supply +j225–237 Ω there. **That coil carries the full base
current**, and its loss, as a fraction of the power delivered, is 0.55–0.57 / 0.30–0.31 /
0.15 dB at Q 25 / 47 / 100. The return path does the λ/4's job at a lower current: per
radiated watt the 5/8 λ draws 0.70–0.73 of the base current of a λ/4 on an infinite perfect plane, so a given return resistance
dissipates 0.50–0.53 of what it would under the λ/4 (Appendix A.7). **Every 5/8 λ dB rests on the
JPC-350's Q at 24.9 and 28.2 MHz, which nobody has measured**, so every such figure carries COIL-Q and
5/8-COND. The book reactances are not cross-checks for this whip: DeMaw's "approximately 165 Ω"
capacitive (*ARRL Antenna Compendium* Vol 2, PDF p.63) states no length, diameter or frequency, and
over 0.58–0.64 λ the length moves the reactance more than any diameter does.

**The end-fed half wave.** It is fed at one end, near a current minimum, and its feed resistance R_f
is the antenna's property, not the transformer's. The books put an end-fed half wave's end impedance
at 3,000–5,000 Ω (ARRL Vol 2 section 11.1.4, PDF p.417, for a Zepp on open-wire line) and give "around
35 and 2,500 Ω" for quarter- and half-wavelength random wires (Vol 3 section 19.1.1 *End-Fed Random Wire*,
PDF p.382), neither measured. **The model's own class is lower: 1–2 kΩ** on these geometries (MODELLED,
spec decision (a)); the matrix quotes no EFHW feed resistance as a number, because R × AGT at an end
feed moves with segmentation, and D17's feed fraction implies about 2.2 kΩ at R_m ≈ 73 Ω. The
transformer's 2800 Ω is its design load, not the antenna's resistance. A return-path resistance R_g
in series at the feed dissipates at most R_g/(R_f + R_g) of the input (Appendix A.6): small at the
design load, and larger at the model's 1 kΩ:

| R_g in the return path | R_f = 2800 Ω (design load): fraction, dB | R_f = 1000 Ω (the model's class): fraction, dB | The same R_g under a λ/4's 36.6 Ω |
|---|---|---|---|
| 30 Ω | 1.1 %, 0.05 dB | 2.9 %, 0.13 dB | 2.6 dB |
| 100 Ω | 3.4 %, 0.15 dB | 9.1 %, 0.41 dB | 5.7 dB |
| 300 Ω | 9.7 %, 0.44 dB | 23.1 %, 1.14 dB | 9.6 dB |

*(**[DERIVED]** first order, Appendix A.6; `tools/verify_tables.py` §28. A sensitivity illustration,
not a comparison of like objects: a radial field's loss resistance referred to its own feed current is
not an EFHW counterpoise's (#11). It holds only while the return is not resonant, and it is an upper
bound on the loss: the real part of a radiating shield's impedance includes its radiation.)*

**So the term a builder controls with radials becomes small for an EFHW.** That is the half of the
"the ground equation changes" premise that is right. The other half is wrong: ground loss happens
wherever the radiator's own near fields meet lossy soil, and the return path is only one of those
places.

**Where the return current goes (Q-B1).** With a counterpoise at the box and the K9YC choke beside it
(R1), on the sloper fed at 5 ft with its apex at 29 ft over average soil, a 13 ft counterpoise along the
ground carries Re(I_cp/I_f) = +0.97 of the feed current on 40 m and +0.99 on 20 m,
leaving Re(I_sh/I_f) = +0.02 on the shield. A 3.5 ft wire hanging straight down leaves +0.30 on the
shield and puts 26.5 W of 100 W into the choke on 40 m (cold R_S; that row is CPS, FB, NC:sh,
FG and BU).
On 15 m the 13 ft wire takes +1.14 and on 10 m +1.63, with −0.57 on the
shield: on those bands the counterpoise and the shield form a loop near resonance (13 ft is 0.28 λ and
0.37 λ in free space, longer electrically 0.5 ft over the soil), while 7 ft does not
(+0.90 / +0.09 on 15 m, +0.95 / +0.05 on 10 m, counterpoise / shield; both rows BU, and the 10 m 13 ft row
NC:sh). **Only three lengths were modelled (3.5, 7 and 13 ft)**, so these are the best of three, not
an optimum: 13 ft on 40 and 20 m and 7 ft on 15 and 10 m. The physics is the guide between the nodes:
avoid a length at which the counterpoise and the shield form a loop near resonance, and give the
return an impedance that dominates the split, which a resonant length does not guarantee. A finer
length sweep is pending, and no length between the three is interpolated (#1). Of the three lengths
modelled, 7 ft is the only one that on no band forms a near-resonant loop with the shield (13 ft does on
15 and 10 m) or leaves about a third of the return on the shield (3.5 ft hanging: +0.28 to +0.30 on
40–10 m). On 40 m it costs −0.37 dB of Ga against 13 ft on the sloper, where it leaves
+0.11 on the shield and puts 11.4 W in the choke (FB, BU); a finer length sweep is pending. (GEN:split;
MODELLED.)

**Where the soil loss goes (Q-B0).** The flux partition divides the delivered power into the space
wave, the choke and the soil by radius from the wire's foot, with the energy budget closed and stated
row by row (results report GEN:qb0; a row whose residual exceeds 2 % is refused). For the 17 m
vertical wire with R1 over average soil, the soil within 0.5 λ takes 0.225 of the delivered
power with the bottom end at 0.5 ft, 0.172 on the 29 ft mast, and 0.133 with the
bottom at 0.1 λ, while the share beyond 0.5 λ, mostly far-field reflection, rises from
0.494 to 0.533 to 0.563. **Raising the bottom end reduces the
near-field soil loss only partly.** What the return does to the soil within 0.5 λ, as a partition of the
delivered power (GEN:qb0, residuals stated per row, refused above 2 %; R5 partitioned for its first
box model only): on 40 m the counterpoise and choke change it by 0.054 or less of the input against the
shield alone (R4 minus R1, 14 shapes); on 20 m R1's share is below R4's by +0.015 to +0.094
(14 shapes), on 17 m by +0.103 to +0.104 (2), on 15 m by +0.023 to +0.333 (6) and on 10 m by
+0.028 to +0.082 (4), the 15 and 10 m R1 rows with the 7 ft counterpoise and only where R4's twin
closes. The partition is by radius from the wire's foot, so it cannot say how much of that difference is
the shield's own return loss and how much the wire's near field. The
5/8 λ's own partition on 10 m (two radials at 5 ft, average soil) puts 0.023 of the input
within 0.5 λ against 0.208 for the λ/4 over the same radials, with the budget closed to
+0.27 % and −1.22 % (GEN:f58a3; those runs carry no coax, because the flux tool
refuses a grounded shield). **That pair is a partition of the input, not a ratio of near-field
losses:** the middle annulus also takes space wave absorbed at steep angles. What it does show is
that the 5/8 λ pays no near-field penalty at its voltage maximum. The partition table covers the
central rows and, on 15 and 10 m, the 7 ft R1 rows; R5's partition covers its first transformer-box model only. The ARRL says the same
in prose, in a QRP SOTA contribution that then draws the opposite practical conclusion: *"The RF
voltage is high and will couple to the ground which will affect the impedance and possible ground
losses. Nevertheless, this eliminates the need for a set of ground radials"* (*Antenna Book* 25th
ed., Vol 3, section 19.4, PDF p.403).

### 3a.5 Over real soil: the three radiators, band by band

The return path is an axis of its own for the EFHW, and the tables name it in the owner's terms:

- **R1, a counterpoise and a choke at the transformer box**: the primary case, and this station's
  preferred set-up. In the tables, #16 wire along the ground at 0.5 ft (hanging where the feed is high
  and the wire is no longer than its drop, CPS) with the K9YC choke: 13 ft on 40, 20 and 17 m, and
  7 ft on 15 and 10 m, the best of the three lengths modelled (3.5, 7, 13 ft; §3a.4).
- **R4, the shield only**, no counterpoise and no choke: the vendor's recommended set-up, and the case
  that shows what the feedline does when it is the counterpoise.
- The matrix also runs R2 (counterpoise, choke 10 ft down the line), R3 (counterpoise, no choke), R5
  (shield only, choke at the box, §3a.6) and R6 (shield only, choke 10 ft down the line, so the first
  10 ft of shield is a defined counterpoise). They are in the results report.

**How to read the tables.** Gains are dBi over average soil, antenna side, AGT-corrected, mean azimuth
(the EFHW's best azimuth after the slash). The Δ column is the absolute difference against the
vertical over four radials of the same band and soil. "Bracket" is the 5/8 λ's or the loaded whip's Ga
over coil Q 25…100, or, on 15 and 10 m, the EFHW's Ga over three source models; for an R4 row the
budget refuses, the step-free variant is a numerical check on that budget, not a value. **Flags:** HT,
a feed above the 4 ft calibration (no EFHW row is calibrated at all); CU, no convergence case covers
that vertical geometry; NC:G or NC:R, the sweep's case is not converged in gain or in R × AGT; NC:q, the
EFHW quantities that did not converge between grids; FG, printed at the finer grid; FB±s, an AGT-line
fallback with its stake in dB; BC, a budget correction applied; BF r, the budget residual r exceeds the
flux tool's limit, so every gain of that row is n/q; BU, no budget twin; CS, the coax hangs in the air;
CPS, a counterpoise no longer than its drop, hanging; NA, the AGT acceptance failed; RR, a resonant
return; COIL-Q and 5/8-COND, an unmeasured coil Q. Full definitions are in the results report's legend.
All rows **[MODELLED]**, unvalidated on the antenna side.

**40 m.** The vertical here is the loaded 25 ft whip on the MO-3.

<!-- mirror: GEN:contrast rows=14; docs/audit/2026-10-19-efhw-results.md, checked by tools/verify_sweep_prose.py -->
| Band | Soil | Radiator and support | Ground system or return | Ga (dBi) | 5-20 mean / best az (dBi) | 20-45 mean / best az (dBi) | Against the vertical over four radials: ΔGa / Δ5-20 / Δ20-45 mean (dB) | Ga after the transformer, 0 to 0.6 dB VENDOR (dBi) | Bracket of Ga (dBi) | Flags |
|---|---|---|---|---|---|---|---|---|---|---|
| 40 m | avg | vertical: 25 ft whip on the MO-3, JPC-350 at Q 47 (loaded), no support | 4 radials flat at 5 ft | -5.59 | -1.99 / — | -0.90 / — | 0 (the reference) | — (no transformer) | Q 25…100 -5.87…-5.42 | HT CU COIL-Q |
| 40 m | avg | vertical: 25 ft whip on the MO-3, JPC-350 at Q 47 (loaded), no support | 2 radials flat at 5 ft | -6.72 | -3.23 / — | -2.03 / — | -1.13 / -1.24 / -1.13 | — (no transformer) | Q 25…100 -7.17…-6.43 | HT COIL-Q |
| 40 m | avg | EFHW 4010, mast: sloper feed-low, apex 29 ft | R1: 13 ft counterpoise and K9YC choke at the box | -3.94 | -5.61 / -3.70 | -0.95 / +0.72 | +1.65 / -3.62 / -0.05 | -4.54…-3.94 | — | HT |
| 40 m | avg | EFHW 4010, mast: sloper feed-low, apex 29 ft | R4: shield only (the vendor's set-up) | -3.78 | -5.43 / -3.55 | -0.78 / +0.88 | +1.81 / -3.44 / +0.12 | -4.38…-3.78 | — | HT |
| 40 m | avg | EFHW 4010, mast: inverted-L, 29 ft / horizontal | R1: 13 ft counterpoise and K9YC choke at the box | -3.32 | -4.40 / -3.06 | +0.06 / +1.33 | +2.27 / -2.41 / +0.96 | -3.92…-3.32 | — | HT |
| 40 m | avg | EFHW 4010, mast: inverted-L, 29 ft / horizontal | R4: shield only (the vendor's set-up) | -3.04 | -4.10 / -2.70 | +0.34 / +1.65 | +2.55 / -2.11 / +1.24 | -3.64…-3.04 | — | HT |
| 40 m | avg | EFHW 4010, mast: inverted-V, apex 29 ft, end 5 ft | R1: 13 ft counterpoise and K9YC choke at the box | -4.30 | -6.52 / -5.10 | -1.22 / -0.66 | +1.29 / -4.52 / -0.32 | -4.90…-4.30 | — | HT |
| 40 m | avg | EFHW 4010, mast: inverted-V, apex 29 ft, end 5 ft | R4: shield only (the vendor's set-up) | -3.98 | -6.18 / -4.76 | -0.89 / -0.30 | +1.61 / -4.19 / +0.01 | -4.58…-3.98 | — | HT |
| 40 m | avg | EFHW 4010, tree: sloper feed-low, apex 30 ft | R1: 13 ft counterpoise and K9YC choke at the box | -3.88 | -5.44 / -3.55 | -0.86 / +0.81 | +1.71 / -3.45 / +0.04 | -4.48…-3.88 | — | HT |
| 40 m | avg | EFHW 4010, tree: sloper feed-low, apex 30 ft | R4: shield only (the vendor's set-up) | -3.72 | -5.26 / -3.40 | -0.69 / +0.96 | +1.87 / -3.27 / +0.21 | -4.32…-3.72 | — | HT |
| 40 m | avg | EFHW 4010, tree: horizontal 25 ft | R1: 13 ft counterpoise and K9YC choke at the box | -1.93 | -6.17 / -3.54 | +0.64 / +2.79 | +3.66 / -4.18 / +1.54 | -2.53…-1.93 | — | CPS CS FB±0.00 HT |
| 40 m | avg | EFHW 4010, tree: horizontal 25 ft | R4: shield only (the vendor's set-up) | -1.74 | -5.99 / -3.34 | +0.84 / +2.97 | +3.85 / -4.00 / +1.74 | -2.34…-1.74 | — | CS HT |
| 40 m | avg | EFHW 4010, tree: sloper feed-high 30 -> 5 ft | R1: 13 ft counterpoise and K9YC choke at the box | -3.61 | -5.42 / -3.59 | -0.63 / +0.99 | +1.99 / -3.43 / +0.27 | -4.21…-3.61 | — | CPS CS HT |
| 40 m | avg | EFHW 4010, tree: sloper feed-high 30 -> 5 ft | R4: shield only (the vendor's set-up) | -3.43 | -5.34 / -3.61 | -0.47 / +1.10 | +2.16 / -3.35 / +0.43 | -4.03…-3.43 | — | CS HT |

*(**[MODELLED]**, unvalidated on the antenna side: results report GEN:contrast, average soil; the flags are per row.)*

All 6 EFHW shapes have more Ga than the loaded vertical over four radials, by +1.29 to +3.66 dB
with R1 on the antenna side and +0.69 to +3.66 dB once the transformer's 0–0.6 dB (VENDOR) is taken off,
because the whip's coil and short radiator cost it efficiency. **In the 5–20° window the vertical is
ahead**, by the EFHW's −4.52 to −2.41 dB (mean azimuth, R1, before the transformer), and in the 20–45°
window the EFHW is −0.32 to +1.54 dB against it. That is §9.3's result, now with the support stated.
On 40 m **R1 does not help** against the shield alone: R1 minus R4 is −0.32 to −0.16 dB in Ga, the choke's few watts
against a shield return that costs little at 0.18 λ. Two 24.25 ft radials (the station's
stack) instead of four λ/4 radials cost the vertical −1.13 dB in Ga and −1.24 dB at
5–20°; count and length change together there.

**20 m.**

<!-- mirror: GEN:contrast rows=14; docs/audit/2026-10-19-efhw-results.md, checked by tools/verify_sweep_prose.py -->
| Band | Soil | Radiator and support | Ground system or return | Ga (dBi) | 5-20 mean / best az (dBi) | 20-45 mean / best az (dBi) | Against the vertical over four radials: ΔGa / Δ5-20 / Δ20-45 mean (dB) | Ga after the transformer, 0 to 0.6 dB VENDOR (dBi) | Bracket of Ga (dBi) | Flags |
|---|---|---|---|---|---|---|---|---|---|---|
| 20 m | avg | vertical: λ/4 whip, no support | 4 radials flat at 5 ft | -5.31 | -1.24 / — | -0.63 / — | 0 (the reference) | — (no transformer) | — | HT CU |
| 20 m | avg | vertical: λ/4 whip, no support | 2 radials flat at 5 ft | -5.49 | -1.46 / — | -0.81 / — | -0.18 / -0.22 / -0.18 | — (no transformer) | — | HT |
| 20 m | avg | EFHW 4010, mast: sloper feed-low, apex 29 ft | R1: 13 ft counterpoise and K9YC choke at the box | -3.74 | -2.65 / -0.36 | +0.82 / +2.71 | +1.57 / -1.42 / +1.45 | -4.34…-3.74 | — | FB±0.01 HT |
| 20 m | avg | EFHW 4010, mast: sloper feed-low, apex 29 ft | R4: shield only (the vendor's set-up) | -4.96 | -3.74 / -1.37 | -0.39 / +1.83 | +0.36 / -2.50 / +0.24 | -5.56…-4.96 | — | HT BC |
| 20 m | avg | EFHW 4010, mast: inverted-L, 29 ft / horizontal | R1: 13 ft counterpoise and K9YC choke at the box | -3.39 | -0.67 / +1.38 | +0.98 / +4.06 | +1.92 / +0.56 / +1.61 | -3.99…-3.39 | — | FB±0.01 HT |
| 20 m | avg | EFHW 4010, mast: inverted-L, 29 ft / horizontal | R4: shield only (the vendor's set-up) | -4.43 | -1.73 / +0.64 | -0.10 / +3.28 | +0.88 / -0.49 / +0.53 | -5.03…-4.43 | — | NA HT BC |
| 20 m | avg | EFHW 4010, mast: inverted-V, apex 29 ft, end 5 ft | R1: 13 ft counterpoise and K9YC choke at the box | -5.34 | -1.21 / +1.17 | -0.92 / +1.30 | -0.03 / +0.03 / -0.29 | -5.94…-5.34 | — | FB±0.00 HT |
| 20 m | avg | EFHW 4010, mast: inverted-V, apex 29 ft, end 5 ft | R4: shield only (the vendor's set-up) | -6.39 | -2.37 / +0.71 | -1.98 / +1.28 | -1.08 / -1.14 / -1.35 | -6.99…-6.39 | — | NA HT BC |
| 20 m | avg | EFHW 4010, tree: sloper feed-low, apex 30 ft | R1: 13 ft counterpoise and K9YC choke at the box | -3.77 | -2.47 / -0.22 | +0.82 / +2.74 | +1.54 / -1.24 / +1.45 | -4.37…-3.77 | — | FB±0.01 HT |
| 20 m | avg | EFHW 4010, tree: sloper feed-low, apex 30 ft | R4: shield only (the vendor's set-up) | -4.99 | -3.56 / -1.23 | -0.39 / +1.88 | +0.33 / -2.33 / +0.24 | -5.59…-4.99 | — | HT BC |
| 20 m | avg | EFHW 4010, tree: horizontal 25 ft | R1: 13 ft counterpoise and K9YC choke at the box | -1.67 | -1.63 / +1.02 | +3.17 / +5.33 | +3.65 / -0.39 / +3.80 | -2.27…-1.67 | — | CPS CS FB±0.00 HT |
| 20 m | avg | EFHW 4010, tree: horizontal 25 ft | R4: shield only (the vendor's set-up) | -2.09 | -1.59 / +1.00 | +2.78 / +4.75 | +3.22 / -0.35 / +3.41 | -2.69…-2.09 | — | CS HT |
| 20 m | avg | EFHW 4010, tree: sloper feed-high 30 -> 5 ft | R1: 13 ft counterpoise and K9YC choke at the box | -3.14 | -2.31 / -0.18 | +1.60 / +3.10 | +2.17 / -1.07 / +2.23 | -3.74…-3.14 | — | CPS CS HT |
| 20 m | avg | EFHW 4010, tree: sloper feed-high 30 -> 5 ft | R4: shield only (the vendor's set-up) | -3.23 | -2.52 / -0.82 | +1.52 / +3.40 | +2.08 / -1.28 / +2.15 | -3.83…-3.23 | — | CS HT |

*(**[MODELLED]**, unvalidated on the antenna side: results report GEN:contrast, average soil; the flags are per row.)*

With R1 the EFHW against the λ/4 reads −0.03 to +3.65 dB in Ga before the transformer
(−0.63 to +3.65 dB after it), −0.29 to +3.80 dB in the 20–45° window and −1.42 to +0.56 dB at
5–20°: 5 of 6 shapes lead in Ga and the inverted-V is level; at the lowest angles, in the mean
azimuth, the two are close. **Here R1 helps**: R1 minus R4 is
+0.09 to +1.22 dB in Ga, because the grounded 25 ft shield is about 0.36 λ on 20 m and its own
current runs 0.5 ft over the soil.

**17 m.**

<!-- mirror: GEN:contrast rows=6; docs/audit/2026-10-19-efhw-results.md, checked by tools/verify_sweep_prose.py -->
| Band | Soil | Radiator and support | Ground system or return | Ga (dBi) | 5-20 mean / best az (dBi) | 20-45 mean / best az (dBi) | Against the vertical over four radials: ΔGa / Δ5-20 / Δ20-45 mean (dB) | Ga after the transformer, 0 to 0.6 dB VENDOR (dBi) | Bracket of Ga (dBi) | Flags |
|---|---|---|---|---|---|---|---|---|---|---|
| 17 m | avg | vertical: λ/4 whip, no support | 4 radials flat at 5 ft | -5.42 | -1.09 / — | -0.77 / — | 0 (the reference) | — (no transformer) | — | HT CU |
| 17 m | avg | vertical: λ/4 whip, no support | 2 radials flat at 5 ft | -5.40 | -1.14 / — | -0.75 / — | +0.02 / -0.05 / +0.02 | — (no transformer) | — | HT CU |
| 17 m | avg | EFHW, a home-cut λ/2 wire on the 4010's transformer, mast: 17 m vertical, 29 ft mast | R1: 13 ft counterpoise and K9YC choke at the box | -5.50 | -0.23 / -0.07 | -1.40 / -1.09 | -0.08 / +0.86 / -0.63 | -6.10…-5.50 | — | FB±0.03 |
| 17 m | avg | EFHW, a home-cut λ/2 wire on the 4010's transformer, mast: 17 m vertical, 29 ft mast | R4: shield only (the vendor's set-up) | n/q | n/q / n/q | n/q / n/q | n/q / n/q / n/q | n/q | step-free variant -6.13 (—) | BF +2.6 % |
| 17 m | avg | EFHW, a home-cut λ/2 wire on the 4010's transformer, mast: 17 m vertical, 32.8 ft mast | R1: 13 ft counterpoise and K9YC choke at the box | -5.47 | +0.06 / +0.22 | -1.83 / -1.46 | -0.06 / +1.15 / -1.06 | -6.07…-5.47 | — | FB±0.05 HT |
| 17 m | avg | EFHW, a home-cut λ/2 wire on the 4010's transformer, mast: 17 m vertical, 32.8 ft mast | R4: shield only (the vendor's set-up) | -5.94 | -0.62 / -0.08 | -2.15 / -1.19 | -0.52 / +0.47 / -1.38 | -6.54…-5.94 | — | HT BC |

*(**[MODELLED]**, unvalidated on the antenna side: results report GEN:contrast, average soil; the flags are per row.)*

The λ/2 vertical wire on the mast is **level with the λ/4 in Ga on the antenna side** (−0.08 dB on
the 29 ft mast, −0.06 dB at 32.8 ft), **level to about 0.7 dB behind after the transformer**
(−0.68 to −0.08 and −0.66 to −0.06 dB), and ahead at 5–20° by +0.26 to +0.86 and
+0.55 to +1.15 dB after it, while it gives up −0.63 and −1.06 dB at 20–45° before
it. The shield-only row on the 29 ft mast is n/q: its budget twin fails closure.

**15 m.**

<!-- mirror: GEN:contrast rows=14; docs/audit/2026-10-19-efhw-results.md, checked by tools/verify_sweep_prose.py -->
| Band | Soil | Radiator and support | Ground system or return | Ga (dBi) | 5-20 mean / best az (dBi) | 20-45 mean / best az (dBi) | Against the vertical over four radials: ΔGa / Δ5-20 / Δ20-45 mean (dB) | Ga after the transformer, 0 to 0.6 dB VENDOR (dBi) | Bracket of Ga (dBi) | Flags |
|---|---|---|---|---|---|---|---|---|---|---|
| 15 m | avg | vertical: λ/4 whip, no support | 4 radials flat at 5 ft | -5.51 | -0.94 / — | -0.93 / — | 0 (the reference) | — (no transformer) | — | HT CU |
| 15 m | avg | vertical: λ/4 whip, no support | 2 radials flat at 5 ft | -5.47 | -1.02 / — | -0.88 / — | +0.04 / -0.08 / +0.04 | — (no transformer) | — | HT CU |
| 15 m | avg | EFHW 4010, mast: sloper feed-low, apex 29 ft | R1: 7 ft counterpoise and K9YC choke at the box | -4.18 | -0.66 / +1.59 | +0.18 / +3.20 | +1.33 / +0.27 / +1.11 | -4.78…-4.18 | P1/P3/EX 5 -4.20…-4.18 | FB±0.00 HT |
| 15 m | avg | EFHW 4010, mast: sloper feed-low, apex 29 ft | R4: shield only (the vendor's set-up) | n/q | n/q / n/q | n/q / n/q | n/q / n/q / n/q | n/q | P1/P3/EX 5 n/q; step-free variant -7.50 (HT) | HT BF -3.6 % |
| 15 m | avg | EFHW 4010, mast: inverted-L, 29 ft / horizontal | R1: 7 ft counterpoise and K9YC choke at the box | -3.39 | +0.37 / +3.42 | +1.51 / +3.90 | +2.13 / +1.31 / +2.44 | -3.99…-3.39 | P1/P3/EX 5 -3.39…-3.39 | FB±0.00 HT |
| 15 m | avg | EFHW 4010, mast: inverted-L, 29 ft / horizontal | R4: shield only (the vendor's set-up) | n/q | n/q / n/q | n/q / n/q | n/q / n/q / n/q | n/q | P1/P3/EX 5 n/q; step-free variant -7.10 (HT) | HT BF -4.9 % |
| 15 m | avg | EFHW 4010, mast: inverted-V, apex 29 ft, end 5 ft | R1: 7 ft counterpoise and K9YC choke at the box | -4.07 | -2.23 / +1.11 | -1.99 / +0.85 | +1.44 / -1.30 / -1.06 | -4.67…-4.07 | P1/P3/EX 5 -4.08…-4.07 | FB±0.00 HT |
| 15 m | avg | EFHW 4010, mast: inverted-V, apex 29 ft, end 5 ft | R4: shield only (the vendor's set-up) | n/q | n/q / n/q | n/q / n/q | n/q / n/q / n/q | n/q | P1/P3/EX 5 n/q; step-free variant -7.22 (HT) | HT BF -5.6 % |
| 15 m | avg | EFHW 4010, tree: sloper feed-low, apex 30 ft | R1: 7 ft counterpoise and K9YC choke at the box | -4.18 | -0.59 / +1.64 | -0.04 / +3.08 | +1.33 / +0.34 / +0.89 | -4.78…-4.18 | P1/P3/EX 5 -4.20…-4.18 | FB±0.00 HT |
| 15 m | avg | EFHW 4010, tree: sloper feed-low, apex 30 ft | R4: shield only (the vendor's set-up) | n/q | n/q / n/q | n/q / n/q | n/q / n/q / n/q | n/q | P1/P3/EX 5 n/q; step-free variant -7.47 (HT) | HT BF -3.6 % |
| 15 m | avg | EFHW 4010, tree: horizontal 25 ft | R1: 7 ft counterpoise and K9YC choke at the box | -2.31 | +1.29 / +5.09 | +2.97 / +6.52 | +3.21 / +2.22 / +3.90 | -2.91…-2.31 | P1/P3/EX 5 -2.31…-2.31 | CPS CS FB±0.01 HT |
| 15 m | avg | EFHW 4010, tree: horizontal 25 ft | R4: shield only (the vendor's set-up) | -4.98 | +0.06 / +1.98 | -0.51 / +2.76 | +0.53 / +0.99 / +0.41 | -5.58…-4.98 | P1/P3/EX 5 -4.98…-4.94 | CS HT |
| 15 m | avg | EFHW 4010, tree: sloper feed-high 30 -> 5 ft | R1: 7 ft counterpoise and K9YC choke at the box | -3.75 | +0.32 / +3.64 | -0.22 / +2.34 | +1.76 / +1.26 / +0.71 | -4.35…-3.75 | P1/P3/EX 5 -3.75…-3.75 | CPS CS FB±0.00 HT |
| 15 m | avg | EFHW 4010, tree: sloper feed-high 30 -> 5 ft | R4: shield only (the vendor's set-up) | -5.03 | +0.52 / +2.69 | -2.18 / -0.27 | +0.48 / +1.45 / -1.26 | -5.63…-5.03 | P1/P3/EX 5 -5.03…-5.01 | CS HT |

*(**[MODELLED]**, unvalidated on the antenna side: results report GEN:contrast, average soil; the flags are per row.)*

With R1 on 7 ft, the best of the three lengths modelled, the EFHW against the λ/4 reads +1.33 to +3.21 dB in Ga before the
transformer (+0.73 to +3.21 after it), −1.06 to +3.90 dB at 20–45° and −1.30 to +2.22 dB at 5–20°
(0 of the 6 R1 rows n/q). **R4 is n/q on 4 of the 6 shapes**
(budget twins outside the flux tool's closure, BF); where both are quotable (2 shapes) R1
minus R4 is +1.28 to +2.67 dB, at 25 ft of coax; the shield's length moves R4 (results report GEN:coax).

**12 and 10 m: the 5/8 λ's bands.**

<!-- mirror: GEN:contrast rows=20; docs/audit/2026-10-19-efhw-results.md, checked by tools/verify_sweep_prose.py -->
| Band | Soil | Radiator and support | Ground system or return | Ga (dBi) | 5-20 mean / best az (dBi) | 20-45 mean / best az (dBi) | Against the vertical over four radials: ΔGa / Δ5-20 / Δ20-45 mean (dB) | Ga after the transformer, 0 to 0.6 dB VENDOR (dBi) | Bracket of Ga (dBi) | Flags |
|---|---|---|---|---|---|---|---|---|---|---|
| 12 m | avg | vertical: λ/4 whip, no support | 4 radials flat at 5 ft | -5.49 | -0.66 / — | -1.00 / — | 0 (the reference) | — (no transformer) | — | HT CU |
| 12 m | avg | vertical: λ/4 whip, no support | 2 radials flat at 5 ft | -5.44 | -0.75 / — | -0.95 / — | +0.05 / -0.08 / +0.06 | — (no transformer) | — | HT CU |
| 12 m | avg | vertical: 5/8 λ whip, JPC-350 at the feed at Q 47, no support | 4 radials flat at 5 ft | -3.18 | +0.59 / — | +0.25 / — | +2.31 / +1.26 / +1.25 | — (no transformer) | Q 25…100 -3.45…-3.00 | HT CU COIL-Q 5/8-COND |
| 12 m | avg | vertical: 5/8 λ whip, JPC-350 at the feed at Q 47, no support | 2 radials flat at 5 ft | -3.23 | +0.57 / — | +0.19 / — | +2.26 / +1.24 / +1.20 | — (no transformer) | Q 25…100 -3.50…-3.06 | HT CU COIL-Q 5/8-COND |
| 10 m | avg | vertical: λ/4 whip, no support | 4 radials flat at 5 ft | -5.52 | -0.48 / — | -1.14 / — | 0 (the reference) | — (no transformer) | — | HT CU |
| 10 m | avg | vertical: λ/4 whip, no support | 2 radials flat at 5 ft | -5.42 | -0.54 / — | -1.03 / — | +0.09 / -0.06 / +0.11 | — (no transformer) | — | HT |
| 10 m | avg | vertical: 5/8 λ whip, JPC-350 at the feed at Q 47, no support | 4 radials flat at 5 ft | -3.03 | +0.68 / — | +0.49 / — | +2.48 / +1.16 / +1.63 | — (no transformer) | Q 25…100 -3.30…-2.86 | HT CU COIL-Q 5/8-COND |
| 10 m | avg | vertical: 5/8 λ whip, JPC-350 at the feed at Q 47, no support | 2 radials flat at 5 ft | -3.09 | +0.66 / — | +0.42 / — | +2.43 / +1.14 / +1.56 | — (no transformer) | Q 25…100 -3.35…-2.92 | HT NC:R COIL-Q 5/8-COND |
| 10 m | avg | EFHW 4010, mast: sloper feed-low, apex 29 ft | R1: 7 ft counterpoise and K9YC choke at the box | -3.84 | +0.32 / +3.34 | -1.15 / +2.84 | +1.68 / +0.80 / -0.01 | -4.44…-3.84 | P1/P3/EX 5 -3.85…-3.84 | FB±0.00 HT |
| 10 m | avg | EFHW 4010, mast: sloper feed-low, apex 29 ft | R4: shield only (the vendor's set-up) | n/q | n/q / n/q | n/q / n/q | n/q / n/q / n/q | n/q | P1/P3/EX 5 n/q; step-free variant -5.88 (NA HT BC) | NA HT BF +6.1 % |
| 10 m | avg | EFHW 4010, mast: inverted-L, 29 ft / horizontal | R1: 7 ft counterpoise and K9YC choke at the box | -2.34 | +0.85 / +3.77 | +2.07 / +3.69 | +3.18 / +1.34 / +3.21 | -2.94…-2.34 | P1/P3/EX 5 -2.35…-2.34 | FB±0.00 HT |
| 10 m | avg | EFHW 4010, mast: inverted-L, 29 ft / horizontal | R4: shield only (the vendor's set-up) | n/q | n/q / n/q | n/q / n/q | n/q / n/q / n/q | n/q | P1/P3/EX 5 n/q; step-free variant -4.00 (NA HT BC) | NA HT BF +5.5 % |
| 10 m | avg | EFHW 4010, mast: inverted-V, apex 29 ft, end 5 ft | R1: 7 ft counterpoise and K9YC choke at the box | -4.22 | -0.40 / +2.57 | -1.06 / +2.97 | +1.29 / +0.08 / +0.08 | -4.82…-4.22 | P1/P3/EX 5 -4.23…-4.22 | FB±0.00 HT |
| 10 m | avg | EFHW 4010, mast: inverted-V, apex 29 ft, end 5 ft | R4: shield only (the vendor's set-up) | n/q | n/q / n/q | n/q / n/q | n/q / n/q / n/q | n/q | P1/P3/EX 5 n/q; step-free variant -5.59 (NA HT BC) | NA HT BF +5.1 % |
| 10 m | avg | EFHW 4010, tree: sloper feed-low, apex 30 ft | R1: 7 ft counterpoise and K9YC choke at the box | -3.82 | +0.32 / +3.41 | -1.21 / +2.81 | +1.70 / +0.80 / -0.06 | -4.42…-3.82 | P1/P3/EX 5 -3.83…-3.82 | FB±0.00 HT |
| 10 m | avg | EFHW 4010, tree: sloper feed-low, apex 30 ft | R4: shield only (the vendor's set-up) | n/q | n/q / n/q | n/q / n/q | n/q / n/q / n/q | n/q | P1/P3/EX 5 n/q; step-free variant -5.85 (NA HT BC) | NA HT BF +6.1 % |
| 10 m | avg | EFHW 4010, tree: horizontal 25 ft | R1: 7 ft counterpoise and K9YC choke at the box | -1.45 | +3.54 / +8.02 | +2.30 / +5.74 | +4.07 / +4.02 / +3.44 | -2.05…-1.45 | P1/P3/EX 5 -1.45…-1.45 | CPS CS FB±0.00 HT BC |
| 10 m | avg | EFHW 4010, tree: horizontal 25 ft | R4: shield only (the vendor's set-up) | -2.84 | +2.06 / +7.07 | +1.11 / +5.30 | +2.67 / +2.54 / +2.25 | -3.44…-2.84 | P1/P3/EX 5 -2.86…-2.84 | CS HT |
| 10 m | avg | EFHW 4010, tree: sloper feed-high 30 -> 5 ft | R1: 7 ft counterpoise and K9YC choke at the box | -2.70 | +0.67 / +4.79 | +0.39 / +3.56 | +2.81 / +1.15 / +1.53 | -3.30…-2.70 | P1/P3/EX 5 -2.70…-2.70 | CPS CS FB±0.00 HT BC |
| 10 m | avg | EFHW 4010, tree: sloper feed-high 30 -> 5 ft | R4: shield only (the vendor's set-up) | -3.74 | +0.66 / +4.77 | -1.53 / +1.81 | +1.78 / +1.14 / -0.39 | -4.34…-3.74 | P1/P3/EX 5 -3.75…-3.74 | CS HT |

*(**[MODELLED]**, unvalidated on the antenna side: results report GEN:contrast, average soil; the flags are per row.)*

**The 5/8 λ against the λ/4 at the same radials (Q-A2).** Over average soil, over the same four or two
radials on 12 and 10 m, the 5/8 λ leads by +2.21 to +2.49 dB in Ga, +1.16 to +1.32 dB at 5–20° and
+1.14 to +1.63 dB at 20–45°, coil included at Q 47. Over poor soil the 5–20° lead grows to
+2.59 to +2.80 dB. **Over good soil the sign reverses at 5–20°**: −0.44 to −0.35 dB, while Ga
(+1.98 to +2.49 dB) and 20–45° still favour the 5/8 λ. That is the honest form of "3 dB over a quarter
wave": the 3 dB is a perfect-ground, lossless, observer-on-the-plane figure (ARRL Vol 1 Table 2.3).
**Over real soil, in this model, the 5/8 λ's lead is mostly in radiated fraction**: its Ga lead is
larger than its low-angle lead, because less of its power goes into the soil under it (§3a.4's
partition) and its high-angle lobe takes part of what remains out of the 5–20° window. W8JI's
"pattern" attribution is for a VHF vehicle-roof model and is not this result (#11).
Two of the four ground systems Q-A2 asks for are **not answered here**: radials at 0.5 ft, which need
their own builder, and the perfect-ground recovery of the book figure. No number from elsewhere fills
either gap.

**The EFHW on 10 m**, with R1 on 7 ft, the best of the three lengths modelled (3.5, 7, 13 ft): against the λ/4 it reads
+1.29 to +4.07 dB in Ga before the transformer (+0.69 to +4.07 after it) and +0.08 to +4.02 dB at
5–20° (6 of 6 shapes ahead in Ga; 0 R1 rows n/q). With the 13 ft counterpoise the
same shapes read −0.99 to +2.30 dB in Ga against the λ/4 (GEN:returns): the loop that length forms with
the shield is why 13 ft is the worst of the three there. R4 is n/q on 4 of the 6 shapes (BF,
NA); where both are quotable (2 shapes) R1 minus R4 is +1.04 to +1.39 dB, at 25 ft of coax and
moved by its length (GEN:coax), so on 10 m with 7 ft **R1 helps** where the
model can say; with 13 ft the sign was not resolved.

**Ranking the three on 10 m, per support** (average soil, Ga / 5–20° mean, dBi; the EFHW after the
transformer's 0–0.6 dB). No support: the 5/8 λ over four radials, −3.03 / +0.68, ahead of the λ/4. On the
mast, the best EFHW shape reads −2.94 to −2.34 / +0.25 to +0.85, level with, within the transformer's bracket, the 5/8 λ. In a tree, the best shape reads
−2.05 to −1.45 / +2.94 to +3.54, ahead of the 5/8 λ.

### 3a.6 Deploying the EFHW: the choke, the counterpoise, the voltages, the band changes

**The choke-and-counterpoise rule (Q-B6).** The ARRL states it twice:

> *"The EFHW requires a counterpoise to stabilize the feed point impedance. The outer surface of the
> coaxial feed line often serves as the counterpoise, so do not use a feed point choke balun without
> a counterpoise wire."* (*Antenna Book* 25th ed., Vol 2, section 12.1.2, PDF p.530)

> *"EFHW designs that depend on this common-mode path as part of the radiating element will not work
> properly if a choke is placed on the feed line at the antenna."* (Vol 3, section 24.6.2, PDF p.830)

The same section 12.1.2 page gives the placement: a choke *"can be added 10 feet or more from the feed point,
or where the feed line reaches ground level if the feed point is elevated"*, and with the feed near
the ground *"a few feet of wire connected to the feed line shield will supplement the feed line shield
in stabilizing the feed point impedance. If installed with the feed point elevated, the feed line
shield serves as a counterpoise and a separate wire is not used."* For an EFHW the current on the
shield's outer surface **is** the counterpoise current, so **the choke goes where the counterpoise is
meant to end**:

- **With a counterpoise at the box (R1)**, the choke goes at the box, and the counterpoise carries the
  return. Of the three lengths modelled (3.5, 7, 13 ft), the best are 13 ft on 40 and 20 m and 7 ft on
  15 and 10 m; 7 ft is the only one of the three that forms no near-resonant loop and does not leave a
  third of the return on the shield on any band, at −0.37 dB of Ga against 13 ft on 40 m; a finer
  length sweep is pending (§3a.4).
- **Without a counterpoise wire**, the choke goes 10 ft or more down the line (R6), so that the first
  stretch of shield is the counterpoise, or where the line reaches the ground under an elevated feed.
  The ARRL's down-the-line placement with a wire fitted as well is R2. What it costs in the model: on
  40 m R6 reads −0.59 to −0.30 dB against R4 over the six shapes, and on 10 m −1.67 to −0.20 dB against R1 with
  7 ft (GEN:returns, average soil).
- **Never a choke at the box with nothing else (R5).** What "will not work properly" means in numbers,
  on the 40 m sloper (apex 29 ft, average soil): Ga −7.90…−7.47 dBi over the two transformer-box
  models, against −3.78 dBi for the shield alone, with the choke taking 57.5…61.0 W of
  100 W at 525…541 V across it; on 20 m, −8.67…−7.73 against −4.96 dBi and
  60.2…67.5 W. In the budget the choke takes 0.584 of the delivered power and the sky
  0.176, against 0.421 for R4 (the partition covers the first box model only).
  **Those watts are at the choke's cold R_S. They mark a problem, not a dissipation you would see**: a
  ferrite choke would heat, its R_S would change, and the figure is a bracket on a failure, not a
  prediction of the owner's choke. (MODELLED; NC:Ga and FG on those rows.) With R1 the same choke
  takes 3.8 W.

**Why operators say an EFHW needs no counterpoise** (`docs/audit/2026-10-25-efhw-counterpoise-reports.md`).
The vendor: *"An EFHW antenna does NOT need a counterpoise"*, the return being "the coaxial cable
shield", and *"bench tests show no change in VSWR with or without a 'counterpoise' wire"* (MyAntennas,
VENDOR). The model agrees on the physics and disagrees on what the evidence shows.

- **In the vendor's set-up the shield is the return.** Under R4 the SWR at the transformer moves with
  the coax length, which it could not do if the shield were not part of the antenna: from 15 to 35 ft
  of coax the largest change over the shapes is 5.73 on 20 m, 5.97 on 15 m and
  3.96 on 10 m, against 1.87, 1.01 and 0.68 with R1 (SWR
  against 2800 Ω through an ideal transformer, DERIVED; only its changes are used). "No counterpoise
  needed" means no *separate* counterpoise.
- **A better (lower) SWR came with a lower Ga, so a meter cannot judge a return system.** The return
  path is in series with the wire at the feed, and on 40 and 20 m these modelled feeds sit below the 2800 Ω design load
  (counterpoise review, section 3e), so any loss added there moves the match *toward* it. Over every matched pair on 40 and 20 m whose Ga is
  quotable, adding a counterpoise without a choke (R4 → R3) never lowered the SWR while raising Ga:
  "SWR down, Ga up" was 0 of 524 pairs on 40 m and 0 of 509 on 20 m. Adding the
  counterpoise **and** the choke (R4 → R1) on 20 m raised the SWR and Ga together in 322 of
  516 pairs. Read literally, SWR and Ga usually moved the same way: of the pairs that changed
  by more than the small thresholds, 121 of 131 on 40 m and 377 of
  393 on 20 m went up together or down together, and on 40 m most changes (393 of
  524) were small. The "it made it worse" reports are true of the SWR, and say almost nothing
  about the signal. (GEN:swrga; the pairs pool correlated cases, so read them as a tendency.)
- **The owner's field test, the one that settles it.** At 10 W, one band at a time, with a clamp-on RF
  current probe over the coax: (1) the vendor set-up, reading the shield current 1 ft below the box,
  at mid-run and at the radio, and the SWR while touching the rig; (2) the 13 ft wire added at the box
  without a choke, clamping the wire too; (3) the choke added at the box; the shield current below it
  should fall to a few per cent of the feed current on 40 and 20 m, and the SWR should stop responding
  to the rig, though the model's tendency (GEN:swrga) is for it to rise on 20 m; (4) briefly, the choke at the box with no wire, feeling the
  choke after a minute, never at 100 W; (5) the efficiency question itself: alternate R4 and R1 every
  30 s for 10 minutes into a remote receiver (a WebSDR or skimmer several hundred km away), and count
  only a median difference above about 1 dB that keeps its sign over several sessions. Steps 1–4 test
  the mechanism; only step 5 tests "worse". A field-strength meter a few metres away reads the near
  field and the ground wave, not Ga.

**The high-voltage ends (Q-B3).** At 100 W with R1, the voltage across the transformer is
534–641 V on 40 m and 273–428 V on 20 m, and the wire's ends sit at 640–856 V and
314–606 V to the soil where the near-field path is quotable; at 5 W, by √P, 143–191 V and
70–136 V (DERIVED). The 17 m vertical on the mast: 563 V across the transformer and
485 V from its bottom end to the soil. **No 10 m end voltage is quoted.** (GEN:volts,
MODELLED; HT on the 40 and 20 m rows, CPS and CS on the high feeds.) The ARRL's rules: *"Both ends of the antenna will be high voltage points and should be
kept clear of tree branches and leaves, and away from where they can be touched accidentally"* (Vol 2
section 12.1.2, PDF p.529); insulate a counterpoise's free end, because *"there will likely be enough RF
voltage to cause an RF burn, particularly at 100 W or higher"* (Vol 2 section 12.1.1 *End-Fed Random Wire
Antennas*, PDF p.527, said of any counterpoise's free end); and *"Limiting power to
100 W or less is also prudent when using an EFHW in a portable or temporary station"* (Vol 3 section 19.1.1,
PDF p.381). A feed at 5 ft puts the hot end at head height: treat it like the vertical's coil (§8.3).

**Band changes (Q-B5).** On the 4010 there are none on 40, 20, 15 and 10 m: the upper three are
harmonics of the same 63 ft wire, so their rows are its harmonic patterns, not re-cut wires. The WARC
bands need a tuner, at 100 W at most (VENDOR). 17 m with the vertical wire is a second wire on the same
transformer. The vertical changes band by its coil tap or its whip length and, on the high bands, a
radial swap (§6.5). Minutes per change are not timed here.

### 3a.7 The limitation matrix

| | Loaded whip (40 m) | Full-size λ/4 (20–10 m) | 5/8 λ (12/10 m) | EFHW, vertical wire (17 m) | EFHW, sloper / inverted-L / V |
|---|---|---|---|---|---|
| **Buildable with this kit** | 25 ft whip on the MO-3, no support | the whip, no support | the 25 ft whip, no support | the mast, home-cut wire | the mast or a tree (§3a.3) |
| **Where the loss lives** | coil and return path (§3.3) | return path (§3.2) | base coil, then return path | transformer; soil under the current maximum | transformer; soil under the current maximum; the shield when it is the resonant return |
| **Near-field soil loss under the radiator** | the return current's | the return current's | small: no penalty at the voltage maximum (§3a.4) | partly reduced by raising the bottom; within 0.5 λ, R1's share is below R4's by +0.103 to +0.104 of the input where both twins close (§3a.4) | on 40 m the return moves the share within 0.5 λ by 0.054 or less; on 20–10 m R1's is below R4's (+0.015 to +0.094, +0.023 to +0.333, +0.028 to +0.082 on 20, 15, 10 m), a partition of the input the radius split cannot attribute (§3a.4) |
| **What the ground system must do** | the whole return; it is most of the antenna | the whole return | the whole return at a lower current | a small return: counterpoise + choke, or the shield | the same |
| **Length and support** | 25 ft + riser, free-standing | 246/f, free-standing | 615/f, free-standing | the mast at 29 ft (ASSUMED) | 63 ft of wire and a 29–30 ft support |
| **Band change** | coil tap (§5.4) | whip length; radial set (§6.5) | whip length and coil | another wire | none on 40/20/15/10 m; WARC by tuner (VENDOR) |
| **Voltage points** | whip tip, coil, radial tips (§8.3) | radial tips (§8.3) | the base and the coil, at head height (§8.3) | the bottom end, near the soil | both wire ends; the feed end at head height on a 5 ft feed |
| **Characteristic failure** | sparse radials; coil Q | sparse radials; coax as an extra radial (§4.7) | coil Q and coil heating; the good-soil sign reversal at low angles | a resonant shield return | a resonant return; a choke at the box with no counterpoise (R5) |
| **Receive** | §4.4's caveat: any vertically polarised radiator; no quantitative claim | the same | the same | the same | mixed polarisation; no claim |
| **Site it fits** | no tree, no permission, 40 m | no tree, the high bands | 12/10 m, no tree, poor soil | a mast and 17 m | a tree or a mast, permission to tie off |

*(Every cell from §3, §3a.3–§3a.6 and §8.3, which carry the sources and provenance; the matrix adds no
number. The 2:1 bandwidth of each radiator is not computed here.)*

### 3a.8 Models against operator A/B reports

The package needs one rule for weighing an operator's A/B comparison against a model, because the
two disagree here as elsewhere. DeMaw W1FB compared a 40 m λ/4 sloping wire at 45° and a 5/8 λ sloping
wire whose pitch he does not state, both over 20 on-ground radials, switched, with the idle antenna
detuned: state-side *"signals received at my Michigan QTH averaged 3-6 dB louder with the 5/8-wave
antenna"*, while on DX *"The 1/4-wave radiator had the edge 75% of the time"* (*ARRL Antenna
Compendium* Vol 2, PDF p.63, printed p.54; OPERATOR REPORT).

**The rule.** An operator A/B is evidence about one installation, one path mix and one time window; it
is cited with those conditions and never converted into a gain figure. It counts against a model only
when the model reproduces the stated geometry (shape, pitch, ground system, matching and the detuning
of the idle antenna), is scored in the elevation window the paths used, and predicts the opposite sign
by more than the report's resolution, about one S unit. Agreeing in sign, it is cited as *consistent
with* the model, not as confirmation; unswitched, or with the idle antenna live, it is anecdote and
carries no weight. An instrumented measurement ranks above both, at its own frequency and ground.
On this rule DeMaw's split (5/8 λ ahead stateside, λ/4 ahead on DX by about one S unit) is consistent
with a raised high-angle lobe, and it cannot test a sub-decibel modelled difference.

### 3a.9 The EFHW's honest ledger

| Item | The 4010 | Source |
|---|---|---|
| Weight | 38 oz, an upper bound (a parts estimate lands lower) | VENDOR |
| Price | $135.92–$163.99 | VENDOR, the product page |
| Length | about 63 ft, plus a 29–30 ft support: the mast or a throw line | VENDOR; §3a.3 |
| Return | #16 wire and the K9YC choke at the box: of the three lengths modelled (3.5, 7, 13 ft), 7 ft is the only one forming no near-resonant loop on any band, at −0.37 dB of Ga against 13 ft on 40 m; a finer length sweep is pending (§3a.4, §3a.6) | §4.7 for the choke |
| Transformer loss | ≤ 0.6 dB (vendor; consistent with 0.4–0.6 dB measured on 49:1 FT240-43 units by others) | VENDOR; VK4BXI, two units back to back, 160–20 m (`research/sources/vk4bxi-thoughts-on-end-fed-antennas.pdf`, PDF p.7); NA6O, 7.1–28 MHz, method not stated (`research/sources/na6o-radio-projects.html`) |
| dB against the λ/4 (four radials, average soil) | per band and window in §3a.5, less the transformer's term | MODELLED |
| Minutes to deploy or change band | not timed here | — |

None of these units is the owner's ~56:1 transformer measured into the antenna's real load, and nothing
in this section describes the owner's actual unit, its SWR or its transformer beyond the vendor's bound.
The owner measurement that would replace the bound is queued (`docs/queued-verification-work.md`).

---

## 4. Efficiency on transmit *and* receive

This section exists because "efficiency" is usually discussed as one number, and what that number
*costs you* is completely different in each direction.

### 4.1 Reciprocity says the antenna is the same both ways

An antenna's gain and pattern are identical on transmit and receive. That is not a rule of thumb;
it is a theorem. A 3 dB lossy antenna is 3 dB lossy in both directions. The ARRL *Antenna Book*
Vol 1 §1.2.1, "Reciprocity In Receiving And Transmitting", states it plainly: *"Many of the
properties of an antenna used for reception are the same as its properties in transmission. It has
the same directive pattern in both cases… The impedance of the antenna is the same, at the same
point of measurement, in receiving as in transmitting."*

### 4.2 But what it costs you is not the same

On receive, you are not listening to your antenna. You are listening to the *ratio* of signal to
noise, and on the low bands both arrive through the same lossy antenna and are attenuated
together. Cut both by 6 dB and the ratio is unchanged.

The limit is whether external noise or your own receiver dominates. Computed from ITU-R P.372-17,
the cost of **6 dB of antenna loss** on receive S/N:

| 6 dB of antenna loss costs, on receive | NF 10 dB | NF 14 dB | NF 18 dB | NF 22 dB |
|---|---|---|---|---|
| **40 m, quiet rural** | 0.15 | 0.37 | 0.83 | 1.70 dB |
| **10 m, quiet site (galactic floor)** | 1.35 | **2.48** | 3.79 | 4.84 dB |
| 40 m, residential | 0.00 | 0.00 | 0.01 | 0.03 dB |
| 10 m, residential | 0.08 | 0.19 | 0.45 | 1.00 dB |

*(Author calculation — `tools/rx_crossover.py`. Receiver noise figure is given as a 10–22 dB range
rather than a number because it varies with the rig and the preamp; the range is an assumption, not
a sourced measurement. External noise is computed from ITU-R P.372-17 Table 1: quiet rural (curve D)
on 40 m, galactic (curve E) on 10 m at a quiet site (§4.3), residential (curve B) for the residential
rows. On transmit the cost is the full 6 dB in every cell.)*

On 40 m, six decibels of antenna loss costs you the full six on transmit and **nothing you can
hear** on receive. That single asymmetry explains the most common complaint in portable operating:

> **"I can hear them fine, but they can't hear me."**

It is not your imagination and it is not the other station's receiver. It is your antenna, working
exactly as physics says it should.

### 4.3 Where the rule breaks — and it breaks where you operate

The usual formulation is "HF is externally noise limited, so efficiency doesn't matter on
receive." RSGB puts the general crossover near 100 MHz, well above HF. But their statement carries
an escape clause: *"unless the receiving antenna is extremely inefficient."*

That clause is written for exactly this antenna.

**The crossover is 12 m / 10 m, and only at a quiet rural site.** The relevant floor on 10 m is **not** P.372's quiet-rural man-made curve, which gives 12.0 dB at
28 MHz — that curve describes man-made noise arriving by ionospheric reflection, and at 28 MHz the
ionosphere is largely transparent to it. What is left is **galactic noise at about 18.6 dB**, and
you cannot be quieter than the galaxy. Against a receiver at 10–22 dB that is a much closer contest
than the low bands, and antenna loss starts costing real receive sensitivity — **1.4 to 4.8 dB of
it**, depending on the rig. It is only with the preamp off, at the noisy end of the range, that the
receiver genuinely dominates.

A quiet rural site far from power lines is precisely where POTA and SOTA operators are. So:

> **In a city, antenna efficiency genuinely does not matter on receive anywhere on HF.
> At a quiet park or summit, on the high bands, it very much does.**

### 4.4 A vertical is noisier than the wire beside it

One more receive effect, independent of efficiency. ITU-R P.372 **defines** its man-made-noise model against a short vertical monopole, and the
conventional reading is that man-made noise is predominantly vertically polarised — so a vertical
couples to it better than a horizontal wire does. The polarisation claim itself is widely repeated
but I could not trace it to a primary measurement, so treat the mechanism as plausible and the
magnitude as unquantified. Two antennas
of identical efficiency at the same site can show meaningfully different noise floors, with the
vertical worse.

Combined with §1.1, this is another reason the wire in the tree keeps winning for regional work.

### 4.5 The feedline also costs you dB, before it costs you anything else

Before the choking argument, the plain arithmetic. Coax loss is small per foot and easy to ignore,
but portable runs are not short and the higher bands are not kind.

**In ascending order of loss. Each cell is 25 ft / 50 ft — two lengths coax is commonly sold
ready-made in — and the number is how much of your transmitter output never reaches the antenna.**

| Cable | 80 m | 40 m | 20 m | 15 m | 10 m |
|---|---|---|---|---|---|
| **LMR-400** | 1% / **3%** | 2% / **4%** | 3% / **5%** | 3% / **6%** | 4% / **7%** |
| **RG-213** | 2% / **4%** | 3% / **6%** | 4% / **8%** | 6% / **11%** | 7% / **13%** |
| **RG-8X** | 4% / **8%** | 6% / **11%** | 8% / **15%** | 9% / **18%** | 10% / **20%** |
| **RG-58** | 5% / **9%** | 7% / **13%** | 9% / **18%** | 11% / **21%** | 13% / **24%** |
| **RG-174** | 8% / **16%** | 11% / **21%** | 16% / **30%** | 20% / **35%** | 22% / **40%** |

*(ARRL *Antenna Book* Vol 3, Table 23.4, "Cable Attenuation (dB per 100 feet)", published by Frank
Donovan W3LPL in 2008 — tabulated directly at amateur band frequencies. All five rows come from that
one table so the comparison is on a single basis. Reproduce any cell with
`python3 tools/coax_loss.py --feet 25`.)*

**RG-174 and RG-316 are not the same cable, and the difference runs the opposite way to most
people's guess.** Both are ~0.1 in miniature 50 Ω coax and they look interchangeable in a pack. But
RG-316 uses a silver-coated copper-covered steel centre, a 95% silver-plated copper braid and PTFE
dielectric, against RG-174's bare copper-covered steel, 90% tinned braid and polyethylene. On
Belden's own datasheets — the same manufacturer, so a fair comparison — RG-316 is the **lower-loss**
cable at HF:

| | 1 MHz | 10 MHz | 50 MHz | 100 MHz |
|---|---|---|---|---|
| RG-174 (Belden 8216) | 1.9 | 3.3 | 5.8 | 8.4 dB/100 ft |
| **RG-316 (Belden 83284)** | **1.2** | **2.7** | **5.6** | **8.3 dB/100 ft** |

That is roughly **18% less loss at 10 MHz** for the same bulk, plus a much wider temperature range.

**On connectors, which is the usual objection:** RG-316 is most visible as SMA jumper stock — it is
the PTFE, high-temperature cable that lives in test equipment, where SMA dominates — and that leads
people to assume UHF-series termination is impractical. It is not. The PL-259 with a **UG-174**
reducer is specified for 0.100 in cable and names both of these by part number: *"fits (but not
limited to) RG-174, RG-188, RG-188A/U, RG-316, RG-316/U Double Shield, LMR-100A, Belden 7805R,
Belden 8216, Belden 83269, Belden 83284"* — 8216 and 83284 being the two rows above. (UG-175 is the
0.195 in reducer for RG-58; UG-176 is 0.240 in. Using the wrong one is a common error.)

**The point that actually matters is that this is a decision about thin coax in general, not about
RG-316.** Both cables are 0.100 in and take the identical connector treatment, so the connector
question does not separate them. If you are willing to run RG-174 to your antenna, RG-316 costs you
nothing extra in connectors and returns about 18% less loss. What separates them is price. What
should give you pause about *either* is mechanical: a 0.100 in cable soldered into a PL-259 is a
small braid and a thin dielectric with little strain relief, and the antenna end of a portable
vertical is exactly where a feedline gets stepped on, wound and yanked. If your radio has BNC — as
most QRP sets do — that is a better mechanical match than forcing a UHF connector onto hair-thin
coax. *(This last paragraph is my engineering judgement, not a cited measurement.)*

Two warnings on the numbers. First, popular comparison articles frequently claim the reverse — that
RG-316 is lossier below 1 GHz — so check a datasheet rather than a blog. Second, **thin coax varies
more between manufacturers than any other class**: Belden's own RG-174 measures about 3.0 dB/100 ft
at 7 MHz where the ARRL table gives 2.1. Treat the RG-174 row above as optimistic for whatever spool
you actually own.

Three things this table is really telling you:

- **RG-174 is not a cable, it is a weight decision.** ARRL names it explicitly for this: *"operators
  who carry QRP equipment may elect to use RG-174 coax, even though it has high losses, because of
  its low weight."* That is the ledger in one sentence — you are buying ounces with decibels, at 30%
  of your power on 20 m. Buy deliberately.
- **LMR-400 is the reverse trade,** and on the low bands it is barely worth carrying: 0.12 dB against
  RG-58's 0.41 dB on 80 m is a quarter of a decibel for several times the mass and stiffness.
- **The cheapest fix is neither cable. It is a shorter run.** Twenty-five feet of RG-58 on 20 m loses
  0.42 dB — better than fifty feet of RG-8X, and lighter than either. Length is the free variable,
  and the path of least resistance is to run whatever length the cable came in.

**Two independent sources agree on these numbers.** Fitting the standard two-term model
α = k₁√f + k₂f to the *RSGB Radio Data Reference Book* (5th ed., 1985) RG-series table and
evaluating it on the bands reproduces ARRL's 2008 RG-58 figures to within 4% across 80–10 m
(`tools/coax_loss.py --cross-check`). Two datasets, twenty-three years apart, one conclusion.

**And under SWR it gets worse, because loss and standing waves compound.** The total line loss is
10·log₁₀[(a²−ρ²)/(a(1−ρ²))] where a = 10^(ML/10) and ρ is |Γ| at the load; the extra is that minus
the matched loss. Fifty feet of RG-58 on 20 m goes from 0.85 dB
matched to **1.30 dB at 3:1** — a quarter of your power rather than a fifth.

### 4.6 Does the feedline length matter? Two different answers

This is the most persistent piece of feedline folklore, and the honest answer is that it depends
which of the coax's *two* conductors you mean. §4.8 and Appendix A.4 develop the point that the
inside and outside of the shield are electrically separate. Length affects them completely
differently.

**Inside the coax — differential mode — length does not matter for loss.** A matched line presents
Z₀ at its input regardless of length; loss is simply the per-foot figure times the feet. There is no
resonance to hit. The widespread rule that coax must be cut to a multiple of λ/2 is explicitly
listed among the myths in Walt Maxwell W2DU's *Reflections III*, in his catalogue of *"misdirected
concepts"* — *"pruning a dipole to exact resonance at the operating (single) frequency and feeding
with an exact multiple of a half-wavelength (λ/2) coax, as no other length will do."* Maxwell also
explains why the belief is so durable: a resonance measured at the *input* of a feedline is *"the
resonance of the combination of the antenna and the feed line, not the resonance of the antenna
alone,"* and it moves with every change of length. People measure the combination, see it change,
and conclude the length was the problem.

Length does change **what impedance your tuner has to match**, because a mismatched line transforms
the load. That is real, and it is why Wolf River's Silver Bullet 1000 instruction sheet notes that
*"coax length can also make tuning on one band difficult, lengthening the coax as little as 5 feet
or more sometimes helps."* But that is a
convenience for the tuner, not a change in antenna efficiency — and §5.5 shows the tuner's own
choice of match can cost far more than the transformation does.

**Outside the shield — common mode — length matters, and this is where your instinct is right.**
The outer surface is a wire in the open, and a wire in the open has resonances. The ARRL *Antenna
Book* Vol 3 states the worst case exactly: *"The worst-case common-mode impedance occurs when the
overall effective path length to ground is a multiple of λ/2, making this path half-wave
resonant."* At that length the path presents a *low* impedance, common-mode current rises, and — for
a vertical — the coax becomes the unplanned second radial that §4.7 is about.

**Note ARRL's condition: a path *to ground*.** The λ/2 rule assumes the far end of the shield is
grounded, as it is at an earthed shack radio. A portable radio that is not earthed leaves that end
roughly open, and then the low-impedance lengths fall near *odd multiples of λ/4* instead. Real
portable stations sit somewhere between (the radio, its leads and the operator are neither a short
nor an open), which is one more reason the choke matters more than the length. The tables below
assume the earthed case.

**One precision that catches people:** the common-mode path runs on the outside of the shield, in
air. It uses **free-space wavelength, with no velocity factor**. The 0.66 or 0.85 on the cable
jacket applies to the inside only. So the lengths to avoid are not the ones a velocity-factor
calculation gives you.

| Band | λ/2 | λ | 3λ/2 | 2λ |
|---|---|---|---|---|
| 80 m | 136.6 ft | 273.2 ft | — | — |
| 40 m | 69.3 ft | 138.5 ft | — | — |
| 20 m | 34.6 ft | 69.3 ft | 103.9 ft | 138.5 ft |
| 15 m | 23.2 ft | 46.4 ft | 69.6 ft | 92.8 ft |
| 10 m | 17.3 ft | 34.6 ft | 52.0 ft | 69.3 ft |

*(Arithmetic on wavelength in feet, 984/f — **not** the 234/f element formula, because this is a physical path length rather than a resonant conductor. No velocity factor: the path is in air. `tools/verify_tables.py` §13.)*

**Now check the ready-made lengths against that table.** Both common short ones land near a
resonance: **25 ft is 7.8% from 15 m's λ/2, and 50 ft is 3.8% from 10 m's 3λ/2.** A 100 ft shack run
sits 3.8% from 20 m's 3λ/2. (That coax is sold in 25/50/100 ft lengths is a retail observation, not
a claim about what any particular operator carries.)

| Length | Nearest resonance | Margin |
|---|---|---|
| 20 ft | 10 m, 17.3 ft | 13.8% — ok |
| **25 ft** | 15 m, 23.2 ft | **7.8% — near** |
| **30 ft** | 20 m, 34.6 ft | **13.4% — ok** |
| 35 ft | 20 m, 34.6 ft | 1.1% — bad |
| **40 ft** | 20 m, 34.6 ft | **13.8% — ok** |
| 45 ft | 15 m, 46.4 ft | 3.0% — bad |
| **50 ft** | 10 m, 52.0 ft | **3.8% — near** |
| **60 ft** | 10 m, 52.0 ft | **13.4% — ok** |
| 100 ft | 20 m, 103.9 ft | 3.8% — bad |

Searching 25–60 ft for the length that stays furthest from *every* half-wave multiple across
80–10 m gives **about 28 ft**, at 19% clear of the nearest. In the longer runs a shack needs,
**60 ft** is the standout. (`tools/coax_loss.py --length-advice`.)

**Does a good choke make this go away? Largely, yes — and that is the important part of the
answer.** A resonant path presents a low impedance — no source here puts a number on it, but tens
to a few hundred ohms is the plausible range. K9YC's 5 kΩ choking target (§4.7) is well above that,
so an effective choke dominates the common-mode path and the resonance stops mattering much. That is precisely why the
target is set so high.

Two caveats keep length from being irrelevant even then. The choke only breaks the path *at the
choke*, so ARRL's guidance is that *"feed line length between the balun and the feed point should be
as short as possible to limit interaction between the feed line's outer surface and the antenna."*
And one choke leaves the station-side segment live, which is why K9YC recommends a second choke at
the radio.

**So, ideal lengths.** In priority order, because getting this backwards is the common mistake:

1. **Choke quality first.** A 5 kΩ choke at the feedpoint buys you more than any length choice, and
   it is the only one of these three that also fixes receive noise (§4.7).
2. **Length for loss second.** This is worth 0.1–1.5 dB and is the one with real numbers behind it.
   Carry the shortest run that reaches.
3. **Length for resonance third.** Worth having if it is free, not worth carrying extra coax for.

- **Portable:** **25–30 ft, and prefer 28–30 over exactly 25.** You want short for loss and weight
  anyway, and 30 ft happens to sit 13% clear of everything while 25 ft sits 8% from 15 m. If you
  already own a 25 ft lead, fit a good choke and stop worrying — do not buy cable to fix a
  third-order effect.
- **Shack:** **60 ft if the run allows it**, avoiding 45, 50 and 100 ft. Use the lowest-loss cable
  the budget and mast will take, since at home neither weight nor bulk is the constraint, and choke
  at both ends.
- **Either:** if SWR shifts when you move or coil the coax, that is common-mode current and the
  answer is a choke, not a different length (§8.2).

### 4.7 Your feedline is an antenna unless you stop it

Without a common-mode choke, the outside of your coax shield is a conductor running from your
antenna, past your battery, your charger, your laptop and your radio's own switching supply — and
at home, past every noise source in the building. On transmit it radiates in an uncontrolled
pattern; on receive it collects all of that and delivers it to your front end.

**How much choking impedance?** More than most people fit. K9YC gives three tiers:

| Purpose | Target common-mode impedance |
|---|---|
| Legacy assumption | 500 Ω — inadequate |
| Eliminate pattern distortion (Maxwell) | 1,000 Ω |
| **Optimise noise suppression (W1HIS / K9YC)** | **5,000 Ω** |

He declines to publish a single headline "I measured N dB of improvement" figure, and gives
something more useful instead — a rule:

> "You get **6 dB of noise reduction for each halving of the current or doubling of the series
> impedance.** This simple math explains why a 5K ohm choke is better than a 1K ohm choke!"

Going from a traditional 500 Ω choke to the 5,000 Ω target is therefore worth **up to 20 dB of
common-mode noise reduction — better than three S-units** on whatever noise arrives via the
feedline. K9YC states the condition: the rule holds once the choke's impedance dominates the
common-mode path. A 500 Ω choke on a low-impedance path may not dominate it, so the first step from
nothing can be worth less than the arithmetic says.

**A recipe that meets the target in one small part.** From K9YC's *A New Choke Cookbook for the 160–10M Bands* (2018): a single
2.4 in (61 mm) Fair-Rite **#31** toroid (part 2631803802) wound with **13 turns of RG400 gives
≥5 kΩ from 80 through 20 m** — the full noise-suppression target across the core portable bands.
Thirteen turns of Teflon or THHN #12 does the same. Use #31 rather than #43 for HF: it has a
dimensional (core) resonance as well as the circuit resonance, so one choke covers more bands, and it
has better temperature behaviour on the low bands. And use a *toroid*, not beads — impedance goes as
the square of the number of turns, which makes a multi-turn toroid the clear winner below 30 MHz.

**Chokes at both ends?** The popular summary is "K9YC says always." What he actually says is more
careful, and worth getting right:

- **At the feedpoint: mandatory, for a vertical with radials.** For a vertical whose other half is
  a sparse radial field, this choke is doing structural work, not RFI cleanup — without it the coax
  shield simply becomes an unplanned radial. **An end-fed half wave is the exception, and the ARRL
  says so**: its feed line's outer surface often *is* the counterpoise, so *"do not use a feed point
  choke balun without a counterpoise wire"* (*Antenna Book* 25th ed., Vol 2, section 12.1.2, PDF p.530).
  With a counterpoise wire at the transformer box, the choke goes at the box; without one, 10 ft or
  more down the line. §3a.6 has the rule and, from the model, what breaking it costs.
- **At the radio: "it depends"** for transmitting — equipment radiating VHF trash is far more
  likely to need it. But for *receiving* he is unambiguous, and describes his own practice: both
  ends of the feedline to each of his Beverages.
- **The λ/4 rule is not the reason.** K9YC's *"use enough chokes that the longest piece of un-choked
  line is less than about λ/4"* is guidance for a station with **several antennas**, where one
  antenna's feedline resonates and couples into another — his worked example is a fan dipole's
  feedline killing his own 80/160 vertical. A portable station with one antenna up at a time does
  not have that problem, and does not need to carry a second choke on that basis. Fit the feedpoint
  choke, and add one at the radio only if you are chasing receive noise from your own gear.

### 4.8 The precision worth teaching: a choke does not isolate anything

This is the part that is almost always explained wrongly.

A choke does **not** isolate your shield from the radials. It must not — the shield's connection to
the radial system *is* the return path, and breaking it would break the antenna.

Skin effect is what makes the distinction possible. At HF, current flowing on the inside surface of
a coax shield and current flowing on the outside surface are, electrically, **two separate
conductors** that happen to share a piece of metal. The inside surface carries your intended return
current down to the radials. The choke's job is to present a high impedance to current on the
**outside** surface — the surface that turns your feedline into an uninvited extra radial.

> **Not isolation. Traffic control on the outside of the shield.**

**For an end-fed half wave the same physics reads the other way round.** There is no radial system
for the inner surface to return to: the transformer's low side, the shield and any counterpoise are
one node, and the current on the shield's *outer* surface **is** the counterpoise current, the
return the transformer needs. The choke still steers that current, so it goes **where the
counterpoise is meant to end**: at the box when a counterpoise wire is fitted (R1 in §3a.5), 10 ft
or more down the line when the first stretch of shield is meant to be the counterpoise (R6). At the
box with no wire (R5), the only return runs through the choke's impedance and the box's stray
capacitance (hence the two box models in §3a.6), which is the
configuration the ARRL says "will not work properly"; §3a.6 gives the model's numbers.

Full derivation in Appendix A.

*See D08 (choke and shield surfaces).*

---

## 5. Whips, loading coils, and matching

### 5.1 Coil Q, and what it actually buys

A loading coil resonates a too-short whip by adding reactance. It also adds **resistance**, and
that resistance sits in series with an already-tiny radiation resistance.

Quality factor Q is the ratio of the two: **R_coil = X_L / Q**. For a base-loaded 17 ft whip on
40 m needing about +j400 Ω:

| Coil Q | Loss resistance | Typical construction |
|---|---|---|
| 100 | **4.00 Ω** | compact commercial coil, small former, fine wire |
| 300 | **1.33 Ω** | large-diameter air-wound, heavy gauge, well spaced |

*(Author calculation — one division, R = X/Q. W8JI publishes a different worked case, a
10-electrical-degree 160 m mobile coil with X_L ≈ 2,200 Ω, which is internally consistent with the
same relation but does not confirm these two numbers.)*

Against 5.8 Ω of radiation resistance, 4 Ω is not a rounding error — it is most of your antenna.

### 5.2 But coil Q matters less than you think, unless your ground is already good

Here is the non-obvious part, and it is the first of two places where the physics hands you the
ledger's central argument.

Tripling Q from 100 to 300 removes 2.67 Ω of loss. Whether that matters depends entirely on what
*else* is in series:

| Ground condition | Efficiency at Q=100 | at Q=300 | **Q is worth** |
|---|---|---|---|
| Perfect ground (0 Ω) | −2.28 dB | −0.90 dB | **1.38 dB** |
| Good radial field (10 Ω) | −5.33 dB | −4.70 dB | **0.63 dB** |
| A few radials on dry dirt (25 Ω) | −7.78 dB | −7.44 dB | **0.35 dB** |

*(Author calculation from the worked example above.)*

W8JI works a different case and gets the same shape: **doubling coil Q gains 2.8 dB over a perfect
ground but only 0.8 dB over a poor one.** That is his computed sensitivity, not a field measurement —
but it is independent corroboration from a different coil and a different band.

> **A high-Q coil over a bad ground system is money spent on the wrong 0.3 dB.**

*See D11 (coil Q).*

### 5.3 Base versus centre loading — and the same lesson from the other direction

> **Read the source's context before you spend money on this.** ARRL's centre-loading figures are
> for an **8 ft mobile whip on a car body**, comparing base loading against loading at the *true
> centre* — 4 ft up an 8 ft whip. Three feet up a 17 ft whip is 18% of its height, not the centre,
> and none of the mast sections in §7.4 will get a coil to mid-whip. Expect a radiation-resistance
> multiplier nearer **1.4×** than the 1.8–2.3× the table gives, and scale the dB accordingly.

Moving the coil up the whip raises radiation resistance by **1.8–2.3×** for ARRL's 8 ft whip with
the coil at true centre (computed across bands from ARRL *Antenna Book* Vol 3 Table 21.1), because
the section below the coil carries near-full current and radiates. It costs more inductance, hence
more coil loss. ARRL's net benefit on 40 m, for that whip:

| Ground condition | Centre loading buys (ARRL, 8 ft mobile whip, true centre) |
|---|---|
| No ground loss | **0.31 dB** — doubling R_rad and doubling coil loss nearly cancel |
| ARRL's 10.65 Ω of loss — a **vehicle body**, not a radial field | **2.44 dB** *(from the table's two feed resistances; holding 10.65 Ω for both gives 2.29 dB)* |

**On the antenna this document is about, the numbers are much smaller.** Modelled with NEC-2 (17 ft
whip, 7.15 MHz, lossy coil, ground loss in series), moving the coil from the base to 3 ft up raises
R_rad from 6.45 to 8.75 Ω (**1.36×**, confirming the 1.4× above) and needs 18% more inductance:

| Ground loss | Coil 3 ft up buys | Coil 4.5 ft up buys |
|---|---|---|
| None | +0.1 to +0.2 dB | +0.1 to +0.2 dB |
| 10 Ω | +0.7 dB | +1.0 dB |
| 25 Ω | +1.0 dB | +1.4 dB |

*(**[MODELLED]**, Q 100 and Q 300 give the same answer to 0.1 dB except over no ground loss, where Q
100 gives the upper figure. `docs/audit/scripts/coil_net.py`, 2026-10-03.)*

Notice this runs the *opposite* way to coil Q. Better coil Q pays off when your ground is good;
centre loading pays off when your ground is bad. **Both roads lead back to the radials** — one
because good ground is what makes the coil upgrade worth buying, the other because bad ground is
what makes centre loading worth its weight. That is the thesis of §2, arrived at twice from
independent directions.

### 5.4 Where to put the loading — measured, on your antenna

§5.3's centre-loading multiplier comes from ARRL's mobile-whip tables. Sevick measured the same
question directly on ground-mounted 40 m verticals, and his data goes further: it covers loading
positions and loading *types* that most treatments never mention. All rows below are at
approximately the same height — about 19 ft — so they compare like with like (*QST*, March 1973):

| Loading method | Height | Measured R_rad | vs. base loading |
|---|---|---|---|
| Base coil | 18 ft 9 in | 7.5 Ω | — |
| Midpoint coil | 19 ft 8 in | 16.5 Ω | **2.2×** |
| Three-quarter-point coil | 19 ft 2 in | 22 Ω | **2.9×** |
| **Top hat** (7 ft wheel, no coil) | 19 ft 2 in | **23.5 Ω** | **3.1×** |

Three things fall out of that table, and two of them are absent from most portable-antenna advice:

- **The centre-loading multiplier is confirmed** — independently, on a ground-mounted antenna rather
  than a car body. Sevick's 2.2× compares a 19 ft 8 in antenna with an 18 ft 9 in one; at equal
  height it is about 2.0×, which is also what NEC gives for a coil at 50% height.
- **Three-quarter-point loading beats centre loading**, and nobody talks about it. If you are going
  to raise the coil anyway, raising it further is better.
- **Capacitive top loading beats every inductive option at the same height** — and a top hat is a
  few ounces of aluminium wire with no coil losses at all. Sevick's rule of thumb from the same
  work: the height reduction a top hat buys you is roughly **twice the disc diameter.**

One caution from his data: **distributed (helical) loading measured *worse* than midpoint loading**,
which is counterintuitive and worth knowing before you buy a helically-wound whip. (Every helical
configuration he measured also carried a 1–4 ft top hat, so the comparison is not perfectly clean.)

### 5.5 Matching, and the same trap as §3.4

A loaded whip's *radiation* resistance is only about 6 Ω, but what the feedline sees at resonance
is that plus the coil and ground losses — roughly 20 Ω over a good ground and 35 Ω over a poor one,
on the worked system in §5.2. The coil cancels the reactance; the transformation to
50 Ω remains, and is usually done with a tapped coil, a transformer, or by simply accepting some
SWR and letting a tuner deal with it.

Beware the familiar trap: **a lossy antenna is an easy antenna to match.** If the match got
suspiciously good when you added something, check whether you added loss.

**And the tuner is not a neutral instrument.** Two points from the literature, and the second is
the sharpest single demonstration of this document's thesis that I have found in print.

First, on what a tuner does. Walt Maxwell W2DU, *Reflections III*, is blunt about the common
misconception: *"Contrary to the belief of many amateurs, an antenna tuner at the line input does
not reduce the SWR on the line; it only matches the line-input impedance to the source of the RF!"*
The standing wave, and the loss it drives in the feedline, are unchanged. What changed is that your
transmitter stopped complaining.

Second, on what it costs. Joel Hallas W1ZR, *The ARRL Guide to Antenna Tuners*, works an example
with a low-resistance, reactive load of the kind a short antenna presents — *"a fairly typical
'random' length of wire … 57.5 feet long fed against ground"*, presenting **25.6 Ω resistive in
series with 100 Ω capacitive at 3.7 MHz**, a 10:1 SWR. *(An earlier edition described this load as
"a 34 foot vertical … almost exactly our antenna". Hallas says no such thing.)*
He then tunes that one load ten different ways with a high-pass T-network and tabulates the result
(Table 4-1):

| Output capacitor | Inductor | Loss | Power lost |
|---|---|---|---|
| 5 pF | 130.6 µH | **8.5 dB** | **85.9%** |
| 10 pF | 82.1 µH | 5.4 dB | 71.3% |
| 30 pF | 34.4 µH | 2.4 dB | 41.7% |
| 100 pF | 12.8 µH | 0.9 dB | 18.4% |
| 500 pF | 4.7 µH | 0.3 dB | 6.8% |
| 5000 pF | 2.6 µH | **0.17 dB** | **3.9%** |

*(Abridged from Hallas, Table 4-1; the full table has ten rows. An L-network matching the same load
came in at 0.11 dB, 2.5%.)*

**Every row is a 1:1 match.** In Hallas's words: *"All combinations will provide a 1:1 match to the
transmitter which will happily pump power into the system."* Same antenna, same feedline, same
perfect SWR reading — and **8.3 dB** between the best and worst settings, with the worst turning
1290 W of a 1500 W transmitter into heat inside the tuner. Hallas's own comment: *"The tuner would
likely melt before your eyes!"* He also notes that *"some values would likely not be realizable at
3.7 MHz"* — the 5 pF row is the obvious candidate — so read 8.3 dB as the computed spread of the
method, not a setting your tuner will necessarily find.

If you take one thing from this document, take this: **your SWR meter cannot see any of that.** It
reads the match at its own terminals and nothing else. The general rule from the table is to reach
resonance with **the smallest inductance** that will do it — Hallas notes *"the highest efficiency
is with the lowest inductance value — often the case"* — but the reliable test is physical, not
electrical: after a long transmission, **feel the tuner**. A tuner doing its job stays cool.

### 5.6 The 5/8 λ: a series coil at the feed

A 5/8 λ is not a resonant element, so it is matched, not tuned. The 25 ft whip collapsed to 5/8 λ
on 12 or 10 m presents a capacitive feed impedance, and the portable match is a series coil at the
feed: the JPC-350 moved off the MO-3 to the base, set to cancel the whip's −j225–237 Ω with
+j225–237 Ω (NEC over the package's radials, GEN:f58a1). It is the §5.1 arithmetic again,
R_coil = X_L/Q, now in series with a much larger resistance, about 68.9–71.0 Ω (R × AGT): the coil
costs 0.55–0.57, 0.30–0.31 and 0.15 dB at Q 25, 47 and 100. **The coil
carries the full base current**, so it is the loss of first resort and its Q is the gate on every
5/8 λ figure in this document; it is unmeasured at 24.9 and 28.2 MHz, and every such figure carries
COIL-Q and 5/8-COND. After the coil the feed is resistive and above 50 Ω, so the radio's ATU does the
rest (a tap on a series coil changes only the reactance; taking the resistance to 50 Ω would need the
coil grounded at its foot as an autotransformer with the feed tapped up it), with §5.5's warning intact. A series-coil 5/8 λ is a higher-Q match
than a λ/4; its 2:1 bandwidth is not computed in this document. The same coil sits at head height on
a 5 ft feed (§7.9, §8.3).

---

## 6. The return path

This is the longest section in the document, because for the antennas it covers it is the most
important one.

### 6.1 The insight the popular treatments never state

There is a puzzle in the literature that confuses nearly everyone: broadcast practice says 120
buried radials; hams are told four elevated radials will do. Both are true, and the reason is a
single sentence:

> **On-ground radials work by shorting out lossy soil — they are in *parallel* with the dirt, so
> you need enough copper to win that divider everywhere current flows. Elevated radials work
> because they are the *only* return path — there is no soil in parallel — so four can do the job
> of a hundred.**

Everything else in this section follows from that.

### 6.1a Your ground-system options, side by side

Before the detail, the whole decision on one page. **Every row is the same antenna with a different
return path**, scored on the four currencies.

| Option | dB | Weight | Cost | Setup | Choose it when |
|---|---|---|---|---|---|
| **Four radials elevated 48 in** | **reference, 0 dB** | ~5 oz | ~$10 wire | 3 min | **Default. Almost always right.** |
| Two *opposed* elevated radials | −0.8 to −3.3 by direction | ~3 oz | ~$5 | 2 min | Weight is critical; accept pattern skew (§6.4) |
| One elevated radial | −0.8 to −3.3, worse behind | ~2 oz | ~$3 | 1 min | Last resort; know where the null is |
| Ten to twelve elevated radials | ~0 to +0.3 | ~14 oz | ~$25 | 8 min | You want repeatability, not more dB (§6.4) |
| Four radials **on the ground** | **−5.19** | ~5 oz | ~$10 | 2 min | You genuinely cannot elevate |
| Sixteen short radials on the ground | not measured against elevated; roughly −1 to −2 | ~12 oz | ~$20 | 6 min | On-ground fallback done properly (§6.2) |
| One 4×6 ft conductive cloth | +1.2 on 10 m, **+0.0 on 80 m** | 5–7 oz | $60–120 | 1 min | High bands, hard ground, no room for wire |
| Commercial ground mat (e.g. Gabil GRA-MAT50) | no vendor dB figure | — | **$26.56** | 1 min | Cheaper than fabric; use §6.10's area table as the guide |
| Four cloths | +1.7 on 10 m, +0.8 on 20 m | 20–28 oz | $240–480 | 3 min | 10/15 m where λ/8 is reachable (§6.10) |
| Cloth **plus** two elevated radials | cloth's figure, plus the radials' | 10 oz | $70–130 | 3 min | Hard ground with anchor points at the edges |
| Vehicle body, bonded | large but unquantified here | 0 | 0 | 0 | You drove in; bond deliberately (§7.5) |

*(dB from §6.8, §6.10 and §6.12. Weights and wire costs are author estimates; cloth pricing is a
range because the fabrics in §6.12 span an order of magnitude in sheet resistance and price.)*

**Read it as three regimes, not ten options:**

1. **Get the wire off the ground.** That is the 5 dB decision and it is free (§6.8).
2. **Then add radials until symmetry, not dB, is what you are buying.** Four is the knee; ten to
   twelve buys predictability rather than signal (§6.4).
3. **Cloth is a high-band and hard-ground answer, not a general one.** On 10 m one panel is most of
   a ground screen; on 80 m it is nothing at all (§6.10).

### 6.2 Radials on the ground — the fallback case, and why they want to be short

> **Read the heading before you read the numbers.** Everything in this subsection is about radials
> *lying on the ground*. That is what you do when the site gives you no way to get them up — a
> parking lot, a hard deck, a park that forbids anything above ground. **If you have a riser, skip
> to §6.4:** four elevated radials come within 0.2 dB of sixty-four on the ground (measured on a
> full-size quarter wave), and none of the
> count arguments below apply to you.

Radials fan out from a common point, so the spacing between adjacent wires grows with radius.
Past the radius where neighbouring wires are too far apart to intercept the current flowing between
them, more length stops helping. N6LF quantifies this with a screen-impedance method after Abbott
(1952): sixty #12 radials over average soil at **1.83 MHz** leave **under 1.3% of the ground loss
at 19 ft, but about 37% of it at 130 ft** — purely from wire spreading. (Those are loss fractions.
Because loss goes as I², the fraction of *current* the wires intercept is roughly 89% and 39%;
that conversion ignores phase, so treat it as approximate.)

The consequence is the opposite of intuition, and it is measured, not modelled:

> **N6LF measured +3.08 dB going from four 33 ft radials to four 21 ft radials on 40 m — better
> performance using 36% less wire.**

With eight radials the same shortening was worth 1.42 dB. So **"8 × 12 ft beats 4 × 25 ft" is
defensible, at roughly 1.5–2 dB** for the same total wire.

For portable work this is the best row in the ledger: shorter and more numerous is not a
compromise. It is better **and** lighter.

**How many?** N6LF: *"a four-radial ground system has very minimal performance; 8, or better yet
16 radials, should be the minimum, except perhaps in an emergency."* Most of the available
improvement arrives with the first 16.

> **But read §6.2a before you spend your evening laying wire.** That advice is for radials
> **on the ground**, and it is inseparable from their **length** — which turns out to matter more
> than the count does. Elevated, the count saturates by four.

### 6.2a Radial LENGTH is the biggest lever — and the count saturates

This is the section that changes what you do on a Saturday afternoon, and it was missing from
earlier editions of this document. The feed impedances and signal changes below are measured; the
loss and dB columns of the first table are inferred from them, and are labelled so.

**Shortening four on-ground radials is worth about 3 dB, measured.** N6LF, *QEX* Jan/Feb 2009
Part 2 — a 34 ft vertical at 7.2 MHz over his own soil, four radials on the ground, nothing else
changed. His measured |S21| rose by *"about 2.8 dB"* as the radials were shortened from 33 ft to
about 23 ft and then stayed flat to 18 ft (Fig 1, recorded during a week of heavy rain); other runs
of the same comparison measured 3.08 dB (§ below) and about 3.6 dB (*QEX* Mar/Apr 2012 Fig 14). His
measured feed impedances (Table 2) show why:

| Radial length | Feed-point Z (measured) | R_in − 37 Ω (inferred loss) | 10·log of R_in ratio (inferred) |
|---|---|---|---|
| 33 ft (0.24 λ) | 135 + j28 Ω | 98 Ω | 0 dB |
| 27 ft | 83 + j51 Ω | 46 Ω | +2.11 dB |
| 24 ft | 67 + j37 Ω | 30 Ω | +3.04 dB |
| 21 ft (0.15 λ) | 60 + j22 Ω | 23 Ω | +3.52 dB |
| **18 ft (0.13 λ)** | **57 + j8 Ω** | **20 Ω** | **+3.74 dB** |

The inferred columns overstate the measured gain (3.74 against about 2.8 dB) because they assume
R_rad stays at 37 Ω while the radials change, and the reactance shows the system detuning as they do
(`docs/recurring-mistakes.md` #2). The direction is not in doubt. **The radials got shorter and the
antenna got better.**

**Why: on-ground radials are electrically longer than they measure.** Soil loads the wire, so a
33 ft radial at 7.2 MHz is resonant well below the band. N6LF: *"we are tuning the radials to
resonance… to compensate for the loading effect of the soil in close proximity to the radial
wire."* His measured optimum is a broad plateau from about **0.13 to 0.17 λ physical**, not a
quarter wave.

**Longer still, and you fall off a cliff.** Severns (*QEX* Mar/Apr 2012 Part 1, Fig 12) models
average gain against radial length and finds a **notch at L ≈ 0.46–0.48 λ**: average gain falls
about 2 dB below its peak with eight radials, about 4.5–5 dB with four and nearly 6 dB with two
(his text's "as much as –7 dB" is the absolute Ga at the bottom of the eight-radial curve, read
against peaks near −5 dB). That figure is for radials at 8 ft (J), H = 68 ft, 3.65 MHz. The mechanism is not subtle: a half-wave radial presents a high
impedance at the feedpoint, so return current cannot get into it and the ground system stops
working. His best length is about **0.28 λ with four radials**, 0.35 λ with sixteen, and the
maximum is *"very broad"* — so anything from there downwards is nearly free.

**That is the whole rule.** Going SHORT is cheap. Going LONG is what costs you. And "long" is not
a fixed number of feet: 33 ft is a quarter wave on 40 m and a **half wave on 20 m**, sitting in the
notch.

**More radials mainly buys tolerance, not gain.** Severns again: *"increasing N doesn't make much
difference in Ga as long as you have four or more radials, but increasing N does push the dip
towards longer radial lengths and reduces the depth of the dip."* Across 1 to 16 elevated radials
at each one's best length, his average gain spans about 0.9 dB. The radial-length axis spans 3.7 dB
measured.

**And at low counts, short radials beat long ones outright.** N6LF, *QST* Mar 2010 Table 1
(= *QEX* Pt 2 Table 4), on the ground at 7.2 MHz, referenced to four 33 ft radials:

| Radials | 33 ft | 21 ft | 21 ft advantage |
|---|---|---|---|
| **4** | 0.00 dB | +3.08 dB | **+3.08 dB** |
| 8 | +2.26 | +3.68 | +1.42 |
| 16 | +3.76 | +3.95 | +0.19 |
| 32 | +4.16 | +4.04 | −0.12 |

The advantage dies by 16 radials and reverses slightly at 32 — a real crossover, not noise. His own
conclusion: *"rather than trying to determine the optimum radial length, which will vary with every
installation due to soil differences, just use at least 16 radials. If you are limited by the total
amount of wire available, you're better off to use a larger number of shorter radials rather than a
few long ones."*

**One practical consequence for the field.** With near-resonant radials the ground system drags the
vertical's tuning with it: N6LF measured the resonant height moving **20 inches** between four and
thirty-two 33 ft radials, but only **one inch** with 21 ft radials. Add wire and re-check resonance
— that is the ground system talking, not a fault.

### 6.2b When you cannot lay a full circle

Portable sites have walls, paths and picnic tables. N6LF measured that too (*QEX* Jan/Feb 2010
Part 7), on-ground 33 ft radials, referenced to a full 32-radial fan at 7.2 MHz:

| Configuration | Cost |
|---|---|
| 90° sector missing (25 radials) | **−0.44 dB** |
| 180° sector missing (17 radials) | −1.91 dB |
| …plus 16 more 33 ft radials on the side that already has them | −1.39 dB |
| …plus fifteen 8.5 ft radials into the gap | −1.52 dB |
| **…plus fifteen 17 ft radials into the gap** | **−0.34 dB** |

Read it this way: **a quarter of the circle missing costs almost nothing.** Half the circle costs
about 2 dB, and it gets worse with frequency — −1.91 dB on 40 m, −3.23 dB on 10 m, measured away
from the receiving station. But the cure is **putting some radials back into the gap**, even short
ones, not piling more onto the side that already has them. Sixteen extra radials on the good side
recovered 0.5 dB; fifteen half-length radials into the gap recovered 1.6 dB.

**And the surprise.** Same paper, Table 3: with **no radials at all**, a single 4 ft ground stake
measured **+2.67 dB better than four 33 ft radials**, and three stakes came within 0.37 dB of four
21 ft ones. That is on N6LF's soil, which he rates good to very good, and stakes do far less on dry
ground — he says so explicitly. But it is a measured reminder that four long radials on the ground
are a poor ground system, not a baseline.

### 6.3 What a ground system is worth — and why it is worth more to you

N6LF measured the total improvement from a single ground stake to 64 radials at 7.2 MHz:

| Antenna | 0 → 64 radials |
|---|---|
| Full-size λ/4 vertical | +2.6 dB |
| λ/8 base-loaded vertical | +3.4 dB |
| **40 m mobile whip (~7.5 ft), coil-loaded** | **nearly +6 dB** |

**The middle row is the measurement taken on your antenna**, and it is worth dwelling on. N6LF's
λ/8 vertical was *"resonated to 7.2 MHz with a base inductor"* (*QEX* May/Jun 2009 Part 4) — about
17 ft, which is Configuration B exactly. Most of the ground-system literature — including most of
the other numbers in §6 — was measured on full-size quarter-wave verticals. The λ/8 vertical gains
3.4 dB against 2.6 dB, and the shorter 7.5 ft mobile whip (0.055 λ) gains **more than twice** what
the full-size antenna gains from the same ground system. **The shorter and more heavily loaded the radiator, the more the
ground system is worth** — the same conclusion §3.3 reached from radiation resistance, now
measured in the field.

### 6.4 Elevated radials: four can work, and four are fragile

The famous result is real: a small number of elevated radials can rival a large buried field.
But N6LF's own follow-up work showed how *delicate* the four-radial case is, which is why his
recommendation moved to **10–12**:

- **Without a feedpoint choke**, a 4-radial elevated system typically loses **0.25–0.5 dB or more** (N6LF's NEC modelling)
  over lossy soil. With 12–16 radials the penalty falls to a few tenths.
- **Current division between four elevated radials is not equal** and changes across the band. A
  horizontal radial above ground behaves as an open-circuited single-wire transmission line,
  series-resonant near λ/4, so small length differences produce large current imbalances (K5IU).
- **Worst-case asymmetry costs 3.34 dB** of gain in the direction away from a single radial, against
  the symmetric case; the antenna's overall peak drops only 0.77 dB. **These figures were modelled
  (NEC, over 0.015/30 soil, radials at 48 in) on a full-size 34 ft vertical.** Unlike the ground-loss numbers in §6.3, they do not
  transfer conservatively to a loaded whip — pattern asymmetry is a different mechanism, and how it
  scales with radiator length is unmeasured (§8.4, note 1). Treat them as indicative for
  Configuration B.
- N6LF himself achieved ±8% current symmetry in controlled experiments. A field deployment does not.

#### Why a second radial is worth so much more than the wire in it

The numbers above say a single radial is bad. They do not say *why*, and the why is the part worth
carrying home, because it tells you where to put the second radial rather than just how many to
bring.

**A radial carries the return current, and a wire carrying current radiates.** With one radial that
radiation is uncancelled: it adds a horizontally-polarised component and tilts the pattern away from
the radial. Put a second radial **in line with the first**, on the opposite side, and the two
radials' currents flow in opposite directions in space — so their radiation cancels, leaving only
the vertical's (*QRP Quarterly*, Oct 1999). The vertical goes back to radiating like a vertical.

That is also the reason §6.14 tells you never to run a radial back alongside the mast, and the
reason the same trick works upside down: a T-top or capacitance hat is *"nothing other than our two
radial vertical flipped over on its head"* — two opposed horizontal wires whose radiation cancels
while their capacitance does the loading (§5.4).

**So the geometry instruction is specific, not vague.** If you can carry only two radials, put them
**opposite each other**, not at ninety degrees. Two radials in line cancel; two at right angles do
not.

#### And do not judge radials by your best direction

This is the trap that makes people conclude radials do nothing. A single radial barely changes
**peak** gain — it moves power around the compass rather than destroying it. Modelling of a short
loaded portable vertical gives maximum gain of **1.7, 1.6 and 1.8 dBi for one, two and four
radials** — flat to within 0.2 dB — while the author notes that *"the difference between the 1
radial system and the 2 radial system is in the shape of the antenna pattern. The second radial
reduces the 'deafness' on the left side of the far field pattern"* (B. Scott Andersen, *Buddipole in
the Field*, Table 6).

Read that against N6LF's directional figures — **−0.77 dB toward the radial, −3.34 dB away from
it** — and the two agree completely. The peak is nearly untouched; the loss is *behind* you.

**Which means a signal report from one station cannot tell you whether your radials are working.**
If your one contact happens to lie toward the radial you will measure almost nothing, conclude the
second radial is not worth carrying, and be wrong by 3 dB in every other direction. This is the
single most misleading experiment an operator can run on a portable vertical, and it is the one most
easily run by accident.

**This finding is older than it looks, and it did not start with amateurs.** RSGB's *Technical
Topics* traces it to Arch Doty K8CFU, John Frey W3ESU and Harry Mills K4HU, who — with input from
Dr George Brown himself, author of the 1937 *Ground Systems as a Factor in Antenna Efficiency* paper
that established the 120-radial broadcast convention — made on the order of 20,000 measurements in
1985–6. Their conclusion, as *Technical Topics* summarises it, was that for equal efficiency a
counterpoise of insulated radials elevated a few feet above ground needs **fewer** wires than the
120–150 buried radials the FCC mandates for US medium-wave transmitters, and that this applies
directly to amateur work on 160, 80 and 40 m. N6LF's measurements forty years later agree.

The ARRL *Antenna Book* Vol 1 reaches the same recommendation from the same evidence:
*"elevated systems with small numbers of radials are very sensitive to the mechanical details of
the radials: i.e. length, droop, asymmetry in the radial fan, nearby conductors and so forth...
Whenever possible an elevated ground system should use 10 or more radials. If you follow that rule
you are very likely to get the performance you expect. With small numbers of elevated radials the
results can be hit or miss."*

**This is the tradeoff in its purest form, and it is why this section is not simply "use four."**
Two or four elevated radials buy you most of the dB for a fraction of the weight and setup time.
What you hand back is *repeatability* — the result now depends on length, droop and symmetry,
which are exactly the things a field deployment controls worst. Ten radials is not more efficient
so much as more **predictable**. Choose deliberately: few radials when you can measure and adjust,
more when you need it to just work.

*See D04 (single versus four radials).*

**And a counterintuitive one worth knowing — with an important limit:** in an *elevated* system,
running a wire from the radial junction down to a ground stake made things **0.5 dB worse** and
increased the current asymmetry. *(That is N6LF's NEC result on one already-asymmetric four-radial
fan, *QEX* May/Jun 2012 — a modelled case, not a general measurement.)*

**This does not transfer to radials lying on the ground.** N6LF measured the opposite there: on
his very good soil, adding ground stakes to four on-ground radials gave *"a substantial
improvement"* (*QEX* Jan/Feb 2009 Part 2, Fig 3), and one to three stakes with **no radials at all**
beat four 33 ft on-ground radials by 2.67–3.3 dB (Table 3, §6.2b). If you are in §6.2's fallback
case, a stake helps. If your radials are elevated, it hurts. Burke & Miller (the
authors of NEC) found the same independently — a ground stake under the monopole showed "only
detrimental effects." An elevated system wants to stay elevated. Do not "help" it with a stake.

### 6.5 Radial length when you change bands — the trap in every commercial kit

Your kit almost certainly shipped with radials cut for 40 m. A quarter wave on 40 m is about 33 ft,
and **33 ft is a half wave on 20 m** — which is where you spend 63% of your operating time (§1.1).

N6LF ran exactly this experiment (*QST* Mar 2010, Round Three, multiband ground systems) and found
the failure:

> "As we move to fewer long radials, however, we found a problem on 20 meters in which the gain
> starts to fall quickly. This is related to the fact that the 33 foot, ¼ wave radials on 40 meters
> are close [to a half wave on 20 m]."

A half-wave radial presents a high impedance at the feedpoint instead of a low one — it stops being
a counterpoise and starts being a resonant appendage. This is the same resonance mechanism that
makes long on-ground radials worse than short ones (§6.2), and it is why his multiband
recommendation is **more radials, shorter**, rather than one set of long ones reused across bands.

**What to do about it:**

- **Carry a set per band** if weight allows — they are wire, and a 20 m set is about 17 ft 5 in flat
  at 5 ft (§6.13), or 16.5 ft in the sloped KJ6ER geometry (§6.13 Case 1).
- **Or carry one shorter set** and accept the compromise. Short radials are non-resonant on
  everything, which is the point: nothing is a half wave.
- **Do not just reuse the 40 m radials on 20 m** and assume the ground system is doing its job.
  It is the one case where the kit as shipped works against you.

This applies to elevated and on-ground radials alike — resonance does not care how high the wire is.

### 6.6 What wire, and why the gauge argument is a distraction

Radial wire wants to be **light, insulated and stranded**, in the #20–#24 range. Insulation matters
because an insulated wire on or near the ground behaves like an elevated radial rather than a buried
one (§6.2); stranded matters because solid wire work-hardens and breaks at the winder after a season
of deployments.

**Gauge itself barely matters, and it is worth seeing how badly it loses to radial count.** Take the
recommended case — four elevated λ/4 radials on 40 m, 100 W — and compute the RF loss in the wire
itself, accounting for skin effect and for the fact that radial current peaks at the feedpoint and
falls to zero at the tip:

| Wire | R_RF per radial | Power lost in all four | Cost |
|---|---|---|---|
| #14 | 1.37 Ω | 0.47 W | 0.020 dB |
| #18 | 2.18 Ω | 0.74 W | 0.032 dB |
| #20 | 2.75 Ω | 0.94 W | 0.041 dB |
| #22 | 3.47 Ω | 1.19 W | 0.052 dB |
| #26 | 5.52 Ω | 1.89 W | 0.083 dB |

*(Author calculation at 7.15 MHz, copper skin depth 24.7 µm; `tools/verify_tables.py` §12.)*

**The entire span from #14 down to #26 is 0.06 dB.** Going from one radial to four is worth 0.77 to
3.34 dB (§6.4) — between ten and fifty times as much, for wire that weighs less. This is the
tradeoff thesis in its cheapest form: **spend your copper on more radials, not on thicker ones.**

The one place gauge does earn its weight is mechanical. #26 is fragile in the field and tangles;
#20–#22 stranded survives being wound, dropped, trodden on and wound again, which is the failure
mode that actually ends activations.

### 6.7 How high

**Tip height is the number that decouples you from ground. Feedpoint height is a loss refinement
worth about half a dB** — that figure is N6LF's Table 4 config 2, base at ground level with tips
raised, at −0.47 dB against fully elevated. Those are two different questions and conflating them causes most of the
confusion.

| Band | 0.03λ | 0.05λ | 0.1λ |
|---|---|---|---|
| 160 m | 16 ft | 27 ft | 53 ft |
| 80 m | 7.9 ft | 13 ft | 26 ft |
| 60 m | 5.5 ft | 9.2 ft | 18 ft |
| 40 m | 4.1 ft | 6.9 ft | 14 ft |
| 30 m | 2.9 ft | 4.9 ft | 9.7 ft |
| 20 m | 2.1 ft | 3.5 ft | 7.0 ft |
| 17 m | 1.6 ft | 2.7 ft | 5.4 ft |
| 15 m | 1.4 ft | 2.3 ft | 4.6 ft |
| 12 m | 1.2 ft | 2.0 ft | 4.0 ft |
| 10 m | 1.0 ft | 1.7 ft | 3.5 ft |

*(Author calculation, wavelength in feet = 984/f(MHz), two significant figures. 1 ft = 0.305 m. Multiband: size for
the lowest band you will use. The three columns are wavelength fractions, not established
thresholds — nobody in the sources calls 0.03λ a minimum or 0.1λ a standard. What is measured is
N6LF's Table 4 at 48 in, which is 0.035λ on 40 m, and W8JI's use of 0.05λ.)*

Running a **single** radial? Nothing averages the ground coupling out, so aim for the 0.1λ column.

*See D12 (elevation chart).*

### 6.8 Geometry: the shape matters far less than the height

N6LF's radial-geometry experiment (*QEX* Mar/Apr 2009, Part 3, Table 4, p. 31 — **not** the 2012
article, which is a different piece):

| Configuration | Relative gain | Z_in |
|---|---|---|
| Four flat elevated radials at 48 in | 0 dB (reference) | 39 + j6 Ω |
| **Half-length elevated radials + inductor** | **−0.36 dB** | — |
| Base at ground level, radial tips raised to 48 in | −0.47 dB | 36 + j6 Ω |
| Gullwing — steep rise at the base, then flat | −0.65 dB | 29 − j11 Ω |
| **Four radials lying on the ground** | **−5.19 dB** | 132 + j22 Ω |

Read it this way: **getting the wire off the ground is worth about 5 dB. Which shape you use to do
it is worth well under 1 dB.** So choose the shape that suits your site and stop agonising.

The ARRL *Antenna Book* Vol 1 (Table 3.4, in N6LF's own chapter) reports the same experiment
*"extended to compare the alternatives"* — it is not an independent test — with one row this table
lacks: **(E), base at 4 ft and radial ends drooping to 3 ft, measured +0.10 dB**, no penalty at all.
Its summary: *"Except for (E), there is a small penalty associated with the alternate elevated
radial configurations (on the order of –0.5 dB) which may be acceptable in many situations."* (The
base coil Q of 350 belongs to option (D), the half-length radials.)

Three notes on how this table is usually misquoted:

- **−5.19 dB is FOUR radials on the ground**, not "everything lying on the ground." The companion
  figure from the same work is the important one: **four elevated radials at 48 in came within
  0.2 dB of sixty-four radials lying on the ground** — measured on a full-size quarter-wave
  vertical, so a conservative floor for a loaded whip.

  *If you check that number against the primary paper you will find 0.1 dB, not 0.2, and both are
  N6LF's.* The experiment is the same one — radials at 0, 6, 12 and 48 inches, normalised to four
  quarter-wave radials lying on the surface. *QEX* Mar/Apr 2009 Part 3 prints the two graph
  readings and does the subtraction: *"with 64 radials lying on the ground surface |S21| = +5.8 dB
  … for four radials and the base of the antenna elevated 48 inches above ground … |S21| = +5.9 dB.
  The difference is only 0.1 dB."* His own later restatement, in *QST* Mar 2010 and again in
  *ARRL's Small Antennas for Small Spaces*, is the rounder **"within 0.2 dB"**. This document uses
  0.2 dB because it is the more conservative of the two. Neither figure deserves its apparent
  precision — both are read off a graph, and the difference between them is narrower than a plotted
  line. The finding is that the two ground systems were **indistinguishable in this experiment**.
- **The half-length + inductor row is routinely omitted** from popular summaries. It is the most
  useful row here for portable work — nearly all the performance at half the wire.
- **Keep the slope shallow — and here is the actual measured basis, rather than a rule of thumb.**
  Table 4 contains two sloped geometries against a flat reference, and their angles follow from the
  configurations N6LF states:

| Geometry | Slope | Measured |
|---|---|---|
| Four flat radials at 48 in | 0° | **0 dB** (reference) |
| Base at ground, tips raised to 48 in | **6.6°** up | **−0.47 dB** |
| Gullwing — steep rise at the base, then flat | 45° up | **−0.65 dB** |
| Base at 4 ft, tips drooping to 3 ft (ARRL Table 3.4 E) | 1.6° down | **+0.10 dB** |

  *(The 6.6° is arithmetic, not a new measurement: N6LF states that *"all the experimental runs were
  done with four 35 foot radials (except as noted)"*, so a 48 in rise over 420 in is asin(48/420) =
  6.6°. An earlier edition used 33 ft and gave 7.0°. The 45° is stated directly in ARRL Vol 1 Fig
  3.28C. `tools/configurations.py`.)*

  **What that supports, and nothing more: radials that rise from a ground-level base cost
  0.47–0.65 dB, and a mild droop from an elevated base cost nothing measurable.** There is no
  published optimum angle — four points is all the data there is. At the shallow end you are within
  half a dB of flat, which is why "slope it gently to reach your stakes" is a defensible field
  practice rather than a compromise you should agonise over. A drooping radial is a safety question
  (it brings the high-voltage tip down toward people, §8.3), not a loss question. Never run the
  radial up alongside the mast — anti-parallel currents cancel.

*See D03 (radial geometry).*

### 6.9 Why the tip end matters: voltage-squared weighting

On a quarter-wave radial, voltage peaks at the **tip** and current peaks at the **feedpoint**.
Capacitive coupling to earth is voltage-driven, and weighting by V² puts **81.8% of the coupling in the
outer half** of the radial, with the inner quarter contributing **2.49%** *(author calculation:
∫sin²(kz) over each portion of a quarter-wave radial)* — even
though that inner quarter carries the most current.

That is the whole justification for the "low feedpoint, high tip" geometry, and it is also why PVC
is harmless at the feedpoint and a poor choice near the tip.

*See D02 (V/I distribution).*

### 6.10 Screens and conductive cloth

A solid screen is the limiting case of a radial fan: **infinite radial density**. Per square foot
it is the best return path available. Its problem is that its area is tiny.

**And unlike most of this section, we can put a number on it.** The ARRL *Antenna Book* Vol 1
Figures 3.18 and 3.19 give ground-system resistance and then **efficiency in dB as a function of
ground-screen radius**, at 3.5 MHz over 0.005/13 ground, normalised to include losses out to 0.5 λ.
The body text states the increments exactly for a quarter-wave vertical:

> *"expanding the screen radius from 0.01 λ to 0.125 λ increases the signal by 1.5 dB. If we further
> increase the radius to 0.250 λ we pick up another 0.6 dB and if we go to a screen radius of
> 0.375 λ the gain is an additional 0.4 dB."*

| Screen radius | Efficiency | Gain over a bare feedpoint |
|---|---|---|
| 0.01 λ | −2.8 dB | — |
| **0.125 λ (λ/8)** | −1.3 dB | **+1.5 dB** |
| 0.25 λ | −0.7 dB | +2.1 dB |
| 0.375 λ | −0.3 dB | +2.5 dB |
| 0.5 λ | 0 dB | +2.8 dB |

*(**[MODELLED]** — ARRL computed Fig 3.19 from R_g and R_rad; it is not a measurement. Deltas are
exact from the text; absolute values are read from the figure to about ±0.2 dB and are internally
consistent with the deltas. `tools/ground_screen.py`.)*

**Why this applies to fabric.** Figure 3.19 is for an *ideal* screen — solid, high conductivity. A
real conductive cloth's own resistance is negligible beside the ground loss it displaces: by the
same integral as Appendix A.5, a 3 ft-radius cloth contributes **0.004 Ω (Shieldex Nora Dell) to
0.14 Ω (Nanking RS)** in series. Against the 5–25 Ω of ground loss it is replacing, that is nothing.
**So a well-bonded cloth approaches the ideal-screen curve, and the table above predicts it.**

Now convert that into panels. One 4×6 ft cloth is 24 sq ft; laid as a disc its radius is 2.8 ft:

| Band | One 4×6 panel | Four panels | Panels to reach λ/8 |
|---|---|---|---|
| 80 m | 0.011 λ · **+0.0 dB** | 0.021 λ · +0.4 dB | **141** |
| 40 m | 0.020 λ · +0.4 dB | 0.040 λ · +0.8 dB | 39 |
| 20 m | 0.040 λ · +0.8 dB | 0.080 λ · +1.2 dB | 10 |
| 15 m | 0.060 λ · +1.1 dB | 0.119 λ · +1.5 dB | 4 |
| 10 m | 0.080 λ · **+1.2 dB** | 0.160 λ · **+1.7 dB** | **2** |

*(`tools/ground_screen.py`, interpolating between ARRL's tabulated points on the h = 0.25 λ curve.
Never extrapolated below 0.01 λ. **One transfer caveat:** the curve is for 3.5 MHz over 0.005/13
soil, and this table moves it to other bands by wavelength alone. ARRL's own Figures 3.20 and 3.21
show R_g for a given screen changing with frequency and soil, so the 15 m and 10 m rows — three
octaves from the curve's conditions — are indicative, not computed for those bands.)*

**Read the two ends of that table.** On 10 m a single cloth buys about 1.2 dB and two panels reach
the λ/8 knee. On 80 m a single cloth buys **essentially nothing**, and reaching λ/8 would take 141
of them. Cloth and screen grounds delight people on the high bands and disappoint on 40 for a
reason that is now arithmetic rather than impression.

#### The "magic carpet" claim, tested

Rolling mesh under a portable vertical has become popular, and Ward Silver N0AX reports the
circulating claim in *Ham Radio Tech: Ground Screens — the "Magic Carpet"?* (DX Engineering,
September 2023): it is *"reported to increase transmitted signal strength by an S unit or even
more."* He reports it; he does not test it. So test it against Figure 3.19.

One S-unit is 6 dB (§2.1). The most any screen can *ever* return is the whole curve, bare feedpoint
to fully-shielded:

| Configuration | Maximum a screen can buy | In S-units |
|---|---|---|
| **A** — full-size λ/4 (h = 0.25 λ) | **2.8 dB** | 0.47 |
| **B** — 17 ft whip on 40 m (h ≈ 0.125 λ) | **≈ 5.2 dB** | ≈ 0.87 |
| Much shorter whip (h = 0.05 λ — e.g. a 17 ft whip on 80 m is 0.065 λ) | **> 9 dB** | > 1.5 |

*(The B and h = 0.05 λ rows are read from Fig 3.19 and approximate. An earlier edition used the
h = 0.05 λ curve for Configuration B, which is 0.124 λ.)*

**So an S-unit is impossible on a quarter-wave whip.** It exceeds the entire theoretical range of a
ground screen for that antenna, over that soil, by more than a factor of two. **It is also out of
reach on this document's Configuration B**, whose entire curve is about 5.2 dB. Only on a much
shorter whip does the full range exceed an S-unit, and even there a mat a few feet across captures
only part of it — on 40 m one 4×6 ft panel is 0.02 λ, near the start of the curve.

**If the claim was ever true, it was for a very short antenna and a large screen; repeated about a
quarter-wave whip it is false.** It is also a clean illustration of why §3.1 splits the
configurations — a result that can be real for one antenna is folklore for another, and nothing in
the claim as usually stated tells you which you have.



Two honest qualifications on that table:

- The logarithmic derivation assumes current is constant along the radial — true for a λ/4 vertical,
  **not** for a loaded short vertical, where loss concentrates nearer the base. **So this is the
  pessimistic case for exactly the antennas this document is about.**
- The "roughly 40% of near-field loss captured by one cloth on 40 m" figure is what the log law
  gives at a 0.001λ inner cut-off. N6LF's Brown-based curve gives about **70%**. Treat 40% as a
  conservative floor.

*See D07 (ground-screen area).*

### 6.11 Testing it yourself — a protocol, and why it is worth doing

Everything in §6.10 rests on a **computed** curve. ARRL derived Figure 3.19 from R_g and R_rad; it
was not measured, and no measured comparison of conductive cloth against wire radials at HF appears
to exist. That makes this one of the few places in amateur antenna work where **a careful operator
with a NanoVNA can test a published prediction** rather than re-derive somebody's result.

**The method is Sevick's, and the algebra is kinder than you would expect.** Feedpoint resistance is

> R_feed = R_rad + R_ground (+ R_coil)

Change *only* the ground system and R_rad and R_coil are unchanged. Efficiency is η = R_rad/R_feed,
so the improvement between two ground systems is

> **Δ (dB) = 10 · log₁₀ ( R_feed,before / R_feed,after )**

**You never need to know R_rad, the soil constants, or the radiation efficiency.** The ratio of two
feedpoint resistance readings is the answer in dB. That is what makes this a garden experiment
rather than a laboratory one.

**Procedure.**

1. Erect the antenna and **do not touch it again.** Any change to the radiator invalidates the
   comparison, because R_rad must stay constant.
2. Fit a good common-mode choke (§4.7) and measure **at the feedpoint**, not through the coax. A
   feedline carrying common-mode current is part of the ground system you are trying to measure.
3. At each step, tune to the frequency where **X = 0** and record **R** there. Comparing R at a
   fixed frequency while resonance moves will mix reactance into your answer.
4. Record, in one session: (a) a single ground stake or bare feedpoint; (b) the cloth or screen;
   (c) a known radial set; (d) cloth *plus* radials. Then repeat (a) as a **closing control**.
5. Compute Δ = 10·log₁₀(R_before / R_after) for each step.

**Controls that decide whether the result means anything.**

- **Do it all in one session.** Soil moisture is the dominant nuisance variable; it changes with
  weather, time of day, and where you stood.
- **The closing repeat of (a) is the whole experiment.** If your final bare-ground reading differs
  materially from your first, conditions drifted and the run is void. Report it anyway — a void run
  honestly reported is worth more than a tidy one that hid the drift.
- **Note the soil, the weather, and the exact geometry.** ARRL's curve is for 0.005/13 ground at
  3.5 MHz; yours is not, and the comparison is only fair if you say what yours was.
- **Repeat on two bands if you can.** §6.10 predicts strongly band-dependent results — a large effect
  on 10 m and almost none on 80 m. That prediction is the most testable thing here.

| Step | R at X = 0 | Δ vs bare | Predicted (§6.10) |
|---|---|---|---|
| Bare feedpoint / one stake | | — | — |
| One 4×6 cloth | | | +1.2 dB on 10 m, +0.0 dB on 80 m |
| Four cloths | | | +1.7 dB on 10 m |
| Four λ/4 radials | | | |
| Cloth + radials | | | |
| **Bare feedpoint again** | | **should match row 1** | |

**What a result would settle.** If a quarter-wave whip shows more than about 2.8 dB from a screen,
either ARRL's curve is wrong for your soil or something other than ground loss changed — most likely
common-mode current, which is why step 2 matters. If it shows a fraction of a dB on 80 m and over a
dB on 10 m, that is Figure 3.19 confirmed on real dirt, and as far as I can establish nobody has
published it.

### 6.12 Cloth versus screen: footprint is the limiter, not material

Sheet resistance, from manufacturer datasheets:

| Material | Sheet resistance |
|---|---|
| Shieldex Nora Dell | < 0.009 Ω/□ |
| Shieldex Nora RS | < 0.03 Ω/□ |
| Chameleon CHA FSR | < 0.05 Ω/□ |
| Shieldex Nanking RS | < 0.3 Ω/□ |
| Aluminium window screen | ~1.4–1.7 mΩ/□ DC (~2.4 mΩ/□ at 7 MHz) — **derived, no measured figure exists** |

Aluminium screen is genuinely the better conductor. But **conductive fabric's sheet resistance sits
two to four orders of magnitude below soil impedance (|Z_s| ≈ 53 Ω), depending on grade**, so it is nowhere near the limiting term.
**Material is not the limiter. Footprint is.**

The widely repeated claim that "fabric's RF resistance is worse than DC suggests because of skin
effect" does not survive checking. Derived from Shieldex's own published areal density, the plating
works out to about **4 µm of copper equivalent planar thickness against a ~25 µm skin depth at
7 MHz** — and the real film is thinner still, a fraction of a micron, because the metal wraps fibre
surface several times the planar area. Either way the entire conductor lies
*within* one skin depth, so skin effect cannot raise its resistance above DC.

So cloth wins for portable on the merits people usually apologise for: 5–7 oz, folds to a fist,
versus about a pound of aluminium screen that creases and tears and will not fold twice.

**Fibreglass window screen is not conductive** (32% glass / 68% PVC). Mistaking it for aluminium
screen is an expensive afternoon.

**Bonding, and why the DC intuition misleads you here.** Aluminium's native oxide is an insulator at
DC, which is why an overlap can read "open" on a meter. At HF it is a *capacitor*, and a large one.
Bulk Al₂O₃ has a dielectric constant of **9.0–10.1** and a volume resistivity above 10¹⁴ Ω·cm
([qedfusion.org Al₂O₃ properties](https://qedfusion.org/LIB/PROPS/PANOS/al2o3.html), cached), and
the film that forms on bare aluminium in air is **self-limiting at about 3 nm** — Fridman,
*Plasma Chemistry*, discussing aluminium etching: *"breaking through the native oxide film (about
3 nm thick) to access the pure metal."* Take ε_r ≈ 9.5 and a 3 nm film, and C = ε₀ε_r A/d makes a
**one-square-inch overlap roughly 18 µF — an impedance of about 1.2 mΩ at 7.15 MHz**, against about
6 MΩ for the same film at DC.

*(`tools/verify_tables.py` §10 computes this. Earlier editions had no citation for the film
thickness and deliberately refused to state one; the Fridman figure supplies it, and being thinner
than the 4 nm previously assumed it makes the impedance lower, not higher — the conclusion is
unchanged and slightly strengthened. Still an order-of-magnitude argument, because real joints are
not a uniform gap —
asperities, weathered oxide, dirt and moisture all vary it. Treat this as the argument for generous
overlap that it is, not as a design equation. A measured RF resistance for an oxide-separated
aluminium lap joint could not be sourced at all.)*

> **Overlap area beats contact pressure.** A joint that ohms out as open on a DVM can still be an
> excellent RF bond, while a single screw through a small washer — almost no area — is a poor one
> even after the washer bites through to metal.

So: **overlap generously, several square inches per bond**, and treat screws and star washers as
mechanical fasteners that stop the overlap moving rather than as the bond itself. Seam spacing of
about **1.5 ft** satisfies the shielded-enclosure λ/20 rule on 10 m (1.7 ft) and everything below;
the stricter λ/50 rule would need 8 in on 10 m, and 1.5 ft meets it only on 40 m and below. Since a
counterpoise is not a shield, λ/20 is already conservative; tighter than that is solving a
shielding problem you do not have. *(An earlier edition said 1.5 ft satisfied λ/50 on 10 m. It does
not: λ/50 on 10 m is 0.69 ft.)*

**The joint dominates the material, by a lot.** Put the two calculations side by side: the entire
3 ft-radius cloth contributes about **0.023 Ω** end to end, while **one** conductive hook-and-loop
closure contributes **0.8 Ω** — **35× the whole cloth**. A single 1 in² bonded overlap, by contrast,
is about 0.0012 Ω of *reactance* (the 3 nm oxide capacitor above), around 19× smaller than the
cloth's resistance and dissipating nothing itself. So the fabric you choose is nearly irrelevant and the
way you join panels is not:

| Seam treatment | Series resistance | Cost on a 36.6 Ω antenna |
|---|---|---|
| One hook-and-loop closure | 0.80 Ω | −0.094 dB |
| Four closures in parallel | 0.20 Ω | −0.024 dB |
| One 1 in² bonded overlap | ~0.0012 Ω (reactive) | ~0 dB |
| Four 1 in² overlaps | ~0.0003 Ω (reactive) | ~0 dB |

*(`tools/verify_tables.py`; overlap impedance is the order-of-magnitude figure from earlier in this
section.)* None of these is large in absolute terms — even the worst is a tenth of a dB. The point
is the *ratio*: if you are going to fuss over conductive fabric grades, fuss over the seams first,
because that is where the resistance actually is.

Two cautions. **Conductive hook-and-loop measures about 0.8 Ω through a closure — 25× the fabric it
joins** ([hookandloop.com, "Electrically Conductive Hook & Loop"](https://www.hookandloop.com/blog/electrically-conductive-hook-loop),
cached; the same source gives up to 1.8 Ω per square inch for the silver-plated hook face); it is a
convenience fastener, not a bond. And **most copper foil tape uses non-conductive
acrylic adhesive**, which makes it another capacitor across the joint rather than a conductor —
conductive-adhesive versions are a different product, and no through-resistance figure for either
was found.

**The largest gap in this whole document:** no calibrated field-strength comparison of cloth versus
wire radials appears to exist — although ARRL Vol 1 Fig 3.19 now supplies a *computed* prediction
(§6.10), and the protocol in §6.11 exists to test it. Every available *comparison* is still WSPR,
SWR, or a vendor claim.

### 6.13 Cutting and tuning radials — and whether they stay tuned in the field

This is the question builders ask most and the literature answers least: **how do you actually tune
radials, and will the tuning you achieved in the garden survive the trip?**

**First, what "tuned" even means, because it differs by type.**

- **On-ground radials are not tuned and should not be.** They are a shorting network across lossy
  soil, and §6.2 shows they work better *short and numerous* than long and few. Cut them all the
  same convenient length, lay them out, and stop. There is nothing to resonate.
- **Elevated radials are tuned, because they are the other half of the antenna.** A vertical with
  elevated radials is a ground-plane antenna — effectively an asymmetric dipole standing on end —
  and the radials set resonance just as the radiator does. This is the case that repays care.

**Second, the number that matters, and the figure usually quoted for it is the wrong antenna.**
N6LF's *QEX* Mar/Apr 2012 Figure 5 is often read as "resonant radial length against height and
soil". It is not. Its caption is *"Dipole half-length for resonance for different values of J and
different soils"*, and the plot is labelled *"80m low dipole, f=3.65 MHz"*. It is a **horizontal
dipole** at height J. N6LF uses it to show how hard a lone horizontal wire detunes near lossy
ground, and then shows that a ground plane's radials do something different: at J = 8 ft over
average soil, the radials of his four-radial ground plane are "resonant" at 67.7 ft, which he calls
*"quite different from the dipole 8 feet above average ground (64.7 feet)"*.

| Soil | Dipole at 0.5 ft | at 2 ft | at 8 ft |
|---|---|---|---|
| Perfect ground (reference) | 67.3 ft | 67.0 ft | 66.4 ft |
| 0.03/20 — very good | 58.2 ft | 63.2 ft | 65.3 ft |
| 0.005/13 — average | 56.2 ft | 61.4 ft | 64.7 ft |
| 0.001/5 — poor | 57.1 ft | 61.5 ft | 64.5 ft |

*(**[MODELLED]**, N6LF, EZNEC Pro4 / NEC-4D, read from his Fig 5; 234/f at 3.65 MHz is 64.1 ft. An
earlier edition of this document presented this table as a symmetric ground plane, so its numbers
became "radial" numbers. They are a dipole's.)*

**What a ground plane's radials actually do near the ground.** NEC-2 with this package's rebuilt
Sommerfeld ground reproduces every point of Figure 5 to within 0.4% when it is modelled as the
dipole it is (`tools/radial_flat.py --validate`). So the same tool can answer the question the
figure was being used for. Here it is for a 40 m ground plane with the whip and radials the same
length, the radials flat at height J, against the same antenna over perfect ground:

| Radials | J = 0.5 ft | 1 ft | 2 ft | 5 ft |
|---|---|---|---|---|
| 1 | **−4.5%** | −2.9% | −1.6% | −0.4% |
| 2 | −2.2% | −1.2% | −0.5% | +0.1% |
| 4 | −0.4% | 0.0% | +0.3% | +0.4% |

*(**[MODELLED]**, NEC-2 Sommerfeld, average soil 0.005/13, 7.15 MHz, #18 wire; change in resonant
length against perfect ground. `tools/radial_flat.py --height`.)*

**So radials near the ground do resonate short, but by a few percent, not ten**, and only when there
are one or two of them. At ankle height a one-radial 40 m system resonates about 18 in short (whip
and radial together), a two-radial one about 9 in; four barely move. The dipole's 9–12% does not transfer: only the radial half of a ground plane
lies near the soil, and radials in opposed directions carry opposing currents, which couple to it
less than a dipole's co-directed ones.

**And note what is doing the work.** Over *perfect* ground the resonant length barely moves with
height at all. The effect is the antenna coupling to **lossy** ground. That is the same mechanism as
the loss in §6.1, seen from a different angle: coupling to real soil changes both what you lose and
where you resonate.

**Third, your actual question: yes, they detune in the field, and here is how much.**

- **Height is the dominant variable, with few radials.** Raising one radial from 0.5 ft to 5 ft
  moves the 40 m system's resonant length by about 5%, and a pair by about 3.5%. That is roughly
  350 and 250 kHz on 40 m. With four radials it is about 2%.
- **Soil is secondary.** Across very good, average and poor soil the spread is under 1% at 0.5 ft
  (about 65 kHz on 40 m) and under 0.5% at 5 ft, whatever the radial count.
- **So the ground under your radials matters most exactly when they are lowest and fewest**, and
  raising them suppresses the variation along with the loss. That is the same mechanism as §6.7:
  **height decouples you, and what it decouples you from includes the variability.**

N6LF is blunt about the sensitivity, and notably corrects his own earlier and more famous work:

> *"My articles on that work failed to emphasize how prone to asymmetric radial currents and degraded
> performance the 4-radial elevated system is. **You cannot just throw up any four radials and get the
> expected results!**… It is also sensitive to the presence of nearby conductors or even variations in
> the soil under the fan. These can cause significant changes in the resonant frequency, the feed
> point impedance, the radiation pattern and the radiation efficiency."*

**And it gets worse as you carry fewer radials, for a reason worth understanding.** Appendix A.1
makes the 1/N argument for *loss*: more radials dilute a bad patch of ground. **The same argument
applies to detuning, because it is the same parallel network.** N radials sit in parallel across the
feedpoint; if one of them lies over an anomalous patch and its own impedance shifts, the system only
moves by roughly that shift divided by N.

| Radials | System shift, when one radial's impedance moves 25% | Sensitivity vs a 4-radial fan |
|---|---|---|
| **1** | **25% — the full amount** | **4×** |
| 2 | 11.1% | 2× |
| 3 | 7.1% | 1.3× |
| 4 | 5.3% | 1× |
| 8 | 2.6% | 0.5× |
| 16 | 1.3% | 0.25× |

*(**[MATH]** — parallel combination of N impedances with one perturbed; `tools/verify_tables.py` §20.
The dilution factor comes out within a few percent of N across a wide range of perturbation sizes.)*

**A single radial has no averaging at all.** The system moves exactly as much as that one wire does,
because that one wire *is* the return path. Four radials give you roughly a quarter of the
sensitivity; sixteen give you a sixteenth. **This is the same physics that makes ten to twelve
radials "predictable" in §6.4** — you are not buying decibels at that point, you are buying immunity
to whatever happens to be under any one wire.

**And with one radial there is a second effect on top of the first.** A lone radial is not merely a
return path; it is half the radiating structure (§6.4). So the soil beneath it moves the pattern and
the feedpoint impedance as well as the resonance, and none of those is averaged either.

*(Two honest limits on this. It is **derived, not measured** — N6LF's soil data is for symmetric
fans, and nobody appears to have measured the one-radial case against varying soil. And it assumes
the anomaly is under *one* radial; ground that is uniformly different everywhere shifts the whole
system regardless of count. What the derivation supports is the **relative** claim: fewer radials,
proportionally more sensitivity. Both authorities say so qualitatively — N6LF that few-radial systems
are "very sensitive to… variations in the soil under the fan", ARRL Vol 1 that "with small numbers of
elevated radials the results can be hit or miss.")*

**Rock is the interesting case.** Rock is poorer ground than soil — lower conductivity — so it sits
at the "0.001/5" end of the tables, and dry rock is poorer still. Modelled, poor soil moves a
ground plane's resonant length by well under 1% against average soil, which is real but small; the
*larger* effect of a summit is usually that you cannot get the radials to lie the way you planned, so their height and
symmetry change. **Worry about the geometry you can see, not the dirt you cannot.**

**So what length do you cut them to before you leave?** That depends on one thing more than any
other, and it is not the band: **do your radials run flat, or do they slope down to the ground?**
The two geometries give opposite answers, and they diverge most exactly where people are least
likely to check — the high bands. Two tables follow. **Read the geometry line above each one and
use the one that matches your build.**

#### Case 1 — radials sloping down to near ground level

Greg Mihran KJ6ER modelled exactly this antenna — a whip on a tripod with the feedpoint 5–6 ft up,
**two elevated tuned radials**, and **the radial ends pegged down at 18–21 in** — in 4NEC2, and
published the resulting lengths (*POTA PERformer*, 2023):

| Band | Whip | **Radial** | Radial ÷ whip | Modelled SWR |
|---|---|---|---|---|
| 40 m | 33.3 ft | **33.0 ft** | 99% | 1.00 |
| 30 m | 23.9 ft | **23.5 ft** | 98% | 1.00 |
| 20 m | 17.1 ft | **16.5 ft** | 97% | 1.00 |
| 17 m | 13.8 ft | **12.5 ft** | 91% | 1.01 |
| 15 m | 11.9 ft | **10.2 ft** | 85% | 1.01 |
| 12 m | 10.7 ft | **8.0 ft** | 75% | 1.01 |
| 10 m | 9.8 ft | **6.4 ft** | 66% | 1.01 |

*(**[MODELLED]**, 4NEC2 including the tripod. Radial end height ~18–21 in. KJ6ER is an individual
builder publishing his own model, not a manufacturer — but the 20 m figure is corroborated by one:
Buddipole's VersaTee documentation gives *"the elevated radials measure 16 ft 6 in. This is a full
¼ wavelength on 20 m."* He is explicit that it is a starting point: *"You will have to experiment in
your own surroundings to finetune these."*)*

##### So are *these* radials a quarter wave?

**Only on the low bands, and only because of the droop.** The percentages below belong to the
sloped geometry above; §"Case 2" gives the flat-radial figures, which run the other way.

| Band | Radial | Quarter wave, 234/f | Radial as % of it |
|---|---|---|---|
| 40 m | 33.0 ft | 32.3 ft | 102% |
| 30 m | 23.5 ft | 23.1 ft | 102% |
| 20 m | 16.5 ft | 16.4 ft | **100%** |
| 17 m | 12.5 ft | 12.9 ft | 97% |
| 15 m | 10.2 ft | 11.0 ft | 93% |
| 12 m | 8.0 ft | 9.4 ft | 85% |
| 10 m | 6.4 ft | 8.2 ft | **78%** |

**On 40, 30 and 20 m these radials essentially *are* a conventional quarter wave (234/f), within
2%.** Cut them from that formula and you will be close enough that the whip finishes the job.

**On 17 m and above they are deliberately and increasingly shorter** — 93% on 15 m, 78% on 10 m.
Cut those from the formula and they will be long, and no amount of whip adjustment will hide it.
**But only while the ends stay pegged near the ground.** Let the same radials run flat and the
shortening reverses; that is Case 2.

**Now compare both elements against the formulas, because they do not behave alike:**

| Band | 234/f | Whip vs 234/f | **Radial vs 234/f** |
|---|---|---|---|
| 40 m | 32.3 ft | +3% | **+2%** |
| 30 m | 23.1 ft | +3% | **+2%** |
| 20 m | 16.4 ft | +4% | **0%** |
| 17 m | 12.9 ft | +7% | **−3%** |
| 15 m | 11.0 ft | +9% | **−7%** |
| 12 m | 9.4 ft | +14% | **−15%** |
| 10 m | 8.2 ft | +19% | **−22%** |

**The whip and the radials move in opposite directions.** The whip runs *longer* than 234/f as
frequency rises; the radials run *shorter*. On the low bands both are within a few percent of the
formula and you can cut straight from it. Above 17 m they part company and you want the table.

**The reason is that the physical geometry is held fixed while the wavelength shrinks.** KJ6ER's
feedpoint stays at 5–6 ft and his radial ends stay near 20 in on every band:

| Band | Feedpoint at 5.5 ft | Radial end at 20 in |
|---|---|---|
| 40 m | 0.04 λ | 0.012 λ |
| 20 m | 0.08 λ | 0.024 λ |
| 10 m | **0.16 λ** | 0.048 λ |

On 40 m the antenna is barely off the ground; on 10 m the same tripod is a genuinely elevated ground
plane with radials sloping steeply down. **It is a different antenna on each band, which is why one
formula cannot describe it.**

**Which leads to the caveat that matters more than the table: these lengths belong to that
geometry.** If your feedpoint sits at 3 ft or 8 ft rather than 5–6 ft, the high-band rows in
particular will move — the low bands much less, because there the height is a small fraction of a
wavelength either way. Use the table as a **starting point to cut to**, confirm it once on your own
support at your own height, and then it is yours.

#### Case 2 — radials running flat at the feedpoint height

**Geometry: feedpoint and radial ends at the same height, 5 ft, wire horizontal.** This is the
tripod-and-two-stakes build where the far end is tied off at chest height rather than pegged at your
ankles. **It is a different antenna from Case 1 and the lengths run the other way.**

| Band | 1 radial | 2 radials | Spread | **Cut to** | as *k*/f | R at resonance |
|---|---|---|---|---|---|---|
| 40 m | 34 ft 0.1 in | 34 ft 3.6 in | 3.5 in | **34 ft 2 in** | 243–245 | 37–53 Ω |
| 20 m | 17 ft 3.0 in | 17 ft 4.9 in | 1.9 in | **17 ft 4 in** | 244–246 | 31–45 Ω |
| 15 m | 11 ft 6.1 in | 11 ft 7.6 in | 1.5 in | **11 ft 7 in** | 244–247 | 28–42 Ω |
| 10 m | 8 ft 7.0 in | 8 ft 8.2 in | 1.2 in | **8 ft 7.5 in** | 244–247 | 26–41 Ω |

*(**[MODELLED]** over average soil (0.005/13), NEC-2 via the rebuilt PyNEC with the Sommerfeld
ground; `tools/radial_flat.py`. The higher R in each pair is the single radial, and part of that
excess is ground loss. #18 and #22 wire differ by under half an inch on every row, so the table is
gauge-independent. Very good and poor soil move every row by under 0.5%.)*

**The whole table is 243–247/f, which is the free-space quarter wave 984/4f (246/f) to within 1%**,
and about 5% longer than 234/f. N6LF found the same for his own ground plane at 8 ft: *"H and L are
actually closest to λ0 [/4] (67.4 feet)"* (*QEX* Mar/Apr 2012 Part 1). One number covers every band
and both radial counts. *(An earlier edition said 240/f. That came from the wrongly applied soil
correction described below.)*

**One set of radials serves both the 1-radial and 2-radial configurations.** The spread is under two
inches from 20 m up and 3.5 in on 40 m, which is inside what whip adjustment absorbs. Do not build
two sets.

**Why this table is stated as whip length *and* radial length.** Radial length is strongly coupled
to radiator length: a 5% error in the whip moves the required radial by 5–10% (`tools/radial_flat.py
--sens`). **A radial table is meaningless unless the radiator is pinned**, so these rows are the
symmetric solution — set the whip to the same length as the radial. A 17 ft telescopic fully
extended is 4 in short of the 20 m row; leave it there and a two-radial set wants to be about
18 ft 2 in instead (`--sens`). It retracts to the 15 m and 10 m marks. On 40 m no whip reaches 34 ft, so
the radiator is loaded and the coil becomes the tuning control; if that much wire is impractical,
§6.8's half-length-plus-inductor row costs about **0.36 dB** and lets the 20 m set do double duty.

**Why the model is over real soil, and what an earlier edition got wrong.** An earlier edition
modelled this table over perfect ground and then shortened every row by 1.0–2.5%, a "soil
correction" fitted to N6LF's Figure 5. It justified that by claiming NEC-2 was "blind to real-soil
detuning", off by 17.6%. Both steps were wrong. The 17.6% came from comparing a 16-radial ground
plane in NEC-2 with Figure 5, which is a **dipole**, so it measured the difference between two
antennas. Modelled as the dipole it is, NEC-2 with the rebuilt Sommerfeld ground reproduces Figure 5
to within 0.4% at every height and soil (`tools/radial_flat.py --validate`, which now fails the run
beyond 1.5%). And the correction was a dipole's detuning applied to a ground plane, which at 5 ft
does not detune at all. The real limits of NEC-2 here are buried wires and wires lying on the
ground, which it cannot model. Elevated wires over real soil, even at 6 in, it handles.

**5 ft is high.** Expressed in wavelengths, 5 ft is 0.036 λ on 40 m rising to 0.144 λ on 10 m. At
that height the modelled soil effect on resonant length is under 0.5% on every band and soil.
**80 m is the exception**: there 5 ft is only 0.019 λ, and with one or two radials expect them to
resonate a few percent short, as in the ground-plane table earlier in this section.

**Third, and this is the answer to "without spending all day": you do not tune the radials in the
field. You tune the whip.** KJ6ER states the procedure directly:

> *"You can easily and quickly finetune the antenna system resonance with an analyzer by slightly
> adjusting the length of the whip up or down once you have attached the right set of radials for
> the band… I recommend you remember generally where to extend the antenna initially for a
> particular band and then make whip adjustments from there."*

**That is the whole trick, and it inverts what most people try.** The radials are wire — awkward to
shorten, impossible to lengthen, lying in grass, and there are two of them to keep matched. The whip
is telescopic: continuously adjustable, at waist height, one hand, and it changes resonance
immediately. **Make the radials the fixed part of the system and the whip the variable part.**

His own field note makes it concrete: 10 m needs only the top four sections extended, while 20 m
needs the whole 17.1 ft — *"the precise whip length will likely vary at each deployment depending on
the surroundings,"* which is §6.13's soil and height variability showing up as a few inches of whip.

**What to do about all of it — the practical procedure.**

1. **Decide the geometry first, then pick the matching table.** Sloping down to near ground level is
   Case 1; flat at the feedpoint height is Case 2. **On 10 m the flat radial is a third longer
   than the sloped one** (8 ft 7.5 in against 6 ft 5 in), so getting this wrong is not a trim, it
   is a recut.
2. **Cut a set per band from that table, and label them.** Spade or clip terminations so a set
   swaps in seconds. Two radials per set, cut to the same length — matched matters more than exact
   (§6.4). Bright-coloured wire, because you will be finding it in grass at dusk.
3. **Cut them 2–3% long the first time** and settle them once, at home, at the height you actually
   deploy at. Fold back rather than cut (§6.14) until you are sure — folding is reversible.
4. **Then stop adjusting radials.** They are now the fixed part of the antenna.
5. **In the field, tune with the whip.** Attach the right radial set, extend the whip to roughly
   where it lived last time, and walk the resonance in with an analyser. Seconds, not minutes.
6. **Write down the whip length per band.** That single habit converts every future deployment from
   a tuning session into a recall. KJ6ER's own example: 10 m is the top four sections only, 20 m is
   fully extended.
7. **If the whip runs out of adjustment, then look at the radials** — and suspect height or symmetry
   before length (§6.13). At 5 ft the soil spread is under 0.5% and you can tune once and forget
   it; at ankle height, with one or two radials, you cannot.
8. **Two opposed radials, same length, same height.** Asymmetry costs more than mistuning (§6.4),
   and it is the thing most easily got wrong while hurrying.

**The honest summary:** on-ground radials need no tuning; elevated radials need tuning at the height
you will actually use. With one or two radials, a change of height between sites shifts resonance
by up to a few hundred kilohertz on 40 m; soil alone shifts it far less. **Which way they need
trimming depends on the geometry, not the band.** Slope them steeply down to near the ground and on
the high bands they come out up to 22% shorter than 234/f (Case 1); run them flat at chest height
and they land on the free-space quarter wave, 246/f, on every band (Case 2). **Get the geometry decided before you
cut: on 10 m the flat radial is a third longer than the sloped one.** Fold-back exists precisely because this is
a field variable, not a bench constant.

### 6.14 Cutting, trimming, and folding back

Cut the radial 2–3% long, deploy it at final geometry, then trim to resonance. **Fold, don't cut** —
folding is reversible and cutting is not.

How folding works: current does **not** stop at the bend. It flows around and back down the tail.
What collapses is the tail's *radiated* field, because the two runs carry opposing currents — so
the radial behaves as though it ended near the fold.

Published practice (RF.Guru) differs from the folklore in one important way:

- **Fold the tail back parallel, held 1–2 cm clear**, and secure it so the spacing cannot change.
- **Do not twist the tail around the main wire.** The cited guidance is *"avoid twisting the folded
  wire around the main wire"* and *"maintain at least 1–2 cm separation for small HF folds."* The
  reason given is coupling, not inductance: *"tighter spacing increases capacitance and coupling…
  the key is consistency: whatever geometry you measure is the geometry you should keep."* A twisted
  tail also chafes insulation and cannot be reproduced next time. **(An earlier edition of this
  document attributed the effect to added "helical inductance." That was my gloss, not the source's,
  and the source says capacitance.)**
- **Never wind the tail into a coil.** That is a series inductor and it moves resonance the wrong
  way.
- Workable to about 5–10% of the radial length; past 10–15% resonance becomes unpredictable. The
  same source suggests practical trim steps of **10–20 cm on the low HF bands and 5–10 cm higher
  up**, and treats a **30–80 cm fold per leg** as a normal temporary tuning range.
- A folded antenna is **tuned in that configuration only.** Unfold it later and the tuning goes too.

**How far an inch moves resonance.** Less than the whole-element rule Δf/f ≈ ΔL/L suggests, because
a radial is only half the antenna and several radials share the shift. Folding one inch off *every*
radial, modelled flat at 5 ft over average soil:

| Band | 1 radial | 2 radials | 4 radials |
|---|---|---|---|
| 80 m | 2.4 kHz | 1.6 kHz | 0.9 kHz |
| 40 m | **8.8 kHz** | **5.7 kHz** | 3.3 kHz |
| 20 m | 35 kHz | 23 kHz | 13 kHz |

*(**[MODELLED]**, NEC-2 Sommerfeld, whip held fixed; `tools/radial_flat.py --fold`. An earlier
edition applied Δf/f = ΔL/L to the radial as if it were the whole antenna and gave 17.3 kHz per inch
on 40 m, two to five times too much. A fold also ends slightly beyond the fold point (A.3), so each
inch folded shortens a little less than an inch cut.)*

*See D05 (fold-back).*

### 6.15 Deploy the ground system first, then tune

Adding radials or a screen raises the antenna's capacitance to a much better ground plane, which
lowers feedpoint impedance and shifts resonance. Tune before the ground system is down and you will
tune twice.

### 6.16 What the ground system must do for a 5/8 λ, and for an end-fed half wave

**The 5/8 λ needs the same ground system as the λ/4, doing less work.** Its return path carries the
whole base current, as the λ/4's does, but per radiated watt that current is 0.70–0.73 of a
λ/4's on an infinite perfect plane, so a given radial field's loss resistance costs it 0.50–0.53 of the power it costs the
λ/4 (Appendix A.7). The fear that it pays extra near-field loss under its voltage maximum is not
supported: over the same two radials at 5 ft on 10 m the soil within 0.5 λ takes 0.023 of
the input under the 5/8 λ against 0.208 under the λ/4 (§3a.4; a partition of the input,
not a ratio of near-field losses). Use the radials §6.4 and §6.13 give for the λ/4. **Not answered
here:** how the 5/8 λ's result moves with radial count, length and height at two to four radials;
nothing in this document says it needs a different set.

**The end-fed half wave needs no radial field for its return path**, only an impedance that carries
the transformer's small return current: a counterpoise with the choke at the box, or the shield with
the choke down the line (§3a.6). **Its own near-field soil loss remains**, under the wire's current
maximum. On 40 m the return moves the soil's share within 0.5 λ by 0.054 or less; on 20–10 m the shield-only
return carries more of it than R1, and the radius partition cannot say whether that is the shield's
own loss or the wire's (§3a.4).

## 7. Mechanical

### 7.1 Stiffness is E·I, and PVC only competes by being fat

PVC's Young's modulus is about 400 ksi. Aluminium's is 10 Msi — **25× stiffer as a material.** PVC
stays in the game only by having a much larger cross-section.

Bending stiffness for a 5 ft section:

| Riser | E·I (lb·in²) | Weight | RF |
|---|---|---|---|
| 1" Sch40 PVC | 34,900 | 1.6 lb | transparent |
| 1-1/4" Sch40 PVC | 77,900 | 2.0 lb | transparent |
| **1-1/2" furniture-grade PVC** | **124,000** | **2.5 lb** | transparent |
| 2" Sch40 PVC | 266,300 | 3.3 lb | transparent |
| **1" OD × 1/16" wall 6061 aluminium** | **203,100** | **1.1 lb** | **conductor** |
| 1" OD × 1/8" wall fiberglass | 134,200 | 1.3 lb | transparent |

*(Author calculation: I = π(D⁴−d⁴)/64; cross-checked against published Schedule 40 weights per foot.)*

**1-1/2" is 3.55× stiffer than 1" for 0.9 lb more**, and because deflection goes as 1/EI that ratio
is exactly what you get in sway — no more, no less. Estimated tip deflection, 17 ft whip on an
unguyed 5 ft riser:

| | 20 mph | 40 mph | base stress at 40 mph |
|---|---|---|---|
| 1" Sch40 PVC | 3.6" | 14.6" | 2,425 psi |
| **1-1/2" Sch40 PVC** | **1.1"** | **4.3"** | **1,037 psi** |

*(Author calculation: δ = FL³/3EI + ML²/2EI, 17 ft tapered whip at Cd 1.2, q = 0.00256v². An earlier
edition compared the two pipes at **different wind speeds** and so overstated the gap as 14×.)*

Neither pipe breaks outright at 40 mph — but PVC creeps under sustained load and embrittles in the
cold, which is precisely when you are doing a winter activation.

A 1" aluminium tube is **1.6× stiffer than 1-1/2" PVC at 44% of the weight.** The catch is the
last column: an aluminium riser below the feedpoint is a conductor in your near field. Bonded to
the shield it extends the counterpoise downward, partially undoing the feedpoint elevation you
built it for; left floating it is a parasitic element. That is a tradeoff to weigh deliberately —
a drive-on mount with a metal mast is exactly this arrangement and it works fine — not an error.

*See D14 (riser stiffness).*

### 7.2 Before you buy anything stiffer, do these two things

**Guy it.** One guy set at the riser top converts a cantilever into a strut in compression. The top
is then held by the guys, so what remains of the tip movement is guy stretch rather than pipe
bending, and the base bending moment largely disappears. This is by far
the highest-leverage fix available and it weighs almost nothing.

**Then shorten it.** Tip height is what decouples you (§6.7); feedpoint height buys the last half
dB. A 4 ft riser instead of 8 ft halves the moment arm for almost no dB.

If you still want to stiffen it: **sleeve only the bottom 2 ft** — bending moment is maximum at the
base, not the top — for about +0.4 lb. Nesting 1" PVC inside 1-1/2" adds only ~30% stiffness for
1.5 lb, which is a poor trade; if you are staying with PVC, stepping up to 2" beats sleeving.

### 7.3 Risers: what to actually use

**Use 1-1/2" furniture-grade PVC.** The pipe this document is written around is Formufit
1-1/2" × 5 ft, whose product listing gives **actual OD 1.900" and actual ID 1.610"** — the
dimensions the stiffness table above is computed from.
It is UV-stabilised and carries no printed lettering, which is the reason to buy it over plumbing
pipe.

Alternatives worth knowing:

| Option | Notes |
|---|---|
| Fibreglass driveway markers (48–60") | A few dollars each, 5/16" solid. RF-transparent and nearly indestructible. Lashing several as a tripod is an obvious use but I have not tested it |
| Fibreglass electric-fence step-in posts | Ground spike and wire clips already fitted |
| Telescoping crappie / fishing pole | Fine for holding a *radial tip* up; too light for a whip mount. Collapsed length not verified |
| Surplus military fibreglass mast sections | Rugged, heavy, and stackable in sections |
| **Fibreglass** painter's extension pole | Never the aluminium version — that is a conductor in your near field |
| Speaker / surveying tripod | Note the thread: **5/8"-11**, so you need an adapter chain |
| Jackite, Spiderbeam, SOTAbeams, MFJ-1910 | The purpose-built answer |

**On PVC and RF loss — weaker than commonly claimed.** PVC's loss tangent (0.01–0.05, against
0.0002 for PTFE) and the standard "don't wind coils on PVC forms" guidance are well sourced. But
**no measurement exists for a PVC riser near a high-voltage point** — the evidence is all about PVC
*inside* coils, a different exposure. Treat it as a reasoned precaution based on the V² weighting
of §6.8, not a measured effect.

### 7.4 Raising the coil without a pound of steel

If you are centre-loading (§5.3), something has to hold the coil up. The obvious answer is
threaded rod, and it is the wrong one — **but not for the reason usually given.**

That rod is not structure. It is the bottom section of the radiator, carrying maximum current.

  **Why the zinc does not save you.** The principle is stated plainly in the EZNEC manual (Roy
Lewallen W7EL): *"EZNEC assumes that the specified material is at least several skin depths thick
at the analysis frequency… If you're not sure whether a plating is several skin depths thick, run a
calculation with the resistivity of the plating metal"* — a plating behaves as itself only if it is
thick compared with a skin depth. Ours is not. Skin depth in zinc at 7 MHz is about **46 µm**. ASTM B633
  commercial plating is **5–8 µm** — a tenth to a sixth of a skin depth. The current is therefore
  *not* confined to the plating; it passes straight through into the steel beneath. And steel is
  ferromagnetic, so its own skin depth collapses to roughly **7.5 µm at μ_r = 100**, or **3.8 µm at
  μ_r = 400**, forcing the current into a very thin layer of a mediocre conductor. The plating is
  corrosion protection. It is not a conductor you get to use.

  | Conductor, 3 ft section, 7 MHz | Ω/ft | Ω total |
  |---|---|---|
  | 1" aluminium tube | 0.0033 | 0.010 |
  | 3/8" zinc-plated steel, μ_r = 100 | 0.217 | 0.65 |
  | 3/8" zinc-plated steel, μ_r = 400 | 0.433 | 1.30 |

  **What that costs depends entirely on how good the rest of the system is** — the same logic as
  §5.2. An earlier edition of this document got it backwards, comparing the rod against a large
  ground loss and calling the result negligible:

  | System | μ_r = 100 | μ_r = 400 |
  |---|---|---|
  | Poor ground, low-Q coil (R_g 25 Ω) | −0.08 dB | −0.16 dB |
  | Decent ground, Q = 100 (R_g 10 Ω) | −0.14 dB | −0.28 dB |
  | Good ground, Q = 300 (R_g 3 Ω) | −0.27 dB | −0.52 dB |
  | Excellent ground, Q = 300 (R_g 1 Ω) | −0.33 dB | **−0.65 dB** |

  So the honest statement is not "steel is negligible." It is that **steel costs somewhere between a
  tenth of a decibel and two thirds of one, and it costs the most precisely when you have done
  everything else in this document right.** At the top of that range it is worth more than tripling
  coil Q over a poor ground (§5.2), and more than the feedpoint choke.

  **A textbook anchor at the top of the range.** Clayton Paul's *Introduction to Electromagnetic
Compatibility* (2nd ed.) sets a review exercise giving skin depth at 1 MHz as **3.33 mils for
aluminium, 5.1 mils for brass and 0.82 mils for stainless steel**. The two non-magnetic figures
reproduce from δ = √(ρ/πfµ) with µ_r = 1 (3.33 and 5.01 mils — the method checks out), so the
stainless figure can be inverted for the permeability he assumed: **µ_r ≈ 400–420**. That does not
settle mild steel, but it puts the high end of the range in a standard EMC textbook rather than in
dispute. **And it means this document's steel figures are conservative**: at µ_r = 400 a 3/8 in rod
is 0.433 Ω/ft rather than the 0.216 Ω/ft quoted at µ_r = 100 — twice as bad as stated.

**Even so, steel's relative permeability at HF is genuinely unresolved** — published claims span "falls to 1
  above 100 kHz" to "μ_r = 400 at RF", a factor of 20, with one EMC trade source noting the data "is
  never provided for commodity metals such as mild or stainless steels." Hence a band across the
  plausible range rather than a single number.

  Take the aluminium tube. It is 7× lighter *and* worth a fraction of a decibel — you do not have to
  pick which reason to believe.

**So take the aluminium — and buy it rather than build it:**

**Buy it, do not build it.** The obvious answer — aluminium tube with 3/8"-24 studs bonded into
the ends — is a machine-shop instruction, not a build instruction, and nobody in a radio club is
going to bother. They do not have to. Ready-made 3/8"-24 aluminium mast sections are a standard
mobile-antenna item, male-threaded on **both** ends:

| Product | Length | Section | Weight | Price | Ω per 3 ft at 7 MHz |
|---|---|---|---|---|---|
| **Hustler MO-3** (DXE HSR-MO-3) | 54" | 0.500" OD × 0.049" wall **tube** | **5.9 oz** | $54.99 | 0.024 |
| Hustler MO-4 (HSR-MO-4) | 22" | 0.500" **solid rod** | 6.8 oz | $44.99 | 0.024 |
| **Super Antenna ER1B** | 12", stackable | 0.375" solid rod, ships with a coupling nut | 3 oz | $29.99 | 0.032 |
| *(for comparison)* 3/8" zinc steel all-thread | 36" | threaded rod | **14.4 oz** | ~$8 | **0.649** |

*(Weights are computed from the vendors' published dimensions; DX Engineering does not publish a
weight field for the MO series. Prices as researched 22 August 2026.)*

**The MO-3 is the one to buy.** It is the only tube in the list — the MO-4 and the ER1B are solid
rod, which is 11.1 oz and 6.2 oz per three feet respectively against the MO-3's 3.9 oz. Against steel all-thread the MO-3 saves **10.5 oz** and buys **0.1 to 0.65 dB** — the low end at
μ_r = 100 over a poor ground, the high end at μ_r = 400 over a good one.

Four things to know before you order:

- **Male threads on both ends means you need a coupling nut to join sections.** The ER1B ships with
  one; the Hustler masts do not. And every extension adds *two* thread joints, not one — see §7.6.
- **54" may be more mast than you want.** That is 4.5 ft of leverage added above your riser, and
  the riser has to carry it. Two stacked ER1Bs (24") or the MO-4 (22") are more proportionate to a
  5 ft PVC riser.
- **The Hustler masts are the tri-metal stack from §7.6** — aluminium tube, brass fitting,
  stainless stud. Anti-seize on assembly, and expect to service the joint.
- **MO-1 and MO-2 fold**, which is exactly what you do not want under a loading coil. The MO-3 is
  the non-folding version of the same mast, and it is $19 cheaper.

If you do own a lathe, 3/8" OD × 0.035" aluminium tube with studs bonded in gets you to 2.1 oz per
three feet. That is the theoretical best and it is not worth anyone's Saturday.

**Sourcing.** DX Engineering sells 6063-T832 aluminium tubing in 0.125" OD steps; subtracting
0.116" of wall leaves 0.009" clearance, so sections nest — **but DXE's own product pages state that
"it cannot be used for telescopic mast building."** It is *joining* stock for a few inches of
overlap at a swaged or clamped joint, not sliding mast stock. Max-Gain Systems for fibreglass.
Texas Towers no longer lists aluminium tubing. Home Depot's metals rack carries 6061 in 1/2", 3/4"
and 1" OD.

### 7.5 The mount is what actually breaks

A single 1/2" hole with a nut torqued against a thin PVC wall, levered by a whip in wind, is a
textbook stress concentration. PVC is notch-sensitive and embrittles in cold. Ranked fixes:

1. **A hardwood plug driven into the pipe end**, with the stud passing through it and secured by a
   large washer and nut on the underside. The whip's bending moment is then reacted as a couple
   between plug and pipe over the plug's whole length — several square inches of distributed
   bearing, against the ~0.07 in² you get from one bolt bearing on one hole. Cheapest, and by a
   good margin the strongest.
   Seal the plug all over with epoxy before fitting: an unsealed plug in a vertical tube collects
   condensation, swells, and can split the pipe — the failure you were designing out. And do not
   thread 3/8"-24 directly into wood; a fine thread in wood strips under cyclic load.
2. Aluminium sleeve epoxied into the top 6".
3. Mount through a Formufit end cap with large fender washers or backing plates both sides.
4. A plate-style mount **clamped around** the pipe rather than bolted through it.

*See D09 (top assembly).*

### 7.6 Threads: the thing that will actually ruin your day

| Thread | Major ⌀ | Pitch | Where you meet it |
|---|---|---|---|
| **3/8"-24 UNF** | 0.3750" | 24 TPI (1.058 mm) | The US antenna standard — whips, stud mounts, Hustler masts |
| **M10×1.0** | 0.3937" | 1.00 mm | Some Gabil products, Japanese whips — **the brand is not a guide, see below** |
| **M10×1.5** | 0.3937" | 1.50 mm | China-made telescopic whips |
| **3/8"-16 UNC** | 0.3750" | 16 TPI (1.588 mm) | Camera tripods (ISO 1222), hardware-store all-thread |
| 1/4"-20 | 0.2500" | 20 TPI | Camera tripods (ISO 1222) |
| 5/8"-11 | 0.6250" | 11 TPI | Speaker stands, surveying tripods |

*(Major diameters and pitches are the defining standards; the percentage comparisons below are
computed from them — `tools/verify_tables.py` §14.)*

**A worked example, because this document had it wrong.** Earlier editions listed "Gabil" as an
M10×1.0 brand, following the association repeated all over the amateur internet. Reading Gabil's own
product listings shows something more useful and more dangerous:

| Gabil product | Thread, per the vendor's own listing | Price |
|---|---|---|
| GRA-CFS10 carbon whip | **3/8-24** | $53.50 |
| GRA-AT330T/TC motorized screwdriver | **3/8-24 mount** | $350.00 |
| GRA-CFP2600 carbon whip | **M10×1.0P** | $397.10 |
| GRA-CF5200 carbon whip | **"M10 by 1.0P *and* 3/8 24 mounting"** | $138.00 |
| GRA-M105 modular whip | **"M10-1.0P *with* 3/8-24 Adapter"** | $39.00 |
| **GRA-RPG portable HF antenna** | **"3/8″-24 mount… includes M10 whip"** | $139.99 |
| GRA-UR90-CF counterpoise / capacity hat | "M10×1.0P compatible" | $68.75 |

*(Read from Gabil's Amazon brand store pages, cached in `research/sources/amazon-gabil/`.)*

**Look at the GRA-RPG row.** A 3/8″-24 mount, shipped with an M10 whip and the adapter between them.
**Both threads, in one box, on one antenna.** That is not carelessness — it is a sensible way to sell
an M10 whip into a 3/8-24 market — but it means the cross-threading pair from the list above can be
sitting in your own bag, already assembled, with the adapter that makes it work easy to lose in grass.

**So the rule is not "Gabil is M10" and it never was.** It is: **the thread belongs to the part, not
to the brand, and one product can contain two.** Check the listing for the exact part number, count
your adapters before you leave, and if a joint starts hard, stop.

**M10×1.25 is not in this table on purpose.** It is a real ISO pitch, widely repeated in ham
writing, but no antenna vendor documents it. Gabil's own page carries a standing warning —
*"M10-1.0 ≠ M10-1.5 — Avoid Mistakes, Check Before You Buy"* — and sells adapters in both pitches
in all four genders. **Saying "M10" without naming the pitch is the actual hazard.**

Three pairs will cross-thread and destroy a mount:

- **3/8"-24 vs 3/8"-16** — identical diameter. Starts by hand, jams two turns in, takes the threads
  with it. Both sit on the same hardware-store rack. And note that ISO 1222 makes 3/8"-16 the larger
  *camera-tripod* thread, so a tripod-mounted build has both pitches present in one assembly.
- **3/8"-24 vs M10×1.0** — diameters differ by 5%, pitches by 6%. The closest and most deceptive
  pair here; an M10×1.0 whip will bite into a 3/8"-24 mount far enough to feel right.
- **M10×1.0 vs M10×1.5** — same diameter, pitch differs 1.5×. Gabil's warning banner exists for
  this one.

*See D06 (thread pitch, drawn to true scale).*

**Corrosion and mechanical failure.** Galvanic potentials against aluminium: **brass 0.56 V,
passive 316 stainless 0.91 V** — both far above the 0.25 V risk threshold, and that is exactly the
brass/stainless/aluminium stack in a typical mast joint. Counterintuitively, **zinc-plated steel is
a *better* galvanic neighbour to aluminium than stainless is.** Stainless-on-stainless galls; use
anti-seize. And stacked adapters are the wind weak point: Firestik's failure analysis says the
stress transfers to the **heavier hex portion of the antenna base**, so a joint left hand-tight
carries its load on the threads instead — which is where they break.

### 7.7 Guys and tensioners

**The cord is usually the limit, not the hardware** — even a small Figure 9 rated at 50 lb exceeds
any sane guy tension — so choose on ease of adjustment with cold or gloved hands. **CamJam XT**
(aluminium, WLL 280 lb) or a Nite Ize Figure 9 both qualify. Or a **trucker's
hitch or taut-line hitch**: free, no hardware, and worth learning. Clamcleat Line-Loks are *not*
the aluminium tensioner. Avoid bungees — a mast on elastic guys can oscillate rather than being held. For a guy ring, a PVC
coupling or a hose clamp with split rings both work; neither is a tested design.

### 7.8 A note on two commonly-cited part numbers

Two Amazon ASINs that circulate in build lists for this kind of antenna do not match their usual
descriptions:

- **B0785MC7VH is not an SO-239 stud mount.** It is a Workman QRCS3 quick-release *mirror mount*
  (~$28), verified across three regional Amazon sites and price-history data.
- **B082YS61HB is not the CamJam XT.** It is the **plastic** CamJam Cord Tightener 4-pack, which
  Nite Ize rates only for "light loads" with **no published working load limit.** For guying a
  mast you want the aluminium XT, B00KSKY0KS.

Home Depot blocks automated access entirely, so Formufit and Everbilt part numbers could not be
verified directly and no price is quoted for them here. The Everbilt fine-thread rod's 24 TPI is
confirmed by derivation rather than by the listing: 3/8" UNF *is* 24 TPI.

### 7.9 The 5/8 λ: the coil moves to the feed, at head height

The 5/8 λ uses the same 25 ft whip and the same coil as the 40 m station; only the coil's position
is new. It leaves the top of the MO-3 and goes **at the feed**, in series between the coax centre
conductor and the whip, with the radials and the shield at the feed as before. Nothing structural
changes: the whip's wind load is the 40 m case already worked in §7.1 and §9.1. Two things do: the
coil is now at the height of the feed, which on this station's 5 ft riser is head height, and it
carries the full base current at several hundred volts (§8.3). Mount it where it cannot be brushed,
and give its tap clip a cover, or a guard ring round the base.

---

## 8. Field deployment, troubleshooting, safety

### 8.1 The five-minute sequence, in the order that matters

1. **Choose the spot** — trees or no trees, and what this specific unit allows (§1.2). Check stakes
   separately from tree attachment.
2. **Ground system first.** Radials, screen or cloth, before anything else. Shorter and more beats
   longer and fewer.
3. **Riser up, and guy it.** One guy set turns a cantilever into a strut.
4. **Whip, coil, feedpoint.** Check the thread pitch before you turn anything, then tighten
   properly onto the shoulder — a joint left hand-tight carries its load on the threads.
5. **Choke at the feedpoint**, and route the coax away perpendicular to the radial, not along it.
6. **Now tune.** Cut long, fold back to resonance. Fold, never coil.

The order is the whole trick: the ground system changes your tuning (§6.14), so it goes down before
you touch the analyser. Tune first and you tune twice.

Pack-down is the same list backwards. Count your stakes before you leave.

**The pack list itself**, which the Field Deploy card carries in abbreviated form:

| Group | Items |
|---|---|
| **Ground system** | radials on separate winders · screen or cloth · stakes · bonding wire · insulators for the radial tips (§8.3) |
| **Support** | riser · guys · tensioners · mount · spare mount hardware |
| **Radiator** | whip · loading coil · thread adapters (know your pitches, §7.6) |
| **Feed** | coax, shortest that reaches (§4.5) · feedpoint choke · a second choke if chasing receive noise (§4.7) |
| **Instruments** | antenna analyser · pen and log · a tape measure if you intend to tune radials on site (§6.13) |

**Two items people forget and then improvise badly:** *insulators for the radial tips*, because
§8.3's voltages land there and a bare tip at knee height is the most dangerous part of the station;
and *a tape measure*, because §6.13 shows radial resonance is a field variable and "about right" is
how a few-hundred-kilohertz error gets made.

*See D10 (setup sequence).*

### 8.2 Troubleshooting: four tests, easiest first

*(The ordering is by how quickly each test rules something out, not by measured frequency —
no survey of actual failure rates exists.)*

**1 · Move the coax. Does the SWR shift?** → Common-mode current on the shield.

*Why this works:* the outside of the shield is a separate conductor from the inside (§4.8), and if
it is carrying current it is part of your antenna. Moving it changes the antenna, so the match
moves. **A properly choked feedline is invisible to the antenna, so moving it should do nothing** —
which is what makes this the fastest test you own. Fit a choke at the feedpoint: N6LF's floor is
>2 kΩ, K9YC's target for noise suppression is 5 kΩ (§4.7), and one toroid gets you there. It lowers
your receive noise floor as well.

**2 · Touch or move one radial. Does it shift?** → Too few radials, or one is doing all the work.

*Why this works:* with enough radials the current divides between them and no single wire matters
much; touching one perturbs a small fraction of the return path. **When one radial moves the match,
that radial is carrying a large share of the return current** — which is the definition of the
problem. Add more, and make them **shorter**, not longer (§6.2). If they are elevated, check they
are the same length and opposed (§6.4) before adding any.

**3 · Is the SWR dip broad and shallow?** → You are looking at loss, not a good match (§3.4).

*Why this works:* a short antenna has low radiation resistance and high stored energy, which is a
high-Q system, and high-Q systems are frequency-selective. **Resistance damps resonance.** So a
broad, shallow dip means something in the system is dissipating — and since the dip got easier to
find, most people record it as success. ARRL Vol 1 states the underlying rule: *"The operating
bandwidth of a shortened antenna will be reduced because shortened antennas have higher Q."*

**4 · Needing far more coil than expected?** → *Possibly* an inadequate ground system. This
diagnostic is widely repeated but **no source measures it** and the physical argument is weaker
than it looks. Treat it as a hint that something is wrong, never as a diagnosis; confirm with
tests 1 and 2 before acting.

*See D13 (troubleshooting tree).*

### 8.2a When the site is not the site you planned for

The five-minute sequence assumes a site that cooperates. Most do not. **These are the substitutions
that keep the antenna honest, and what each one costs.**

| Problem | What to do | What it costs |
|---|---|---|
| **No anchor points for radials** | Weight the tips with rocks or stakes and accept a lower, less symmetric fan. Keep the two you have *opposed* (§6.4) | Height is the dominant term (§6.13); low radials also detune |
| **Solid rock, nothing will drive** | Rock is poorer ground than soil, so elevate rather than fight it. Use the mast base and guy lines as your only anchors | Under 1% resonance shift vs average soil (§6.13); the geometry error is larger |
| **Wet ground, or standing water** | Good news — wet soil is a better ground. Do not stake into water you might later stand in (§8.3) | Usually a gain, not a loss |
| **Wind** | Guy first, tune second. A whip that moves is a whip whose resonance moves | §7.2: guy before you buy anything stiffer |
| **Too small a footprint for λ/4 radials** | Shorten them and add more, or fold the tails back — never leave one long radial (§6.2, §6.14) | Short and many beats long and few on the ground |
| **Only one direction available for radials** | Put two in that direction, in line, rather than one — you get the cancellation without the space | §6.4: the opposed pair is what cancels |
| **Cannot get the feedpoint above knee height** | Rope off the radial tips. This is a safety decision, not a performance one | §8.3: the tips are the hazard |
| **Nothing works and the SWR is wild** | Stop tuning and fit the choke. Nine times in ten this is common-mode current (§8.2) | Two minutes |

**The general rule when a site fights you: give up symmetry last.** Length you can fold, height you
can compromise, count you can reduce — but an asymmetric fan costs more than any of those (§6.4) and
it is the one that cannot be fixed by tuning.

### 8.3 Safety

- **The radial tip and whip tip reach kilovolt potentials at legal limit.** Keep them out of reach
  — another argument for height, and for siting the antenna away from a picnic area. The ARRL
  *Antenna Book* Vol 1 Fig 3.27 puts numbers on it: radial-to-ground potentials run from about
  **250 V_RMS to nearly 2000 V_RMS** across 4-, 12- and 32-radial λ/4 systems.
- **Running QRP does not get you out of this, and running few radials makes it worse.** ARRL Vol 1
  Fig 3.27 plots radial-to-ground voltage along the wire for 4, 12 and 32 λ/4 radials under stated
  conditions — **3.5 MHz, 1500 W, radials 8 ft above ground and 69.7 ft long** — and the 4-radial
  curve peaks at the tip at about **1800 V_RMS**. Two laws scale it. Voltage goes as **√power**
  (ARRL: *"if you drop the power from 1500 W to 100 W, a factor of 15:1, the voltages only drop by a
  factor of less than four"*). And voltage goes as **1/N**, because the base current divides among
  the radials — the figure confirms this at N = 12, where 1800 × 4/12 = 600 V is exactly what the
  12-radial curve reads.

| Radials | 5 W | 100 W | 1000 W | |
|---|---|---|---|---|
| **1** | 416 V | **1,860 V** | 5,880 V | *extrapolated — upper bound* |
| **2** | 208 V | 930 V | 2,940 V | *extrapolated — upper bound* |
| **3** | 139 V | 620 V | 1,960 V | *extrapolated — upper bound* |
| **4** | 104 V | 465 V | 1,470 V | **plotted (ARRL Fig 3.27)** |

  *(V_RMS at the radial tip. Computed by `tools/radial_voltage.py`, which reproduces the figure's
  own 12-radial curve as a check.)*

  **Read the 100 W column against the figure's own 4-radial peak.** A single radial at 100 W lands
  in the same territory — around 1,800–1,900 V — as *four* radials at the full legal limit. The QRP
  operator running one wire is not in a gentler regime than the contest station.

  **If 100 V at 5 W sounds implausible, check it against something familiar:** a resonant half-wave
  dipole fed with 5 W sits at roughly **200 V** on its tips. Hundreds of volts at QRP is simply what
  a resonant open-ended wire does — the power is low but the impedance at the open end is enormous.

  Four honest limits. Rows 1–3 are **extrapolated below the measured range** (the figure has 4, 12
  and 32), and the error there could run **either way**, because the feedpoint resistance of a
  vertical with very few elevated radials is not settled in the sources. ARRL measured 39 Ω for four
  flat elevated radials (§6.8). RSGB's *Technical Topics* reports the American K8CFU team measuring
  21–33.5 Ω over a 64-radial counterpoise, and G6CJ giving **19–21 Ω** as typical "with a few raised
  horizontal radials" — well below the 36.6 Ω assumed here, which would mean *more* base current and
  *higher* voltages than the table shows. Pulling the other way, a single radial makes the system an
  asymmetric dipole, which should raise the resistance and lower the voltage. Treat rows 1–3 as an
  order of magnitude, not a reading. The remaining three limits all push the same direction: these
  are **RMS**, so peak is 1.41× higher; the figure is **80 m at 8 ft** on a full-size λ/4, and other
  bands and heights will differ; and a **short loaded whip** draws more base current for the same
  radiated power, pushing its voltages up rather than down.

  These numbers are anchored on the published figure and scaled — they are not derived here from a
  transmission-line model, and that is deliberate. Treating one radial as a wire over a ground plane
  gives Z₀ ≈ 520 Ω and predicts about 830 V for the 4-radial case, less than half what the figure
  plots. At 0.028 λ above lossy soil, four sparse radials are not a wire over a ground plane, and
  the simple model does not apply.

- **What to do about it.** ARRL's recommendation is elevated radials **8 feet or more** above
  ground. That is usually impractical portable, so the substitutes are not optional extras:
  terminate every radial in a proper **insulator** rather than a bare tip, put a **ball of solder**
  over the wire end so it cannot form a corona point, and site or rope off the tips so nobody —
  including a dog on a lead — can reach them. If you are running one or two radials, the tips are
  the most dangerous part of your station.
- **A 5/8 λ's base and coil are at head height and at several hundred volts.** With the JPC-350 at
  the feed on 12 or 10 m, NEC puts the base at 61–63 V at 5 W and 274–284 V at 100 W (V_RMS,
  Q 47, GEN:f58a1, MODELLED). The ARRL warns of exactly this: *"Verticals taller than λ/4 can also
  have very high voltages near the base. This is a very real safety hazard!"* (*Antenna Book* Vol 1,
  section 3.2.1, PDF p.139). No book gives a touch distance for a 5/8 λ coil, so the rule is the radial
  tip's: nobody touches the whip, the coil or the feed while you transmit, and on a 5 ft feed you
  rope off the base. **If you ground-mount the feed**, the whip's current minimum, 5.0–5.5 ft
  above the base (GEN:f58a1), is within reach as well.
- **An end-fed half wave has two hot ends.** At 100 W its wire ends sit at several hundred volts to
  the soil on 40 and 20 m, and the feed end is at head height on a 5 ft feed (§3a.6 has the numbers
  and the ARRL's rules). Insulate both ends and a counterpoise's free end.
- **When you fold a radial back, the fold region becomes the new high-voltage end** and inherits
  the same clearance rules.
- **Telescoping whips and power lines.** A 17 ft whip going up is longer than most people
  instinctively allow for. Look up before you extend.
- **Guy lines are a trip hazard**, and at Zion they are explicitly a footprint issue too. Flag them.
- Bleed static off the antenna before touching the feedpoint in dry or windy conditions.

### 8.4 The completed ledger

**If your radials are elevated — which on a riser they are:**

| Choice | dB gained | Ounces | Dollars | Minutes | Source |
|---|---|---|---|---|---|
| **Get the radials off the ground** | **+1.8 to +5.2**¹ | 0 | 0 | 2 | QEX 3/2009 T4, measured |
| **1 → 4 elevated radials** | **+0.77 to +3.34**¹, by direction | +2 oz | wire | 3 | QEX 3/2009 T3, NEC |
| Fit the feedpoint choke | +0.25–0.5 TX, more on RX | 4–8 oz | one #31 toroid | 1 | QEX 5/2012, NEC |
| **Don't** run a wire to a ground stake | **+0.5** (by not doing it) | 0 | 0 | 0 | QEX 5/2012, NEC, one asymmetric fan |
| Half-length radials + inductor | −0.36 vs full length | −3 oz | small coil | 3 | QEX 3/2009 T4 |
| Coil 3–4.5 ft up the whip, over a **poor** ground | +1.0 to +1.4 | +6 oz² | $54.99 | 3 | NEC §5.3, DXE |
| Coil 3–4.5 ft up the whip, over a **good** ground | +0.1 to +0.2 | +6 oz² | $54.99 | 3 | NEC §5.3, DXE |
| Coil Q 100 → 300, **perfect** ground | +1.38 | — | — | 0 | author calc, §5.2 |
| Coil Q 100 → 300, **poor** ground | +0.35 | — | — | 0 | author calc, §5.2 |
| Aluminium coil riser instead of steel | +0.1 to +0.65 | −10.5 oz | $54.99 | 0 | author calc, §7.4 |
| 12/10 m: collapse the 25 ft whip to 5/8 λ, coil at the feed | +2.21 to +2.49 Ga, +1.16 to +1.32 at 5–20° against the λ/4 over the same radials, average soil; **negative at 5–20° on good soil** | 0 | 0 | not timed | §3a.5, MODELLED; HT, CU, COIL-Q, 5/8-COND |

**If you genuinely cannot elevate** — a parking lot, a hard deck, a park that forbids anything
above ground — then and only then does the on-ground radial-count table apply:

| Choice (radials **on the ground**) | dB gained | Ounces | Minutes | Source |
|---|---|---|---|---|
| Shorten 4 × 33 ft radials to 21 ft | +3.08 | −2 oz | 5 | QST 3/2010 T1 |
| 4 → 16 radials at 21 ft | +0.87 | +6 oz | 6 | QST 3/2010 T1 |
| 4 → 8 radials at 21 ft | +0.60 | +2 oz | 2 | QST 3/2010 T1 |

¹ Measured or modelled on a full-size 34 ft vertical at 7.2 MHz, not a coil-loaded whip — and the
two rows do not transfer for the same reason, so read them differently.

**Row 1 (getting the radials off the ground) transfers conservatively.** That figure is a
*ground-loss* number, and §6.3 measures directly that a shorter, more heavily loaded antenna gains
*more* from its ground system, not less. Your loaded whip should do at least this well.

**Row 2 (1 → 4 elevated radials) has no such guarantee.** That range is a *pattern-asymmetry*
effect — a single elevated radial skews the azimuth pattern, costing 0.77 dB toward the radial and
3.34 dB away from it — not a ground-loss effect, so the §6.3 argument does not cover it.

**The mechanism, and why peak gain misleads, are in §6.4** — a single radial's radiation is
uncancelled and tilts the pattern; two *opposed* radials cancel; and peak gain barely moves while
the loss goes behind you. That matters here because it means row 2 is not a number you can verify
with one signal report.

**What still has no answer is how the asymmetry scales with radiator length.** Searching a general
technical library beyond the antenna shelf did not turn it up. The physical argument says it should
be worse for a short antenna — the radial's radiation is set by the return current, while the
radiator's falls as it shortens, so the ratio grows — but that is reasoning, not evidence. G6XN's
practical condition is the closest thing to guidance: a single radial is acceptable *"provided that
it is short enough not to upset the radiation pattern"* (RSGB *Technical Topics*). **Treat row 2's
range as indicative for a full-size vertical and unquantified for a loaded whip.**

² Six ounces assumes the aluminium mast section of §7.4, not steel all-thread. An earlier edition
of this ledger costed centre loading at a pound, which was the steel figure the same document tells
you not to buy.

**The end-fed half wave has its own ledger** (§3a.9): its decibels against this vertical are per band
and window in §3a.5, and its return path is a choice between a counterpoise with the choke at the
box and the shield with the choke down the line, not a radial count.

Read the first table's top two rows against everything below them. **The two largest entries cost
nothing and two ounces respectively**, and both are in the return path. Everything under them is
refinement — and the second table is a fallback, not a plan.

## 9. Your options per band, and the wire you are competing with

§3a sets the three radiators side by side on every band, 40 to 10 m, the EFHW's transformer inside
the comparison as its vendor bound: on 40 m every EFHW shape wins in average gain and the vertical
at low angles; on 20 m the EFHW with a counterpoise and choke leads in Ga on 5 of 6 shapes
(the inverted-V is level); on 17 m a λ/2 vertical wire is level with the λ/4 in Ga to about 0.7 dB
behind after the transformer, and ahead at low angles; on 15 and 10 m the EFHW on a 7 ft counterpoise (the best of the three lengths modelled)
leads the λ/4 in Ga on every shape; on 12 and 10 m the 5/8 λ leads the λ/4 except at low angles over
good soil, and on 10 m in a tree the EFHW is ahead of both. This section keeps the 40 m case in detail, because it is the band where the vertical is
weakest and the wire is cheapest.

§3.3 established that a 17 ft whip on 40 m is a poor antenna — 0.124 λ, R_rad 5.8 Ω. What it did
not do is show you the way out, or what you are giving up by choosing it. This section does both,
because on 40 m you have a real alternative and the honest answer is not "buy a vertical."

### 9.1 Length is the lever, and it is the only big one

Radiation resistance goes as the square of effective height, so every foot you add pays compound
interest. **Aluminium risers count, because they radiate** — that is why §7.4 insists on aluminium
rather than steel all-thread.

| Configuration | Electrical length | R_rad (NEC-2) | Base X (NEC-2) | vs a 17 ft whip |
|---|---|---|---|---|
| 17 ft whip, base coil | 0.124 λ | 6.8 Ω | −378 Ω | — |
| 17 ft whip on a 4.5 ft aluminium riser | 0.156 λ | 11.4 Ω | −250 Ω | **+1.1 to +1.9 dB** |
| **25 ft whip** (e.g. Chameleon CHA SS25), base coil | 0.182 λ | 16.4 Ω | −169 Ω | **+1.6 to +3.0 dB** |
| **25 ft whip on a 4.5 ft aluminium riser** | 0.214 λ | 25.4 Ω | −75 Ω | **+2.0 to +4.2 dB** |
| 25 ft + riser + top hat | ~0.24 λ | higher still | near zero | more again; not modelled here |

*(**[MODELLED]** R and X: `tools/nec_model.py`, uniform whip over perfect ground, the riser treated
as the bottom of the radiator. The dB column is the **efficiency** difference against the 17 ft
whip, η = R_rad/(R_rad + X/Q + R_ground), over the range R_ground 5–25 Ω and coil Q 100–300; the
smaller figure is a good ground and a good coil. An earlier edition took 10·log of the R_rad ratio
alone (from the ARRL fit, used past its l < 0.1 λ limit) and printed +2.0 / +3.4 / +4.8 / +5.8 dB.
That shortcut is right only when losses dwarf R_rad, which on this antenna they do not.)*

**A longer whip on a conducting riser is worth two to four decibels before you touch the ground
system**, and it costs no setup time — the riser is the mast you were putting up anyway. This is
the single highest-leverage change available on 40 m and it is mostly a purchasing decision.

Efficiency of the 25 ft + riser case (R_rad 25.4 Ω, coil reactance about 75 Ω):

| Ground | Coil Q = 100 | Coil Q = 300 |
|---|---|---|
| Four elevated radials, good soil (5 Ω) | −0.89 dB | **−0.82 dB** |
| Four elevated radials (10 Ω) | −1.53 dB | −1.47 dB |
| A few radials on the ground (25 Ω) | −3.04 dB | −3.00 dB |

*(An earlier edition used a coil reactance of 250 Ω, which belongs to the 17 ft whip on a riser,
and got −1.25 to −4.10 dB.)*

**Note the shape of that table**: the ground system moves you over 2 dB, the coil under 0.1 dB. On 40 m,
as everywhere in this document, **the return path is where the decibels are.**

### 9.2 What it costs

| Item | Weight | Price | Note |
|---|---|---|---|
| Chameleon CHA SS25, 25 ft telescopic whip | 1.30 lb | **$100.00** | 3/8-24 stud, 1000 W, collapses to ~27 in |
| Hustler MO-3 aluminium mast, 54 in | 5.9 oz | **$54.99** | §7.4's recommended riser; radiates |
| Loading coil (e.g. JPC-350 sliding tuner) | ~8 oz | ~$40 | sliding tap = field-adjustable resonance |
| Four 33 ft radials, #20 stranded | ~5 oz | ~$10 | §6.6: gauge barely matters |
| **Total** | **~2.4 lb** | **~$205** | |

*(Whip and mast prices as listed August 2026, retrieved from the vendors' own pages; the coil is a
class of product rather than a single part, so treat its price as indicative.)*

**If you are buying a complete system rather than assembling one**, note that the Chameleon MPAS
Lite ships with either whip and the 25 ft option costs **$5 more** (§2.2) — which buys the +1.6 to
+3.0 dB in the table above. That is the cheapest decibel you can buy anywhere in this document.

**For comparison, the end-fed half wave this station carries, the MyAntennas EFHW-4010-1K-ICAS, is
about 63 ft of wire on a ~56:1 transformer, 38 oz and $135.92–$163.99 (VENDOR, its product page),
plus a throw line or the mast, a counterpoise wire and a choke.** It covers 20, 15 and 10 m on its
harmonics as well. That is the real competitor: about the vertical's weight, and cheaper. *(An
earlier edition put a 40 m EFHW at "66 ft of wire, a 49:1 transformer … roughly $60 and 12 oz". It
named no unit, and no EFHW of that weight and price is named in the sources here, so the figure is
withdrawn.)*

### 9.3 So can the vertical match a wire in a tree?

Take the honest case: your 25 ft whip on a riser with four elevated radials, against an EFHW hauled
25 ft up a tree. **The answer depends on how far away the other station is.**

The EFHW has no ground system in its return path, so what it loses it loses in its transformer and to
the soil beneath it rather than in radials — but at 25 ft on 40 m it is only **0.18 λ high**, and a horizontal wire that low fires mostly upward. The
vertical radiates at low angles and has a null overhead. Comparing them properly needs absolute
gain, not each antenna against its own peak:

| Elevation | Half-wave wire at 25 ft, broadside | Full-size λ/4 vertical, four radials at 5 ft |
|---|---|---|
| 5° | −11.1 dBi | −6.0 dBi |
| 10° | −5.3 dBi | −2.3 dBi |
| 20° | +0.1 dBi | −0.2 dBi |
| 30° | +2.8 dBi | −0.3 dBi |
| 45° | +4.9 dBi | −2.4 dBi |
| 90° (overhead) | +6.2 dBi | null |

*(**[MODELLED]** NEC-2, average soil 0.005/13, 7.15 MHz, lossless wire; the vertical's ground loss
is in the Sommerfeld model. `docs/audit/scripts/wire_vs_vert.py`. Against its own overhead peak the
wire is −19.2, −13.3, −7.6, −4.5 and −2.0 dB at 5, 10, 20, 30 and 45°, from
F(θ) = sin(2π·h/λ·sin θ); `tools/verify_tables.py` §19. Your loaded 25 ft whip on a riser sits
roughly 1–1.5 dB below the full-size vertical's column (§9.1).)*

**Break-even is near 20° broadside to the wire — about 15° once the loaded whip's extra loss is
counted.** *(An earlier edition put it at 40–45°, by setting the wire's pattern against its own
peak and the vertical's loss alone.)*

- **Above that — regional work.** The wire wins, and by a lot: 3 dB at 30°, 7 dB at 45°. It is
  pointed where those signals arrive.
- **Below that — distance.** The vertical wins, by 1–3 dB at 10° and 4–5 dB at 5°. Off the ends of
  the wire its advantage is larger, because the wire's pattern has nulls there and the vertical's
  does not.

**So: for regional 40 m work, a wire at 25 ft will very likely beat this vertical, and no amount of
ground system fixes that** — the difference is in the pattern, not the antenna. Answering "will it make
the same number of contacts" honestly means knowing what fraction of your 40 m contacts sit either
side of about 20°, and **that is a question your own log answers better than this document can.**

**The vertical's real case on 40 m is not that it is better.** It is that it works where there is no
tree, where you may not hang anything, where you have no room for 66 ft of wire, and where you want
the same antenna to do 20 m properly. Those are good reasons. "More contacts on 40 m from a
wooded park" is not one of them.

> **If you have a suitable tree and permission, put a wire in it for 40 m.** Carry the vertical for
> 20 m, for the treeless site, and for the park that says no.

Two things this section does not know, and will not pretend to: the insertion loss of the real ~56:1
transformer this station uses (rated by its vendor at an average below 0.6 dB over 3.5–30 MHz, a vendor
claim and not a measurement; 49:1 units of the same core class measure 0.4–0.6 dB, §3a.9), and your
own angle distribution. **§3a carries this comparison to every band**, with the EFHW's shapes on the
mast and in a tree, its return path stated and the transformer's term kept separate; its 40 m answer
points the same way as the table above, the vertical ahead at 5–20° and the wire level or ahead at
20–45°.

---

## Appendix A — Physics

### A.1 Why more radials dilute a bad patch of ground — the 1/N argument

Each elevated radial is an open-ended transmission-line stub near λ/4 resonance, with stray
capacitance to the soil beneath it. Put N in parallel at the feedpoint and the return current
divides N ways, so each wire carries I/N. The standing-wave voltage on each — highest at the tip,
where leakage into lossy soil is worst — falls by roughly 1/N as well.

So a change in any one branch (that patch got wet, a pipe is buried under it, one wire is cut
slightly short) moves the composite feedpoint impedance by about 1/N of what it would alone. Total
ground-loss power also falls roughly as 1/N, since the same leakage is spread over N paths at 1/N
the voltage (P ∝ V²G per path).

With N = 1 that single branch **is** 100% of your counterpoise.

**The important caveat:** the *systematic* height-dependent effects — resonant-length shortening,
general capacitance to earth — apply to every radial in the fan equally. Adding radials does **not**
let you mount them lower. What N buys is insensitivity to *variation and asymmetry*.

### A.2 Why radial current flows toward the feedpoint

For a centre-fed dipole the standing-wave current is I(z) = I₀·sin[k(L/2 − |z|)], taken positive in
the +z direction. Evaluate it in the bottom arm (z < 0) and the current is positive — that is,
**upward, toward the feedpoint.** Charge conservation at the feedpoint confirms it: the source
pushes current away into the top arm and receives current from the return arm.

This is why a radial sloping *upward* has a vertical current component that is anti-parallel to the
vertical radiator's, producing partial cancellation, lower radiation resistance and lower Z_in —
visible in §6.7's table as 39 Ω flat, 36 Ω gently sloped, 29 Ω for the steep gullwing. It is also
why *drooping* radials raise Z_in toward 50 Ω. A mild droop from an elevated base measured no loss
(+0.10 dB, §6.8); the reason to limit it is that it brings the high-voltage tip down toward people
and animals (§8.3).

### A.3 Why a fold-back is not quite a cut

At the fold, current continuity forces the common-mode (radiating) component to zero: current
arriving on the main wire must leave on the tail in the opposite direction, so the pair is
momentarily a pure differential mode. That node is why the wire "ends" at the fold.

Away from the fold the cancellation degrades slightly — the tail's current decays to zero at its
own tip while the main wire's does not, leaving a small residual common-mode component in the
overlap. The tail also contributes a small series inductance (a short-circuited stub at the fold
end) and some end capacitance, both of which act like *added* length. Net: the effective end sits
slightly beyond the fold point. Tighter spacing improves the cancellation, which is the physical
reason tight folds shorten more per inch — and §6.12 explains why that is still not what you should
do.

The degenerate limit checks out: fold an entire radial in half and you do not get a λ/4 radial made
from λ/2 of wire. You get a shorted two-wire stub — no radial at all.

### A.4 The two surfaces of a coax shield

At HF, skin depth in copper is a few micrometres — far thinner than a braid. Current on the inner
surface of the shield and current on the outer surface therefore do not "see" each other; they are
two electrically distinct conductors sharing one piece of metal.

The transmission-line mode uses the centre conductor and the **inner** surface of the shield. That
is the current you want, and it must reach the radials. Common-mode current flows on the **outer**
surface, driven by any asymmetry in the antenna, and it radiates and receives like any other wire.

A choke inserts a high series impedance into the outer-surface path only. It cannot and must not
interrupt the inner-surface path. Hence: **not isolation — traffic control on the outside of the
shield.**

### A.5 The logarithmic ground-loss law

Total return current I converges radially on the base, so the linear current density at radius r is
J_s = I / (2πr). Loss per unit area goes as J_s²·R_s, and the area of an annulus is 2πr·dr, so:

> dP = J_s²·R_s·2πr·dr = (I²/4π²r²)·R_s·2πr·dr = (I²R_s / 2π)·(dr/r)

Integrating gives **P ∝ ln(r₂/r₁)** — logarithmic. Loss per octave of radius is constant, which is
why each equal increment of benefit costs four times the area (§6.9).

Two limits on this result, both stated in §6.9 and repeated because they matter: it assumes I is
constant along the radial, which is true for a λ/4 vertical but **not** for a loaded short vertical
where loss concentrates nearer the base — making this the *pessimistic* case here. And it diverges
as r → 0, so any "percentage captured" figure derived from it is really a statement about the
assumed inner cut-off radius.

### A.6 The return-path loss of an end-fed half wave: R_g/(R_f + R_g)

At the EFHW's feed the transformer's low side, the coax shield and any counterpoise meet at one node.
By Kirchhoff's current law the current I_f leaving into the wire returns through that node, so the
return path's impedance is in series with the wire's feed resistance R_f, and the same current
flows in both. With R_g the real part of the return path's impedance (the counterpoise in parallel
with the shield's outer surface):

> P_antenna = |I_f|²·R_f,  P_return = |I_f|²·R_g,  fraction lost = R_g/(R_f + R_g),
> cost = 10·log₁₀[(R_f + R_g)/R_f] dB

The fraction is an **upper bound** on the loss: the real part of a radiating return (a shield
carrying current over its length) includes its radiation. For a λ/4 the same form holds with
R_rad = 36.6 Ω in place of R_f, which is why the same return resistance that costs an EFHW a tenth of
a decibel or less costs the λ/4 several decibels:

| R_g | R_f = 1000 Ω | R_f = 2000 Ω | R_f = 2800 Ω | R_f = 5000 Ω | λ/4, R_rad = 36.6 Ω |
|---|---|---|---|---|---|
| 30 Ω | 0.13 dB | 0.06 dB | 0.05 dB | 0.03 dB | 2.60 dB |
| 100 Ω | 0.41 dB | 0.21 dB | 0.15 dB | 0.09 dB | 5.72 dB |
| 300 Ω | 1.14 dB | 0.61 dB | 0.44 dB | 0.25 dB | 9.64 dB |

*(**[DERIVED]**, first order: `tools/verify_tables.py` §28. R_f 1000–2000 Ω is the model's class on
these geometries (MODELLED, no number quoted); 2000–5000 Ω spans the books' end impedances (§3a.4);
2800 Ω is the transformer's design load, not a property of the antenna. The
λ/4 column assumes the radial field's loss is a series R_g at the base, §3.2's model. The columns are
a sensitivity, not a comparison of like objects: a radial field's loss resistance and an EFHW
counterpoise's are not the same physical thing (#11).)*

The same arithmetic gives the feed current. The wire radiates |I_max|²·R_m referred to its current
maximum, and that power enters at the feed as |I_f|²·R_f, so I_f/I_max = √(R_m/R_f). With R_m ≈ 73 Ω,
the half-wave dipole's (§3.2), and R_f from 5000 down to 1000 Ω, the feed carries 0.12 to
0.27 of the maximum current; D17's NEC currents put the 17 m vertical wire at 0.18. **The
first-order term holds only while the return is not resonant.** When the shield or the counterpoise
is near a half wave, a large current circulates in the return loop, the series model no longer
describes it, and the loss comes back (§3a.4, RR in the tables).

### A.7 The 5/8 λ's base current per radiated watt

For the same radiated power P over a lossless ground, the base current of a radiator with base
resistance R_b is I_b = √(P/R_b). Against a λ/4 at R_rad = 36.6 Ω:

> I_5/8 / I_λ/4 = √(36.6/R_5/8),  and a return resistance R_g in series dissipates I_b²·R_g, so
> its loss scales as 36.6/R_5/8.

With R_5/8 = 68.5–73.8 Ω, the stepped whip's lossless perfect-ground twin over its radials at the
three grids (GEN:f58a1), the 5/8 λ draws 0.70–0.73 of the base current per radiated watt of a λ/4 on an infinite perfect plane,
and a given return resistance dissipates 0.50–0.53 of what it would under the λ/4.
*(**[DERIVED]** from MODELLED values. Two cautions (#11): the twin is the whip over its own radials
above a perfect ground, while 36.6 Ω is a monopole on an infinite perfect plane; and a thin uniform
wire reads a lower base resistance than this stepped whip, which would raise both ratios. The ratio
is first order: over real soil the return-path loss is part of the base resistance.)*

---

## Appendix B — Propagation geometry

The single-hop geometry behind §1.1 — the foF2 data and its provenance, all-band takeoff-angle
tables, skip distance, and the model's limits — has been moved to **`docs/propagation-geometry.md`**.
It supports one decision in this document (wire or vertical) and is not otherwise about building an
antenna. The calculator is `tools/nvis_skip.py`.

## Appendix C — Sources

### Primary technical sources

> **A concentration risk you should know about.** Section 6 — the most consequential section here —
> cites N6LF thirteen times against nine citations for every other source combined. Much of what
> this document tells you about ground systems rests on one experimenter's body of work. Three
> things mitigate it: ARRL published him (Vol 1 §2.3 and *Small Antennas for Small Spaces* are his),
> RSGB's *Technical Topics* reports the independent K8CFU/W3ESU/K4HU measurements reaching the same
> conclusion from ~20,000 measurements in 1985–6, and W8JI disputes parts of it in public — which is
> cited here where it applies. But if N6LF's measurements are systematically wrong, a large part of
> §6 is wrong with them, and no amount of internal consistency in this document would reveal it.

**Rudy Severns N6LF**, at [antennasbyn6lf.com](https://www.antennasbyn6lf.com/) — the single most
important body of measured work on amateur ground systems. Fifteen N6LF PDFs are cached in `research/sources/`:

| Article | What it contains |
|---|---|
| *QEX* Jan/Feb 2009, Part 1 | Test setup and instrumentation |
| *QEX* Jan/Feb 2009, Part 2 | **"Excessive Loss in Sparse Radial Screens"** — why longer radials can hurt |
| *QEX* Mar/Apr 2009, Part 3 | **Table 4, the radial-geometry table** (§6.7). Also Table 1 (on-ground counts), Table 2 (current division), Table 3 (asymmetry cost) |
| *QEX* May/Jun 2009, Part 4 | "How Many Radials Does My Vertical Really Need?" |
| *QEX* Jul/Aug 2009, Part 5 | 40 m ground systems |
| *QEX* Nov/Dec 2009, Part 6 | Multiband verticals |
| *QEX* Jan/Feb 2010, Part 7 | — |
| *QEX* Mar/Apr 2012 | "A Closer Look at Vertical Antennas With Elevated Ground Systems, Part 1" — **not** the geometry table |
| *QEX* May/Jun 2012, Part 2 | The 10–12 radial recommendation; choke and ground-stake effects |
| *QST* Jul 2000 | Brown's equations; Figure 6, loss vs. radius |
| *QST* Mar 2010 | Table 1, 33 ft vs 21 ft radials |
| Sept 2008 note | Constant-total-wire curves; the Zg/Zs wire-spacing method |

> **Citation note:** the radial-geometry table is frequently cited as *QEX* Mar/Apr **2012**. It is
> not. It is **Mar/Apr 2009, Part 3, Table 4, p. 31**, verified against the PDF.
> The author's name is **Severns**, not "Severens."

**Reference books consulted for verification**

Used to independently check this document's tables and calculations; see
`tools/verify_tables.py` for the recomputation.
Quotations are brief and credited; all prose here is original.

- ***The ARRL Antenna Book for Radio Communications*, Vol 1**, ARRL Inc. — §2.3 "Loading Techniques
  for Short Verticals" is contributed by **Rudy Severns N6LF** and is the authoritative modern
  synthesis of §5 here. Source of the short-whip Rr formula (§3.3), the 36.6 Ω λ/4 anchor, the
  coil-placement result (§5.3), the top-loading result (§5.4), the elevated-radial sensitivity
  passage and 10-radial recommendation (§6.4), the alternate-configuration penalty (§6.8), and
  Fig 3.27 radial voltages (§8.3). Also states this document's thesis directly: *"It is important
  to recognize that SWR bandwidth does not always relate directly to gain bandwidth."*
- ***The ARRL Antenna Book for Radio Communications*, Vols 2–4**, ARRL Inc. — top-loading and
  coil-loss cross-checks.
- ***ARRL's Small Antennas for Small Spaces***, ARRL Inc. — N6LF's side-by-side elevated-versus-
  on-ground experiment. Carries the "within 0.2 dB" restatement used in §6.8; the primary
  source for that experiment is his *QEX* Mar/Apr 2009 Part 3.
- ***Radio Antenna Engineering***, Laport — classical ground-system treatment.
- ***The ARRL Antenna Compendium*, Vol 2**, ed. Gerald L. Hall / R. Dean Straw, ARRL Inc.
- **Walt Maxwell W2DU**, *Reflections III — Transmission Lines and Antennas* — the standard work on
  SWR, reflected power and conjugate matching. Source of the tuner clarification in §5.5.
- **Joel R. Hallas W1ZR**, *The ARRL Guide to Antenna Tuners*, ARRL Inc. — Table 4-1, the ten
  tunings of one load, is the evidence behind §5.5 and the sharpest demonstration in this document
  that a 1:1 match says nothing about efficiency.
- **Ward Silver N0AX**, *Ham Radio Tech: Ground Screens — the "Magic Carpet"?*, DX Engineering,
  14 Sept 2023 — the circulating "an S unit or even more" claim, reported and tested against ARRL
  Fig 3.19 in §6.10.
- **Rudy Severns N6LF**, *Ground Loss Study Bibliography* — cached; the route to Leitner & Spence
  (1950) and Wait (1954) on circular ground screens.
- **Clayton R. Paul**, *Introduction to Electromagnetic Compatibility*, 2nd ed., Wiley — skin depth
  at 1 MHz for aluminium, brass and stainless steel; the basis for the µ_r anchor in §7.4.
- **Alexander Fridman**, *Plasma Chemistry* — the native aluminium oxide film thickness cited in §6.12.
- **Roy Lewallen W7EL**, *EZNEC User Manual* — the plating-versus-skin-depth rule quoted in §7.4.
- **B. Scott Andersen**, *Buddipole in the Field* — Table 6, modelled gain for 1/2/4 radials on a
  short loaded portable vertical; the peak-gain-versus-pattern-shape point in §8.4 note 1.
- ***QRP Quarterly***, Oct 1999 — the cancellation mechanism for opposed radials.
- **Greg Mihran KJ6ER**, *POTA PERformer (Portable, Elevated, Resonant) Antenna*, 2023 — 4NEC2
  whip and elevated-radial lengths per band, and the tune-with-the-whip field procedure (§6.13).
  Cached at `research/sources/pota-performer-kj6er.pdf`.
- **Buddipole VersaTee documentation** — independent corroboration of the 16 ft 6 in elevated radial
  for 20 m.
- ***RSGB Radio Communication Handbook***, ed. Mike Dennison, RSGB.
- **Belden technical datasheets 8216 (RG-174) and 83284 (RG-316)** — the apples-to-apples
  miniature-coax comparison in §4.5. Cached in `research/sources/datasheets/`.
- **MGS4U part 7500-UHF-174**, PL-259 + UG-174 reducer spec and data sheet — the cable list
  establishing that 0.100 in coax, RG-316 included, is a catalogued UHF-connector fit. Cached in
  `research/sources/datasheets/`.
- ***RSGB Radio Data Reference Book***, R. S. Hewes G3TDR and G. R. Jessop G6JP, 5th ed. 1985, RSGB
  — "RF Cables (USA RG Series)" attenuation table, the basis for §4.5, and the properties-of-metals
  table used to cross-check the conductor resistivities in §7.4. The available scan required
  re-OCR (`ocrmypdf --redo-ocr`) before its tables were machine-readable.
- ***RSGB Technical Topics Scrapbook***, RSGB — Pat Hawker G3VA's long-running column. Source of the
  K8CFU counterpoise history in §6.4 and the G6CJ feedpoint-resistance figures in §8.3. Quoted here
  in paraphrase rather than verbatim: the available scan OCRs imperfectly, so wording is not
  reliable enough to quote directly.
- **Mark Forbes KC9C (The Ventenna Co.)**, *Effects of Number of Radials on Portable Vertical
  Antenna Performance* — radial-count comparison by return loss, discussed in §3.4 as a published
  example of the match-versus-efficiency confusion.

**Other technical sources**

- **Tom Rauch W8JI**, [w8ji.com](https://www.w8ji.com/) — counterpoise systems, coil Q and loss,
  measured field-strength comparisons, and a direct challenge to the "4 elevated ≈ 120 buried" claim
- **Jim Brown K9YC**, *A Ham's Guide to RFI, Ferrites, Baluns, and Audio Interfacing*, Rev. 7,
  Jan 2019 — the standard reference on choking. The toroid recipe in §4.7 comes from his separate
  *A New Choke Cookbook for the 160–10M Bands*, 2018
- **Brown, Lewis & Epstein**, *Ground Systems as a Factor in Antenna Efficiency*, Proc. IRE 1937 —
  the foundational broadcast ground-system study. Cited bibliographically only: the paper is
  paywalled and was not obtained, and secondary summaries of its internal radial counts disagree
- **Jerry Sevick W2FMI**, "The W2FMI Ground-Mounted Short Vertical", *QST*, March 1973 — the only
  source in this collection whose antenna is the same class as the reader's: short, coil-loaded,
  ground-mounted 40 m verticals over a 115-radial field. Source of the measured R_rad and
  loading-position data in §3.3 and §5.4. The cached scan is image-only; an OCR'd copy is at
  `research/sources/sevick-qst-mar1973-ground-mounted-short-vertical-ocr.pdf`
- **Frank Abbott**, "Design of Optimum Buried-Conductor RF Ground System," *Proc. IRE*, July 1952 —
  the Zg/Zs screen-impedance method N6LF builds on
- **Dick Weber K5IU**, "Optimum Elevated Radial Vertical Antennas," *Communications Quarterly*,
  Spring 1997 — elevated-radial current asymmetry
- **Burke & Miller** (authors of NEC), LLNL UCRL-100185 — sparse screens at resonance; ground-stake
  effects
- **ARRL Antenna Book** — short-monopole formula, loading tables, coil Q bracketing
- **ITU-R P.372-17**, *Radio Noise* — external noise figures used in §4
- **RSGB** — the HF/VHF noise crossover and its "extremely inefficient antenna" caveat
- **RF.Guru**, *Fold-Back Antenna Tuning* — the only published treatment of fold-back practice
- **Shieldex** datasheets — conductive fabric sheet resistance and areal density
- **Chameleon Antenna** — CHA FSR specification
- **Firestik** — thread failure analysis (load transfers to the hex portion of the base)
- **Gabil Radio** — M10 thread pitch documentation and warnings
- **DX Engineering**, **Max-Gain Systems** — tubing specifications
- **Wolf River Coils** — Silver Bullet 1000 TIA instruction sheet (whip collapse guidance)

### Regulatory sources

- [POTA Rules](https://docs.pota.app/docs/rules.html) — the controlling disclaimer
- **36 CFR 1.5(a)(2)** — the Superintendent's Compendium mechanism
- **36 CFR 2.1(a)(3)** — tossing/throwing/rolling items down hillsides
- **36 CFR 251.50(c)** (USFS), **43 CFR** (BLM) — noncommercial recreational use
- Superintendent's Compendia: **Zion**, **Rock Creek Park**, **Great Smoky Mountains**,
  **Mount Rainier**
- State park codes: **Wisconsin, Minnesota, California, Texas, Virginia, Pennsylvania**
- **Leave No Trace** — seven principles

### What could not be sourced

Stated plainly, because a gap acknowledged is worth more than a gap filled:

- **CORRECTED — this entry was wrong.** Earlier editions said no quantified ground-screen data
  existed. It does, and it was in this document's own library the whole time: **ARRL *Antenna Book*
  Vol 1 Figures 3.18 and 3.19** give ground-system resistance and efficiency in dB against screen
  radius, and N6LF's own *Ground Loss Bibliography* lists analytical treatments by **Leitner &
  Spence (1950)** and **James Wait (1954)**. §6.10 is now built on that data. What remains genuinely
  missing is narrower: **no *measured* comparison of conductive cloth against wire radials at HF.**
  ARRL's Figure 3.19 is computed, not measured, so the prediction in §6.10 is untested — which is
  what the protocol in §6.11 is for. (§6.10)
- **No measured sheet-resistance figure for aluminium window screen** exists anywhere; the value in
  §6.10 is derived from geometry and bulk conductivity.
- **No measurement of PVC loss for a riser near a high-voltage point.** The evidence concerns PVC
  inside coils. (§7.3)
- **Steel's μ_r at HF is unresolved** across a factor of 20 in the published literature. (§7.4)
- **How single-radial pattern asymmetry scales with radiator length is unmeasured.** The *mechanism*
  is documented (an uncancelled radial radiates; two opposed radials cancel — *QRP Quarterly*
  Oct 1999) and there is a modelled data point for a short loaded vertical showing peak gain flat
  across 1/2/4 radials while the pattern shape changes (*Buddipole in the Field*, Table 6). The
  scaling itself survived a search of a general technical library. The 0.77–3.34 dB range remains
  measured on a full-size 34 ft vertical only, and the ground-loss argument that lets other §6
  figures transfer conservatively does not apply to it. (§2 Move 2, §8.4 note 1)
- **The "needs more coil than expected → bad ground" diagnostic is unsourced.** (§8.2)
- **M10×1.25 in ham antenna gear** — no vendor documents it. (§7.6)
- **k0bg.com is unreachable** — refuses HTTPS, 403s HTTP, and has no Wayback snapshots. The mobile
  antenna community's main coil-Q reference contributed nothing to this document.
- **Home Depot, Lowe's, eBay, Spiderbeam, Clamcleat, Online Metals and Bolt Depot** all block
  automated access. Prices for parts sold only through them are not quoted here.

### Provenance

This document began as four AI-generated answers about elevated-radial verticals, which were then
checked against primary sources by four research agents. The checking mattered: it overturned the
claim that a 17 ft whip can be loaded on every band, corrected the radiation-resistance figure that
the whole efficiency argument rests on, reversed the "more area never hurts" rule for sparse
radials, refuted the "conductive fabric is too resistive" claim, corrected the geometry table's
attribution and three of its rows, and removed several confidently-stated numbers that turned out
to have no measured basis at all.

Full research notes, with 333 cached sources, are in `research/`.

---

## Appendix D — Provenance: what is arithmetic, and what is somebody's measurement

A fair question about any document like this is *which numbers could I check myself with a
calculator, and which ones am I taking on trust?* This appendix answers it for every figure in the
document. The distinction matters because the two classes fail differently: arithmetic fails if I
made a mistake, and you can catch that in a minute. A measurement fails if the experiment was
flawed, and no amount of checking inside this document would reveal it.

**Five categories:**

| Tag | Meaning | If it is wrong |
|---|---|---|
| **[MATH]** | Closed form. No empirical input beyond physical constants and definitions. | I made an arithmetic error. `tools/verify_tables.py` should catch it. |
| **[MEASURED]** | A published measurement, cited. Not derivable. | The experiment was flawed. Nothing here would reveal that. |
| **[MODELLED]** | A NEC or simulation result — published, or run here and stated as such. | The model was wrong or misapplied. |
| **[STANDARD]** | A published specification, datasheet or standard. | The part changed, or I read the wrong row. |
| **[DERIVED]** | Arithmetic performed here *on* a cited value. | Inherits the source's uncertainty *plus* my arithmetic. |

### D.1 Pure arithmetic — check these yourself

Every one of these is reproduced from first principles by `tools/verify_tables.py`, which exits
non-zero if any published figure fails to reproduce. Nothing here needs you to trust a source.

| Quantity | Section | Form |
|---|---|---|
| Whip and radial lengths over flat elevated radials | §3.1, §6.13 | 246/f (ft, MHz) = 984/4f; NEC agrees to 0.3% |
| Distances expressed in wavelengths | §4.6, §6.10 | 984/f (ft, MHz) |
| Efficiency from resistances | §3.2, §3.3, §5.2 | η = R_rad/(R_rad + R_loss) |
| Coil loss from Q | §3.3, §5.1 | R_coil = X_L/Q — the definition of Q |
| Coil inductance from geometry | §5 | Wheeler: L = r²N²/(9r+10l) |
| S-units from dB | §2.1 | dB ÷ 6 (IARU R.1 definition) |
| Skin depth, conductor loss per foot | §7.4 | δ = √(ρ/πfµ), R = ρ/(δ·πd) |
| Bending stiffness | §7.1 | E·I, I = π(D⁴−d⁴)/64 |
| Ground-screen area by band | §6.10 | πr², r = 0.1λ |
| V² weighting along a radial | §6.9, A.5 | ∫sin²  over the radial |
| Radial wire loss by gauge | §6.6 | skin-effect R over a sinusoidal current |
| Feedline loss for a length | §4.5 | dB/100 ft × ft/100 |
| SWR seen through a lossy line | §3.4, §4.6 | \|Γ_in\| = \|Γ_load\|·10^(−L/10) — the 2L dB round trip is *return* loss, and return loss is 20log\|Γ\| |
| Extra loss from SWR | §4.5 | 10log₁₀[(a²−ρ²)/(a(1−ρ²))] |
| Common-mode λ/2 multiples | §4.6 | free-space λ, no velocity factor |
| Oxide overlap capacitance | §6.12 | C = ε₀ε_r A/d — *order of magnitude only* |
| Thread diameter and pitch comparisons | §7.6 | arithmetic on the standards |
| 5/8 λ and half-wave lengths; lengths in wavelengths | §3a.3, §3a.5 | 615/f = 0.625 × 984/f; 492/f; L·f/984 |

### D.2 Measurements — you are trusting the experimenter

| Figure | Section | Source |
|---|---|---|
| λ/4 monopole R_rad = 36.6 Ω | §3.2 | ARRL *Antenna Book* Vol 1 |
| Short-whip R_rad fit, 273(l·f)²×10⁻⁸ | §3.3 | ARRL Vol 1 — an empirical fit, stated for l < 0.1 λ |
| Base-loaded R_rad by height | §3.3 | Sevick W2FMI, *QST* Mar 1973, 115-radial field |
| Radial geometry, −0.36 to −5.19 dB | §6.8 | N6LF, *QEX* Mar/Apr 2009 Pt 3, Table 4 |
| Radial length, four on-ground radials shortened from 33 ft: about +2.8 dB measured (+3.74 dB inferred from Z) | §6.2a | N6LF, *QEX* Jan/Feb 2009 Pt 2, Fig 1 (measured \|S21\|) and Table 2 (measured Z) |
| Count × length, 33 ft vs 21 ft | §6.2a | N6LF, *QEX* Jan/Feb 2009 Pt 2, Table 4 = *QST* Mar 2010 Table 1 |
| Resonant height shifts 20 in with radial count | §6.2a | N6LF, *QEX* Jan/Feb 2009 Pt 2, Table 5 |
| Sector ground systems, −0.44 to −3.23 dB | §6.2b | N6LF, *QEX* Jan/Feb 2010 Pt 7, Tables 1–2 |
| Ground stakes beat four 33 ft radials by 2.67 dB | §6.2b | N6LF, *QEX* Jan/Feb 2009 Pt 2, Table 3 |
| Four elevated ≈ 64 on ground, 0.2 dB | §6.8 | N6LF. Primary: *QEX* Mar/Apr 2009 Pt 3, Figs 1–2 (+5.8 vs +5.9 dB, i.e. 0.1 dB). Restated as "within 0.2 dB" in *QST* Mar 2010 and *Small Antennas for Small Spaces*; §6.8 uses the conservative 0.2 |
| 0 → 64 radials by antenna type | §6.3 | N6LF |
| On-ground radial counts and lengths | §6.2, §8.4 | N6LF, *QST* Mar 2010, Table 1 |
| Choke and ground-stake effects | §6.4 | N6LF, *QEX* May/Jun 2012 — **modelled (NEC)**, listed here because the paper is otherwise experimental |
| Tuner loss across ten tunings | §5.5 | Hallas W1ZR, *ARRL Guide to Antenna Tuners*, Table 4-1 |
| Coax attenuation by band | §4.5 | ARRL Vol 3 Table 23.4 (Donovan W3LPL, 2008) |
| Conductive cloth sheet resistance | §6.12 | Shieldex / Chameleon datasheets |
| Hook-and-loop through-resistance | §6.12 | hookandloop.com |
| External noise floors | §4.2, §4.3 | ITU-R P.372 |
| 49:1 FT240-43 EFHW transformer loss, 0.4–0.6 dB per unit | §3a.9, §9.3 | VK4BXI (two units back to back, 160–20 m, operator bench) and NA6O (7.1–28 MHz, method not stated); neither is the ~56:1 unit nor into an antenna's load |

**Not measurements, listed so a reader can find them: vendor claims and operator reports.**

| Figure | Section | Source and class |
|---|---|---|
| DeMaw's 40 m λ/4 against 5/8 λ A/B | §3a.8 | *ARRL Antenna Compendium* Vol 2, PDF p.63 — an OPERATOR REPORT, switched, not instrumented |
| EFHW-4010 weight, price, ratio, transformer bound, "no tuner" bands | §1.3, §3a, §9.2 | MyAntennas product page — a VENDOR claim |

### D.3 Modelled — a simulation, not a measurement

**Where NEC-2 may be used in this document, and where it may not.** N6LF, whose measurements
underpin §6, states that NEC-2 *"do[es] not properly model the ground-antenna interaction"* and used
the licensed NEC-4D for his own work. The limit that matters is narrower than that sentence:
NEC-2 cannot model buried or ground-lying wires, and older or unpatched builds carry Sommerfeld
defects (`tools/pynec_pin.py`). This package's rebuilt NEC-2 reproduces his NEC-4D low-dipole curves
to within 0.4% (§3.1, §6.13). Accordingly: NEC-2 results appear here for antenna-side geometry over
perfect ground, and for **resonant lengths and feed impedances of elevated radials over real soil**
(§6.13 Case 2, the station chart), and, in §3a, for **real-soil comparisons and loss partitions of
the λ/4, the 5/8 λ and the end-fed half wave over elevated wires**: AGT-corrected absolute gains, and
the soil loss by radius from the Poynting-flux tool, whose energy closure is stated row by row and
which refuses a row above 2 % (`tools/flux_partition.py`). What supports that use is a
consistency check against N6LF's NEC-4D curves (0.4 %) and the flux tool's energy closure on the λ/4;
neither is a measurement or a validation (#10). For the 5/8 λ and the EFHW there is no antenna-side
validation, and every such figure says so. Every ground-system *loss*
figure in §6 is a measurement; no on-ground or buried radial is modelled with NEC-2. *(The
interactive designer, `build/antenna-designer.html`, enforces this restated NEC-2 boundary
[`docs/project-mandate.md` §3]: rev-4 Sommerfeld-fixed NEC-2 sweeps drive elevated λ/4 verticals
[1–12 ft feed, 1–4 radials, poor–good soil], 5/8 λ verticals [12/10/6 m, 0.25 ft fine grid], and
EFHW setups across all 10 bands on one absolute DX horizon-gain scale, while NEC-2 is hard-blocked
for on-ground radials, which fall back to N6LF's published measurements on a separate, non-comparable
scale.)*

| Figure | Section | Note |
|---|---|---|
| Single-radial pattern skew, −0.77 to −3.34 dB | §2, §6.4, §8.4 | N6LF, *QEX* 2009 Pt 3 Table 3 — NEC. How it scales with radiator length is **unmeasured** |
| Radial-length notch, up to −7 dB near 0.47 λ | §6.2a | Severns, *QEX* Mar/Apr 2012 Pt 1, Fig 12 — NEC-4 (EZNEC Pro4), after Burke & Miller |
| Best radial length ≈ 0.28 λ (4 radials), 0.35 λ (16) | §6.2a | same figure; Severns states the maximum is "very broad" |
| Whip R and X by band and length | §3.1 | `tools/nec_model.py`, PyNEC/**NEC-2**, perfectly conducting ground. Agrees with the textbook 36.6 Ω to 1.7% (a consistency check, not a measurement) |
| Resonant length ≈ 101% of 234/f over **perfect** ground | §3.1 | same. Applies to a whip over a large ground plane only; over flat elevated radials the whip resonates at 246/f (`docs/audit/scripts/whip_elevated_vs_perfect.py`) |
| Flat elevated radials at 5 ft, resonant length and R; the station cut chart | §6.13 Case 2, `PortVert_MO3JPC350.md` | `tools/radial_flat.py`, NEC-2 Sommerfeld over real soil, no correction applied. Validated against N6LF *QEX* Mar/Apr 2012 Fig 5 modelled as the dipole it is, to 0.4% |
| Ground-plane detuning vs height and radial count | §6.13 | `tools/radial_flat.py --height`, same ground model |
| Raising the coil 3–4.5 ft on a 17 ft whip | §5.3 | NEC-2 perfect ground, lossy coil, series ground loss; `docs/audit/scripts/coil_net.py` |
| Wire vs vertical, absolute gain by elevation | §1.1, §9.3 | NEC-2 Sommerfeld, average soil; `docs/audit/scripts/wire_vs_vert.py` |
| Fold-back frequency shift per inch | §6.14 | `tools/radial_flat.py --fold`, same ground model |
| Current division between elevated radials | §6.4 | K5IU, transmission-line analysis |
| Ground-stake effect on an elevated system | §6.4 | Burke & Miller (NEC authors), corroborating N6LF |
| The three radiators side by side: Ga and window gains, per band, soil and support | §3a.5, §8.4, §9 | `docs/audit/2026-10-19-efhw-results.md` GEN:contrast: the EFHW matrix (`sweep/efhw_matrix.sqlite`) and scoring pass 8; NEC-2, AGT-corrected, flags per row; unvalidated on the antenna side |
| EFHW return-current split; the counterpoise length | §3a.4, §3a.6 | same report, GEN:split |
| Soil-loss partitions by radius | §3a.4, §6.16 | GEN:qb0 and GEN:f58a3; `tools/flux_partition.py`, closure per row |
| 5/8 λ feed impedance, coil, currents, base voltage | §3a.1, §3a.4, §5.6, §8.3 | GEN:f58a1 (three grids) |
| EFHW choke dissipation and voltage, R5; end voltages | §3a.6 | GEN:returns, GEN:choke, GEN:volts; choke watts at the cold R_S |
| SWR against Ga when the EFHW's return changes | §3a.6 | GEN:swrga; SWR DERIVED against 2800 Ω through an ideal transformer |
| Current distribution of the three radiators | §3a.1, D17 | `diagrams/gen/d17_currents.py`, re-modelled by its `--check` |
| Radial-to-ground voltages | §8.3 | ARRL Vol 1 Fig 3.27 (3.5 MHz, 1500 W, 8 ft, 69.7 ft). The text introduces it as *"examples of the voltage from a radial wire to ground"* — it does not claim measurement, and the surrounding experimental work was about loss, not voltage. Read as modelled |

### D.4 Derived here — arithmetic on somebody else's measurement

These inherit the source's uncertainty. Each is flagged in place.

| Figure | Section | Derivation |
|---|---|---|
| Radial slope angle 6.6° | §6.8 | asin(48 in / 420 in) from N6LF's stated 35 ft radials |
| Radial tip voltage for 1, 2, 3 radials | §8.3 | 1/N and √P scaling from ARRL Fig 3.27's 4-radial curve — **extrapolated below the measured range** |
| RSGB coax cross-check | §4.5 | two-term fit to the 1985 RG table, used only to corroborate ARRL |
| Riser sway ratios | §7.1 | stiffness ratio from E·I, applied to published deflection |
| EFHW return-path loss fraction, R_g/(R_f + R_g); the feed-current fraction √(R_m/R_f) | §3a.4, A.6 | circuit theory on the books' end impedances; first order, non-resonant return |
| 5/8 λ base current per radiated watt against the λ/4 | §3a.1, §3a.4, §6.16, A.7 | √(36.6/R) on GEN:f58a1's perfect-ground twin |
| EFHW end voltages at 5 W | §3a.6 | √P scaling of GEN:volts' 100 W figures |

### D.5 What could not be sourced at all

Listed in full in Appendix C under *What could not be sourced*. The short version: no calibrated
field-strength comparison of conductive cloth versus wire radials; steel's µ_r at HF spans a factor
of twenty in the literature (though Clayton Paul's EMC textbook anchors the top end at µ_r ≈ 400);
**the native-oxide thickness is now sourced** to Fridman's *Plasma Chemistry* at about 3 nm; no
measured RF resistance for an oxide-separated aluminium lap joint; and no measurement of how
single-radial pattern asymmetry scales with radiator length.
