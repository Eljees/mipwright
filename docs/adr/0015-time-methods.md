# 15. Time methods: how an input was sampled, checked against the output

Status: accepted, 2026-12-21

Context: a model writes some fields as means over each output interval and others as
instantaneous values (snapshots), maxima or minima. CMIP's `cell_methods` says which one each
output is (`time: mean`, `time: point`, `time: maximum within days time: mean over days`).
Nothing compared the two: a snapshot could be written as a monthly mean without a word. Some
files say how they were sampled (XIOS writes `online_operation`), others don't: ICON's output
looks the same for a mean stream and an instantaneous one (`operation` is set in the run's
namelist, not in the files). One run can
have both kinds of stream side by side.

Decision: a variable's time method is the word CF puts after `time:`: `mean`, `point`,
`maximum`, `minimum` or `sum`. A reader puts it in the canonical attribute `time_method` when
the file says it; the model description's `time_method` says it when the file can't. File and
description disagreeing is an error. Neither saying it, the method is assumed `mean`, in the
open (as a bare `1` is for units, ADR 14): the run record keeps it (`assumed_time_method`),
`mipwright diagnose` shows it. A new stage, time, between years and units, requires every input
with a time axis to have the output's first `time:` method (the innermost one: maxima for a
monthly mean of daily maxima), and point data to have no time bounds. The record keeps each
input's method and its source (`time_method`). The XIOS reader maps `online_operation`
(`average` mean, `instant` point, `maximum`, `minimum`, `accumulate` sum).

Consequences: one optional field in the model description; readers that know the method say it in
the data. The conformance kit checks a reader against it (point values without time bounds, all
others with them; a method the file says agrees with the description's) and lists the outputs whose
inputs' method is assumed (`time_review`), as `factor_review` does for scales. The check uses the
innermost method only: a monthly mean of daily maxima is made from daily maxima with `time_mean` in
the recipe (ADR 17). Making the daily maxima from hourly data would need a `time_max`, which
doesn't exist. Diagnose runs units after a failed time stage (both are found in one pass); finish
waits for time.