# 6. Units: pint underneath, CF strings at the edges, corrections are explicit

Status: accepted, 2026-12-20

Context: in earlier pipelines, factors and result units are written by hand, and nothing checks
that they agree. One had a units default that overwrote a file's `degC` with `K`.
REcoM files carry units that are wrong (`DFe` says mmol, is umol) or not CF (`[mmol/m3]`).

Decision: one module, `units.py`, on one pint registry. Units travel as CF strings in
attributes and are parsed where they are used; the layer that owns the string is named in
errors. A variable's units come from the file; the model description may fill them when the file
has none, never replace them. A wrong file value is replaced only by a `Correction` that states
what the file says, what is true and why; it fails once the file no longer says that.

Consequences: no hand-written factors in recipes or rules. An accumulation that was not divided
fails at conversion with a hint instead of passing with a wrong value.

Addendum, 2026-12-20: scaling factors. CMIP7 asks for `so`/`sos` in `1E-03`, `co2` and
`sossq` in `1E-06`, `aod550volso4` in `1E-09`. A leading number in a units string is a factor;
it becomes a dimensionless pint unit of its own, so parsing still returns a unit and recipes
carry factors through arithmetic (`1E-03` squared is `1E-06`). `to_cf` writes the factor first,
in CMOR's spelling. `g kg-1` and `1E-03` are the same units; `1` converts to `1E-03` by 1000,
never relabelled. `psu` is not a CF unit: the error points to a units correction. Declared and
file units now agree when they are the same however spelled, not only when pint's names match.
