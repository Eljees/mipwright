# 3. Finishing follows from the spec, users don't list it

Status: accepted, 2026-12-20

Context: in an earlier pipeline a user lists `set_time_bounds`, `set_spatial_bounds`,
`set_coordinate_attributes`, `set_variable_attributes` in every rule, and validation checks that
they are there and in order. They are the same for every rule of a kind.

Decision: after the recipe, a fixed finishing sequence turns the canonical result into the
output, driven by the spec's axes and their kinds. Users write only the science.

Consequences: no step ordering for users to get wrong. This is not automatic ordering of user
steps, which we tried before and dropped: the sequence is fixed and the same for every variable.
