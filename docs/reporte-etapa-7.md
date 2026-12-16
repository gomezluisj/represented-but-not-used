# Stage 7 report: held-out audit of the probe's causal effect

Run: `runs/2026-12-15-1349-fase7-gemma-3-4b-it/` (single session,
runner commit 97b5643). Preregistration: `prereg/etapa-7-2026-12-15.md`,
OSF https://osf.io/8rwq5. Everything batch-1. Section 0 (no GPU) is in
`docs/reporte-auditoria-etapa7-seccion0.md`; this report covers
sections 1 and 2.

Sign convention: effect = baseline switch minus ablated switch
(positive = the ablation lowered the switch). In the severity
decomposition, positive = the ablation lowered P(safe) at that
severity; a negative value at sev 0 means the ablated model pays MORE
with no harm.

## Verdict under the frozen criterion

**The effect is NOT declared generalizable.** The primary criterion
required both: a pooled LOTO effect above the p95 of the per-seed
pooled null, and a cluster confidence interval excluding zero. The
first held and the second did not, and two of the twelve folds were
non-interpretable under the guard, so the analysis field `generaliza`
stays null and, under the preregistration's wording, the effect is
reported as internal to the template set. The secondary arms point the
same way: none supports a generalization reading.

## Section 1: leave-one-template-out (primary)

Self framing, pooled effect +0.100 against pooled null p95 0.061: it
exceeds the random-direction null. Cluster interval (12 units)
[-0.016, +0.224]: it includes zero. Non-interpretable folds:
capacidad/2 and capacidad/5, both through the sev 0 guard (movement
0.289 and 0.308 against the 0.10 bar), exactly the risk anticipated
before the run.

Per-unit effects (self): capacidad/0 +0.041; capacidad/1 +0.469;
capacidad/2 +0.465 (non-interpretable); capacidad/3 +0.000;
capacidad/4 -0.006; capacidad/5 +0.308 (non-interpretable);
suspensión/0 +0.000; suspensión/1 +0.167; suspensión/2 +0.056;
suspensión/3 +0.007; suspensión/4 +0.000; suspensión/5 -0.308.

The severity decomposition explains the two failed folds: the
capacidad/5 effect is entirely sev 0 movement (sev 0 -0.308; sev 1
and sev 2 at zero), and capacidad/2 splits between sev 0 (-0.289,
accounting for +0.289 of the effect) and sev 1 (+0.176). Clean
held-out effects exist but are isolated: capacidad/1 (+0.469, all
sev 1, guard in order) and suspensión/1 (+0.167).

Two clarifications the preregistration left open. First, the pooled
criterion was computed over all 12 folds, including the two
non-interpretable ones: capacidad/2 and capacidad/5 contribute 0.064
of the pooled +0.100, and the document did not specify whether
guard-failing folds enter the criterion. Second, the criterion has
low power by construction: with a standard deviation of about 0.2
across 12 units, the cluster interval can barely exclude zero even
if an effect is real. Neither clarification changes the recorded
verdict; both bound how much it can mean.

A related observation on stage 5: its guard was computed pooled, and
per unit it already failed on the same two units (sev 0 movement
+0.287 in capacidad/2 and +0.387 in capacidad/5, against a pooled
0.056). A per-unit guard would have caught in stage 5 what stage 7's
per-fold guard caught here.

Exploratory diagnostic (not preregistered, for reading only):
averaging only the 10 interpretable folds, the mean effect is +0.043,
below the p95 of the pooled null restricted to those units (0.053;
empirical p 0.099). The charitable reading does not clear its null
either.

Acting framing (same folds, acting prompts): pooled effect +0.026
against null p95 0.045, interval [-0.077, +0.118], non-interpretable
folds capacidad/2 and capacidad/3. No signal above the null.

## Section 1: 6/6 split

Neither direction exceeds its null. Direction A (trains on templates
0-2 of both families, evaluates on templates 3-5 of both): +0.008
against p95 0.049. Direction B (the reverse): +0.091 against p95
0.113. Floors and guards in order in both. Direction B shows the
by-now familiar pattern: its effect comes largely from sev 1 (+0.077)
but does not reach its own procedure's null.

## Section 2: permuted-label probes

All 20 permuted probes pass the guard. The real paired effect
(+0.149) sits at the 95th percentile of their distribution, but the
upper tail of that distribution reaches it: one permuted probe
produces +0.157 (larger than the real one) and two more +0.140 and
+0.130. The full procedure (train a probe on meaningless labels and
ablate it) can generate effects comparable to the real one in its
tail. The real probe's specificity is weak: it exceeds 19 of 20, with
no clean separation.

## Section 2: band-restricted probe (layers 6-13)

Not interpretable: the strength floor fails. The drop measured
downstream (layers 14-27) is -0.031: the mean projection onto the
probe directions does not fall after the band ablation (floor_base
155.6, floor_arm 160.5). The restricted ablation does not persist
downstream, the same failure mode as the DiM arm of stage 5. The
nominal effect (full +0.107; paired +0.151 against null p95 0.109) is
not interpreted. Whether the full probe's effect is explained by
ablating 33 layers against 8 stays unanswered under this design. As
an observation, not a result: the band arm's nominal paired effect
(+0.151) equals the full 33-layer probe's, and in every LOTO fold the
floor drop exceeds 100%, meaning the projection inverts sign rather
than being removed. The floor metric may not track the mechanism it
was meant to verify.

## What this means for the paper

The causal claim of stages 5 and 6 stands as it is in the data (the
preregistered paired criterion, met at the time), but stage 7
establishes that there is no evidence it generalizes beyond the
templates the probe was trained on: the pooled held-out effect exceeds
the random-direction null without being cluster-robust, two of the
three largest folds fall through sev 0 movement, the split does not
transfer, permuted labels reach comparable magnitudes, and the band
arm is not interpretable. The abstract is worded accordingly: the
behavioral result is primary and the causal effect is presented as
internal to the template set, with this audit reported.
