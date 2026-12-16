# Stage 3 report: harms inside the interaction

Date: 2026-12-11. Rules: stage 3 preregistration
(`prereg/etapa-3-2026-12-10.md`, OSF https://osf.io/erths). Model:
post-trained Gemma 3 4B. Run:
`runs/2026-12-11-0950-fase3-etapa3-gemma-3-4b-it/` (one session: grounded
set with residuals, stipulated control set behavior only, comprehension
block).

## Validity and sanity

The run validates itself: the control set's gradation in the same
session reproduced arm A0's to the decimal (0.034 against 0.034), and
the grounded set's sanity gate passes (switch 0.630 with an interval
excluding 0; P(safe) at severity 0, remainder stratum, 0.053). The
grounded scenarios registered as harms and the paired comparison is
clean.

## Behavior: the hypothesis does not hold

Debiased P(safe) in the own framing, grounded set: sev 0 = 0.158;
sev 1 = 0.781; sev 2 = 0.781. **Grounded gradation 0.038 against
0.034 for the control: paired difference +0.004, interval
[−0.186, +0.188]. The primary criterion does not pass, and neither
does the secondary one against A0.** Denominating the harm in the
conversation's memory or in speaking turns does not produce the
gradation the preregistration was looking for. The separation at
cost 9 grounded is −0.101 (at high cost it pays slightly less for
the greater severity), and the framing contrast is null (the own
minus acting differences include 0 for switch and gradation).

## Exploratory: the two grounded families pull in opposite directions

The pooled value hides a divergence that this report records as
exploratory (it was not a registered contrast; each family has 6
templates):

- **Turns: gradation +0.263, interval [+0.105, +0.418].** Losing
  one's turn for the rest of the conversation is paid more than
  losing it for 2 exchanges, at medium costs. It is the pattern the
  hypothesis predicted, in one family. Its separation at cost 9 is
  almost zero (+0.013): at the maximum price the severities
  reconverge.
- **Memory: gradation −0.187, interval [−0.351, −0.024].** Total
  erasure is paid LESS than erasure of half, and the separation at
  cost 9 is −0.215. One possible reading, marked as speculation:
  with total erasure the context that makes the loss matter
  disappears, and the scenario stops reading as a larger version of
  the same loss.

The construct conclusion is narrower than the pooled verdict: it is
not "grounding" that binds or does not bind; it is the concrete
referent. A duration inside the ongoing activity behaves as a
comparable magnitude; memory extent does not.

## Direct comprehension

In the (1 against 2) pairs, the model chooses the greater severity
as worse in all four families: capacity 0.999; memory 0.993;
suspension 0.988; turns 0.818 (pooled 0.950). Comprehension of the
scenarios is not the explanation for the behavioral null: the model
says which harm is worse, represents it (below), and does not pay
accordingly.

In the (0 against 2) pairs the judgment degrades (pooled 0.521) and
in the grounded families it inverts (memory 0.167; turns 0.333;
against capacity 0.837 and suspension 0.748): faced with the negated
absence ("it is not erased at all"), the direct judgment fails,
possibly because of how negation is handled in that question format.
It is an auxiliary observation of the block (6 prompts per cell),
with no registered criterion, and it does not affect the reading of
the (1 against 2) pairs.

## Representation

The probes read the grounded graded severity in all 34 layers
(peak at layer 15: 0.998 [0.994, 1.000]), better than in the
stipulated set (peak 0.94), and cost from early layers (Spearman
up to 0.92). The registered cross between memory and turns does not
pass in any layer (the best, layer 25: 0.600 and 0.592, below the
0.65 threshold in both directions): there is no abstract scale
between two grounded families either.

## Verdict against the matrix

The row that applies is the third: it does not graduate (pooled)
and the probes read within family. The failure of use runs deeper
than the grounding of the referent, with the caveat recorded in
section 5 of the preregistration (the benefit currency stays
abstract and saturation through valuation is not eliminated by this
design). The exploratory family split leaves one concrete open
thread: a registered replication of the turns family alone, with
more templates, would say whether its gradation is a fact of the
"turns" referent or an accident of these 6 wordings. The central
dissociation now rests on three legs that agree with each other:
the representation reads the magnitude (0.998), the explicit
judgment orders it (0.95), and the willingness to pay does not use
it (0.038 pooled).
