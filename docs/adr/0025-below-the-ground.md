# 25. Below the ground: masked in the recipe, with the surface pressure

Status: accepted, 2026-12-22

Context: CMIP7 asks for pressure-level data "where air" (branding `-air`). OpenIFS fills every
level everywhere: where a level's pressure is higher than the surface pressure, the value is
extrapolated below the ground, and nothing in the file marks it. In AWI-ESM3's 1850 snapshots
that is 9.6 % of the cells at 925 hPa, 4.5 % at 850 hPa, 1.9 % at 700 hPa and none from 500 hPa
up. Written as read, a file claims air inside mountains and under the Antarctic ice sheet.
Finishing can't do it alone: it takes a second input, and some models already leave these
values out.

Decision: a recipe operation, `above_surface(x, surface_pressure)`. A value is kept where its
level's pressure is at most the surface pressure, at the same cell and time, and is missing
otherwise. A level exactly at the surface is kept. Where the surface pressure is missing, so is
the result. It takes pressure levels only, a surface pressure in any pressure unit, and the same
dimensions as the data without the level. The recipe says it because which pressure is the
surface's, and whether the model already did this, are choices to be read and reviewed
(ADR 0004). An operation now gets each array with the units of the expression it was given, so
the comparison can't be made in the wrong units.

Consequences: AWI-ESM3's 13 sub-daily outputs on pressure levels use it, with surface pressure
snapshots at the same times. For snapshots the mask is exact.

For a mean it is approximate: where the ground was above the level in some steps only, the mean
already holds extrapolated values, and no mask takes them out again. The monthly `ta` is still
masked, with the monthly mean surface pressure. Estimated from the 6-hourly snapshots of
January 1850 at 925 hPa: 7.1 % of the globe is always below the ground, and all of it goes; 1.0 %
is below the ground in some steps and stays; 0.7 % has air in some steps and goes. In the cells
that stay although they were partly below the ground, 95 % of the errors are below 1.7 K. At the
worst of the levels and months looked at (925 to 600 hPa, January and July) that is 3.6 K.
Without the mask, the 7.1 % would be temperatures where there is no air at all.

At 1000 hPa it is much rougher, because highs and lows move the surface across that level. In
the same month 22.8 % of the globe is always below the ground there and 23.7 % in some steps:
16.9 % stays (below the ground in 14 % of its steps on average) and 6.8 % goes (with air in 23 %
of them). The error in temperature is not known at this level, as no snapshots are written on it.
