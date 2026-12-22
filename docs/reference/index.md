---
hide:
  - toc
---

# Reference

The other sections explain. These pages list: every command, every key, every operation, with
what it takes and what happens when you leave it out. Look things up here once you know what you
are looking for.

<figure class="mw-figure">
--8<-- "i15-reference-map.svg"
<figcaption>Which file names which. The run file is the start: it names a recipes file and a
model. The words on the arrows are the keys that do the naming. Click a box to go to its
page.</figcaption>
</figure>

| You are writing | look at | explained in |
|---|---|---|
| a command | [Command line](cli.md) | [Reading a diagnose report](../using/diagnose.md) |
| `run.yaml` | [Run file](run-file.md) | [The run file](../using/run-file.md) |
| `recipes.yaml` | [Recipes](recipes.md) | [Writing recipes](../using/recipes.md) |
| `model.yaml` | [Model description](model-description.md) | [Describing the model](../plugin/model.md) |
| a reader | [Canonical form](canonical-form.md), [Python](python.md) | [The reader](../plugin/reader.md) |
| a plugin's tests | [Python](python.md#the-conformance-kit) | [Test files and the conformance kit](../plugin/testing.md) |

A test compares these pages with the code (`tests/test_docs_reference.py`). A key, option or
operation that is added without being written down here fails it.
