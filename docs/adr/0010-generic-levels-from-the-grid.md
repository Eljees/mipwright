# 10. The grid says what a generic level is

Status: accepted, 2026-12-20

Context: the ocean tables (Phase 3, REcoM on FESOM) list `olevel` as a dimension. `olevel` is
not a coordinate entry. It is a generic level name that three entries share (`depth_coord`,
`ocean_sigma`, `ocean_sigma_z`), and `alevel` has six. Which one applies depends on the model's
vertical coordinate, which the tables can't know. Compiling a spec looked `olevel` up as an
axis and failed.

Decision: a model description's grid names the coordinate entry for each generic level it has
(`levels: {olevel: depth_coord}` for FESOM's z-levels). `compile_variable` takes this mapping
and swaps in the entry before kinds claim it, so `table_axis` is the concrete entry. A generic
level the grid doesn't name is a `[spec]` error that lists the choices. A choice outside the
generic level is a `[spec]` error too. This works the same way as the horizontal plane, whose
kind the grid decides.

Rejected: choosing by the data's `level_kind` or standard_name. That can't work in general,
because `alevel` has two entries with the same standard_name
(`atmosphere_hybrid_sigma_pressure_coordinate`).

Consequences: three small edits to Phase 1 modules: spec/compile.py and spec/tables.py (look up
and resolve), model/__init__.py (`Grid.levels`), and one line in run.py that passes it on. Kinds,
the reader interface and the writer don't change. Variables without generic levels compile as
before.
