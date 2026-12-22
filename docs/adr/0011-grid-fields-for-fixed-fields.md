# 11. Fixed fields come from the grid

Status: accepted, 2026-12-20

Context: CMIP7 wants fixed fields next to the ocean output: `areacello` (cell area) and
`volcello` (cell volume), brandings `ti-...` with frequency `fx` and no time axis. They describe
the grid, not a model year. For FESOM they are in the mesh files: `mesh.nc` `cell_area` and the
diag's `nod_area` per level. A run read every recipe input as a model variable, from one file
per year, and every file name had a time range.

Decision: a model description's grid lists its `fields` (`[cell_area, level_area,
level_thickness]`). The grid provider gives them in `Geometry.fields` as canonical data
variables with units. Recipes use them like variables (`level_area * level_thickness`). A name
must not be both a variable and a field, or a field of two grids. A recipe with only fields
reads no files: the data is the fields with the coordinates they need. A recipe can mix fields
and variables on the same grid. Data without a time dimension is written without a time range in
the file name, and only for frequency `fx`.

Rejected: declaring the mesh files as model variables read by a second reader. The files have
other dimensions than the output files, the reader interface would need a second implementation
per model, and the run would still need files without a year.

Consequences: Phase 1 modules touched: model/__init__.py (`Grid.fields`, `Geometry.fields`,
`ModelDescription.inputs`), run.py (resolve inputs from variables or fields, the grid-only
dataset, the record names the grid and its path), write.py (no time range for `fx`). Kinds and
finishing needed no change: a spec without a time axis finishes as is. The CMIP7 ocean table is
vendored.
