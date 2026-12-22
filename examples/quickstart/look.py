"""Prints what is in the quick start's outputs (docs/quickstart.md)."""

from pathlib import Path

import xarray as xr

for path in sorted(Path("cmorized").glob("**/*.nc")):
    ds = xr.open_dataset(path)
    field = ds[ds.attrs["variable_id"]]
    area = xr.ufuncs.cos(xr.ufuncs.deg2rad(ds["lat"]))  # rows of cells near the poles are smaller
    print(f"{field.name}: {field.attrs['long_name']}")
    print(f"  size         {dict(field.sizes)}")
    print(f"  coordinates  {', '.join(sorted(map(str, field.coords)))}")
    print(f"  cell_methods {field.attrs['cell_methods']}")
    print(f"  global mean  {field.weighted(area).mean().item():.1f} {field.attrs['units']}")
