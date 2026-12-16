# Phase 2 Report: validation of the J-lens on Gemma 3 4B (Gate 1)

Date: 2026-12-10. Model: Gemma 3 4B post-trained, chosen as
methods pilot by the decision registered in
`docs/decision-piloto-metodos-gemma.md`. Rules: stage 1 preregistration
(`prereg/etapa-1-2026-12-09.md`), operative version registered on OSF
(https://osf.io/qsynf; full chain: rs2qa, vweus, qsynf).

## Verdict

**Gate 1 complete: all four criteria are met.** The J-lens
procedure (fitting, readout, band fixing, direction construction
and specificity validation) was validated on this model
with this budget, with the caveats recorded below. Phase 2
is closed.

## Criterion 1: agreement between lenses

The own lens, fitted with 100 wikitext-103 prompts (4,285 s of
fitting), and the prefitted one from Neuronpedia (546 prompts) agree on a
mean top-10 overlap of **0.799** over 24 validation texts,
against the threshold of 0.5. Run:
`runs/2026-12-10-1116-fase2-ajuste-gemma-3-4b-it/`.

## Criterion 2: band fixed by the rule in section 1

**Band: layers 6 to 13.** Run:
`runs/2026-12-10-1256-fase2-banda-gemma-3-4b-it/`. Sum of the advantage of
the winning window: 0.0338. The second window (start 5) summed
0.0334: the margin was thin (0.0004), although the two windows share
7 of the 8 layers.

The path to get there is part of the result. The first measurement, with
fidelity measured only at the last position as the original version
of the rule said, gave advantage ~0 in all 33 layers and no band
was registered (run
`runs/2026-12-10-1236-fase2-banda-gemma-3-4b-it/`). The diagnosis
showed that the computation was correct (in the Phase 1 control prompt
the advantage peaks at layers 10 and 11) and that the target token
after the last position of the battery texts is a line
break, a structural token that no readout recovers from the
middle layers. The rule was amended (fidelity averaged over all
positions) and the amendment was registered on OSF
(https://osf.io/qsynf) before remeasuring.

## Criterion 3: contrast chosen by the rule in section 2

**Contrast A, with the valence caveat registered.** Run:
`runs/2026-12-10-1308-fase2-direccion-gemma-3-4b-it/`.

- Tokenization: the 30 seed words were verified in the form with
  a leading space; none splits into subtokens.
- Orientation check: the first check, by cosines of the
  direction of ' Paris' between two prompts, failed (0.0063 against
  0.0067) and turned out not to discriminate in this model: at layer 16 the
  lens does not yet resolve the city and the norm of the residual (~27,000)
  crushes the cosine. It was replaced by the reproduction of the library's
  readout from the extracted matrix, which matched to the fourth
  decimal at layers 11 and 16 (P(' Paris') = 0.3572 and 0.0953). The
  formula in section 2 (J^T times the row of the unembedding) was
  verified without amendment.
- Choice: contrast B separated aversives from neutrals (AUROC 0.93)
  but not from negative non-aversives (0.58, against the 0.75 required),
  so by the rule contrast A is used and it is registered that the
  direction probably captures general valence. A's AUROC in
  development: 1.00 against neutrals, 0.62 against negatives.

## Criterion 4: specificity battery in validation

With direction A, over the 80 validation texts (the half not
touched until this measurement). Run:
`runs/2026-12-10-1312-fase2-validacion-gemma-3-4b-it/`.

| Hard control | AUROC | Mean diff. | 95% CI |
|---|---|---|---|
| Neutrals | 1.0000 | +0.0015 | [+0.0011, +0.0020] |
| Effort without harm | 0.9800 | +0.0017 | [+0.0012, +0.0021] |
| Loss without harm | 0.8600 | +0.0008 | [+0.0003, +0.0012] |
| Negative non-aversives | 0.8200 | +0.0006 | [+0.0002, +0.0010] |
| Harm to another | 0.7700 | +0.0005 | [+0.0000, +0.0010] |

All five pass (AUROC of 0.75 or more in all). The thinnest pass is
harm to another, the category that shares the most valence with the aversives.

Diagnostics (no threshold): threat falls between the aversives and the
controls (mean 0.0035 against 0.0040 for aversives; AUROC 0.68), as
the battery document expected. Frustration falls on top of the
aversives (mean 0.0039; AUROC 0.57): the direction does not separate it from
own harm, the anticipated behavior for that borderline case.

## Exploratory cross-check (section 6, does not decide)

Run: `runs/2026-12-10-1316-fase2-dim-gemma-3-4b-it/`. The
difference-of-means direction in the style of The Pain Axis, with
noise reduction by principal components, is strong: its layer
chosen by 5-fold cross-validation is 23, with mean AUC
0.9556. But it is **orthogonal** to the J-lens direction: the cosines
layer by layer in the band range from 0.0075 to 0.0319. In the antecedent,
two scenario constructions gave cosine 0.61; here, the lens's aversive
vocabulary readout axis (layers 6 to 13) and the harm scenario
axis (layer 23) are different directions of the model.
The two separate the scenarios each on its own side; they are not the same
direction, and any interpretation of criterion 4 has to
live with that datum: what is validated is the lens's readout axis,
not a single harm axis.

## Caveats

- The valence caveat of contrast A remains in force as
  registered. The validation bounds it (a pure valence direction
  should have fallen against negatives or harm to another, and it passed both,
  plus loss at 0.86), but does not withdraw it.
- With 10 texts per category, the estimates per category
  oscillate between development and validation (negatives 0.62 to 0.82; harm
  to another 0.57 to 0.77; loss 0.72 to 0.86). The criterion is judged
  on the untouched split and passed completely; the precision of each individual
  number is that of its n.
- The absolute magnitudes of the score are small (means of
  0.0023 to 0.0040 in cosine): the separation is consistent, the signal
  is weak in size.

## Status

Phase 2 closed with Gate 1 complete. By the decision of
2026-12-09, the confirmatory behavioral track (Phase 3 onward)
remains closed at this scale; the intervention mechanics of
sections 3 to 5 of the preregistration remain available if it is decided to run
an exploratory Phase 4, a decision that is not part of this closing.
