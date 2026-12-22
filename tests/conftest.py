"""Shared test helpers."""

import numpy as np
import pytest


class NoReads:
    """Duck array with shape and dtype that fails when its values are asked for: checks and
    canonical validation must work on it."""

    def __init__(self, shape, dtype="float32"):
        self.shape = shape
        self.dtype = np.dtype(dtype)
        self.ndim = len(shape)

    def __array__(self, *args, **kwargs):
        raise AssertionError("a check read the data")

    def __getitem__(self, key):
        raise AssertionError("a check read the data")

    def __array_function__(self, func, types, args, kwargs):
        raise AssertionError(f"a check called {func.__name__} on the data")

    def __array_ufunc__(self, ufunc, method, *inputs, **kwargs):
        raise AssertionError(f"a check called {ufunc.__name__} on the data")


@pytest.fixture
def no_reads():
    """The ``NoReads`` class, to build data variables that refuse reads."""
    return NoReads
