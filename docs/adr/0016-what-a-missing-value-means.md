# 16. What a missing value means: a reviewed model fact

Status: accepted, 2026-12-21

Context: FESOM writes the sea-ice fraction `a_ice` only where there is ice. Open water is the
fill value: in AWI-ESM3's esm-hist output for 1850, about 70% of the CORE3 nodes on every day.
CMIP7's siconc is the fraction of each cell covered by ice, 0 % over open water. Written as read,
siconc would be missing over most of the ocean. AWI's own CMIP7 rules set the missing values to
0 (`lr_ice_free_zero`). Whether a missing value means zero, or land, or no data, is a fact about
one model variable that the file can't tell.

Decision: the model description says it per variable, with its reason, like a units
correction: `missing_means: {value: 0, reason: ...}`. The run's read stage fills the missing
values in, lazily, for every reader alike, and marks the variable (`missing_means`,
`missing_note`); the run record and `mipwright diagnose` show both. Recipes stay science only.

Consequences: one optional field in the model description and a few lines in the read stage. Every
missing value of the variable is filled, so the fact only fits variables whose grid has no cells
where the value is truly undefined (FESOM's nodes are all sea). `tests/test_read_stage.py` checks
the fill with a toy reader, so it doesn't depend on an example plugin. The conformance kit reads
with the reader alone and sees the missing values as the file has them.