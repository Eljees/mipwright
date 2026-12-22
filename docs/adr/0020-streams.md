# 20. Streams: what a model writes, apart from what it is

Status: accepted, 2026-12-21

Context: each entry under `variables` in a model description mixes two kinds of fact. Some are
true of the quantity in every file it is in: units and their corrections, mask, what a missing
value means, what its levels are where it has levels. Others are true of one set of files: the
file pattern, the grid, how often and how it was sampled (`time_method`, `accumulated`). Models write one quantity to several sets of files, and many quantities to one set, so
with one entry per variable both kinds are repeated:

- awiesm3: `NPPn` and `NPPn_day` repeat their `units_correction`; the daily entries share theirs
  through YAML anchors, a YAML trick standing in for what the format can't say. A unit fixed in
  the monthly entry stays wrong in the daily one, without a word.
- A model that writes many variables to one file repeats the same `grid`, `files` and
  `time_method` in each of them; the stream itself appears only in a comment.
- Recipes name the file set, not the quantity: `NPPn_day + NPPd_day` for daily intpp, where the
  monthly recipe says `NPPn + NPPd`. The science is the same; the recipe text is not.

Models describe their output the same way, as a set of files that holds some fields, sampled
one way: an XIOS `file_def`, an ICON `output_nml`, FESOM's io namelist. Model writers have that
in front of them when they write a description.

Decision: a model description has `streams` and `variables`.

A stream is a set of files the model writes: `grid`, `files`, `frequency` (a CMIP frequency:
`1hr`, `day`, `mon`, ...), and, where they hold for all of its fields, `time_method` and
`accumulated`. Its file pattern may hold `{variable}`, the name in the files.

A variable is a quantity: its name in the files (`variable`, ADR 0019), `units`,
`units_correction`, `mask`, `missing_means`, `level_kind`, and the streams it is in (`streams`, a
list). `level_kind` stays with the variable because FESOM's monthly files mix fields with and
without levels under one pattern; it applies in a stream whose files give the variable levels
(`PhyC` in the monthly files), and not in one that gives none (the daily surface files).

```yaml
streams:
  fesom_mon:
    grid: core3
    files: fesom/{variable}.fesom.{year}.nc
    frequency: mon
    time_method: mean
  fesom_day:
    grid: core3
    files: fesom/{variable}_day.fesom.{year}.nc
    frequency: day
    time_method: mean
variables:
  NPPn:  # net primary production, small phytoplankton, vertically integrated
    streams: [fesom_mon, fesom_day]
    units_correction:
      found: mmolC/m2/d
      units: mmol m-2 d-1
      reason: REcoM writes the element into the unit (mmolC is mmol of carbon); CF units can't name it
```

A fact is said once, where it is true. A stream fact is not allowed on a variable, nor a
variable fact on a stream: the description is refused, naming the key and where it belongs.
Sharing a units correction across streams is safe: it applies only while a file still says
`found`, so a stream whose files say something else is left alone.

Recipes name the variable (`NPPn + NPPd`). Which stream serves it, for one output:

1. the variable is in one stream: that stream;
2. otherwise the stream whose `frequency` is the output's;
3. otherwise the recipe names it (`NPPn@fesom_day`), e.g. inside `time_mean` for a monthly output
   from daily files. The run doesn't average behind the recipe's back (ADR 0017), so it doesn't
   pick a finer stream either: with no stream at the output's frequency and none named, the
   recipe is refused, naming the variable's streams.

The stream's `frequency` is a declared fact, so the selection is made before any file is read;
the run checks it against the time bounds it reads and refuses a mismatch. The choice goes into the run record and
diagnose (`NPPn: fesom_day, the output's frequency`).

The core resolves a variable in a stream to one `ModelVariable` with both kinds of fact, as it
has today. Readers, `FileFinder`s, the run's stages after the recipe, run records and the
conformance kit get what they get now; readers don't change.

Consequences:

- The example description is rewritten. awiesm3's 15 `_day`/`_sfc` entries go: 6 become one
  more stream of a monthly variable (`NPPn`, `NPPd`, `PhyC`, `DiaC`, `PhyChl`, `DiaChl`), 9 become
  variables of their own, and the YAML anchors go. The daily recipes read like the monthly ones.
- The old form (grid and files on each variable) is not kept as a shorthand: two forms would
  double the docs and the checks, and nothing is published yet. A variable in a file of its
  own is a stream with one field, or uses `{variable}` in a stream shared with others.
- A per-variable exception to a stream fact (one field of a stream sampled differently) is not
  allowed. If a model needs it, that field is in a stream of its own.
- Recipes don't mix streams of different frequencies outside `time_mean`; ADR 0017 already
  refuses it.

Made possible, not decided here:

- A conformance check that compares two streams of one quantity (the monthly mean of the daily
  stream against the monthly stream), which catches a wrong `time_method` or units fact.
- A command that drafts a description from a run's output: fields and their names from the
  files, frequency and time method from the time bounds, levels from the dimensions, grouped
  into streams. The model writer reviews it and adds what only a person knows (units
  corrections, signs, reasons).
