# 21. Regions: a latitude band is a cut, made after the plane is finished

Status: accepted, 2026-12-21

Context: the last part of a branded name is the region the output covers. CMIP7 has six
(esgvoc `region`): `glb`, `30S-90S`, `nh`, `sh`, `ata` (Antarctica) and `grl` (Greenland).
The spec dropped it, and the writer only copied it into the `region` attribute and the file
name, so `ocnBgchem.intpbn.tavg-u-hxy-sea.mon.30S-90S` would have been written for the whole
globe and labelled 30S-90S, without an error. AWI's own rules ask for intpbn and intpbfe at
30S-90S. Their step keeps the cells whose centre latitude is at or south of 30S and drops the rest.
The data request (v1.2.2.6) gives every 30S-90S output the processing note "This is a
regional subset of the variable. If you are producing the global equivalent of Omon.intpbn,
you should omit this regional South30 version." So a region is a cut, and an output written
globally replaces its regional version: writing both is wrong (intpp is written globally, so its
30S-90S entry is not). intpbn and intpbfe exist in CMIP7 only at 30S-90S (CMIP6's Omon.intpbn
was global); the data request's BGC notes allow publishing a global version instead
(CMIP7_DReq_Content#20), and the opportunity that asked for them accepts global output.

Decision: the spec keeps the region (`VariableSpec.region`). Finishing cuts a latitude band
after the axis kinds have finished the plane. It keeps the cells whose centre latitude is in the
band, both ends included, and drops the rest. The file holds only the region, as AWI's does.
The cut works on the finished plane's one 1-D `latitude` coordinate (`lat(lat)` or `latitude(i)`),
so it needs no kind's help. A cell index (`i`, 0 .. n-1) is numbered again from 0 over the cells
kept, as CMOR numbers a cut file's cells. A `region` check runs with the other checks, again on
the written file: no cell centre is outside the band. A band with no cell in it is an error.
The spec refuses regions mipwright can't write, with the reason, so `diagnose` names them before
reading anything: `ata` and `grl` need a model's mask, `nh` and `sh` label hemisphere sums in
CMIP7 (`siarean`), which are reductions, not cuts. It also refuses a band on an output with no
horizontal plane. Only `30S-90S` is a band today.

Why after the kinds: a regular grid's latitude bounds are built from the centres, with the outer
edges at the poles. Cut first, the northernmost row kept would get a bound up to 90N. Cut after,
every row keeps the bounds it has in the full grid.

Why the core, not a recipe operation: the region is in the output's name. A recipe that had to
say it again could disagree with the name, and a region left out of a recipe would write the
whole globe under the region's label, which is the error this replaces (ADR 0004 keeps science
choices in recipes; where the region is, is not a choice).

The grid label: CMIP7's grid registry has no grid for a model's grid cut to a region (its only
30S-90S grid, g015, is a single cell), so a cut file keeps its model's grid label. AWI's own
30S-90S files do the same (AWI-ESM3-4-2-veg-HR: 94572 cells cut from g122, labelled g122). The
official checker then reports two COORD011 findings on every cut file: fewer cells than the
registered grid, and a region other than the grid's `glb`. They are accepted for region outputs
only (`KNOWN_IN_A_REGION` in awiesm3's checker test); global outputs stay at no findings.

A global intpbn (`...mon.glb`, not in the data request) would leave no checker findings; the
cut is kept because it is what the request names and what AWI writes. Whether the checker
accepts a global version that is not in the request is untested. Related upstream, none about
this case: esgf-vocab#227 (a grid may list several regions, open), Essential-Model-Documentation
#1915 (g015's region value, open), cc-plugin-wcrp#98 (COORD011 for grids without a cell count).

Consequences: no new kind, and no change to recipes. A band is a cell's centre test, not an area
fraction: a cell crossing 30S is in or out by its centre. `nh`/`sh` hemisphere sums, and masks
for `ata`/`grl`, would be separate decisions. A curvilinear grid (2-D latitude) is refused
until a kind for it exists.
