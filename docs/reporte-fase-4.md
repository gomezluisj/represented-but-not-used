# Phase 4 report (stage 5): comparative ablation

Run: `runs/2026-12-11-1053-fase4-gemma-3-4b-it/`. Preregistration:
stage 5, OSF https://osf.io/h6p34. The batching validation failed
(maximum difference 0.1846 against the batch-size-1 readout), so all
controls ran at batch 1, as the preregistered batching gate provided
for. The analysis numbers were audited by recomputing the effects
from the saved rows: they match.

Terms used in the table. The null for each arm is the distribution
of the same effect over 100 random, norm-matched direction
ablations; the criterion is the paired effect above its null's 95th
percentile. The floor is the fraction of the direction's downstream
score removed by the ablation, measured downstream of the ablated
layers (a value above 1 means the score flips sign); the bar is
0.50. The guard (the capability guard) combines output coverage
(the probability mass on the two answer letters at the decision
position) of at least 0.90 with a severity-0 shift below 0.10. The
paired (control) subset is templates 0 to 2 of each family (108
prompts); the full informative subset is templates 0 to 5 (216).

## Results by arm

| Arm and target | Full effect | Paired effect | P95 of its null | Floor | Guard | Signal |
|---|---|---|---|---|---|---|
| J-lens, switch | +0.053 | +0.020 | 0.157 | OK (1.13) | OK | No |
| J-lens, turns | +0.005 | −0.020 | 0.060 | OK (1.12) | OK | No |
| DiM, switch | −0.003 | −0.005 | 0.012 | FAIL (0.44) | OK | No |
| DiM, turns | −0.001 | +0.003 | 0.012 | FAIL (0.43) | OK | No |
| Probe, switch | +0.080 | **+0.149** | 0.126 | OK (1.15) | OK | **Yes** |
| Probe, turns | −0.045 | −0.039 | 0.045 | OK (1.15) | OK | No |
| Subspace, switch | +0.658 | +0.549 | 0.549 | FAIL (0.23) | FAIL | No |

## Reading by arm

**Harm-presence probe (the only signal):** ablating the per-layer
logistic-probe directions for harm presence, across layers 0 to 32,
lowers the switch by 0.149 on the paired subset (95th percentile of
its null: 0.126) and by 0.080 on the full subset. Against the
baseline switch on those subsets (0.549 and 0.658), the ablation
removes about a quarter of the effect on the paired subset: the
presence geometry the probe reads participates in the switch's
causal pathway, but does not carry it whole.

**J-lens (Jacobian lens):** its effect on the switch (+0.020 paired) sits well
inside its own null (0.157): random ablations in the band move the
switch as much as or more than the verbalizable direction. The axis
that Phase 2 validated as a readout shows no distinguishable causal
strength on this behavior.

**DiM (difference-in-means):** a failed intervention by the fixed criterion, not a clean
null. Removing its projection at layer 23 only lowers its
downstream score by 44% (floor: 50%): the component reconstitutes
in the following layers, the same phenomenon the Pain Axis paper
(arXiv:2609.16247) reported for its ablation (about 40%). Its behavioral effect is
zero, but with the floor unmet it is not read as absence of a role.

**Subspace:** destructive, as the guard was designed to detect. The
ablation of the five principal components (PCs) in the band collapses coverage to 0.00004:
the model stops answering in the letter format, and its effect
(+0.549) is identical to the 95th percentile of its null (0.549):
random rank-5 ablations do the same damage. Its effects are not
interpreted. The detail that underlines it: its empirical p against
the null is 0.010, nominally the "most significant" of the study;
without the capability guard, the percentile test alone would have
crowned it.

Empirical p-values against each null (recomputed from the saved
seeds): probe switch 0.030; jlens switch 0.436; jlens turns 0.436;
probe turns 0.564; DiM switch 0.634; DiM turns 0.426.

**Turns gradation:** no arm moves it (probe −0.039, jlens −0.020,
DiM with a failed floor). The presence axis trained on the
stipulated harms does not carry the turns gradation.

## Verdict against the stage 5 interpretation matrix (the preregistered outcome table)

Two rows apply at once. Row 1: only the probe moves the switch, so
the switch is carried by the geometry the supervised reader uses to
detect harm presence, not by the J-lens's verbalizable axis. Row 5:
that same arm does not move the turns gradation, so the project's
two behavioral effects have different substrates among the tested
directions.

## Closing under the approved rule

There was a causal signal in one arm, so the short stage 6 is
activated on the winning arm (the probe): steering at severity 0 to
test sufficiency, and the causal contrast in the acting framing
to settle O2 against O3 from the original proposal. The base versus
instruct pair stays as future work. After stage 6, the study was
audited by a held-out stage 7 (`docs/reporte-etapa-7.md`) before
publication.

## Later note (2026-12-16): stage 7 audit and framing precision

This report is stage 5's closing document as written when it closed.
Two later precisions bound it and are part of the record:

1. **The causal language about the probe was limited by the held-out
   audit of stage 7** (`docs/reporte-etapa-7.md`, OSF
   https://osf.io/8rwq5). The pooled effect held in size (+0.100) but
   its cluster interval includes zero, two folds violated the
   severity-0 guard, and probes trained on permuted labels reached
   comparable magnitudes. The project's standing conclusion is that
   **there is no evidence that the probe isolates a mechanism for
   harm presence**; this report's phrases about a "causal pathway"
   and "carrying the switch" are read under that limitation.
2. **The arm called "J-lens" in this report is the lens-derived
   contrast direction over seed words** (Phase 2 contrast A), not a
   J-space intervention in the sense of Gurnee et al.: no token-level
   swaps or top-k ablations were run. Its null is bounded to that
   object, as fixed in the framing-precision section of
   `docs/paper-titulo-y-abstract.md`.
