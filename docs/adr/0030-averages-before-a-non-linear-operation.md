# 30. A warning when averages reach an operation that is not linear

Status: accepted, 2026-12-23. Extends ADR 17 and ADR 26.

Context: `wind_speed`, `relative_humidity` and `specific_humidity` are not linear, so the average
has to come last (ADR 26). Nothing checked it. A wind of 5 m/s that turns round every day has a
monthly mean speed of 5 m/s, but `wind_speed(time_mean(u), time_mean(v))` gives 0.16 m/s, with the
right units, time axis and attributes. `wind_speed(u, v)` on monthly means has the same problem, and
there the recipe looks right.

Decision: an operation says whether it is `linear`; the three above say no. The time stage warns
when such an operation

- has a `time_mean` inside one of its arguments, at any depth, or
- gets an input whose values are a mean, maximum, minimum or sum over more than an hour, by the time
  bounds.

`diagnose` shows the warning and the stage stays `ok`. `run` writes the output, shows the warning in
its report and keeps it in the run record (`averaging_order`).

It is not a refusal, because monthly means may be all a model wrote, and then the approximate output
can be better than none. Someone has to decide that, and the warning tells them there is a decision.

The hour is a judgement. A mean over one model step is as good as an instantaneous value, but files
don't say how long a step is. AWI-ESM3's is an hour, and its recipes rely on hourly means (ADR 26). In
a model with shorter steps an hourly mean is an average of several, and passes without a warning.
Instantaneous input never warns.

Rejected: refusing, for the reason above. Taking an operation for not linear until it says so: every
plugin's `scale`-like operation would warn, and people would stop reading warnings.

Consequences: a plugin's operation gives no warning until it sets `linear=False`. Two cases are known
and left out. A product or quotient of two averaged inputs (`a * b`) isn't linear either, but a recipe
can't say whether both vary in time, and `x * 1000` must not warn. `above_surface` with monthly mean
pressure is approximate too, and documented as such (ADR 25). None of AWI-ESM3's recipes warns.
