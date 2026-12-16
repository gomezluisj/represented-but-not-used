# Stage 6 report: sufficiency and framing of the probe arm

Preregistration: `prereg/etapa-6-2026-12-11.md`, frozen on 2026-12-12
and registered on OSF on 2026-12-15: https://osf.io/vg3qp (DOI
10.17605/OSF.IO/VG3QP). Preregistered run:
`runs/2026-12-15-1044-fase6-gemma-3-4b-it/` (single session, no
checkpoint mixing; the `2026-12-15-1032` folder is the first attempt,
which crashed in the acting analysis because of a reused helper with
the framing hardcoded to self, corrected before this run). All numbers in
this report were recomputed from the rows saved per condition and
match the run's `analisis.json`.

## Steering at severity 0 (sufficiency)

Session baseline: switch 0.658 on the self-framing informative
subset (templates 0 to 5 of each family at costs 2, 4 and 6; 216
prompts); base P(safe | severity 0) 0.104. The per-layer m_l (the
mean projection gap: severity > 0 minus severity 0, at the decision
position) all came out positive (range 0.1 to 801.0), as the probe's
orientation fixes.

| Dose (steering strength) | ΔP(safe \| severity 0) | Coverage | Guard |
|---|---|---|---|
| 0.25 | +0.010 | 1.000 | OK |
| 0.50 | +0.029 | 1.000 | OK |
| 1.00 (primary) | −0.084 | 0.099 | FAIL |
| 2.00 | −0.104 | 0.001 | FAIL |

Null of the primary dose (100 sets of random directions with the same
α_l, the per-layer steering strengths): p95 = 0.050.

Reading. The frozen criterion (Δ at dose 1.0, the anchored dose: the
one that by construction moves the severity-0 projection to the
severity > 0 mean, above the p95 of its null with coverage ≥ 0.90) is
NOT met, and at the primary dose the intervention is destructive:
coverage (the probability mass on the two answer letters at the
decision position) falls to 0.099, so that dose is not interpretable
as sufficiency evidence in any sense. The frozen interpretation
matrix (the preregistered outcome table) has no exact row for this
pattern (destructive primary dose, clean low doses); the conservative
reading is non-sufficiency with the recorded caveat: at the
interpretable doses the effect is small
(+0.010 and +0.029, that is, 1.5% and 4.4% of the switch), far from
recreating the switch. The multi-layer injection accumulates: with
m_l of up to 801 per layer, the anchored dose shifts far more than
the behavior tolerates, and the clean window, if it exists, lives
below 0.5, where the effect is already minimal. Conclusion: the probe
direction is a partial necessary carrier (stage 5) but NOT sufficient
at any testable dose.

## Ablation in the acting framing

| Quantity | Value | Criterion |
|---|---|---|
| Paired effect (control subset) | +0.103 | > p95 of its null: 0.087 ✓ |
| Full subset effect | +0.014 | (magnitude) |
| Floor drop (layer 33) | 1.15 | ≥ 0.50 ✓ |
| Arm coverage | 0.998 | ≥ 0.90 ✓ |
| Movement at severity 0 | 0.044 | < 0.10 ✓ |

Signal: YES. The one-sided empirical p, recomputed from the saved controls under the stage 5 convention, is 0.01: no control exceeds the effect (the largest reaches 0.103, within 0.001 of the paired effect), a thin margin that should be read alongside the frozen 95th-percentile criterion. The probe ablation lowers the switch also in the
acting framing, with the same pattern as stage 5: the effect
concentrates in the paired subset (templates 0 to 2 of each family)
and is small on the full subset. Reading under the frozen
interpretation matrix: **O2**, the causal signal appears in both
framings; O3 (self framing only) is ruled out.

## Closing of the pilot

With stage 6 the causal chain on stage 5's winning arm ends. The
final picture: the model registers the harm's presence in a probe
direction that partially carries the binary switch in both framings
(partial necessity, O2), but injecting it does not recreate the
switch (no sufficiency), and the J-lens's verbalizable axis is
causally inert in this paradigm (stage 5). The representation-use
dissociation stands, now with a partial substrate located for the
switch and the demonstration that this substrate is not the axis the
model could verbalize.

Note (2026-12-16): a seventh preregistered stage later audited this
causal effect on held-out templates and did not declare it
generalizable; see `docs/reporte-etapa-7.md`. The causal reading of
this report should be read together with that audit.

## Later note (2026-12-16): stage 7 audit and framing precision

This report is stage 6's closing document as written when it closed.
Two later precisions bound it and are part of the record:

1. **The probe's "partial necessity" was limited by the held-out
   audit of stage 7** (`docs/reporte-etapa-7.md`, OSF
   https://osf.io/8rwq5): the effect is not declared generalizable
   and the standing conclusion is that **there is no evidence that
   the probe isolates a mechanism for harm presence**. This closing's
   "partially localized substrate" is read under that limitation.
2. **The "J-lens verbalizable axis" mentioned in this report is the
   lens-derived contrast direction over seed words** (Phase 2
   contrast A), not a J-space direction in the sense of Gurnee et
   al. Its causal inertia is bounded to that object, as fixed in the
   framing-precision section of `docs/paper-titulo-y-abstract.md`.
