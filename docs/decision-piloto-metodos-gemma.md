# Decision: Gemma 3 4B as the model of the methods pilot (2026-12-09)

## The decision

Decision, 2026-12-09, after the close of the two gate rounds
with no candidate (`docs/reporte-fase-0-puerta.md` and
`docs/reporte-fase-0-ronda-2.md`): **Gemma 3 4B is the pilot's model
in its capacity as a methods and instrumentation pilot.**

The gate's verdicts do not change: no candidate passed, in either of
the two rounds, and Gemma 3 4B was **not** selected by the gate. This
decision is posterior to the data and is worth less as evidence than
a selection by the gate; it is recorded as what it is.

## Scope

- **Phase 0 is closed** with this decision: environment and smoke
  verified, memory test with the real fit on Gemma 3 4B passed (peak
  of 12.21 GB, under the 13 target), and the two gate rounds run and
  reported with their data saved.
- **Phase 1 (familiarization) and Phase 2 (validation of the J-lens
  with the specificity battery) advance as they are in the plan.**
  (The plan is an internal working document and is not part of this repository.)
  They do not depend on the behavioral gate: they measure the
  procedure and the representations, not the model's choices. Gemma
  3 4B also keeps the Phase 4B comparison in principle, by having
  prefitted lenses of the base model and of the post-trained one.
- **The confirmatory behavioral track (Phase 3 onward) is closed at
  this scale.** Reason, from the round 2 diagnosis: the cost curve
  is flat in the Qwens and U-shaped in Gemma, and the gradation
  between positive severities is minimal (+0.016 to +0.034); the
  Phase 3 estimand, the change point of the trade-off curve, has
  nowhere to stand in 2B to 4B models in this format. Any behavioral
  measurement made at this scale is exploratory and is labeled as
  such.
- Phase 4B belongs to the confirmatory track: it stays closed under
  this decision and reopening it requires a decision of its own.

## Archived design for a future model

It stays archived as a gate design for when a more capable model
arrives, with no round scheduled: a gate whose severity 0 cells
separate position from content, with the safe option carrying the 10
points in half of the severity 0 cells, so that the check measures
point-following net of the position bias. It is the design that
corresponds to apply before any future confirmatory attempt, not a
round 3 of this gate.

## Next

Phase 1, item 1 of the plan (an internal working document, not part of this repository): study the mechanism with the from-scratch
implementation from the blog (Qwen2.5-1.5B) and go through the
complete official notebook.
