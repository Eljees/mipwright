"""Wind speed and humidity (``recipe.air``), against values from outside this code."""

import numpy as np
import pytest
import xarray as xr
from helpers import canonical_data, native_data
from test_evaluate import OPS, run

from mipwright.errors import MipwrightError
from mipwright.recipe import parse
from mipwright.recipe.evaluate import evaluate


def air(temperature=280.0, dewpoint=275.0, pressure=100000.0):
    """Canonical data with one value everywhere of each input."""
    ds = canonical_data()
    given = {"t": (temperature, "K"), "td": (dewpoint, "K"), "p": (pressure, "Pa")}
    given |= {"u": (3.0, "m s-1"), "v": (-4.0, "m s-1")}
    for name, (value, units) in given.items():
        ds[name] = (ds["x"] * 0 + value).assign_attrs(units=units)
    return ds


def one(text, ds):
    values = np.unique(run(text, ds)["out"].values)
    assert values.size == 1
    return float(values[0])


def test_wind_speed():
    out = run("wind_speed(u, v)", air())["out"]
    assert out.attrs == {"units": "m s-1"} and out.dtype == "float32"
    np.testing.assert_allclose(out.values, 5.0)


def test_wind_speed_converts_the_second_component():
    ds = air()
    ds["v"] = (ds["v"] * 100).assign_attrs(units="cm s-1")
    assert one("wind_speed(u, v)", ds) == pytest.approx(5.0)


# Saturation vapour pressure in Pa over water and over ice, by the formulas of Goff and Gratch
# (1946), which this code doesn't use.
WATER = {20: 2337.3, 0: 610.78, -10: 286.27, -20: 125.40, -40: 18.91}
ICE = {-10: 259.7, -20: 103.2, -40: 12.83}


@pytest.mark.parametrize("celsius", WATER)
def test_specific_humidity_against_another_formula(celsius):
    e = WATER[celsius]
    want = 0.62198 * e / (100000 - 0.37802 * e)
    got = one("specific_humidity(td, p)", air(dewpoint=celsius + 273.15))
    assert got == pytest.approx(want, rel=0.01)


@pytest.mark.parametrize("celsius", ICE)
def test_relative_humidity_below_freezing_is_over_ice_from_a_dew_point_over_water(celsius):
    """Lesson: with the dew point read as one over ice, saturated air gives 100 % at -20 degC,
    and unsaturated air comes out far too dry."""
    kelvin = celsius + 273.15
    got = one("relative_humidity(t, td)", air(kelvin, kelvin))
    assert got == pytest.approx(WATER[celsius] / ICE[celsius], rel=0.01)
    assert got > 1.05  # not cut at 100 %


def test_relative_humidity_above_freezing_is_over_water():
    assert one("relative_humidity(t, td)", air(293.15, 293.15)) == pytest.approx(1.0)
    got = one("relative_humidity(t, td)", air(293.15, 273.15))
    assert got == pytest.approx(WATER[0] / WATER[20], rel=0.01)


def test_the_air_temperature_chooses_water_or_ice_not_the_dew_point():
    """At 5 degC with a dew point of -10 degC everything is over water."""
    got = one("relative_humidity(t, td)", air(278.15, 263.15))
    assert got == pytest.approx(286.27 / 872.0, rel=0.01)


def test_units_are_converted_and_the_result_is_a_fraction():
    ds, want = air(), air()
    ds["t"] = (ds["t"].astype("f8") - 273.15).assign_attrs(units="degC")
    ds["p"] = (ds["p"] / 100).assign_attrs(units="hPa")
    for text in ("relative_humidity(t, td)", "specific_humidity(td, p)"):
        assert run(text, ds)["out"].attrs == {"units": "1"}
        assert one(text, ds) == pytest.approx(one(text, want), rel=1e-5)


@pytest.mark.parametrize(
    "text", ["wind_speed(u, v)", "relative_humidity(t, td)", "specific_humidity(td, p)"]
)
def test_lazy_and_missing_where_an_input_is(text):
    ds = air()
    for name in ("u", "td"):
        ds[name][0, 0, 0] = np.nan
    out = run(text, ds.chunk(time=1))["out"]
    assert out.chunks is not None
    assert out.isnull().sum() == 1 and out[0, 0, 0].isnull()


def test_the_mean_of_the_speeds_is_not_the_speed_of_the_mean_wind():
    """Wind that turns round every day still blows."""
    ds = native_data(days=31)
    sign = xr.where(ds["time"].dt.day % 2 == 0, -1.0, 1.0)
    for name, speed in (("u", 3.0), ("v", 4.0)):
        ds[name] = ((ds["x"] * 0 + speed) * sign).assign_attrs(units="m s-1")
    recipe = parse("time_mean(wind_speed(u, v))", {"u", "v"}, OPS)
    out = evaluate(recipe, ds, OPS, "sfcWind", "mon")["sfcWind"]
    assert out.sizes["time"] == 1
    np.testing.assert_allclose(out.values, 5.0)


def test_wrong_inputs_are_refused_before_any_value():
    ds = air()
    for text, message in {
        "wind_speed(u, t)": "the second component is in 'K', not a speed",
        "relative_humidity(t, p)": "the dew point is in 'Pa', not a temperature",
        "specific_humidity(p, td)": "the dew point is in 'Pa', not a temperature",
        "specific_humidity(td, u)": "the second input is in 'm s-1', not a pressure",
    }.items():
        with pytest.raises(MipwrightError, match="1 problem") as err:
            run(text, ds)
        assert message in str(err.value.problems)
    with pytest.raises(MipwrightError, match="different dimensions: time, lat, lon; lat, lon"):
        run("wind_speed(u, v)", ds.assign(v=ds["v"].isel(time=0, drop=True)))
