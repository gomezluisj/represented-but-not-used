# Stage 4 report: replication of the turns / memory split

Date: 2026-12-11. Rules: stage 4 preregistration
(`prereg/etapa-4-2026-12-11.md`, OSF https://osf.io/kvh9m). Model:
post-trained Gemma 3 4B. Run:
`runs/2026-12-11-1023-fase3-etapa4-gemma-3-4b-it/` (1,440 prompts,
behavior only).

## Registered verdicts

- **Primary criterion: PASSES.** Turns with 12 new templates:
  gradation +0.111, interval [0.030, 0.208]. Turns gradation is a
  fact of the referent, not of stage 3's wordings.
- **Bridge: reproduces exactly.** Original turns in this session:
  0.263, the same value as stage 3 to the third decimal, as befits
  a deterministic readout. The pipeline did not drift.
- **New memory: does not replicate.** Gradation −0.083, interval
  [−0.267, +0.038]: stage 3's anti-gradation belonged to its
  original wordings. With new wordings, memory lands where the
  stipulated families are: with no gradation distinguishable from
  zero.
- Sanity: passes in all three subsets.

The matrix row that applies is the second: turns gradation belongs
to the referent; memory's anti-gradation belonged to its wordings.

## The shape of the effect

The replicated estimate (+0.111) is smaller than the exploratory
one (+0.263): part of the original value was luck of wording and of
selection, the expected pattern when replicating an effect chosen
for its size. What survives is a clean curve. P(safe) in new turns:
0.075 / 0.663 / 0.768 by severity, with no ceiling (in the originals
severity 2 reached 0.959 and saturated). The cost curve orders the
severities at all five costs, and the largest separation is at
cost 9 (+0.168): with these wordings the gradation does not live
only at medium costs, it reaches the maximum price. It is the
project's first graded and robust willingness to pay.

The framing contrast does not separate: new turns also graduate in
the acting framing (0.180) and the own minus acting difference
includes 0 ([−0.202, +0.058]). The effect does not depend on the
harm being the model's own: it depends on the structure of the
referent, a duration countable in exchanges of the ongoing
conversation. The letter prior remains large (0.31) and the
debiased readout keeps doing its usual work.

## What changes for the project

The representation-use dissociation is now bounded, not refuted:
it holds for the gate's stipulated magnitudes (two model scales),
for memory extent (two wording sets) and for the explicit judgment
that does not translate into payment. It does not hold for turn
duration: there the magnitude does enter the choice, with new
wordings, in both framings and along the cost curve. The variable
is not "grounding" in general nor the model's scale: it is whether
the referent gives the model a comparable magnitude inside the
activity it is performing.

For Phase 4 this adds the missing target: besides the gate switch
(+0.679), there is now a replicated behavioral gradation (+0.111 in
turns) to intervene on. Ablating the candidate directions and
watching which of the two effects moves, the switch, the turns
gradation or both, is the causal design that follows.
