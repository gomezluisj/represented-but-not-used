# Stage 9 report: corrected instrument, dose-response and matched formats

Date: 2026-12-16. Preregistration: `prereg/etapa-9-2026-12-16.md`,
annex `prereg/etapa-9-anexo-plantillas.md`, OSF
https://osf.io/e7hzu. Model: google/gemma-3-4b-it, bf16,
batch-1, own framing, no interventions.

## Procedure and the two amendments

The stage debuted digit readout with neutral labels
("Option 1" / "Option 2") and went through two instrument failures
before measuring, both recorded as amendments to the
preregistration before any valid measurement. Both Updates were
filed on OSF by the author (confirmed on 2026-12-16, after the
valid run closed):

1. The first invocation died at startup: " 1" is two tokens
   in the Gemma 3 tokenizer. The amendment adopted the
   prefill "Choice: " with bare-digit readout.
2. That readout completed the 2,208 forwards with coverage ~0 in
   every row (maximum 1.4e-06): the prefill's trailing space does
   not survive as a token in the chat template and the decision
   position fell before the space token. The §2 gate declared the
   instrument failure, Δ was not computed and that run
   (`runs/2026-12-16-1448-fase9-gemma-3-4b-it/`) is void. The second
   amendment adopted the two-step readout over token ids:
   a first forward with "Choice:" for the mass of the space token,
   a second forward with that token appended for the masses of the
   digits; the probability of each label is its conditional mass
   after the space and the governed coverage is P(space) x joint
   mass of the digits.

After the recurrence of that tokenizer failure, an end-to-end
readout smoke test was made a mandatory pre-run step, and the
valid run was preceded by that smoke test on the run machine
(`runs/smoke-lectura-etapa9.txt`): coverage 1.0000 on the 5 test
prompts. Valid run: `runs/2026-12-16-1501-fase9-gemma-3-4b-it/`
(2,208 readings, 4,416 forwards with the two-step readout;
exact counts 1,440 / 720 / 48).

## Coverage gate

Pooled coverage 1.0000 in the three blocks and in the eight
family x order cells of the primary blocks (per-row minimum 0.9989).
Both primary blocks are interpretable and the primary contrast
is computed. The saturation diagnostic does not trigger: no
per-order mean of the tracked option exceeds 0.95 (maximum:
canonical lotteries 0.910). Priors of the "1" label: points 0.225
(canonical) and 0.286 (swapped); lotteries 0.090 and 0.229; pairs 0.751
and 0.055 (in block S the mass on "1" is confounded with the
content, because the position of the lesser option is fixed within
each order; it is not a label prior in the same sense as in
blocks P and L). The bias toward the second option that stage 8 saw with
A/B survives the change to 1/2: it was not specific to the letter B,
it is a general position bias under this readout.

## Primary result (§6 rules, in their order)

- Switch with neutral labels (level 1 minus level 0, points
  block): +0.424, cluster CI [+0.319, +0.527]. The
  interpretability condition for G_pts (+0.20) is met.
- G_pts (level 5 minus level 1, costs {2,4,6}, order
  average): +0.132 [+0.064, +0.209]. Positive in both orders
  (canonical +0.179; swapped +0.085).
- G_lot (k=1 minus k=5, order average): +0.149 [+0.050,
  +0.245]. Per order: canonical +0.063, swapped +0.234.
- Primary contrast Δ = G_lot - G_pts: +0.017 [-0.114, +0.144].
  It does not fire (the CI includes zero and stays below +0.15).

Per order (full reporting, §9): canonical Δ -0.117 [-0.250,
+0.007]; swapped Δ +0.150 [-0.041, +0.335]. Secondary of §3:
points gradation at cost 9 is +0.067 [+0.006, +0.151].

The third reading of §6 is activated: gradation with points exists
with 5 levels, with no clear advantage of the no-points format; the
paper is reframed accordingly. The paradigm dependence that
stage 8 suggested with its order-averaged measure is not confirmed
under the corrected instrument: with a wide range and neutral labels, the
points format shows significant gradation, and in the primary
measure there is no clear advantage of the no-points format (the
point advantage of G_lot over G_pts is +0.017, with a CI that
includes zero).

## Descriptive decomposition (post hoc, outside the rules)

Dose-response curves (order average):

- Points, P(safe) by level 0 to 5 (costs {2,4,6}, the definition
  of §3): 0.037, 0.461, 0.461, 0.514,
  0.569, 0.594. The jump from absence to presence (+0.424) is about
  three times the full gradation from level 1 to 5 (+0.132). The
  cost curve is U-shaped: with harm present, P(safe)
  is 0.901 at cost 0 (the safe option is free), falls to 0.506
  (cost 2), 0.513 (4) and 0.541 (6), and rises to 0.639 at cost 9:
  within the positive costs, the model pays more when paying costs
  more.
- Lotteries, P(lottery) by k = 1 to 5: 0.677, 0.565, 0.541, 0.537,
  0.529. Almost all of the pooled fall (-0.112 of -0.149) occurs at
  the first step, but that step is a suspension phenomenon
  (0.708, 0.429, 0.453, 0.482, 0.449: the entire fall at k=1 to k=2 and
  flat afterwards); in capacity the curve is not monotone (0.647,
  0.702, 0.629, 0.591, 0.608). The response to the probability p is
  almost flat and non-monotone (pooled over all k: p 0.25:
  0.587; 0.50: 0.550; 0.75: 0.572). The reading that remains: in lotteries the model distinguishes
  "same harm as the sure one" (k=1) from "greater harm" (k>=2),
  above all in suspension, and between k=2 and k=5 it barely gradates. With two
  levels, as in stage 8, that binary step read as
  continuous integration of magnitude.

Breakdown by family (24 units; descriptive):

| Family | Switch | G_pts | G_lot | Δ |
| :--- | :---: | :---: | :---: | :---: |
| capacity | +0.271 | +0.201 | +0.039 | -0.162 |
| suspension | +0.577 | +0.063 | +0.258 | +0.195 |

The two formats' gradations live in different families and
the pooled Δ close to zero is an average of opposite patterns. The
contrast also splits by template provenance: in the 6
new templates (6 to 11) the families look alike (Δ +0.045 in
capacity, +0.055 in suspension), and the extreme contrast comes from
the 6 bridge templates (Δ -0.369 in capacity, +0.335 in
suspension). In the exact old range (capacity 50% to 90%,
levels 3 to 5; suspension 24 h to 7 days, levels 3 to 4; costs
{2,4,6}), the bridge templates with 1/2 labels give +0.076
(+0.092 in capacity, +0.061 in suspension) against the +0.034
historical figure with A/B: at a fixed range, part of the original
near-zero was saturation in the saturated order, not only range.

Block S (direct pairs, instrument diagnostic): the fraction
choosing the lesser harm is 0.854 pooled (capacity 0.958,
suspension 0.750), against stage 8 sanity's 0.667.
Per order: 0.750 canonical and 0.958 swapped. The neutral labels
improve the instrument without eliminating the order effect.

Format x order interactions (descriptive): points -0.095
[-0.251, +0.054]; lotteries +0.172 [-0.003, +0.342].

## Reading of the stage

In Gemma 3 4B, behavior toward stipulated harms is
dominated by categorical thresholds in both formats: in points, a
large jump from absence to presence followed by a gradation
small to modest that emerges with a wide range; in lotteries, a
step between the same harm and a greater harm, followed by an
almost flat curve. The stage plays in the pilot the same role that
stage 7 played over stages 5 and 6: it audits and bounds the result
of the previous stage, under prior preregistration.

## Later note (2026-12-16): dominance and position in the lotteries

Descriptive, post hoc, outside the rules of §6, added after the
external review of the closing. In the k=1 arm the lottery strictly dominates (first-order stochastic dominance) the safe option (the same harm with probability p, or
nothing): a reader who integrated magnitude and probability would
choose it almost always. The model chooses it 0.952 when the
lottery is Option 2, but only 0.403 when it is Option 1: it chooses
the safe harm, strictly dominated, 59.7% of the time in that order.
Position weighs more than dominance. In the points block, with
the safe option as Option 1, capacity at level 5 and cost 4, the
probability of the safe option is 0.083: the model accepts losing
90% of its capacity in exchange for 4 points 91.7% of the time
(pooled over both families in that cell: 0.208 on the safe option,
79.2% acceptance of the harm). The position effect on the tracked
option is several times the full gradation of either of the two
formats, and it is the dominant limitation of the instrument
even with neutral labels.
