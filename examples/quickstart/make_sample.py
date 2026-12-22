"""Writes one year of made-up model output for the quick start (docs/quickstart.md).

The files are laid out like AWI-ESM3's atmosphere output (OpenIFS, written by XIOS) on its real
192 x 400 grid, but no model ran: the values come from the short formulas below. They are there
to try mipwright with, not to publish or study.

    python make_sample.py             # writes outdata/ next to this script
    python make_sample.py DIRECTORY   # writes DIRECTORY/outdata/
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

YEAR = 1850
NLAT, NLON = 192, 400
HOUR = 3600.0  # seconds; the model sums its radiation over each hourly step


def temperature(lat: np.ndarray, day: np.ndarray) -> np.ndarray:
    """2 m temperature in K (time, lat): warm at the equator, and each hemisphere has a summer."""
    s = np.sin(np.deg2rad(lat))
    season = np.cos(2 * np.pi * (day - 200) / 365)  # 1 in mid-July, -1 in mid-January
    return 301.0 - 40.0 * s**2 + 14.0 * s * season[:, None]


def sunlight(lat: np.ndarray, day: np.ndarray) -> np.ndarray:
    """Sunlight at the top of the atmosphere in W m-2 (time, lat), the mean over a day."""
    tilt = np.deg2rad(23.44) * np.sin(2 * np.pi * (day - 81) / 365)[:, None]
    phi = np.deg2rad(lat)
    noon_to_sunset = np.arccos(np.clip(-np.tan(phi) * np.tan(tilt), -1, 1))
    up = noon_to_sunset * np.sin(phi) * np.sin(tilt)
    across = np.cos(phi) * np.cos(tilt) * np.sin(noon_to_sunset)
    return 1361.0 / np.pi * (up + across)


def dataset(name: str, units: str, values: np.ndarray, lat, lon, edges) -> xr.Dataset:
    """One variable (time, lat) as XIOS writes it, the same at every longitude."""
    bounds = np.stack([edges[:-1], edges[1:]], axis=1)
    time_attrs = {
        "standard_name": "time",
        "calendar": "gregorian",
        "units": f"seconds since {YEAR}-01-01 00:00:00",
    }
    data = np.repeat(values[:, :, None], len(lon), axis=2).astype("float32")
    attrs = {
        "units": units,
        "online_operation": "average",
        "interval_operation": "1 month",
        "interval_write": "1 month",
    }
    return xr.Dataset(
        {
            name: (("time_counter", "lat", "lon"), data, attrs, {"_FillValue": np.float32(1e20)}),
            "time_counter_bounds": (("time_counter", "axis_nbounds"), bounds),
        },
        coords={
            "lat": ("lat", lat, {"standard_name": "latitude", "units": "degrees_north"}),
            "lon": ("lon", lon, {"standard_name": "longitude", "units": "degrees_east"}),
            "time_counter": (
                "time_counter",
                bounds.mean(axis=1),
                {**time_attrs, "bounds": "time_counter_bounds"},
            ),
        },
        attrs={"title": "Made-up data for mipwright's quick start, not output of any model"},
    )


def main(directory: Path) -> None:
    lat = np.linspace(-89.53125, 89.53125, NLAT, dtype="float32")
    lon = (0.45 + 360.0 / NLON * np.arange(NLON)).astype("float32")
    months = pd.date_range(f"{YEAR}-01-01", periods=13, freq="MS")
    edges = np.array([(m - months[0]).total_seconds() for m in months])
    day = (edges[:-1] + edges[1:]) / 2 / 86400  # the middle of each month, in days

    sun = sunlight(lat, day)
    reflected = 0.25 + 0.3 * np.sin(np.deg2rad(lat)) ** 2  # the share sent back to space
    fields = {
        "2t": ("K", temperature(lat, day)),
        "tisr": ("J m-2", HOUR * sun),  # sunlight coming in
        "tsr": ("J m-2", HOUR * sun * (1 - reflected)),  # sunlight that stays
    }
    target = directory / "outdata" / "oifs"
    target.mkdir(parents=True, exist_ok=True)
    for name, (units, values) in fields.items():
        path = target / f"atm_remapped_1m_{name}_{YEAR}-{YEAR}.nc"
        dataset(name, units, values, lat, lon, edges).to_netcdf(path, engine="netcdf4")
        print(f"wrote {path.relative_to(directory)}")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent)
