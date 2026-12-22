---
hide:
  - toc
---

# Layers

Change the model, and the science stays the same. Change the CMIP tables, and the model stays
the same. That only works if the code for one doesn't know about the other, so mipwright is
built in layers, and each layer knows as little as it can.

<figure class="mw-figure">
--8<-- "i11-layers.svg"
<figcaption>Top: the way of the data. Bottom: what each layer may know about. The recipe and the
spec never meet. Finishing brings the recipe's result to what the spec asks for.</figcaption>
</figure>

## Why a recipe can't see the spec

`phyc` is `PhyC + DiaC`. The model has both in `mmol m-3`, and the CMIP7 table wants
`mol m-3`. If recipes could look at the table, someone would soon write
`(PhyC + DiaC) / 1000`. That is right until the table or the model changes, and then it is
wrong without a word.

So the recipe says only that phytoplankton carbon is the sum of two kinds. The units are worked
out from the inputs, and finishing converts them to the spec's. When either side changes, the
conversion follows, or the output is refused.

The same holds the other way. The spec knows that `phyc` has a depth axis, but not that FESOM
calls its levels `nz`. Reading a new model can't break what is known about CMIP.

## How it is kept that way

A test (`tests/test_layers.py`) lists what each module may import and fails on anything else.
Another (`tests/test_no_model_code.py`) fails when a model's name turns up in the core's code.
So the picture above is not only a plan. The code can't drift away from it unnoticed.

## What it means for you

An error names the layer it is in: `[recipe]`, `[model]`, `[spec]`. As each layer has one owner,
that tells you which file to open and often whom to ask
([which file to fix](../using/diagnose.md)).

More: [Design](../design.md), [ADR 0001](../adr/0001-layers.md).
