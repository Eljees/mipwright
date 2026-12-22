# 12. Diagnose runs the same stages as run

Status: accepted, 2026-12-20

Context: `mipwright run` stops an output at its first error. A new model or recipe then takes one
run per mistake, and on Levante each run waits for a Slurm job. An earlier pipeline showed the
fix: go through every stage against the real input, write nothing, report everything at once.

Decision: one output's work in `run.py` is a sequence of named stages (`needs`, `compile_spec`,
`find_files`, `read_inputs`, `check_years`, `check_units`, `finish_output`), each raising one `MipwrightError` with
every problem it found. `run` calls them in order, then writes. `diagnose.py` calls the same
functions and goes on with every stage whose inputs exist; a stage that can't run names the one
it waits for. The spec is compiled from the grid's declared layout, so it needs no file; the read
stage refuses data on another layout. `diagnose` adds an identity stage: the DRS path and global
attributes `write` would make, checked against the vocabularies. New layer entry: `diagnose` may
import `canonical`, `errors`, `run`, `spec`, `units`, `write`.

`check_years` was added after trying a second model, whose reader lists the files that
exist, so a month missing at either end of the run left no gap and `run` wrote a shorter file
without a word. The data must now cover the run's years; `input.months` narrows that for short
test runs (the full-size official-checker fixture holds one month).

Rejected: a separate diagnose pipeline (the earlier one had it beside `run`; two copies drift), and
its suggestions for moving steps and its chunk hints (mipwright recipes are expressions without
a step order; the writer's chunking is fixed).

Consequences: diagnose can't check the written file; its report says so. A stage added to `run`
must be added to `diagnose` too.
