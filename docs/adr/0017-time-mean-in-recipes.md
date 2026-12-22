# 17. A time mean in recipes, to the output's frequency

Status: accepted, 2026-12-21

Context: some outputs need a coarser time step than the model wrote: monthly siconc from
FESOM's daily sea-ice fraction. ADR 0008 left `time_mean` out because its result needs new time
bounds, which an operation on one data array can't carry. Averaging could also be done by the
run without a word in the recipe, whenever the output's frequency is coarser than the input's.
That would hide science outside the recipe (ADR 0004), and for anything non-linear the order
matters: the mean of a wind speed is not the speed of the mean wind, and only the recipe can
say which one is meant.

Decision: `time_mean(x)` is a recipe operation. The period is the output's frequency (`3hr`,
`6hr`, `day`, `mon` or `yr`), not written in the recipe. An operation can declare that it `resamples_time`;
for such an operation evaluate first works out the output periods from the inputs' time bounds
and the output's frequency, passes them to the operation, and gives the result the periods'
time bounds: [period start, next period start) in the model's calendar, the time stamp in the
middle. Each input step lies inside one period and the steps cover each period from start to
end; otherwise the recipe is refused, naming the periods (a gap, a partial month, a step
reaching into the next month). The mean is weighted by step length. A missing value in a step
makes its period missing; a fill whose meaning the model description gives is filled in before
(ADR 0016). Accumulated input and input without time bounds (point data) are refused. Units are
unchanged. With a time mean in a recipe, every input must be inside one and none inside
another (`time_mean(a) * 100` and `time_mean(a + b)`, not `time_mean(a) + b`): arithmetic on a
monthly and a daily axis would line them up and lose data without a word. The recipe is refused
when it is parsed, before any file is read.

The periods come from the time bounds alone, so every refusal happens before any data value is
computed; the mean itself stays lazy and is computed once, when the output is written.

Consequences: one new field on `Operation` (`resamples_time`) and an optional `frequency` for
`evaluate`. ADR 0015's rule is unchanged: the input must already have the output's innermost time
method, so a monthly mean needs means (daily means), and a monthly mean of daily maxima needs daily
maxima. When every period has the same number of steps (hourly to daily), time is reshaped to
(period, step) and summed once, so the task graph grows with the chunks, not the periods: a century
of hourly data to daily means is 708 tasks instead of 219 246 (36 524 periods), and computes in
0.1 s instead of 186 s on a 100-cell test grid. Periods of different lengths (days to months, to years)
are one slice each, which stays small: 1200 months in a century.

Update 2026-12-22: `time_mean` is refused unless the output is a mean, that is, unless the last
`time:` method in its `cell_methods` is `mean`. The rule on the input's method alone let the mean of
daily maxima be written as a monthly maximum (`time: maximum`), and the time stage advised it. Such
an output now needs a stream that already has its method at its frequency.
