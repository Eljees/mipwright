# 27. The run file says where a grid's files are

Status: accepted, 2026-12-22

Context: some grids are built from files of their own. FESOM's mesh has the cell corners, the
layer bounds and the cell areas, and the output files don't. The model description named the folder
(`grids.core3.path`), a path on one machine, in one person's account. The mesh is a fact of the
model, but where a copy of it lies is not: the description was wrong everywhere else, and a user
could only change it by editing the plugin.

Decision: `input.grids` in the run file maps a grid's name to the path of its files, relative to the
run file like its other paths. It comes before `path` in the model description, which stays, for a
plugin that brings small grid files itself. A name the model doesn't have is refused, and so is a
grid whose coordinates are in the output files, where a path would do nothing. AWI-ESM3's
description no longer has a path; an output that needs the mesh is refused with the line to add. The
run record keeps the path as `grid_path`.

Rejected: an environment variable. The run file is what a run record points to, and a path set
outside it couldn't be found again.

Consequences: run files for ocean outputs of AWI-ESM3 need one more line. Atmosphere run files don't
change. A model description has no paths that hold on one machine only.
