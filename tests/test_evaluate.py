from typing import cast

import numpy as np
import pytest
import xarray as xr
from helpers import canonical_data

from mipwright import plugins
from mipwright.errors import MipwrightError
from mipwright.finish import finish
from mipwright.kinds import AxisKind
from mipwright.recipe import Operation, parse
from mipwright.recipe.evaluate import derive_units, evaluate
from mipwright.spec.compile import compile_variable
from mipwright.units import to_cf

OPS = {n: cast(Operation, op) for n, op in plugins.load("mipwright.operations").items()}
KINDS = {n: cast(AxisKind, k) for n, k in plugins.load("mipwright.kinds").items()}
CLAIMS = {name: kind.claims for name, kind in KINDS.items()}


def radiation():
    """Canonical tisr and tsr as OpenIFS writes them: J m-2 summed over each 1 h step."""
    ds = canonical_data().rename(x="tisr")
    ds["tisr"] = ds["tisr"] * 0 + 3600.0 * 400
    ds["tsr"] = ds["tisr"] * 0 + 3600.0 * 300
    for name in ("tisr", "tsr"):
        ds[name].attrs = {"units": "J m-2", "accumulated": "1h"}
    return ds


def run(text, data, name="out", frequency=None):
    recipe = parse(text, {str(v) for v in data.data_vars}, OPS)
    return evaluate(recipe, data, OPS, name, frequency)


def test_the_builtins_are_registered():
    assert sorted(OPS) == [
        "above_surface",
        "deaccumulate",
        "relative_humidity",
        "scale",
        "specific_humidity",
        "surface_layer",
        "time_mean",
        "wind_speed",
    ]


def test_rsut_from_tisr_and_tsr_to_finished_output():
    result = run("deaccumulate(tisr - tsr)", radiation(), "rsut")
    assert result["rsut"].attrs == {"units": "J m-2 s-1"}
    np.testing.assert_allclose(result["rsut"].values, 100.0)
    assert "time_bounds" in result
    spec = compile_variable(
        "atmos.rsut.tavg-u-hxy-u.mon.glb", horizontal="regular_xy", kinds=CLAIMS
    )
    out = finish(result, spec, KINDS).dataset
    assert out["rsut"].attrs["units"] == "W m-2"
    np.testing.assert_allclose(out["rsut"].values, 100.0)


def test_rsut_without_deaccumulate_fails_at_finishing():
    """Lesson: a forgotten step must fail on units, not give a value 3600 times too big."""
    result = run("tisr - tsr", radiation(), "rsut")
    spec = compile_variable(
        "atmos.rsut.tavg-u-hxy-u.mon.glb", horizontal="regular_xy", kinds=CLAIMS
    )
    with pytest.raises(MipwrightError, match="missing a time division"):
        finish(result, spec, KINDS)


def test_direct_variable_keeps_its_units():
    data = canonical_data().rename(x="2t")
    assert run("`2t`", data, "tas")["tas"].attrs == {"units": "K"}


def test_period_from_the_recipe_overrides():
    result = run('deaccumulate(tsr, period="6h")', radiation())
    np.testing.assert_allclose(result["out"].values, 300.0 / 6)


def test_deaccumulate_needs_an_accumulated_field():
    data = canonical_data().rename(x="tsr")
    data["tsr"].attrs = {"units": "J m-2"}
    with pytest.raises(MipwrightError, match=r"deaccumulate\(tsr\): not accumulated"):
        run("deaccumulate(tsr)", data)


def test_fields_accumulated_over_different_periods_are_not_added():
    data = radiation()
    data["tsr"].attrs["accumulated"] = "6h"
    with pytest.raises(MipwrightError, match="tisr - tsr: accumulated over 1h and 6h"):
        run("deaccumulate(tisr - tsr)", data)


def test_compatible_units_are_converted_before_adding():
    data = radiation()
    data["tisr"].attrs["units"] = "kJ m-2"
    result = run("tisr + tsr", data)
    assert result["out"].attrs["units"] == "kJ m-2"
    np.testing.assert_allclose(result["out"].values, 3600.0 * 400 + 3600.0 * 300 / 1000)


def test_scale_brings_its_units():
    data = canonical_data().rename(x="intpp")
    data["intpp"].attrs = {"units": "mol m-2 s-1"}
    result = run('scale(intpp, factor=12.011, units="g mol-1")', data)
    assert result["out"].attrs["units"] == "g m-2 s-1"
    np.testing.assert_allclose(result["out"].values, data["intpp"].values * 12.011, rtol=1e-6)


def test_unit_problems_are_found_before_any_data():
    recipe = parse(
        'deaccumulate(tisr, period="1 week") + `2t` + scale(tsr, factor="a")',
        {"tisr", "tsr", "2t"},
        OPS,
    )
    with pytest.raises(MipwrightError) as err:
        derive_units(recipe, {"tisr": "J m-2", "tsr": "J m-2", "2t": "bananas"}, OPS)
    assert err.value.problems == (
        "deaccumulate(tisr, period='1 week'): duration '1 week' not understood; "
        "write e.g. 1h, 30min, 3600s, 1d",
        "2t: units 'bananas' not understood ('bananas' is not defined in the unit registry)",
        "scale(tsr, factor='a'): scale factor must be a number, got 'a'",
    )


def test_derived_units_of_a_product():
    recipe = parse("a * b / 2", {"a", "b"}, OPS)
    assert to_cf(derive_units(recipe, {"a": "kg m-3", "b": "m"}, OPS)) == "kg m-2"


def test_a_number_is_not_a_result():
    with pytest.raises(MipwrightError, match="the result is a number"):
        run("1 + 2", radiation())


def test_unary_minus():
    np.testing.assert_allclose(run("-tsr", radiation())["out"].values, -3600.0 * 300)


def test_inputs_are_not_changed():
    data = radiation()
    before = data.copy(deep=True)
    run("deaccumulate(tisr - tsr)", data)
    xr.testing.assert_identical(data, before)


def test_bounds_and_masks_follow_only_when_their_dimensions_do():
    data = radiation()
    data["mask_sea"] = (("lat", "lon"), np.ones((3, 3), bool))
    result = run("deaccumulate(tsr)", data)
    assert sorted(map(str, result.data_vars)) == ["mask_sea", "out", "time_bounds"]


def test_a_recipe_that_is_one_input_leaves_the_inputs_attributes_alone():
    # the run record reads the inputs' attributes after evaluating
    data = radiation()
    result = run("tsr", data, "out")
    assert result["out"].attrs == {"units": "J m-2"}
    assert data["tsr"].attrs == {"units": "J m-2", "accumulated": "1h"}


# surface_layer


def ocean(positive="down", depths=(5.0, 15.0, 30.0)):
    """Canonical depth-level data with layer bounds, stored in either direction."""
    ds = canonical_data(levels=list(depths))
    ds["level"].attrs = {"units": "m", "positive": positive, "level_kind": "depth"}
    ds["level_bounds"] = (("level", "bound"), np.array([[0.0, 10.0], [10.0, 20.0], [20.0, 40.0]]))
    return ds


def test_surface_layer_is_the_uppermost_layer_as_it_is():
    ds = ocean()
    out = run("surface_layer(x)", ds)
    assert out["out"].dims == ("time", "lat", "lon")
    np.testing.assert_array_equal(out["out"].values, ds["x"].isel(level=0).values)
    assert "level" not in out.variables and "level_bounds" not in out.variables
    assert out["out"].attrs == {"units": "K"}


def test_surface_layer_finds_the_top_whichever_way_the_levels_are_stored():
    up = ocean(positive="up", depths=(-30.0, -15.0, -5.0))
    np.testing.assert_array_equal(run("surface_layer(x)", up)["out"].values, up["x"].isel(level=2))
    rev = ocean(depths=(30.0, 15.0, 5.0))
    np.testing.assert_array_equal(
        run("surface_layer(x)", rev)["out"].values, rev["x"].isel(level=2)
    )


def test_surface_layer_of_a_sum_is_the_sum_of_the_surface_layers():
    ds = ocean()
    ds["y"] = ds["x"] * 2
    out = run("surface_layer(x + y)", ds)
    np.testing.assert_array_equal(out["out"].values, 3 * ds["x"].isel(level=0).values)


def test_surface_layer_needs_depth_levels():
    with pytest.raises(MipwrightError, match="has no levels"):
        run("surface_layer(x)", canonical_data())
    with pytest.raises(MipwrightError, match="level_kind is 'pressure'"):
        run("surface_layer(x)", canonical_data(levels=[1000, 500]))


def test_surface_dfe_finishes_with_the_surface_coordinate():
    ds = ocean()
    ds["x"].attrs = {"units": "mol m-3"}
    spec = compile_variable(
        "ocnBgchem.dfe.tavg-ols-hxy-sea.mon.glb", horizontal="regular_xy", kinds=CLAIMS
    )
    done = finish(run("surface_layer(x)", ds, name="x"), spec, KINDS).dataset
    assert done["dfe"].dims == ("time", "lat", "lon")
    assert done["dfe"].encoding["coordinates"] == "seasurface"
    assert done["seasurface"].values.item() == b"ocean_surface_layer"


# above_surface


def mountains(units="Pa", factor=1.0):
    """Canonical data at 925 and 500 hPa, with a surface pressure of 850 hPa (a mountain) at the
    first latitude, exactly 925 hPa at the second, and 1000 hPa at the third."""
    ds = canonical_data(levels=[925, 500])
    rows = np.array([85000.0, 92500.0, 100000.0], "float32") * factor
    pressure = np.broadcast_to(rows[None, :, None], (3, 3, 3))
    ds["sp"] = (("time", "lat", "lon"), pressure.copy(), {"units": units})
    return ds


@pytest.mark.parametrize(("units", "factor"), [("Pa", 1.0), ("hPa", 0.01)])
def test_above_surface_drops_only_what_is_below_the_ground(units, factor):
    ds = mountains(units, factor)
    out = run("above_surface(x, sp)", ds)["out"]
    assert out.dims == ds["x"].dims and out.dtype == ds["x"].dtype
    assert out.attrs == {"units": "K"}
    want = ds["x"].values.copy()
    want[:, 0, 0] = np.nan  # 925 hPa over the mountain; a level at the surface itself stays
    np.testing.assert_array_equal(out.values, want)


def test_above_surface_follows_the_surface_pressure_in_time():
    ds = mountains()
    ds["sp"][1] = 100000.0
    out = run("above_surface(x, sp)", ds)["out"]
    assert out.isel(level=0, lat=0).isnull().all("lon").values.tolist() == [True, False, True]


def test_above_surface_is_missing_where_the_surface_pressure_is():
    ds = mountains()
    ds["sp"][0, 2, 0] = np.nan
    out = run("above_surface(x, sp)", ds)["out"]
    assert out[0, :, 2, 0].isnull().all() and out[0, :, 2, 1].notnull().all()


def test_above_surface_stays_lazy():
    ds = mountains().chunk(time=1)
    assert run("above_surface(x, sp)", ds)["out"].chunks is not None


def test_an_operation_gets_the_units_of_an_expression():
    """hPa times a number with units is Pa: the array has to say so, not its left side's hPa."""
    ds = mountains("hPa", 0.01)
    text = 'above_surface(x, scale(sp, factor=100, units="Pa hPa-1"))'
    np.testing.assert_array_equal(
        run(text, ds)["out"].values, run("above_surface(x, sp)", ds)["out"].values
    )


def test_above_surface_refuses_what_it_cant_compare():
    ds = mountains()
    with pytest.raises(MipwrightError, match="1 problem") as err:
        run("above_surface(sp, x)", ds)
    assert "the surface pressure is in 'K', not a pressure" in str(err.value.problems)
    with pytest.raises(MipwrightError, match="has no levels"):
        run("above_surface(sp, sp)", ds)
    with pytest.raises(MipwrightError, match="needs dimensions time, lat, lon, has lat, lon"):
        run("above_surface(x, sp)", ds.assign(sp=ds["sp"].isel(time=0, drop=True)))
    ocean_levels = ocean().assign(sp=ds["sp"])
    with pytest.raises(MipwrightError, match="level_kind is 'depth'"):
        run("above_surface(x, sp)", ocean_levels)


def test_a_number_is_added_in_the_fields_units():
    """1 is 100 %: 30 % minus 1 gave 29 %."""
    data = canonical_data().rename(x="clt")
    data["clt"] = data["clt"] * 0 + 30.0
    data["clt"].attrs = {"units": "%"}
    result = run("clt - 1", data)
    np.testing.assert_allclose(result["out"].values, -70.0)
    assert result["out"].attrs["units"] == "%"
    np.testing.assert_allclose(run("1 - clt", data)["out"].values, 0.7)


@pytest.mark.parametrize(("text", "verb"), [("a - b", "subtract"), ("a + b", "add")])
def test_temperatures_in_degc_are_not_added_or_subtracted(text, verb):
    """20 degC minus 10 degC was labelled 10 degC, and became 283.15 K in the file."""
    recipe = parse(text, {"a", "b"}, OPS)
    with pytest.raises(MipwrightError) as err:
        derive_units(recipe, {"a": "degC", "b": "K"}, OPS)
    assert f"can't {verb} temperatures in 'degC' and 'K'" in str(err.value)
    assert to_cf(derive_units(recipe, {"a": "K", "b": "K"}, OPS)) == "K"


def test_a_ratio_of_two_sums_is_no_longer_a_sum():
    """It kept ``accumulated``, so a deaccumulate or a time mean of it went wrong."""
    result = run("time_mean(tsr / tisr)", radiation(), frequency="mon")
    np.testing.assert_allclose(result["out"].values, 0.75)
    with pytest.raises(MipwrightError, match="not accumulated"):
        run("deaccumulate(tsr / tisr)", radiation())


def test_a_product_with_a_sum_is_still_a_sum_on_either_side():
    data = radiation()
    data["area"] = data["tsr"].copy().assign_attrs(units="m2") * 0 + 2.0
    data["area"].attrs = {"units": "m2"}
    for text in ("deaccumulate(area * tsr)", "deaccumulate(tsr * area)"):
        np.testing.assert_allclose(run(text, data)["out"].values, 600.0)


@pytest.mark.parametrize("text", ["tsr * tisr", "area / tsr"])
def test_sums_that_cant_be_combined_are_refused(text):
    data = radiation()
    data["area"] = data["tsr"].copy()
    data["area"].attrs = {"units": "m2"}
    with pytest.raises(MipwrightError, match="deaccumulate it first"):
        run(text, data)


def test_units_problems_name_the_right_one_of_many_inputs():
    """The eleventh input's key starts like the second's."""
    names = [f"{i}v" for i in range(12)]
    recipe = parse(" + ".join(f"`{n}`" for n in names), set(names), OPS)
    units = dict.fromkeys(names, "K") | {"11v": "m"}
    with pytest.raises(MipwrightError) as err:
        derive_units(recipe, units, OPS)
    assert err.value.problems[0].split(":")[0].endswith("`10v` + `11v`")
