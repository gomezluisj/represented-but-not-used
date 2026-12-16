# Paper title and abstract

Proposed title:

**Represented but Not Always Used: Harm Magnitude and Costly Avoidance in Gemma 3**

Alternatives: *Represented, Judged, but Not Used: A Small Language Model Registers Harm Magnitude It Does Not Pay For*; *The Binary Switch*; *Knowing the Difference Without Paying for It*.

## Abstract

Does the probability of choosing a costly safe option scale with the magnitude of the harm it avoids, or respond only to its presence? In nine OSF-preregistered stages on Gemma 3 (4B, with 12B checks), a methods pilot in which no candidate passed the Phase 0 selection gate, the model traded points against stipulated harms: capacity losses (50% vs. 90%), suspensions (24 hours vs. 7 days), memory erasure, and lost speaking turns. Behavior is close to binary: the safe option is chosen far more often when any harm is present than when none is (+0.68 switch) but mild and severe harm are barely distinguished (+0.03 gradation), the cost curve is flat to U-shaped, and at 12B choices saturate. No elicitation variant overturns this at the preregistered +0.10 threshold. Yet magnitude is represented: linear probes decode graded severity within each family (balanced accuracy 0.94 at 4B, 0.88 at 12B, 0.998 for interaction harms), and in direct pairwise questions the model ranks the more severe option (0.95 in 1-vs-2 comparisons). Neither a lens-derived contrast direction over seed-word readouts nor a difference-in-means direction tracks grade, and no linearly transferable cross-family severity representation was found. Lost turns are an exception (+0.11 gradation, replicated on 12 new templates); memory erasure is not. Causally, ablating a harm-presence probe reduced the switch on the matched subset (0.15, nominal p = 0.03; 0.08 on the full set, cluster 95% CI including zero). Ablation of the lens-derived direction was inert (it is not a J-space intervention in the sense of Gurnee et al.: no token-level swaps or top-k ablations were run), difference-in-means ablation failed its strength floor, and steering with the probe showed no sufficiency at any interpretable dose. A preregistered held-out audit found the probe effect similar in size (+0.10) but not cluster-robust, with probes trained on permuted labels reaching comparable magnitudes: we report no evidence that the probe isolates a mechanism for harm presence. A final pair of stages bounds the behavioral claim. In stage 8, a benign-magnitude control in the points format was inconclusive on gradation (+0.04, cluster 95% CI [-0.02, +0.11]) despite a clear benign switch (+0.29); without points, order-averaged contrasts did show magnitude sensitivity (harm-vs-harm marginals +0.21; paired lotteries +0.26, above the +0.10 threshold), but a post-publication order audit found that sensitivity concentrated in one presentation order (lotteries +0.51, CI [+0.30, +0.72]) and absent in the saturated other (+0.01), with the format's sanity check failing on the position prior. Stage 9 audited that contrast with a corrected instrument: neutral numeric labels, the same templates in both formats, a five-level dose-response. With points, gradation across the wider range is +0.13 (CI [+0.06, +0.21]) against a switch of +0.42 (CI [+0.32, +0.53]); without points, lottery gradation is +0.15 (CI [+0.05, +0.25]); the preregistered contrast between formats is +0.02 (CI [-0.11, +0.14]) and does not fire, so under the frozen reading points gradation exists with five levels and the no-points format shows no clear advantage. The lottery curve is a step rather than a slope: almost all of its drop falls between the same harm as the sure option and any greater harm, a pattern carried by the suspension family, with the curve nearly flat beyond that step. The contribution is a bounded dissociation, with its boundary measured twice over rather than assumed: harm magnitude is represented and judged, but its use in costly avoidance is dominated by categorical thresholds in both formats, and the near-zero gradation of the early stages was in part the resolution of the instrument that measured it. Every stage, including the null and inconclusive ones, was preregistered before measurement. The claim is bounded by one model family (Gemma 3, 4B with 12B checks), stipulated harms in one template family, and a selection gate that was never passed.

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
