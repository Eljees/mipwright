# 1. Four layers, one direction

Status: accepted, 2026-12-20

Context: in the pipelines we used before, model specifics, the science and CMOR formatting are
mixed in one step list. Supporting native OpenIFS output in one of them touched 11 core files and
32 lines of the model plugin.

Decision: separate the model description, the canonical form, the recipe, and the spec with its
axis kinds. Imports go one way only, checked by `tests/test_layers.py`. Errors name their layer.

Consequences: a model change stays in its plugin; a structural change is a new kind. Readers
take on the work of normalizing model output, which is where it belongs.
