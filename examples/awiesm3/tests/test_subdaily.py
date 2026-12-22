"""Outputs every 1, 3 and 6 hours, from files on the native grid laid out as XIOS writes them,
and the daily and monthly ones averaged from the same files (wind speed and humidity).

Every one of these recipes runs on a small grid. Ten, one of each sort, go through the official
checker at the real grid size: one January, as a year of hourly data is 1.4 GB.
"""

import json
from pathlib import Path

import awiesm3
import numpy as np
import pytest
import xarray as xr
from awiesm3.reader import READER
from test_run import runfile
from xios_files import SUBDAILY_UNITS, native, subdaily, write_native

from mipwright.diagnose import diagnose
from mipwright.errors import MipwrightError
from mipwright.run import RunFile, run

MODEL = awiesm3.model()
SUBDAILY = [k for k in awiesm3.recipes() if k.split(".")[3] in ("1hr", "3hr", "6hr")]
FROM_HOURS = [*SUBDAILY, *(k for k, r in awiesm3.recipes().items() if "@oifs_1h`" in r)]
FROM_HOURS = sorted(set(FROM_HOURS))
JANUARY = {"directory": "outdata", "years": [1850, 1850], "months": [1, 1]}

HOURLY = "atmos.tas.tavg-h2m-hxy-u.1hr.glb"
SNAPSHOTS = "atmos.tas.tpt-h2m-hxy-u.3hr.glb"
AVERAGED = "atmos.tas.tavg-h2m-hxy-u.6hr.glb"
LEVELS = "atmos.hus.tpt-p7h-hxy-air.6hr.glb"
MAXIMUM = "atmos.wsg.tmax-h10m-hxy-u.1hr.glb"
REGION = "atmos.clt.tavg-u-hxy-u.1hr.30S-90S"
FLUX = "atmos.hfls.tavg-u-hxy-u.3hr.glb"
WIND = "atmos.sfcWind.tavg-h10m-hxy-u.mon.glb"
RELATIVE = "atmos.hurs.tavg-h2m-hxy-u.day.glb"
SPECIFIC = "atmos.huss.tpt-h2m-hxy-u.1hr.glb"
SEA_LEVEL = 101325.0  # Pa
MOUNTAIN = 65000.0  # Pa: the first 100 cells of the full size files


# Every recipe, small


# No level is below the ground; saturated air at 20 degC. Every other input is 7.0.
SMALL = {"sp": SEA_LEVEL, "2t": 293.15, "2d": 293.15}
WANT = {"ps": SEA_LEVEL, "tas": 293.15, "hurs": 100.0, "sfcWind": 7 * 2**0.5, "huss": 0.01446}


@pytest.fixture(scope="module")
def small(tmp_path_factory) -> dict[str, Path]:
    base = tmp_path_factory.mktemp("small")
    for name, v in MODEL.readable().items():
        if v.frequency in ("1hr", "3hr", "6hr"):
            options = subdaily(v.stream)
            value = SMALL.get(v.in_file, 7.0)
            write_native(base / "outdata", name, SUBDAILY_UNITS[v.in_file], value=value, **options)
    outcomes = run(RunFile.load(runfile(base, input=JANUARY, select=FROM_HOURS)))
    assert {o.branded: o.error for o in outcomes} == dict.fromkeys(FROM_HOURS)
    return {o.branded: o.path for o in outcomes if o.path is not None}


@pytest.mark.parametrize("branded", FROM_HOURS)
def test_every_recipe(small, branded):
    _realm, name, branding, frequency, _region = branded.split(".")
    with xr.open_dataset(small[branded]) as ds:
        hours = {"day": 24, "mon": 744}.get(frequency) or int(frequency.removesuffix("hr"))
        point = branding.startswith("tpt")
        assert ds.sizes["time"] == 744 // hours - point  # the snapshot of February 1st is cut
        assert ("time_bnds" in ds) != point
        # every input is in CMIP7's units
        np.testing.assert_allclose(ds[name].values, WANT.get(name, 7.0), rtol=1e-3)


def test_every_pressure_level_output_leaves_out_what_is_below_the_ground():
    recipes = {k: r for k, r in awiesm3.recipes().items() if k in SUBDAILY and "-air." in k}
    assert len(recipes) == 13
    assert all(r.startswith("above_surface(") for r in recipes.values())


# One of each sort, full size


def write_big(directory: Path, name: str) -> None:
    v = MODEL.readable()[name]
    ds = native(v.in_file, SUBDAILY_UNITS[v.in_file], rows=160, per_row=252, **subdaily(v.stream))
    steps = np.arange(ds.sizes["time_counter"], dtype="float32") / 100
    ramp = steps.reshape(-1, *[1] * (ds[v.in_file].ndim - 1))
    base = 280 if SUBDAILY_UNITS[v.in_file] == "K" else 0
    scale = 1e-4 if v.in_file == "hus" else 1
    shape = ds[v.in_file].shape
    data = np.broadcast_to(base + scale * ramp, shape).copy()
    if v.in_file == "sp":
        data[:] = SEA_LEVEL
        data[:, :100] = MOUNTAIN
    ds[v.in_file] = ds[v.in_file].copy(data=data)
    path = directory / v.files.format(year=1850)
    path.parent.mkdir(parents=True, exist_ok=True)
    ds.to_netcdf(path, engine="netcdf4")


CHECKED = [
    *(HOURLY, SNAPSHOTS, AVERAGED, LEVELS, MAXIMUM, REGION, FLUX),
    *(WIND, RELATIVE, SPECIFIC),
]


@pytest.fixture(scope="module")
def written(tmp_path_factory) -> dict[str, Path]:
    base = tmp_path_factory.mktemp("subdaily")
    inputs = ("2t@oifs_1h", "2t@oifs_3h_pt", "hus@oifs_6h_pl7h", "sp@oifs_6h_pt")
    near = ("2d@oifs_1h", "10u@oifs_1h", "10v@oifs_1h", "2d@oifs_1h_pt", "sp@oifs_1h_pt")
    for name in (*inputs, *near, "wsg10", "clt", "hfls"):
        write_big(base / "outdata", name)
    outcomes = run(RunFile.load(runfile(base, input=JANUARY, select=CHECKED)))
    assert {o.branded: o.error for o in outcomes} == dict.fromkeys(CHECKED)
    return {o.branded: o.path for o in outcomes if o.path is not None}


@pytest.mark.parametrize(
    ("branded", "steps", "time_range"),
    [
        (HOURLY, 744, "185001010030-185001312330"),
        # The snapshot of February 1st at 00:00 is outside January, so it is cut.
        (SNAPSHOTS, 247, "185001010300-185001312100"),
        (AVERAGED, 124, "185001010300-185001312100"),
        (LEVELS, 123, "185001010600-185001311800"),
        (FLUX, 248, "185001010130-185001312230"),
    ],
)
def test_file_names_and_time_axes(written, branded, steps, time_range):
    path = written[branded]
    assert path.name.endswith(f"_{time_range}.nc")
    assert path.name.split("_")[2] == branded.split(".")[3]
    with xr.open_dataset(path) as ds:
        assert ds.sizes["time"] == steps
        assert ("time_bnds" in ds) == (".tpt-" not in branded)


START = (
    "the run starts at 1850-01-01 00:00, its first snapshot is 3 h later; "
    "one at the start may be in an earlier file"
)


def test_the_record_and_diagnose_say_the_first_snapshot_may_be_missing(written):
    root = next(p for p in written[SNAPSHOTS].parents if p.name == "cmorized")
    found = diagnose(RunFile.load(root.parent / "run.yaml"))
    for branded in (HOURLY, SNAPSHOTS, AVERAGED):
        record = json.loads(
            (
                root / "records" / written[branded].parent.name / f"{written[branded].stem}.json"
            ).read_text()
        )
        assert record.get("assumed_start") == ([START] if branded == SNAPSHOTS else None)
        notes = found[branded]["years"].notes
        assert (f"assumed start: {START}" in notes) == (branded == SNAPSHOTS)


def test_values(written):
    with xr.open_dataset(written[HOURLY]) as ds:
        np.testing.assert_allclose(ds["tas"][:, 0], 280 + np.arange(744) / 100, rtol=1e-6)
    with xr.open_dataset(written[AVERAGED]) as ds:
        want = 280 + np.arange(744).reshape(-1, 6).mean(axis=1) / 100
        np.testing.assert_allclose(ds["tas"][:, 0], want, rtol=1e-6)


def test_levels_below_the_ground_are_missing(written):
    with xr.open_dataset(written[LEVELS]) as ds:
        missing = ds["hus"].isnull()
        below = ds["plev"] > MOUNTAIN
        assert int(below.sum()) == 3  # 925, 850 and 700 hPa
        np.testing.assert_array_equal(missing.isel(time=5)[:, :100].all("i"), below)
        assert not missing.isel(time=5)[:, 100:].any()


@pytest.mark.parametrize("branded", CHECKED)
def test_the_official_checker_finds_nothing_new(written, branded):
    pytest.importorskip("compliance_checker")
    from test_official_checker import KNOWN_IN_A_REGION, findings

    known = KNOWN_IN_A_REGION if branded == REGION else {}
    assert set(findings(written[branded], branded.split(".")[1])) <= set(known)


# The snapshot at New Year


def tas_file(base: Path, stream="oifs_3h_pt", *, year=1850, month=12) -> Path:
    """One month of ``2t`` as ``year``'s file, each value the number of its month."""
    options = {**subdaily(stream), "year": year, "month": month, "value": float(month)}
    return write_native(base / "outdata", f"2t@{stream}", **options)


def january_1851(base: Path) -> RunFile:
    january = {"directory": "outdata", "years": [1851, 1851], "months": [1, 1]}
    return RunFile.load(runfile(base, input=january, select=[SNAPSHOTS]))


def test_the_snapshot_at_new_year_comes_from_the_file_before(tmp_path):
    before, own = tas_file(tmp_path), tas_file(tmp_path, year=1851, month=1)
    runs = january_1851(tmp_path)
    (outcome,) = run(runs)
    assert outcome.error is None and outcome.path is not None
    assert outcome.path.name.endswith("_185101010000-185101312100.nc")
    with xr.open_dataset(outcome.path) as ds:
        assert ds.sizes["time"] == 248
        # The first value is December's file's, and only that one.
        assert ds["tas"][:2, 0].values.tolist() == [12.0, 1.0]
    record = json.loads(
        (
            runs.output_root / "records" / outcome.path.parent.name / f"{outcome.path.stem}.json"
        ).read_text()
    )
    assert record["inputs"]["2t"]["files"] == [str(before), str(own)]
    assert "assumed_start" not in record


def test_without_the_file_before_the_run_says_so(tmp_path):
    tas_file(tmp_path, year=1851, month=1)
    (outcome,) = run(runs := january_1851(tmp_path))
    assert outcome.error is None and outcome.path is not None
    record = json.loads(
        (
            runs.output_root / "records" / outcome.path.parent.name / f"{outcome.path.stem}.json"
        ).read_text()
    )
    assert "one at the start may be in an earlier file" in record["assumed_start"][0]


def test_only_a_file_that_ends_with_the_years_snapshot_is_added(tmp_path):
    snapshots, means = (MODEL.readable()[f"2t@{s}"] for s in ("oifs_3h_pt", "oifs_1h"))
    out = tmp_path / "outdata"
    own = out / snapshots.files.format(year=1851)
    assert READER.files(snapshots, out, 1851) == [own]  # missing: the run reports it
    before = tas_file(tmp_path)
    assert READER.files(snapshots, out, 1851) == [before, own]
    tas_file(tmp_path, month=11)  # ends on December 1st, 1850
    assert READER.files(snapshots, out, 1851) == [own]
    tas_file(tmp_path, "oifs_1h")
    assert READER.files(means, out, 1851) == [out / means.files.format(year=1851)]


def test_inputs_with_different_times_are_refused_not_a_crash(tmp_path):
    names = ("2t@oifs_3h_pt", "ts@oifs_3h_pt")
    one, other = (MODEL.readable()[n] for n in names)
    paths = [tas_file(tmp_path), tas_file(tmp_path, year=1851, month=1)]
    ts = write_native(tmp_path / "outdata", names[1], year=1851, **subdaily("oifs_3h_pt"))
    with pytest.raises(MipwrightError, match="don't have the same coordinates") as err:
        READER.read([*paths, ts], [one, other], None)
    assert any(
        p.startswith("ts") and "1851-01-01T00:00" not in p and "time=248" in p
        for p in err.value.problems
    )
