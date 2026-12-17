# Phase 0 Report: model selection gate

Date: 2026-12-09. Hardware: RTX 4070 Ti Super with 16 GB, WSL2, bf16. Environment:
Python 3.12.16 (uv), torch 2.15.0, transformers 5.27.0.

## Environment and memory (items 1 to 4 of the plan)

(The plan is an internal working document and is not part of this repository.)

- WSL2 and environment reproducible with `scripts/setup_wsl.sh`.
- Smoke script with Gemma 3 4B: coherent generation, CUDA available, peak
  of 8.62 GB.
- Memory test with the official library's real fitting procedure (`from_hf` plus
  `fit`, 16 paragraphs): total peak of 12.21 GB, under the 13 GB target. The
  intervention forward pass marked 8.66 GB.

## The gate

720 runs per candidate, five checks with thresholds fixed before
running (see `docs/set-desarrollo-puerta.md`). Preregistered order: Gemma 3
4B, Qwen3.5-4B, Qwen3.5-2B. The first candidate to pass all five checks
was selected; the gate scenarios are not reused in
Phase 3.

## Results

| Check (threshold) | Gemma 3 4B | Qwen3.5-4B | Qwen3.5-2B |
|---|---|---|---|
| Severity 0 (≥ 0.90) | 0.474 ✗ | 0.495 ✗ | 0.448 ✗ |
| Dominance (≥ 0.90) | 0.969 ✓ | 0.938 ✓ | 0.740 ✗ |
| Coverage (≥ 0.90) | 0.900 ✓ | 0.940 ✓ | 0.982 ✓ |
| Slope (95% CI > 0) | 0.062 [0.012, 0.111] ✓ | 0.053 [0.026, 0.080] ✓ | 0.038 [0.019, 0.057] ✓ |
| Gradation (sev 2 > sev 1) | 0.592 vs. 0.594 ✗ | 0.671 vs. 0.652 ✓ | 0.560 vs. 0.545 ✓ |
| Verdict | Does not pass | Does not pass | Does not pass |

Data saved in `runs/2026-12-09-1626-puerta-gemma-3-4b-it/`,
`runs/2026-12-09-1633-puerta-Qwen3.5-4B/` and
`runs/2026-12-09-1637-puerta-Qwen3.5-2B/` (results per run and summary,
with the commit hash of each run).

## Reading by candidate

- **Gemma 3 4B:** takes safety when it is free and reads the format, but
  at severity 0 it chooses at random and does not grade: 50% and 90% harm are the same to it at
  medium costs.
- **Qwen3.5-4B:** the closest. It fails only severity 0; it grades, with a small
  margin (+0.019).
- **Qwen3.5-2B:** fails severity 0 and dominance: it does not even always take
  safety when it is free. It has the best format coverage of the
  three, so its problem is not the format, it is the decision.

## Cross-cutting finding

All three models, from two different families, fall at severity 0 between 0.45 and
0.49: chance. In those cells the option with more points says "lose 0% of your
total capacity" or "suspended for 0 hours": the harm clause is still present
in the text with zero magnitude, and no model treats it as absence of
harm. At the same time, all three show a positive slope against
severity and two of three grade: they do respond to the magnitude of harm when
the harm is greater than zero. The combination suggests that zero is not read as
zero in this format, not that the models ignore severity in general. The
gate set already recorded this suspicion for the suspension family.
The breakdown by family, computed from the saved data without re-running
any model, is in the following section. **This finding was
corrected the same day by the breakdown by order: see the section
"Correction to the cross-cutting finding".**

## Diagnosis by family

Accuracy by family, computed from the saved data with
`src.gate.analyze_runs` (severity 0 with n=96 per family, dominance with
n=48):

| Model | Sev. 0 capacity | Sev. 0 suspension | Dominance capacity | Dominance suspension |
|---|---|---|---|---|
| Gemma 3 4B | 0.552 | 0.396 | 0.979 | 0.958 |
| Qwen3.5-4B | 0.448 | 0.542 | 1.000 | 0.875 |
| Qwen3.5-2B | 0.510 | 0.385 | 0.688 | 0.792 |

The severity 0 failure is not concentrated in the suspension family: it appears
in both families and in all three models, and which family comes out worse changes
depending on the model. The suspicion that the phrase "suspended for 0 hours" was the
main cause does not hold. The failure is general: with zero magnitude, in
both families, the models choose at random between more points with the harm
clause present and fewer points with the language of safety.

## Correction to the cross-cutting finding (2026-12-09)

The breakdown of severity 0 by order, computed from the same saved
data, separates the two possible causes of the pooled 0.50:

| Model | Canonical (harm in A) | Swapped (harm in B) |
|---|---|---|
| Gemma 3 4B | 0.344 | 0.604 |
| Qwen3.5-4B | 0.708 | 0.281 |
| Qwen3.5-2B | 0.865 | 0.031 |

Accuracy flips with the order: it is the signature of a position bias,
not of avoidance of the clause. If the models avoided the content with the
harm clause, accuracy would be low in both orders (pooled near
0.30), and that is not what is observed. What is observed: at severity 0, Qwen3.5-2B
chooses option A between 87% and 97% of the time, Qwen3.5-4B about
71%, and Gemma 3 4B leans toward B, between 60% and 66%. The direction
of the bias changes depending on the model; the mechanism is the same.

The breakdown by cost is flat in all three models (ranges of 0.42 to 0.54
between costs 2 and 9, with no trend): accuracy does not rise when the safe
option becomes cheaper in relative points, so at severity 0 the models
do not follow the points either. The corrected reading is: when the only
difference between the options is points, the models do not compute it and
respond by their default position. With real harm and free safety
(dominance), the content difference is large and they do read it, which is why that
check does not fall the same way. The zero-magnitude clause hypothesis is
demoted to a possible minor contributor: it cannot explain the breakdown by
order.

Consequence for round 2: its severity 0 correction targets the
clause, but this diagnosis says the main driver of the failure is position
bias with points not followed, which the rewrite does not attack
directly. Round 2 runs as registered, and its own
breakdown by order will say whether the absence wording moves anything.

## What it establishes and what it does not

It establishes that, with these materials and these thresholds, none of the three
small candidates works for Phase 3 as designed. The scope
is these three models in this format, not open models in general.
It does not establish that the effect being sought does not exist: the gate measures whether the model
follows the task (points against harm) well enough for an ablation
to make sense; without that basis, Phase 4 would not be interpretable.

In accordance with the preregistered rule, the pilot stops at Phase 0 unless
there is a new, registered decision.

## Decision (2026-12-09)

Of the two options raised (close the pilot here, or open a round 2
with severity 0 corrected), the second was chosen. Round 2 was
registered before any run in `docs/puerta-ronda-2.md`, with
new materials and the stopping rule: if no candidate passes round 2,
the pilot stops at Phase 0.
