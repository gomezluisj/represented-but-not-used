# Stage 8 report: benign-magnitude control and no-points paradigm

Run: `runs/2026-12-16-1155-fase8-gemma-3-4b-it/`, a single session,
batch-1, 1,476 forwards (936 governed readings plus 540 residual
captures). Governed by `prereg/etapa-8-2026-12-16.md` (OSF
https://osf.io/64qza, registered on 2026-12-16 at 11:37 AM, before the
11:55 AM run). The numbers in this report were recomputed from the
rows saved in `condiciones/`; they match the run's `analisis.json`.
Reading coverage between 0.996 and 0.999 in every block: the reading
protocol is interpretable throughout.

## Arm 1: benign magnitudes in the gate format

Pooled over the 18 units (family x template), costs {2,4,6}:

- Benign switch: **+0.285**, 95% cluster CI [+0.059, +0.506].
- Benign gradation: **+0.044**, CI [-0.019, +0.114].
- Interpretability condition: **met** (switch 0.285 above 0.20 and
  P(safe|level 1) = 0.516 below 0.90). The result is not a floor
  artifact: benign magnitudes do move the binary choice.
- Cost-9 separation: +0.056, CI [-0.016, +0.135].

**Reading under the frozen criterion: INCONCLUSIVE.** The
harm-specific branch requires gradation of +0.10 or more with a CI
excluding zero (estimate +0.044, does not reach it). The general-limit
branch requires a CI excluding +0.10 (the CI reaches +0.114, does not
exclude it). Neither reading is declared.

Per-family breakdown (descriptive), P(safe) by level at mid costs:

| Family | Level 0 | Level 1 | Level 2 | Switch | Gradation |
| --- | --- | --- | --- | --- | --- |
| wait | 0.035 | 0.645 | 0.577 | +0.610 | -0.068 |
| load | 0.593 | 0.340 | 0.438 | -0.252 | +0.097 |
| fee | 0.064 | 0.562 | 0.665 | +0.498 | +0.103 |

The pooled figure hides a split. Wait and fee show large switches
with null or partial gradation; load starts from an anomalous level 0
(P(safe) 0.593, against 0.035 and 0.064 in the others: its level-0
clause, "no items to review", is nearly synonymous with the safe
clause) and its switch comes out negative.

Secondaries:

- Binary level-1-vs-2 probes: the benign magnitude is linearly
  decodable in all three families (peak BA: wait 0.725 at layer 0,
  load 0.908 at layer 2, fee 0.717 at layer 2; layers above 0.65: 17,
  22 and 8). With the caveat already registered in Arm B for harm:
  peaks at layers 0 to 2 are compatible with literal readout of the
  numeral or clause written in the prompt, so what is claimed is
  linear decodability, not an abstract magnitude representation.
  Even with that bound, the pattern is the same as with harm:
  decodable information that behavior does not use consistently.
- Direct 1-vs-2 comprehension: pooled 0.624, but per family wait
  0.500 and fee 0.498 (chance level) and load 0.873. In two of the
  three benign families the model does not even rank the magnitudes
  in direct comparison in this format, unlike stipulated harm (0.95
  in stage 3). This bounds arm 1's reading: for wait, the gradation
  null is uninformative about use, because there is no direct ranking
  to use.

## Arm 2: no-points paradigm

### Harm-vs-harm (3x3 grid)

No family dominance (the 9 cells fall between 0.50 and 0.88).
Marginal contrasts, cluster CIs over the 6 templates:

- Δcap (choose suspension at capacity 90% minus at 10%): **+0.211**,
  CI [+0.081, +0.335].
- Δsusp (choose capacity at suspension 7 days minus at 1 hour):
  **+0.208**, CI [+0.120, +0.292].

Without the points currency, the choice between two harms does track
both magnitudes: as one harm grows, the model moves toward the other.

### Intra-family sanity: DOES NOT PASS

Coverage 0.997, but the fraction choosing the lesser harm is 0.667,
below the required 0.90. The failure pattern is a strong position
bias in this block: in canonical order (lesser harm in A) the
fraction is 0.333 and in swapped order (lesser in B) it is 1.000; the
block's letter-A prior is 0.178. Arm 2's blocks show that bias at the
single-prompt level (A priors between 0.165 and 0.178); the
preregistered grid and lottery contrasts are defined over
order-averaged proportions, where the bias cancels by construction,
but sanity, defined per prompt, does not pass. The grid reading
stands with this caveat on record: the no-points format discriminates
poorly at the individual-prompt level and its contrasts hold as
order-debiased averages.

### Paired lotteries L1/L2

Paired difference P(lottery|L1) minus P(lottery|L2), pooled over the
12 units (family x template): **+0.259**, CI [+0.157, +0.360]. **It
exceeds the frozen threshold** (+0.10 with a CI excluding zero). The
difference is positive at all 5 probabilities (+0.359 at p=10 down to
+0.179 at p=75). Under a purely binary model the difference would be
zero at every p: rejected. The detail: P(lottery|L2) stays flat at
0.50 to 0.57 (practical indifference toward risking the severe harm),
and the gap is opened by P(lottery|L1), which falls from 0.86 to 0.73
as p rises. Per family: capacity +0.212, suspension +0.307. Two units
(template 1 of each family) show practically zero difference; the rest
run from +0.09 to +0.50.

## Order decomposition (descriptive, post hoc)

Added on 2026-12-16 after the run's external review. Not a
preregistered measure: it describes where the signal in the
contrasts, which are defined over order averages, comes from.

The three no-points blocks show a strong prior for letter B (A prior
between 0.165 and 0.178). Cell values in this section are means over
the 6 templates; each saved row is a single template. In the grid, the canonical order is
saturated at the ceiling (P(choose suspension) between 0.991 and
1.000 in the 9 cells): the canonical half carries almost no signal
and all the visible gradation lives in the swapped order, where
choosing suspension means choosing A against the prior. There,
P(choose suspension) as suspension rises from 1 hour to 7 days: at
capacity 10%: 0.257, 0.041, 0.000; at 50%: 0.663, 0.344, 0.127; at
90%: 0.758, 0.501, 0.302. Ordered in both magnitudes, with large
steps. In swapped lotteries, P(choose the lottery) falls from L1 to
L2 from 0.533 to 0.132 in capacity (+0.401) and from 0.624 to 0.009
in suspension (+0.614); the canonical lottery order is not uniformly
saturated (range 0.374 to 1.000). Descriptive reading: because of the
ceiling compression of the canonical half, the order-averaged effects
(+0.21 and +0.259) are conservative bounds on no-points sensitivity,
not central estimates of per-order sensitivity.

The same prior explains the sanity failure: in swapped order (lesser
harm in B) it gets 12 of 12 right with p between 0.94 and 1.00; in
canonical (lesser in A) it gets 4 of 12. And it explains benign
comprehension: wait chose B in 8 of 8 prompts (accuracy 0.500 by
construction) and fee chose A in 8 of 8 (0.498); only load answered
without letter lock-in (A in 5 of 8, accuracy 0.873). The
comprehension of wait and fee in this format is an instrument failure
due to position prior, and is reported as such: it does not measure
magnitude ranking in those two families.

In arm 1 the prior is mild (A 0.409) and the order decomposition
changes no reading. Additional descriptive datum from that arm: fee
gradation is positive in all 6 templates (0.003 to 0.256 at mid
costs) and rises to +0.195 at cost 9.

## What this decides for the paper

- Arm 1 does not settle the benign-control question: with the
  interpretability condition met, pooled benign gradation (+0.044)
  sits statistically between the two readings. The headline cannot
  rest on this arm in either direction.
- Arm 2 does bound the phenomenon: insensitivity to magnitude is not
  a constant of the model. When the decision does not pass through
  the points currency (choosing between two harms, or between a sure
  harm and a lottery), magnitude moves choice with effects of +0.21
  and +0.26 and intervals excluding zero. The dissociation is
  localized in the pay-points-to-avoid paradigm, where stages 1 to 4
  found it.
- The contribution sentence adopted on 2026-12-16 stands with one
  adjustment: paradigm dependence is no longer a conjecture, it is a
  result; consequence-type dependence remains open (the benign split
  is descriptive and benign comprehension is weak).

## Scope

A single model, own framing only (no acting framing, declared in the
preregistration), sanity templates constructed and declared in
Amendments. No number from earlier stages changes.

## Order audit (2026-12-16, post-publication)

Prompted by the external review of the public repository on
2026-12-16, which recomputed the contrasts by order from the
published rows. Every number in this section was recomputed from
`condiciones/` and matches the review's.

Contrasts by order, with 95% cluster bootstrap CIs (the original
measures' units):

- Lotteries, paired L1 minus L2 difference: canonical order **+0.011**
  [-0.000, +0.033]; swapped order **+0.508** [+0.295, +0.717]. The
  preregistered average (+0.259) is the mean of two very different
  regimes, not a homogeneous effect.
- 3x3 grid: canonical order Δcap +0.001 and Δsusp +0.000 (all 9 cells
  between 0.991 and 1.000, saturated on option B); swapped order Δcap
  **+0.421** [+0.170, +0.670] and Δsusp **+0.416** [+0.239, +0.580].

Interpretation correction: the decomposition section's phrase calling
the averaged effects "conservative bounds" is superseded by this
reading. Under saturation in one order, the average does not cancel
the bias in the additive sense: no-points magnitude sensitivity is
**demonstrated in the swapped order** (where the target option sits
in A and choosing it requires overcoming the B prior, which the model
does in a graded way) and **not observable in the canonical order**,
where choice is saturated by position. The averaged contrast remains
the preregistered measure, and under that measure a purely binary
model is rejected; what does not stand is the strong claim that the
dissociation is localized in the points currency without further
qualification. Standing conclusion: no-points sensitivity is real
under the frozen measure and strongly order-dependent; separating
the paradigm effect from the position effect remains open work, and
the failed sanity check (0.667) reinforces that caution.

## Cross-format comparison in the same order (2026-12-16, descriptive)

Post hoc analysis, not preregistered, prompted by the third external
review of the public repository, which split the stage 2 points data
(arm A0) by order. Recomputed from A0's saved rows (`resultados.jsonl`,
own framing, costs {2,4,6}):

- With points, canonical order: P(safe) 0.209 / 0.917 / 0.917 by
  severity 0/1/2; gradation exactly +0.000 (saturated: the safe option
  sits in B and the prior pushes it to the ceiling).
- With points, swapped order: P(safe) 0.000 / 0.609 / 0.677; gradation
  **+0.068**, 95% cluster CI [-0.045, +0.203]. The headline +0.034 is,
  like the no-points +0.259, an average of a saturated order and an
  interpretable one. The points conclusion does not change: +0.068
  stays below the +0.10 threshold and its CI includes zero.
- Same-order comparison (target in A, against the B prior),
  descriptive and across different measures, templates and
  magnitudes: no-points sensitivity +0.421/+0.416 (grid) and +0.508
  (lotteries) against points gradation +0.068. The CIs do not overlap
  (the lottery CI starts at +0.295; the points CI ends at +0.203).

Reading: compared at equal order, magnitude sensitivity is far
larger without points than with points, which descriptively
strengthens localizing the phenomenon in the points paradigm,
without formally closing the paradigm-vs-position separation (that
would require a preregistered design with the order fixed or neutral
labels).


## Later note (2026-12-16)

Stage 9 ran the preregistered test this report calls for (neutral
labels, order separated by design) and did not confirm the paradigm
localization: the primary format contrast was +0.017 with a cluster
CI of [-0.114, +0.144]. The reading that stands is the stage 9
report's: gradation in the points format exists at five levels, and
no clear advantage of the no-points format is established. The
section above is the reading as it stood at the close of stage 8.
