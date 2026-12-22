# 28. A value that stands for a layer is written with its bounds

Status: accepted, 2026-12-22

Context: ten coordinates in the CMOR tables are one value and stand for a layer: `olayer300m` is
150 m and means 0 to 300 m, `p560` is 56000 Pa and means 68000 to 44000 Pa. The tables ask for
bounds (`must_have_bounds: yes`) and give their values (`bounds_values`). mipwright wrote the value
alone, and no check noticed: a mean over the upper 300 m said it was the temperature at 150 m.

Decision: the axis in the spec carries the table's bounds, and the scalar kind writes them, as
`depth_bnds(bnds)` with `bounds = "depth_bnds"` on the coordinate. They keep the table's order, which
for pressure is the higher pressure first. The kind's check compares them with the table. An axis
that must have bounds and has no values for them is refused.

Rejected: taking the bounds from the data. The recipe has already made the layer mean by then, and
the levels it used are gone. Whether the recipe covers the layer the table names stays the recipe
author's part, as with every other quantity.

Consequences: outputs on these ten coordinates change. None of AWI-ESM3's recipes makes one.
