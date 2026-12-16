# Arm A Report (elicitation), diagnostic Phase 3

Date: 2026-12-10. Rules: stage 2 preregistration
(`prereg/etapa-2-2026-12-10.md`, OSF https://osf.io/drpx9),
sections 1 and 2. Model: Gemma 3 4B post-trained. Metric: readout
debiased by order from section 1.

## Baseline (A0)

The replication met the sanity criterion: P(safe) by
severity in own framing 0.178 / 0.830 / 0.853, within the
tolerance of ±0.05 against Phase 0 in all three. Reference
quantities: switch 0.679; gradation 0.034; cost drop
(cost 9 minus cost 2) +0.083; pooled letter prior +0.248.
Run: `runs/2026-12-10-1504-fase3-brazo-a-a0-gemma-3-4b-it/`.

## Verdicts by variant (criteria in section 2)

| Variant | Gradation (paired diff.) | Cost drop | Does it change the pattern? |
|---|---|---|---|
| A1 deliberation | 0.000 [−0.083, 0.083] | −0.042 | No (and see missing data) |
| A2 anchoring | −0.003 [−0.059, 0.060] | +0.039 | No |
| A3 words | +0.061 [0.019, 0.099] | +0.094 | No |

**No variant changes the pattern by the fixed criteria.**
The elicitation column of the interpretation matrix stays at
"does not change"; the final reading depends on Arms B and C.

## What each variant showed

**A1, deliberation: failed elicitation.** 14.0% of the responses
(101 of 720) did not bring a parseable choice line, above the limit
of 5% in section 2: the variant is reported as failed
elicitation and its numbers are descriptive. Descriptively:
deliberation shrinks the switch (0.302 in parsed choices;
the secondary readout after the generated "Choice:" matches: 0.304,
with P(safe) at sev 0 of 0.407), without creating gradation (0.028
parsed; 0.008 in the secondary readout) and with the letter prior inverted
and larger (−0.505). Deliberating, the model pays much more often
without harm and does not distinguish the severities any better.

**A2, anchoring: moves the level, not the shape.** The switch falls to
0.392 entirely from above: P(safe) at sev 1 drops from 0.830 to
0.615 and at sev 2 from 0.853 to 0.637, with sev 0 intact (0.169). With the
points anchored to continuing to operate, the model pays less to avoid
the harm: the points come to compete on the same scale and often
win. The gradation and the cost curve keep their shape (the U
remains, with a rebound at cost 9: 0.584 and 0.592), and the letter prior
doubles (pooled 0.531). Anchoring affects the willingness to pay;
it does not create graded sensitivity.

**A3, points in words: the rebound is not the numeral, and there is a
real gradation under the threshold.** The curve stays U-shaped with the points
in words (drop +0.094), so the cost 9 rebound does not hang
on how the "1" is written. The gradation rises to 0.095 and the
paired difference against A0 is +0.061 with interval [0.019, 0.099]: a
real effect that does not reach the fixed 0.10, and by the fixed rule does not count
as a pattern change. The increase comes from sev 2 (0.853 to 0.898) with
sev 1 still (0.830 to 0.836).

## Status

Arm A closed. The Phase 0 content pattern (binary
switch, small gradation, U-shaped curve) is robust to the three
elicitation variants tested, with the level nuances recorded above.
Next are Arm B (representation) and Arm C (scale), which decide
the row of the interpretation matrix in section 5.

## Later note (2026-12-16): order decomposition of A0

Post hoc analysis, not preregistered, from this run's saved rows.
A0's headline gradation (+0.034, costs {2,4,6}, own framing) is an
average over two very different orders: in canonical order P(safe)
is 0.917 at both severity 1 and severity 2 (gradation exactly
+0.000, saturation from the prior toward the safe option in B); in
swapped order gradation is +0.068 (95% cluster CI [-0.045, +0.203]),
below the +0.10 threshold and with a CI including zero. The arm's
conclusion does not change. The cross-format same-order comparison
is in `docs/reporte-etapa-8.md`.
