# 22. No means from instantaneous samples

Status: accepted, 2026-12-21

Context: a model can write a field as instantaneous values (time method `point`, ADR 0015) where
the data request asks for a time mean. We met it with sea surface height, written as one
snapshot a month, on the 1st at 00:00, where CMIP7 asks for
`ocean.zos.tavg-u-hxy-sea.mon.glb`. ADR 0015 refuses point input for a mean output, and
`time_mean` (ADR 0017) refuses input without time bounds, which point data never has. The question
was whether a mean of samples may stand in for a time mean. A mean of frequent samples (hourly
values to a monthly mean) is close to a true mean, and CF can say how the samples were taken
(`cell_methods` with `(interval: ... comment: ...)`). A mean of one sample a month is not a
mean at all, and a snapshot on the boundary between two months belongs to neither. No input we
have holds dense instantaneous samples of a field CMIP wants as a mean; CMIP7's point outputs
(`tpt`) are made from point data already.

Decision: a mean output is made from mean input only. Point input for a `time: mean` output stays
refused, and `time_mean` stays refused for point data. The refusal says what to do instead: have
the model write means (ICON: `operation = "mean"` in the stream's output_nml), or use the output's
point (`tpt`) version where the data request has one. A model description can't override this
(no flag "point may stand in for mean"): that would put a science choice outside the recipe
(ADR 0004).

Consequences: nothing new in the core; the two refusal messages point here. A monthly mean
of `zos` can't be written from monthly snapshots. If a model with dense instantaneous samples
turns up, the path is a separate recipe operation `sample_mean(x)`, not a change to `time_mean`:
samples in [period start, next period start), the period bounds on the result as with
`time_mean`, a minimum number of samples per period (taken from CMIP's guidance, not guessed),
and the run record and `mipwright diagnose` saying "mean of N instantaneous samples". Whether
the official checker accepts a `cell_methods` with an `(interval: ...)` note has to be tested
then; if not, the note goes in `comment`. That is a new decision, made with real data.
