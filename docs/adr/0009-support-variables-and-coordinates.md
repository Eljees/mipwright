# 9. Support variables travel with the data; `coordinates` follows CF

Status: accepted, 2026-12-20

Context: the first native-grid output (tasmax on OpenIFS g235, Phase 2) needs the cell corners
(`lat_vertices`, `lon_vertices`) to reach the `unstructured_xy` kind, and `latitude longitude`
in the variable's `coordinates`. Recipe evaluation and finishing each kept a hard-coded pair
(time and level bounds), and finishing listed only scalar coordinates. Both were enough for
regular grids and dropped what a native grid needs, before the kind could see it.

Decision: the canonical form names its support variables once, `canonical.SUPPORT` (time
bounds, level bounds, cell corners), with their helper dimensions `HELPER_DIMS` (`bound`,
`vertex`). Evaluation and finishing carry every support variable that is present. After the
kinds have run, a support variable still under its canonical name is a `[finish]` error naming
the kinds: each must be used (renamed or dropped) by one. The variable's `coordinates` lists
every non-dimension coordinate on its dimensions, sorted (CF): scalars such as `height` and
auxiliary coordinates such as `latitude` on `i`.

Rejected: kind hooks (`support`, `auxiliary`) through which each kind declares what to keep and
list. They change the interface every kind implements, to answer what the canonical form and
CF already answer. If a kind ever needs a support variable outside the canonical set, the
canonical form grows, with its own decision.

Consequences: Phase 2 needed three small edits to Phase 1 modules (canonical.py,
recipe/evaluate.py, finish.py), all replacing a special case with this rule; no kind, spec,
reader interface or writer change. Regular-grid output is unchanged. A new support variable is
one entry in `canonical.SUPPORT`.
