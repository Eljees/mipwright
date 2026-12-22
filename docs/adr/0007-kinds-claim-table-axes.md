# 7. The spec is compiled from the CMOR tables; kinds claim the table axes

Status: accepted, 2026-12-20

Context: the spec layer can't import the kinds (kinds import the spec), yet each table axis
(`time`, `height2m`, `plev19`, later `olevel`) must end up with a kind. A list of axis names per
kind inside the spec would need an edit for every new kind.

Decision: `spec.compile.compile_variable` takes a CMIP7 branded name
(`realm.variable.branding.frequency.region`) and a mapping of kind name to a claim function
(axis name, coordinate entry -> bool). Every axis must be claimed by exactly one kind; none or
several is a `[spec]` error naming them. Longitude and latitude together are one horizontal
axis whose kind the caller names, because the output grid, not the table, decides it.
`AxisSpec` gains `table_axis` (the coordinate table's name) and `parts` (lat and lon of the
plane). The CMOR tables are vendored, unchanged, with checksums tested.

Consequences: a new kind brings its claim and needs no change to the spec. The whole atmos table
compiles today except for axes no kind takes yet, a lone latitude (zonal means), axes missing
from the coordinate table (`alevel`); a test sweeps the table so these stay the only gaps.
(Units with a scaling factor were a gap too until ADR 6's addendum.)
