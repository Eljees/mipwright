"""mipwright: CMORization where models plug in as data and every output is checked against the spec.

The layers, in the order data moves through them (docs/design.md):

- ``model``: what a model writes (catalogue, grids) and readers that bring it to canonical form;
- ``canonical``: one standard in-memory form for any model's output;
- ``recipe``: the science, an expression over canonical inputs;
- ``spec`` and ``kinds``: what CMIP asks for, and how each kind of axis is finished and checked.
"""

from importlib.metadata import version

from mipwright.errors import MipwrightError

__version__ = version("mipwright")
__all__ = ["MipwrightError", "__version__"]
