"""One error type that names the layer at fault, so a message says where to look.

>>> raise MipwrightError("recipe", "no input 'phyd'; inputs: phyn, phyc_cocco")
Traceback (most recent call last):
...
mipwright.errors.MipwrightError: [recipe] no input 'phyd'; inputs: phyn, phyc_cocco
"""

import traceback
from pathlib import Path
from typing import Literal, get_args

Layer = Literal["model", "canonical", "recipe", "spec", "finish", "edge", "plugin"]
LAYERS: tuple[str, ...] = get_args(Layer)


class MipwrightError(Exception):
    """An error a user can act on: ``layer`` says which part to fix, ``problems`` lists them all.

    A loader that finds several mistakes raises one error with every problem, not the first.

    >>> err = MipwrightError("model", "2 problems", problems=("tas: no units", "pr: no files"))
    >>> print(err)
    [model] 2 problems
      - tas: no units
      - pr: no files
    """

    def __init__(self, layer: Layer, message: str, problems: tuple[str, ...] = ()) -> None:
        if layer not in LAYERS:
            raise ValueError(f"unknown layer {layer!r}; known: {', '.join(LAYERS)}")
        self.layer = layer
        self.message = message
        self.problems = problems
        super().__init__(str(self))

    def __reduce__(self) -> tuple[type[MipwrightError], tuple[Layer, str, tuple[str, ...]]]:
        """Pickled by its parts, so that it gets back whole from a worker process."""
        return type(self), (self.layer, self.message, self.problems)

    def __str__(self) -> str:
        lines = [f"[{self.layer}] {self.message}", *(f"  - {p}" for p in self.problems)]
        return "\n".join(lines)


def reported(err: Exception) -> MipwrightError:
    """``err`` as a ``MipwrightError``, for a loop that must go on with the next output. An error
    of the file system or of a file is the model output's (``[model]``); anything else is a mistake
    in a plugin or in mipwright (``[plugin]``), and says where it was raised.

    >>> print(reported(OSError(-101, "NetCDF: HDF error", "2t.nc")))
    [model] OSError: [Errno -101] NetCDF: HDF error: '2t.nc'
    """
    if isinstance(err, MipwrightError):
        return err
    said = f"{type(err).__name__}: {err}"
    if isinstance(err, OSError):
        return MipwrightError("model", said)
    frames = traceback.extract_tb(err.__traceback__)
    where = (f"raised in {Path(frames[-1].filename).name}:{frames[-1].lineno}",) if frames else ()
    return MipwrightError("plugin", f"unexpected {said}", where)
