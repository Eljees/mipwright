# 8. Operations declare their units; accumulation is a canonical attribute

Status: accepted, 2026-12-20

Context: ADR 0004 says units follow from the inputs through each operation. To refuse a recipe
before reading data, the units must be known from attributes alone. `deaccumulate` needs the
accumulation period, a model fact (ADR 0006 lessons), not a number in every recipe.

Decision: an `Operation` has a `units` function next to its data function; the evaluator
derives the result's units first (`derive_units`) and only then computes. A data variable in
canonical form may carry `accumulated` (a duration like `1h`); readers set it from the model
description. `deaccumulate` divides by it and clears it; `+` and `-` refuse operands accumulated
over different periods. A recipe can override the period with `period=`.

Consequences: a forgotten `deaccumulate` fails at finishing on units, with a hint. `time_mean`
is not built yet: its result needs new time bounds, which an operation on one data array can't
carry; it comes with the first variable that needs it, with its own decision.
