---
hide:
  - toc
---

# 2. Describing the model

`model.yaml` says what the model writes. It holds facts, not code, and each fact is written
once, in the place where it is true. Some facts are about a set of files: these files are
monthly, on this grid. Those belong to a **stream**. Others are about a quantity, wherever it is
written: this field's units are wrong in a known way. Those belong to a **variable**. Streams sit
on **grids**.

<figure class="mw-figure">
--8<-- "i5-model-anatomy.svg"
<figcaption>Part of AWI-ESM3's description. A variable is in one or more streams, and a stream
is on a grid. <code>NPPn</code> is written monthly and daily, so it is in two streams. Below
each part are the facts that belong there.</figcaption>
</figure>

Start from what the model was told to write, not from a directory listing. For AWI-ESM3 that is
XIOS's `file_def`. For other models it's the output namelist.

## The top

```yaml
name: awiesm3-lr
calendar: gregorian
reader: xios
```

The name is what run files refer to. The reader is the one registered under that name
([step 1](package.md)).

The calendar is the one the model ran with. mipwright compares it with the calendar in the files
and refuses the run when they differ, because then one of the two is wrong.

## Grids

```yaml
grids:
  oifs_remapped:
    provider: in_file          # the coordinates are in every file
    layout: regular            # lat, lon
    label: g271                # the grid's registered CMIP7 label
    description: OpenIFS TCO95 interpolated by XIOS to 400 longitude x 192 latitude points
  core3:
    provider: fesom_mesh       # built from FESOM's mesh files
    layout: unstructured       # cells
    label: g236
    levels: {olevel: depth_coord}
    fields: [cell_area, level_area, level_thickness, cell_thickness]
    description: FESOM2 CORE3 unstructured mesh (220509 nodes, 47 z-levels)
```

`label` must be a grid label CMIP7 knows, and `description` goes into each written file's `grid`
attribute. `levels` says what CMIP7's generic ocean level (`olevel`) is on this grid: depth.
`fields` lists what the grid provider can give besides coordinates. Recipes use those like
variables, which is how fixed fields such as `areacello` are made.

`core3` doesn't say where the mesh files are, because that differs by machine. The run file does, in
`input.grids`.

A third grid, `oifs_native`, holds the daily extremes on OpenIFS's own grid.

## Streams

```yaml
streams:
  oifs_1m:
    grid: oifs_remapped
    files: oifs/atm_remapped_1m_{variable}_{year}-{year}.nc
    frequency: mon
  oifs_1m_accumulated:         # the same files, for fields summed over each model step
    grid: oifs_remapped
    files: oifs/atm_remapped_1m_{variable}_{year}-{year}.nc
    frequency: mon
    accumulated: 1h
  fesom_mon:
    grid: core3
    files: fesom/{variable}.fesom.{year}.nc
    frequency: mon
```

- `files`: the pattern, relative to the run's input directory. `{year}` is the year and
  `{variable}` the variable's name in the files. For a pattern this can't express, see
  [finding a year's files](reader.md#finding-a-years-files).
- `frequency`: `1hr`, `3hr`, `6hr`, `day`, `mon` or `yr`. The run checks it against the time
  steps it actually reads.
- `accumulated`: the period over which a field is summed. OpenIFS's radiation fields are summed
  over each one-hour model step. That is a fact about how these files were written, so it sits
  on the stream, and `oifs_1m_accumulated` exists just to say it.
- `time_method`: how the fields were sampled in time (`mean`, `point`, `maximum`, `minimum`,
  `sum`). AWI-ESM3 never sets it, because XIOS writes it into every file
  (`online_operation`) and the reader passes it on. Set it where your files don't say. If
  nobody says, a field is read as a mean, and the run tells you it assumed that.

A field sampled differently from the rest of its stream doesn't belong in that stream. Give it
a stream of its own.

## Variables

Most variables need only their streams:

```yaml
variables:
  2t:
    streams: [oifs_1m, oifs_1h, oifs_3h_pt]  # monthly, hourly, every 3 hours
  tisr:
    streams: [oifs_1m_accumulated]
  t:
    streams: [oifs_1m_pl, oifs_6h_pl3]
    level_kind: pressure
  NPPn:                        # written monthly and daily
    streams: [fesom_mon, fesom_day]
```

The other facts are for what the files get wrong or leave out:

- `units`: only where a file has no units. It never replaces units a file has, with one
  exception. A file that says `1` says the value has no dimension, but not on what scale, so
  `units` may name the scale (`%`, `g kg-1`, or `1` for a plain fraction).
- `units_correction`: units that are wrong or not CF. It names what the file says (`found`),
  the right units, and why.
- `level_kind`: what the levels are (`pressure`, `depth`, `height`, `model`).
- `mask`: where the values are valid (`sea`). Nothing applies a mask yet, so an output that needs
  such a variable is refused. Set the values that aren't valid to missing in the reader instead.
- `missing_means`: what a missing value stands for, and why.
- `variable`: the name in the files, where it isn't the key.

Put a fact in the wrong place and loading stops, saying where it belongs:

```
[model] model 'x': 4 problems
  - calendar: missing
  - reader: missing
  - variables.chl.files: a stream fact; it belongs on the variable's stream
  - variables.chl.streams: missing
```

## Facts found the hard way

The facts below took longest to get right, and each one is written down with its reason.

**Units that aren't CF.** REcoM writes units in brackets, and puts the element into the unit:

```yaml
  DIC:
    streams: [fesom_mon]
    level_kind: depth
    units_correction:
      found: "[mmol/m3]"
      units: mmol m-3
      reason: REcoM writes units in brackets, which is not CF
```

**Units that are wrong.** Dissolved iron is the same mistake, only worse. The file says mmol,
but the values are µmol:

```yaml
  DFe:
    units_correction:
      found: "[mmol/m3]"
      units: umol m-3
      reason: >-
        REcoM keeps iron in umol/m3 but writes [mmol/m3] (AWI's rules/recom.yaml; their published
        dfe is DFe x 1e-6 mol m-3, checked 2026-12-20)
```

A correction applies only while the file still says `found`. Once the model is fixed and a file
says something else, reading stops with "check the correction is still needed". So a correction
can't outlive the bug it was written for.

**Missing isn't always missing.** FESOM writes sea-ice fraction only where there is ice:

```yaml
  a_ice:
    streams: [fesom_ice_day]
    units: "1"
    missing_means:
      value: 0
      reason: FESOM writes a_ice only where there is ice, so a missing value is ice-free water
```

The run fills in the value after reading, and the reason goes into the run record.

!!! tip "Model facts go here, not in recipes"
    A units fix written in a recipe would have to be repeated in every recipe that uses the
    variable, and forgotten in one of them. Written here, it holds for every output.

!!! success "The kit checks"
    Loading the description checks its shape: every key known and in its place, and every grid a
    stream names and every stream a variable names declared. `check_model` then compiles every recipe against
    it ([step 4](recipes.md)), and `check_reader` checks that the facts reach the data
    ([step 3](reader.md)).
