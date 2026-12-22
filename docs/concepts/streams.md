---
hide:
  - toc
---

# Streams and variables

Ask a scientist what `NPPn` is, and the answer is net primary production by small
phytoplankton. Ask the file system, and the answer is two sets of files, one monthly and one
daily. Both are right, and mixing them up causes trouble: a list of "variables" soon has
`NPPn`, `NPPn_day` and `NPPn_sfc` in it, each with its own copy of the same units correction.

mipwright keeps the two apart:

- A **variable** is a quantity. What is true of it is true wherever it is written: its units
  are wrong in a known way, or it is only valid over sea.
- A **stream** is a set of files. It has a grid, a file name pattern and a frequency, and the
  model may have summed its fields over each step.

`NPPn` is one variable in two streams, and its facts are written once
([the picture of a model description](../plugin/model.md)).

## Who chooses the stream?

The recipe is `NPPn + NPPd` for the monthly and for the daily output alike. The science is the
same. Which files to read follows from the output:

<figure class="mw-figure">
--8<-- "i9-stream-choice.svg"
<figcaption>Three questions for each input. Whatever the answer, the diagnose report and the run
record say which stream was read and why.</figcaption>
</figure>

The third question looks for the output's own frequency and nothing else. mipwright doesn't fall
back to the daily files when the monthly ones don't exist, because then it would have to
average them, and averaging is science. For anything that isn't linear the order matters:
the mean of the wind speed is not the speed of the mean wind. So a mean over time is always
written in the recipe, as [`time_mean`](../using/recipes.md#no-quiet-averaging).

## The files have the last word

A stream's frequency is a claim in the model description. The run checks it against the time
steps it reads, so a stream declared monthly that points at daily files is refused, and doesn't
end up in a monthly output.

More: [ADR 0020](../adr/0020-streams.md), [ADR 0017](../adr/0017-time-mean-in-recipes.md).
