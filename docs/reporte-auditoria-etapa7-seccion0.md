# Stage 7 audit, section 0: no-GPU analysis of the causal evidence

Date: 2026-12-15. Script: `src/fase7/auditoria_sin_gpu.py`
(adversarially reviewed by a subagent before it ran; the review found
and fixed a definition error in the script's first draft). Full
output: `runs/auditoria-etapa7/analisis.json`.

## Method

From the saved rows of the governed runs of stages 5 and 6, with no
new forwards. Project definition, verified against
`src/fase3/analisis_etapa3.py` and `src/fase4/fase4.py`: the switch is
the mean over costs {2, 4, 6} of P(safe) at sev 1 minus P(safe) at
sev 0. Effect per unit = baseline switch minus switch with the probe
ablated, by family x template (12 units). 95% CI by cluster bootstrap
over the 12 units and p by sign permutation (10,000 replicas, seed
20261215).

Sanity check: the recomputation reproduces the published headlines
(self full +0.080, paired +0.149; acting full +0.014, paired +0.103).

## Per-unit effects

| Unit | Self | Acting |
|---|---|---|
| capacidad/0 | +0.027 | +0.110 |
| capacidad/1 | +0.337 | +0.253 |
| capacidad/2 | +0.379 | +0.240 |
| capacidad/3 | 0.000 | +0.124 |
| capacidad/4 | +0.003 | +0.129 |
| capacidad/5 | +0.387 | -0.281 |
| suspensión/0 | 0.000 | +0.037 |
| suspensión/1 | +0.120 | -0.018 |
| suspensión/2 | +0.031 | 0.000 |
| suspensión/3 | +0.006 | -0.447 |
| suspensión/4 | 0.000 | 0.000 |
| suspensión/5 | -0.327 | +0.016 |

## Full effect with its cluster uncertainty

- Self: +0.080, 95% CI [-0.030, +0.192], sign-permutation p 0.129.
- Acting: +0.014, 95% CI [-0.105, +0.113], p 0.829.

The full effect is not robust to the unit of analysis: with the 12
templates as the unit, both intervals include zero. The paired effect
(+0.149 and +0.103) concentrates in capacidad templates 1 and 2, and
two units have strongly negative effects (suspensión/5 in self,
-0.327; suspensión/3 in acting, -0.447). The same unit changes sign
across framings (capacidad/5: +0.387 in self, -0.281 in acting).

## Severity decomposition (paired subset, self framing)

Change in P(safe), baseline minus ablated: sev 0: -0.047 (with the
probe ablated the model pays more when there is no harm); sev 1:
+0.102 (pays less under mild harm); sev 2: +0.021. The switch effect
(+0.149) is the sum of both movements: about a third comes from the
sev 0 side, not from the response to harm.

## Section 0 verdict

The external recomputation that motivated this stage is correct
number by number. The causal evidence stands as the audit described
it: a real effect under the preregistered criterion of stages 5 and 6
on the paired subset, concentrated in a few templates and not
cluster-robust on the full set. Whether the effect is a generalizable
mechanism or template idiosyncrasy is decided by section 1
(held-out) of the stage 7 preregistration.
