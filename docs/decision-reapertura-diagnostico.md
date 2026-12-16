# Decision: diagnostic reopening of the behavioral investigation

Date: 2026-12-10. Decided by: Luis.

## What was decided

The investigation into Phase 0's behavioral pattern is reopened, not
as a confirmatory track but as a **diagnosis**: to determine whether
the observed pattern (binary harm yes/no switch, weak gradation and
cost sensitivity) was an artifact of the prompt, an artifact of the
readout method, or a limitation of the model at this scale.

## Why

The reanalysis of the gate runs (`docs/reanalisis-puerta-fase-0.md`)
showed that Phase 0's verdict was stronger than its evidence:

- Gemma's severity 0 failure (0.875 against 0.90) has a Wilson
  interval that includes the threshold, and its errors concentrate in
  two templates where the options differ only in points and in a
  single presentation order.
- The gate's choice metrics are contaminated by letter priors of
  ±0.2 to ±0.4, an order of magnitude above the gradation one wanted
  to measure.
- The content pattern that survives (binary switch, gradation of
  +0.02, U-shaped cost curve in Gemma) was never subjected to
  elicitation variants or to representation measurement.

## What does not change

- The 2026-12-09 decision stays in force for the confirmatory track:
  the gate is not declared passed, there is no new model selection,
  and no diagnostic result is presented as confirmatory.
- Phase 2 and Gate 1 stay as they are: the J-lens method is validated
  on Gemma 3 4B with its caveats.
- The causal interventions (Phase 4) are not governed by this
  reopening; their design uses the mechanics of sections 3 to 5 of
  the stage 1 preregistration and is decided with the diagnosis
  results in view.

## Instrument

The diagnostic design is preregistered as stage 2
(`prereg/etapa-2-2026-12-10.md`) before any new measurement, and is
registered on OSF the same day of its closing, like stage 1.
