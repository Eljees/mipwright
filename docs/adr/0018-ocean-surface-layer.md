# 18. The ocean surface: a recipe operation and a character scalar

Status: accepted, 2026-12-21

Context: CMIP7 asks for many ocean variables twice: on the model's levels (`tavg-ol-hxy-sea`,
axis `olevel`) and at the surface (`tavg-ols-hxy-sea`, axis `osurf`). The data request means
"the uppermost ocean layer", and CMIP6's `depth0m` is gone: `osurf` is a character scalar,
`seasurface = "ocean_surface_layer"`, with no depth. The spec read every scalar value as a number,
so none of the 32 surface variables compiled. Which values go there is a science choice: the top
layer as it is, an interpolation to some depth, or a model's own surface output. AWI's own rules
take the first native layer and neither interpolate nor integrate.

Decision: a scalar axis may hold text (`AxisSpec.value` is a number or a string, by the
coordinate entry's `type`). The scalar kind keeps it a scalar in the dataset and writes it as a
character array on one `strlen` dimension, held as ASCII bytes, as CMOR writes it and the CMIP7
checker reads it (text held as unicode is written with `_Encoding`, which netCDF4 reads back as
one string; the checker then fails). The top layer is a recipe operation, `surface_layer(x)`: the
level with the shallowest depth, found from the level coordinate whichever way it is stored,
without the level dimension; the level bounds go with it. It takes depth levels only and refuses
anything else. The osurf kind does not pick the layer itself: that would hide a science choice
outside the recipe (ADR 0004), as ADR 0017 decided for time means.

Consequences: no new kind and no change to finishing. A model that writes its own surface field
(FESOM's daily `*_sfc` files, one `nz_sfc` layer) names that field in the recipe and needs no
operation, as long as the reader gives it without a level. An operation that picks some other
level, or interpolates to a depth, would be a new operation with its own name.
