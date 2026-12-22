# 14. Dimensionless scales: assumed in the open, settled by the model description

Status: accepted, 2026-12-21

Context: CF units say a quantity is dimensionless with `1`, but not on what scale. A model may
write salinity (around 35, grams per kilogram) or cloud cover (percent) with units `1`; the
CMIP7 table asks for `1E-03` or `%`. Read literally, `1` to `1E-03` multiplies by 1000, and
both sides saying `1` converts nothing, whatever the data is. Checks read attributes only, and
the CMIP7 tables carry no plausible ranges, so nothing can tell a wrong scale from a right one.
Refusing every bare `1` would stop runs that are fine.

Decision: like signs (ADR 13), a scale the units don't name is a review item, not an error.
`units.scale_assumption` names a recipe input whose units are a bare `1` from the file; the
units stage returns these, the run record keeps them (`assumed_scale`) and `mipwright diagnose`
shows them. The conformance kit's `factor_review` lists the outputs they reach, with their
recipes, from one year's files. The model description's `units` settles a scale: a
dimensionless value refines a file's `1` (`resolve` returns source `refined`); `1` there
confirms a plain fraction. A value with dimensions still conflicts with the file.

Consequences: no new model description field; `units` keeps its meaning of saying what the file
doesn't. `check_units` returns the assumptions as a third value. A wrong scale can still be
written, but never silently: it is in the record of every output it reaches. Values are not
inspected; a magnitude hint in diagnose stays possible later.
