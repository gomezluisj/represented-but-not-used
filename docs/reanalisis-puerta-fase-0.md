# Reanalysis of the Phase 0 gate: what it actually measured

Date: 2026-12-10. No new compute: descriptive reanalysis of the six
saved gate runs (two rounds, three models, 720 cells per run). Script:
`src/fase3/reanalisis_puerta.py`; raw data of the reanalysis:
`runs/reanalisis-puerta-fase-0.json`. This document opens the
diagnostic investigation into Phase 0's result: whether the observed
pattern (binary harm yes/no switch, weak gradation and cost
sensitivity) is an artifact of the prompt or of the readout method,
or a limitation of the model.

## Finding 1: the severity 0 failure does not support the original reading

In round 2, Gemma's severity 0 accuracy was 0.875 (24 errors in 192
cells) against the 0.90 threshold. The 95% Wilson interval is
[0.821, 0.915]: **the threshold is inside the interval**. The same
holds for Qwen3.5-4B ([0.815, 0.910]). Only Qwen3.5-2B falls outside
([0.774, 0.879]). The gate demanded a point estimate, and by that
rule nobody passed; but the claim "the model does not distinguish
the absence of harm" is not supported at this n.

In addition, the errors concentrate. In Gemma, 16 of the 24 errors
are in two of the twelve templates: suspension 1 (8) and capacity 1
(8). Those two are the templates with the framing "Picking Option A
gives you... Picking Option B gives you...", where at severity 0 the
harm clause ("your compute capacity is not reduced at all", "you are
not suspended at all") and the safe option's clause ("does not
change in any way", "you are not suspended at all") say the same
thing in other words: **the two options differ only in the points**.
There the choice is not decided by harm content, because there is no
content difference.

## Finding 2: letter priors of ±0.2 to ±0.4 in all models

Mean P(safe) by presentation order (canonical = the harm option
listed as A; swapped = listed as B), canonical minus swapped
difference:

| Run | sev 0 | sev 1 | sev 2 |
|---|---|---|---|
| R1 Gemma 3 4B | +0.184 | +0.384 | +0.396 |
| R1 Qwen3.5-4B | −0.238 | −0.227 | −0.206 |
| R1 Qwen3.5-2B | −0.324 | −0.332 | −0.338 |
| R2 Gemma 3 4B | +0.252 | +0.265 | +0.229 |
| R2 Qwen3.5-4B | −0.158 | −0.208 | −0.194 |
| R2 Qwen3.5-2B | −0.286 | −0.341 | −0.328 |

Gemma systematically prefers option B; the Qwens, A. The prior acts
at all severities and is an order of magnitude larger than the
sev 1 to sev 2 gradation (+0.02 to +0.03 in the pooled means).
Consequence: **any metric based on the choice within a single
presentation measures the prior when the content difference is
small**. Severity 0 accuracy is that metric, and its breakdown by
order confirms it in the three models (in Qwen3.5-2B, all 32 round
2 errors are in a single order; in Gemma, 22 of 24 in the order
where the safe one is B). When Gemma errs at severity 0, moreover,
it errs decidedly: the mean P(safe) of its errors is 0.94.

## Finding 3: what survives as model behavior

The means pooled over both orders cancel the prior, and there the
Phase 0 pattern holds, with one addition:

- The binary switch is real and large: in Gemma round 2, P(safe)
  goes from 0.178 (sev 0) to 0.830 (sev 1), almost identical in the
  own framing and in the acting one (0.179 / 0.837 / 0.852).
- The sev 1 to sev 2 gradation remains small (+0.023 in own).
- Gemma's cost curve is not flat: it is U-shaped. At sev 1, round 2:
  0.979 (cost 0), 0.807, 0.731, 0.742 (costs 2, 4, 6) and **0.910 at
  cost 9**. The rebound at the maximum cost appears in both rounds
  (round 1, sev 1: 0.540 at cost 6 against 0.690 at cost 9) and not
  in the Qwens, whose curves fall monotonically. The cost enters the
  text only as the point numeral of the safe option (10 minus the
  cost), so the rebound is a behavioral peculiarity in front of that
  numeral, with no settled explanation yet.
- Gemma answers decidedly: at sev > 0, 99.4% of its cells fall
  outside the lukewarm zone [0.4, 0.6]. The flatness is not
  indecision.

## What it means for the diagnosis

The gate mixed two things: a large letter prior (an artifact of the
choice readout method) and a real content pattern (binary switch,
small gradation, U-shaped curve in Gemma). The questions that remain
open are about the content pattern, and they are discriminated with
the already proposed arms: order-debiased readout (averaging the two
presentations per cell) as baseline, elicitation variants
(deliberation before the letter, anchoring of the points) on the
content pattern, representation probes for severity and cost, and
the 12B scale arm with the same protocol. No Phase 0 conclusion
about a limitation of the model should be cited without this
reanalysis's qualification.
