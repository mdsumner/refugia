"""Copernicus CEMS fire danger (cems-fire-historical-v1: GEFF on ERA5) for the Tasmania pilot box.

    uv run --with cdsapi python sources/cems_fire.py [OUTDIR [FIRST LAST]]

Downloads the Keetch-Byram drought index, the drought factor and the McArthur (Mark 5) fire
danger index, daily, reanalysis, consolidated, system 4.1, on the 0.25 degree grid over 143.5 to
149 E, 44 to 39.25 S, as NetCDF: OUTDIR/cems_fire_tasmania_<YYYY>.nc (default data/cems, years
1979 to 2025, which covers fire years 1980-2025). One request per calendar year (1,098 fields;
the service allows 3,720), and years already there are skipped, so rerun after a failure.

Needs an account on the Copernicus Early Warning Data Store (https://ewds.climate.copernicus.eu),
the dataset's licence accepted at the bottom of its download page, and the personal access token
from your EWDS profile page in environment variable EWDS_KEY (or as key: in ~/.cdsapirc). Licence
CC BY 4.0. Compare with checks/ffdi_cems.py.
"""
import os
import sys

import cdsapi

URL = "https://ewds.climate.copernicus.eu/api"
AREA = [-39.25, 143.5, -44.0, 149.0]   # N, W, S, E: the grid of gadi/ffdi_grid025.py
VARIABLES = ["keetch_byram_drought_index", "drought_factor", "fire_danger_index"]


def main(outdir="data/cems", first=1979, last=2025):
    os.makedirs(outdir, exist_ok=True)
    client = cdsapi.Client(url=URL, key=os.environ.get("EWDS_KEY"))
    for y in range(int(first), int(last) + 1):
        path = os.path.join(outdir, f"cems_fire_tasmania_{y}.nc")
        if os.path.exists(path):
            continue
        request = {"product_type": ["reanalysis"], "variable": VARIABLES,
                   "dataset_type": ["consolidated_dataset"], "system_version": ["4_1"],
                   "year": [str(y)], "month": [f"{m:02d}" for m in range(1, 13)],
                   "day": [f"{d:02d}" for d in range(1, 32)], "grid": ["0.25/0.25"],
                   "data_format": ["netcdf"], "area": AREA}
        client.retrieve("cems-fire-historical-v1", request, path + ".part")
        os.replace(path + ".part", path)
        print("wrote", path, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
