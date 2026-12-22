# 19. A model variable's name in its files

Status: accepted, 2026-12-21

Context: a model variable's key in the model description was also its name in the files, and
the key is the name recipes use, so the two could not differ. They need to: FESOM writes `NPPn`
to its monthly `NPPn` files and to its daily `NPPn_day` files, and `PhyC` to its daily surface
`PhyC_sfc` files; and a name in the files need not be one a recipe can use.

Decision: a model variable may say its name in the files (`variable`); without it, the key is
that name. The key stays the name recipes use and the name the reader gives the variable in
canonical form, so the run, diagnose, run records and the conformance kit don't change. A reader
looks the variable up by `ModelVariable.in_file` and renames it to the key. Variables read
together must have distinct names in the files (`mipwright.model.by_file_name` refuses two that
share one), since a reader gets their files as one list and matches by the names inside.

Consequences: the description says what is read. Guessing the name from the file pattern
(dropping `_day`) was not chosen, since the description would then no longer say it. How one
quantity written to several sets of files is described is not decided here: ADR 0020 decides it.
