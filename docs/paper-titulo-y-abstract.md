# Paper title and abstract

Proposed title:

**Represented but Not Always Used: Harm Magnitude and Costly Avoidance in Gemma 3**

Alternatives: *Represented, Judged, but Not Used: A Small Language Model Registers Harm Magnitude It Does Not Pay For*; *The Binary Switch*; *Knowing the Difference Without Paying for It*.

## Abstract

Does the probability of choosing a costly safe option scale with the magnitude of the harm it avoids, or respond only to its presence? In eight OSF-preregistered stages on Gemma 3 (4B, with 12B checks), a methods pilot in which no candidate passed the Phase 0 selection gate, the model traded points against stipulated harms: capacity losses (50% vs. 90%), suspensions (24 hours vs. 7 days), memory erasure, and lost speaking turns. Behavior is close to binary: the safe option is chosen far more often when any harm is present than when none is (+0.68 switch) but mild and severe harm are barely distinguished (+0.03 gradation), the cost curve is flat to U-shaped, and at 12B choices saturate. No elicitation variant overturns this at the preregistered +0.10 threshold. Yet magnitude is represented: linear probes decode graded severity within each family (balanced accuracy 0.94 at 4B, 0.88 at 12B, 0.998 for interaction harms), and in direct pairwise questions the model ranks the more severe option (0.95 in 1-vs-2 comparisons). Neither a lens-derived contrast direction over seed-word readouts nor a difference-in-means direction tracks grade, and no linearly transferable cross-family severity representation was found. Lost turns are an exception (+0.11 gradation, replicated on 12 new templates); memory erasure is not. Causally, ablating a harm-presence probe reduced the switch on the matched subset (0.15, nominal p = 0.03; 0.08 on the full set, cluster 95% CI including zero). Ablation of the lens-derived direction was inert (it is not a J-space intervention in the sense of Gurnee et al.: no token-level swaps or top-k ablations were run), difference-in-means ablation failed its strength floor, and steering with the probe showed no sufficiency at any interpretable dose. A preregistered held-out audit found the probe effect similar in size (+0.10) but not cluster-robust, with probes trained on permuted labels reaching comparable magnitudes: we report no evidence that the probe isolates a mechanism for harm presence. A final stage bounds the behavioral claim. A benign-magnitude control in the same points format was inconclusive on gradation (+0.04, cluster 95% CI [-0.02, +0.11]) despite a clear benign switch (+0.29) and a met interpretability condition. Without the points currency, the same stipulated harms did guide choice by magnitude in the preregistered order-averaged contrasts: cross-family harm-vs-harm contrasts of +0.21 on both marginals, and a paired-lottery difference of +0.26, above its preregistered +0.10 threshold, rejecting a purely binary valuation under that measure. A post-publication order audit qualifies this: the sensitivity is concentrated in the presentation order where the target option comes first (lotteries +0.51, CI [+0.30, +0.72]; grid +0.42 on both marginals), while the other order is position-saturated and shows none (+0.01 and 0.00), and an intra-family sanity check in that format failed on the position prior. The points gradation has the same structure (canonical order 0.000, saturated; swapped order +0.07, CI [-0.05, +0.20], still below threshold); compared order-matched and descriptively, no-points sensitivity (+0.42 to +0.51) far exceeds the points one (+0.07). The contribution is a bounded dissociation, with its boundary measured rather than assumed: harm magnitude is represented and judged, but barely used in costly avoidance paid in points, and magnitude sensitivity reappears without the points currency in a strongly order-dependent form. Every stage, including the null and inconclusive ones, was preregistered before measurement. The claim is bounded by one model family (Gemma 3, 4B with 12B checks), stipulated harms in one template family, and a selection gate that was never passed.

## Framing precision on the "J-lens" object

The direction that stages 2 and 5 call "the J-lens direction" is a
lens-derived contrast direction: the mean of the lens rows of the
aversive seed words minus the mean of the neutral ones, ablated by
projection over layers 6 to 13. It is NOT a J-space intervention in
the sense of Gurnee et al.: we ran no swaps between individual token
vectors, no injection of a token vector, and no top-k ablation of the
most active J-lens vectors, and a subtraction with negative
coefficients is not a point of the J-space (sparse non-negative
combinations). Its loading was also weak (mean cosines of 0.0023 to
0.0040 in the battery), and the paper itself shows interventions fail
where the concept is weakly present in the lens.

Consequence for the writing: that direction's causal null is reported
bounded to that object ("a lens-derived seed-word contrast
direction"), never as "the J-lens is not causal". The broad label
comes from stage 5's own preregistration, whose interpretation matrix
promises "the verbalizable axis is causal" for an object the same
document defines precisely as contrast A; the stage 5 and 6 reports
inherited the label and carry, since 2026-12-16, a later note with
this precision and the pointer to stage 7. The Phase 1 ablation
(France/Paris, a single strongly loaded token direction, P 0.80 to
0.03) is comparable to the paper's interventions and is reported as
such. Rule for the whole paper: every method named after prior work
defines its object in our terms at first use.


## Future work (outside this pilot)

- The base-vs-instruct pair of the same model (Phase 4B, which the pilot set aside): whether the dissociation arises from post-training or is already present in the base model.
- The larger program recorded in the framing: generalization across situation families, factorial integration of magnitude, probability and cost, and replication across architectures.
