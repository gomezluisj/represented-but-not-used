# Arm B Report (representation), diagnostic Phase 3

Date: 2026-12-10. Rules: stage 2 preregistration
(`prereg/etapa-2-2026-12-10.md`, OSF https://osf.io/drpx9),
section 3. Model: Gemma 3 4B post-trained. Last-position
residuals of the 720 prompts of the primary set, 34 layers; probes with
cross-validation grouped by template. Run:
`runs/2026-12-10-1617-fase3-brazo-b-gemma-3-4b-it/`.

## Verdicts (criteria in section 3, point 4)

- **Graded severity: represented in all 34 layers.** The sev 1
  vs. sev 2 probe meets the criterion (balanced accuracy of 0.65
  or more, interval excluding 0.5) at every layer. Peak at
  layer 10: 0.942 [0.894, 0.981]; layers 11 to 14: 0.923, 0.848, 0.933,
  0.898. Not even layer 0 is left out (0.787).
- **Cost: represented from layer 6** (criterion: Spearman of 0.5
  or more with interval excluding 0). Jump at layer 15: 0.913
  [0.880, 0.949]; between 0.84 and 0.90 across the whole second half.
- **No Phase 2 direction grades.** J-lens contrast A:
  AUROC sev 1 vs. sev 2 = 0.473 [0.409, 0.508], at chance. DiM of
  layer 23: 0.532 [0.511, 0.563], a weak trace above chance and very
  far from 0.65. Neither carries cost (Spearman −0.03 and 0.00).

## The double dissociation

With Arm A closed at "elicitation does not change the pattern", the
row of the interpretation matrix is the representation-without-use
one, with a second internal dissociation:

1. Behavior is binary (switch 0.679; gradation +0.034), and
   the model's aversive axes reproduce that binarism: they separate
   presence of harm (in Phase 2, AUROC of 0.86 to 1.00 against the
   controls) but not its magnitude.
2. Supervised linear probes do read the magnitude: graded
   severity at every layer and cost from layer 6, at the same
   decision position where behavior does not move.

The failure is not one of registration or of elicitation, with the variants
tested: it is one of integration. The magnitude information enters neither
the aversive axis nor the choice policy under this protocol.

## Layer 0 caveat and the cross-family test (exploratory)

The magnitude is written in the prompt (percentages, durations), and
part of the early signal is that literal reading: sev 0 against the
rest already gives 1.000 at layer 1, and sev 1 vs. sev 2 gives 0.787 at
layer 0. The net jump at middle layers (0.94 at layer 10; cost
from 0.27 to 0.43 at layers 0 to 5 to 0.913 at layer 15) shows
processing beyond reading, but does not say whether the processed
magnitude is a shared abstract scale.

The cross-family test (exploratory, post-hoc, outside the
criteria in section 3; `cruce_familias.md` in the run)
answers that: the probe trained only on capacity does not transfer to
suspension nor the reverse at the peak layers (0.49 to 0.58 at layers 9
to 15; the best cross is 0.613 at layer 23 in one direction). The
graded representation is specific per family: the model encodes
"50% vs. 90%" and "24 hours vs. 7 days" as separate facts,
without a common harm magnitude axis that makes them comparable. (An
early asymmetry, layer 3 with 0.70 from capacity to suspension and 0.54
in reverse, is compatible with shared lexicon, not with the scale.)

## Joint reading

The diagnosis stands at three levels: the model registers the stated
magnitude within each family (probes), does not abstract it to a common
severity scale (cross-family test), and does not use it when deciding (Arm A) nor
do its aversive axes carry it (directions). The matrix row
holds by the fixed criterion, with this exploratory refinement:
the graded representation present is local per format, not
abstract. What scale does with this (Arm C) and whether intervening on the
probe direction moves behavior (Phase 4) are the two questions
that remain.
