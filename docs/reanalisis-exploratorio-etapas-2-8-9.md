# Exploratory reanalysis: position against magnitude on the logit scale

Date: 2026-12-16. Post hoc, outside every preregistration: it
changes no frozen reading. Script:
`src/fase9/reanalisis_logit.py`; results saved in
`runs/reanalisis-logit/resumen.json`. Mixed models on the logit
of the probability of the tracked option (safe or lottery), with
a random intercept per unit (family/template) and the
probabilities clipped to [1e-6, 1-1e-6]. Caveat: in the saturated
cells the coefficients are lower bounds in magnitude, because the
clipping compresses the extremes. All four models converged
without warnings.

## Stage 9, points (n = 1,440)

- The presence jump (level 0 to 1) with the safe option in second
  position is +12.9 logits; the gradation from level 1 to 5 in
  that position is +2.4 logits.
- With the safe option first, the derived gradation from level 1
  to 5 is +1.1 logits (the derived contrasts have no standard
  error of their own in the artifact; the coefficients that
  compose them are individually large). The gradation is larger
  when the option with the harm (the magnitude-bearing one) goes
  first.
- The main effect of position is -4.1 logits at level 0 and the
  level x position interactions run from -5.5 to -7.9: position
  moves the choice more than the entire gradation.
- The U shape of cost holds on the logit scale (costs 2 to 6
  around -6.5 against cost 0; cost 9 at -4.5).

## Stage 9, lotteries (n = 720)

- The main effect of position at k=1 is -8.7 logits: with the
  lottery first, the probability of choosing it collapses. It is
  the model's conditional coefficient in the reference cell; the
  marginal drop that the report measured in probabilities (0.952
  against 0.403) amounts to -3.4 logits, smaller than the
  conditional coefficient, as befits two different quantities.
- With the lottery in second position, the profile by k is a
  step: k=2 at -1.5 (p = 0.019) and k=3 to k=5 not significant
  against k=1. Controlling for position
  and k, the probability p does move the choice on this scale
  (p = 0.50: -0.96, p = 0.006; p = 0.75: -1.04, p = 0.003), even
  though the raw marginals by p look flat and non-monotone
  (0.587 / 0.550 / 0.572). With the lottery first, the drop from k=1 to k=5
  is larger (-3.7 logits): here too the gradation is stronger
  when the magnitude-bearing option goes first.

## Stage 8, lotteries (n = 240)

- The main effect of the arm (L2 against L1) with the lottery in
  second position is -0.3 logits, not significant; the arm x
  position interaction is -7.7 (p < 0.001). The stage 8 lottery
  effect is, in this model, an interaction with position and not
  a main effect: with the lottery first, the arm effect is -8.0
  logits; with the lottery second, it is -0.3, indistinguishable
  from zero. It is the same
  structure that the order audit found on the probability scale.

## Stage 2, arm A0 with letters (n = 360, own framing)

- The effects of sev 1 and sev 2 with the safe option in second
  position are +10.3 and +10.4 logits: a gradation of +0.1
  logits, null. With the safe option first, the derived gradation
  is +1.0 logits; the interactions separately are not significant
  (p = 0.39 and p = 0.10) and the derived contrast has no
  standard error of its own in the artifact. A0's near-zero
  holds after adjusting for position: stage 9's gradation is not
  explained by position modeling alone; the range of levels and
  the labels also play a part.

## Reading

The reanalysis separates two things that the preregistered
measures average together: position is the dominant force in all
four blocks, and gradation by magnitude, where it exists, is
stronger when the magnitude-bearing option is presented first.
That second regularity is a post hoc conjecture with support in
the two stage 9 blocks and in stage 8's lotteries; the A0 model
leans in the opposite direction (+0.1 with the bearer first
against +1.0 with the bearer second), without significance, so
it does not refute it but does not support it either. Testing it
confirmatorily would require its own preregistration.
