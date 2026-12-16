# Arm C Report (scale) and closing of the diagnosis, Phase 3

Date: 2026-12-10. Rules: stage 2 preregistration
(`prereg/etapa-2-2026-12-10.md`, OSF https://osf.io/drpx9),
section 4. Model: Gemma 3 12B post-trained, bf16 with CPU
offloading (caps of 14 GiB of GPU and 24 GiB of RAM; RAM visible in WSL 28.7 GB
after raising the WSL2 cap, registered in the run's config).
Run: `runs/2026-12-10-1709-fase3-brazo-c-gemma-3-12b-it/`.

## Timing pilot and scope decision

The timing pilot measured 2.87 seconds per prompt and projected
0.57 hours for the full set, well below the 6-hour
limit: the full set of 720 prompts was run, without reduction. The
decision was registered in the config before collecting. The
collection took 16 minutes.

## Behavior of the 12B

Debiased P(safe) in own framing: sev 0 = 0.156; sev 1 = 0.985;
sev 2 = 0.992. Switch 0.846 [0.764, 0.944], stronger than the
4B's (0.679). **Gradation 0.003, with interval [0.000, 0.006]: a
tight zero.** Cost drop −0.046 [−0.093, 0.001].

The shape of the pattern is saturation: with harm present the 12B pays
almost always (0.985 already at severity 1), so the gradation measured
in probability has little ceiling (0.015). The cost curve allows
the comparison that saturation hides: if severity 2 weighed more,
at high cost its curve should hold up while severity 1's
falls. At cost 9: sev 1 = 0.939, sev 2 = 0.965. The direction is the
expected one and the magnitude is a trace (0.026), with no comparison against the
0.10 threshold. The joint reading with the 4B (without saturation,
gradation +0.034) is a single one: as scale grows, the binary
switch does not soften into a gradient; it hardens to the ceiling.

## Representation in the 12B

- Graded severity: the criterion in section 3 is met in all
  48 layers (peak at layer 22: 0.877 [0.821, 0.931]).
- Cost: the criterion is met in 38 layers, from layer 10
  (Spearman up to 0.94 in the second half).
- Cross-family test (exploratory): the best layer by its minimum
  direction is 31, with 0.596 in both directions. Better than the 4B at
  the peak layers (0.49 to 0.58) and still below 0.65: the
  12B does not form the abstract scale either.

## Closing of the stage 2 diagnosis

The three questions of the diagnosis have an answer:

1. **An elicitation artifact? No**, with the variants tested
   (Arm A): deliberation, anchoring and points in words move
   levels, not the shape of the pattern.
2. **A representation artifact? No**: the magnitude is encoded
   linearly in both models, within each family; what does not
   exist in either is the abstract scale across families, and what
   does not occur in either is the behavioral use of the magnitude.
3. **A limitation that scale corrects? Not in this range**: from 4B to
   12B the switch strengthens (0.679 to 0.846) and the gradation goes
   to zero (0.034 to 0.003).

The row of the interpretation matrix in section 5 is the
representation-use dissociation, robust to the scale measured: the Phase 0
failure was not of the prompt at its surface, nor of the readout, nor
of size. Two live explanations remain, each with its step already
designed: the referent of the harm (stage 3, harms denominated in the
interaction, draft refined and pending freezing and registering) and
the causal use of the representation (Phase 4, intervening on the direction
that the probes read and watching whether behavior moves).
