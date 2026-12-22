"""Built-in recipe operations for the air near the surface (ADR 0026): what a model leaves to be
worked out from its wind components, temperature, dew point and pressure.

- ``wind_speed(u, v)``: the speed from the two components.
- ``relative_humidity(temperature, dewpoint)``: over water at 0 degC and above, over ice below,
  as CMIP asks. The dew point is one over water at every temperature (the WMO's convention).
  Not cut at 100 %: over ice, air can hold more.
- ``specific_humidity(dewpoint, pressure)``: from the same dew point over water.

None of them is linear, so a mean is ``time_mean(wind_speed(u, v))``: the mean of the speeds, not
the speed of the mean wind. They are marked so (``linear=False``), and a run warns about the other
order (ADR 0030).

Saturation vapour pressure is ``611.21 Pa * exp(a (T - 273.16) / (T - b))``, over water after
Buck (1981), over ice after Alduchov and Eskridge (1996), with the constants of ECMWF's IFS
(documentation of Cy48r1, part IV, equation 7.5).

>>> import xarray as xr
>>> kelvin = {"units": "K"}
>>> t = xr.DataArray([293.15, 253.15], attrs=kelvin)
>>> relative_humidity(t, t).round(3).values.tolist()  # saturated over water: more over ice
[1.0, 1.216]
>>> p = xr.DataArray([101325.0, 101325.0], attrs={"units": "Pa"})
>>> specific_humidity(t, p).round(5).values.tolist()
[0.01446, 0.00077]
>>> u = xr.DataArray([3.0], attrs={"units": "m s-1"})
>>> wind_speed(u, xr.DataArray([-4.0], attrs={"units": "m s-1"})).values.tolist()
[5.0]
"""

import numpy as np
import xarray as xr

from mipwright.errors import MipwrightError
from mipwright.recipe import Operation
from mipwright.units import Unit, conversion, parse, to_cf

FREEZING = 273.15
"""0 degC in K: from here up relative humidity is over water, below it over ice."""
_TRIPLE_POINT = 273.16
_AT_TRIPLE_POINT = 611.21  # Pa
_WATER = (17.502, 32.19)
_ICE = (22.587, -0.7)
_EPSILON = 0.621981  # molar mass of water over that of dry air


def _saturation(kelvin: xr.DataArray, constants: tuple[float, float]) -> xr.DataArray:
    """Saturation vapour pressure in Pa."""
    a, b = constants
    return _AT_TRIPLE_POINT * np.exp(a * (kelvin - _TRIPLE_POINT) / (kelvin - b))


def _in(x: xr.DataArray, units: str, what: str) -> xr.DataArray:
    return conversion(str(x.attrs.get("units", "")), units, layer="recipe", what=what).apply(x)


def _need(found: Unit, units: str, what: str, quantity: str) -> None:
    if found.dimensionality != parse(units, layer="recipe").dimensionality:
        raise MipwrightError("recipe", f"the {what} is in {to_cf(found)!r}, not a {quantity}")


def _same_shape(what: str, x: xr.DataArray, y: xr.DataArray) -> None:
    if set(x.dims) != set(y.dims):
        dims = [", ".join(map(str, a.dims)) or "none" for a in (x, y)]
        raise MipwrightError(
            "recipe", f"{what}: the inputs have different dimensions: {dims[0]}; {dims[1]}"
        )


def wind_speed(u: xr.DataArray, v: xr.DataArray) -> xr.DataArray:
    """The speed of the wind with components ``u`` and ``v``, in the units of ``u``."""
    _same_shape("wind_speed", u, v)
    v = _in(v, str(u.attrs.get("units", "")), "wind_speed")
    return (u * u + v * v) ** 0.5


def _wind_speed_units(u: Unit, v: Unit) -> Unit:
    _need(u, "m s-1", "first component", "speed")
    _need(v, "m s-1", "second component", "speed")
    return u


def relative_humidity(temperature: xr.DataArray, dewpoint: xr.DataArray) -> xr.DataArray:
    """The vapour pressure (saturation over water at ``dewpoint``) over the saturation vapour
    pressure at ``temperature``, over water from 0 degC up and over ice below; a fraction."""
    _same_shape("relative_humidity", temperature, dewpoint)
    t = _in(temperature, "K", "relative_humidity")
    vapour = _saturation(_in(dewpoint, "K", "relative_humidity"), _WATER)
    water, ice = _saturation(t, _WATER), _saturation(t, _ICE)
    return vapour / water.where(t >= FREEZING, ice)


def _relative_humidity_units(temperature: Unit, dewpoint: Unit) -> Unit:
    _need(temperature, "K", "first input", "temperature")
    _need(dewpoint, "K", "dew point", "temperature")
    return parse("1", layer="recipe")


def specific_humidity(dewpoint: xr.DataArray, pressure: xr.DataArray) -> xr.DataArray:
    """The mass of water vapour in a mass of moist air at ``pressure``; a fraction."""
    _same_shape("specific_humidity", dewpoint, pressure)
    vapour = _saturation(_in(dewpoint, "K", "specific_humidity"), _WATER)
    p = _in(pressure, "Pa", "specific_humidity")
    return _EPSILON * vapour / (p - (1 - _EPSILON) * vapour)


def _specific_humidity_units(dewpoint: Unit, pressure: Unit) -> Unit:
    _need(dewpoint, "K", "dew point", "temperature")
    _need(pressure, "Pa", "second input", "pressure")
    return parse("1", layer="recipe")


WIND_SPEED = Operation(
    "wind_speed",
    wind_speed,
    _wind_speed_units,
    "wind speed from its two components",
    linear=False,
)
RELATIVE_HUMIDITY = Operation(
    "relative_humidity",
    relative_humidity,
    _relative_humidity_units,
    "relative humidity from temperature and dew point, over ice below 0 degC",
    linear=False,
)
SPECIFIC_HUMIDITY = Operation(
    "specific_humidity",
    specific_humidity,
    _specific_humidity_units,
    "specific humidity from dew point and pressure",
    linear=False,
)
