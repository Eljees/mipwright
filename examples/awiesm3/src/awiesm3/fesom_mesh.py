"""The ``fesom_mesh`` grid provider: what FESOM's output files lack or get wrong, from its mesh.

Cells: the XIOS files carry each node's corners, but only the centres of the elements around
it, so a coastal node's cell stays open on the coast side (5265 CORE3 nodes lie outside their
own corners, found on Levante 2026-12-20). ``mesh.nc`` (pyfesom2 ``writeCDO`` with
``coast=True``, the grid AWI's own CMOR campaign uses) has closed cells with up to 16 corners
and double-precision centres. The provider gives those as canonical ``lat``, ``lon`` and
``lat_vertices``/``lon_vertices``, and the reader uses them over the file's.

Levels: FESOM writes only the mid-points of its z-levels. The layer interfaces, which bound
those levels, are in the mesh's ``fesom.mesh.diag.nc`` (``nz``: interfaces, ``nz1``:
mid-points, positive down, units "meters"). The provider reads them from the grid's ``path``
and gives the canonical ``level`` (mid-points) and ``level_bounds`` (consecutive interfaces).
The reader checks the files' levels against these mid-points, which catches a wrong mesh. (The
REcoM notes first pointed at core3_nocav, with 211726 nodes. The run used core3, with 220509.)

Fields (for fixed fields like areacello, volcello and thkcello): ``cell_area`` is ``mesh.nc``'s
``cell_area`` (m2). ``level_area`` is the diag's ``nod_area`` for each layer (the area at its top
interface, which shrinks near the sea floor), missing where the layer is dry (below the sea
floor, or above it under an ice shelf, where ``nod_area`` is 0). ``level_thickness`` is the
distance between a layer's interfaces. ``cell_thickness`` is that distance in each cell, missing
where ``level_area`` is: full layers, as FESOM has without partial cells. AWI's published
areacello, volcello and thkcello are ``cell_area``, ``level_area x level_thickness`` and
``cell_thickness`` (checked on Levante 2026-12-20 and 12-21, 3.8e-6).
"""

from pathlib import Path

import numpy as np
import xarray as xr

from mipwright import canonical
from mipwright.errors import MipwrightError
from mipwright.model import Geometry, Grid
from mipwright.units import conversion

DIAG = "fesom.mesh.diag.nc"
CELLS = "mesh.nc"


def cells(mesh: xr.Dataset, where: str) -> xr.Dataset:
    """Canonical centres and corners from a pyfesom2 CDO grid (``ncells``, ``vertices``)."""
    missing = [v for v in ("lat", "lon", "lat_bnds", "lon_bnds") if v not in mesh.variables]
    if missing:
        raise MipwrightError("model", f"{where}: no {', '.join(missing)}")
    corners = {
        canonical.VERTICES[0]: mesh["lat_bnds"],
        canonical.VERTICES[1]: mesh["lon_bnds"],
    }
    if any(np.isnan(c.values).any() for c in corners.values()):
        raise MipwrightError("model", f"{where}: corners with missing values")
    dims = (canonical.CELL, canonical.VERTEX)
    return xr.Dataset(
        coords={
            canonical.LAT: (canonical.CELL, mesh["lat"].values.astype("float64")),
            canonical.LON: (canonical.CELL, mesh["lon"].values.astype("float64")),
            **{k: (dims, v.values.astype("float64")) for k, v in corners.items()},
        }
    )


def fields(diag: xr.Dataset, mesh: xr.Dataset, level: xr.Dataset, where: str) -> xr.Dataset:
    """Canonical ``cell_area``, ``level_area``, ``level_thickness`` and ``cell_thickness`` from
    the mesh's files; ``level`` is what ``levels`` gives for them."""
    missing = [n for n, ds in (("cell_area", mesh), ("nod_area", diag)) if n not in ds]
    if missing:
        raise MipwrightError("model", f"{where}: no {', '.join(missing)}")
    interfaces = level[canonical.LEVEL_BOUNDS].values
    nod_area = np.asarray(diag["nod_area"].values, dtype="float64")
    if nod_area.shape[0] != interfaces.shape[0] + 1:
        raise MipwrightError(
            "model",
            f"{where}: nod_area has {nod_area.shape[0]} levels, the mesh {interfaces.shape[0] + 1}"
            " interfaces",
        )
    nodes = mesh["cell_area"].size
    if nod_area.shape[1] != nodes:
        raise MipwrightError(
            "model",
            f"{where}: {DIAG} has {nod_area.shape[1]} nodes, {CELLS} {nodes} (two meshes?)",
        )
    area = {"units": "m2"}
    wet = nod_area[:-1] > 0
    thickness = interfaces[:, 1] - interfaces[:, 0]
    return xr.Dataset(
        {
            "cell_area": (canonical.CELL, mesh["cell_area"].values.astype("float64"), area),
            "level_area": (
                (canonical.LEVEL, canonical.CELL),
                np.where(wet, nod_area[:-1], np.nan),
                area,
            ),
            "level_thickness": (canonical.LEVEL, thickness, {"units": "m"}),
            "cell_thickness": (
                (canonical.LEVEL, canonical.CELL),
                np.where(wet, thickness[:, None], np.nan),
                {"units": "m"},
            ),
        }
    )


def levels(diag: xr.Dataset, where: str) -> xr.Dataset:
    """Canonical ``level`` and ``level_bounds`` from a mesh diag's interfaces ``nz``."""
    if "nz" not in diag:
        raise MipwrightError("model", f"{where}: no interfaces 'nz'")
    nz = diag["nz"]
    convert = conversion(nz.attrs.get("units", "m"), "m", layer="model", what=f"{where} nz")
    interfaces = np.abs(np.asarray(convert.apply(nz).values, dtype="float64"))  # top is -0.0
    if interfaces.size < 2 or not np.all(np.diff(interfaces) > 0):
        raise MipwrightError("model", f"{where}: interfaces 'nz' are not increasing with depth")
    mid = (interfaces[:-1] + interfaces[1:]) / 2
    if "nz1" in diag and not np.allclose(np.abs(diag["nz1"].values), mid):
        raise MipwrightError("model", f"{where}: mid-points 'nz1' are not halfway between 'nz'")
    attrs = {"units": "m", "positive": "down", "level_kind": "depth"}
    return xr.Dataset(
        coords={
            canonical.LEVEL: (canonical.LEVEL, mid, attrs),
            canonical.LEVEL_BOUNDS: (
                (canonical.LEVEL, canonical.BOUND),
                np.stack([interfaces[:-1], interfaces[1:]], axis=1),
            ),
        }
    )


class FesomMesh:
    """Registered as ``fesom_mesh`` under ``mipwright.grids``."""

    name = "fesom_mesh"

    def geometry(self, grid: Grid, sample: xr.Dataset | None) -> Geometry:
        """The mesh's centres, corners and levels, and the fields the grid declares."""
        if not grid.path:
            raise MipwrightError(
                "edge",
                f"grid {grid.name!r}: the run file doesn't say where the mesh is; add "
                f"input.grids: {{{grid.name}: <folder with {DIAG}>}}",
            )
        paths = {name: Path(grid.path) / name for name in (DIAG, CELLS)}
        for name, path in paths.items():
            if not path.is_file():
                raise MipwrightError("model", f"grid {grid.name!r}: no {name} in {grid.path}")
        with (
            xr.open_dataset(paths[DIAG], decode_times=False) as diag,
            xr.open_dataset(paths[CELLS], decode_times=False) as mesh,
        ):
            level = levels(diag, str(paths[DIAG]))
            coords = xr.merge([level, cells(mesh, str(paths[CELLS]))])
            where = str(Path(grid.path))
            given = fields(diag, mesh, level, where) if grid.fields else xr.Dataset()
        return Geometry(
            layout=grid.layout, coords=coords, fields=given.assign_coords(coords.coords)
        )


FESOM_MESH = FesomMesh()
