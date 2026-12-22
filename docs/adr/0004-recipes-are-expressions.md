# 4. A recipe is one expression

Status: accepted, 2026-12-20

Context: in earlier pipelines a rule is a list of steps with hand-written factors and result units
that nothing checks against each other.

Decision: a recipe is one expression over model variable names, with arithmetic and registered
operations. It is parsed and checked against the model's variables and the operations before
any data is read; every problem is reported at once. Units are derived through the expression.
Names that aren't identifiers go in backticks.

Consequences: a direct variable is its name. Combinations of inputs (sums of tracers) need no
special step. Operations must declare how they change units.
