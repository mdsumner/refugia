"""Copernicus CEMS fire danger (cems-fire-historical-v1: GEFF on ERA5) for the Tasmania pilot box.

    uv run --with cdsapi python sources/cems_fire.py [OUTDIR [FIRST LAST]]

Downloads the Keetch-Byram drought index, the drought factor and the McArthur (Mark 5) fire
danger index, daily, reanalysis, consolidated, system 4.1, on the 0.25 degree grid over 143.5 to
149 E, 44 to 39.25 S, as NetCDF (default OUTDIR data/cems, years 1979 to 2025, which covers fire
years 1980-2025). Up to three calendar years per request (at most 3,294 fields; the service
allows 3,720), because the wait in the EWDS queue is per request: OUTDIR/cems_fire_tasmania_<YYYY>.nc
for one year or cems_fire_tasmania_<FIRST>-<LAST>.nc for a run of years. Years already in either
kind of file are skipped, so rerun after a failure; checks/ffdi_cems.py reads both.

Needs an account on the Copernicus Early Warning Data Store (https://ewds.climate.copernicus.eu),
the dataset's licence accepted at the bottom of its download page, and the personal access token
from your EWDS profile page: in environment variable EWDS_KEY, or else in the file ~/.ewds_key
(only the token; chmod 600), which keeps it off the command line and out of shell history.
Licence CC BY 4.0. Compare with checks/ffdi_cems.py.
"""
import glob
import os
import re
import sys

import cdsapi

URL = "https://ewds.climate.copernicus.eu/api"
AREA = [-39.25, 143.5, -44.0, 149.0]   # N, W, S, E: the grid of gadi/ffdi_grid025.py
VARIABLES = ["keetch_byram_drought_index", "drought_factor", "fire_danger_index"]
PER_REQUEST = 3                          # years: 3 x 366 days x 3 variables < 3,720 fields


def have(outdir):
    """Calendar years already downloaded, from the file names."""
    years = set()
    for f in glob.glob(os.path.join(outdir, "cems_fire_tasmania_*.nc")):
        m = re.search(r"cems_fire_tasmania_(\d{4})(?:-(\d{4}))?\.nc$", f)
        if m:
            years.update(range(int(m.group(1)), int(m.group(2) or m.group(1)) + 1))
    return years


def batches(years, done, size=PER_REQUEST):
    """Runs of consecutive missing years, at most `size` long."""
    run = []
    for y in years:
        if y in done:
            if run:
                yield run
            run = []
            continue
        run.append(y)
        if len(run) == size:
            yield run
            run = []
    if run:
        yield run


def key():
    k = os.environ.get("EWDS_KEY")
    f = os.path.expanduser("~/.ewds_key")
    if not k and os.path.exists(f):
        with open(f) as fh:
            k = fh.read().strip()
    return k or None   # None: cdsapi looks in ~/.cdsapirc


def request(years):
    return {"product_type": "reanalysis", "variable": VARIABLES,
            "dataset_type": "consolidated_dataset", "system_version": ["4_1"],
            "year": [str(y) for y in years], "month": [f"{m:02d}" for m in range(1, 13)],
            "day": [f"{d:02d}" for d in range(1, 32)], "grid": "0.25/0.25",
            "data_format": "netcdf", "area": AREA}


def main(outdir="data/cems", first=1979, last=2025):
    os.makedirs(outdir, exist_ok=True)
    todo = list(batches(range(int(first), int(last) + 1), have(outdir)))
    if not todo:
        print("all years present in", outdir)
        return
    client = cdsapi.Client(url=URL, key=key())
    for ys in todo:
        tag = str(ys[0]) if len(ys) == 1 else f"{ys[0]}-{ys[-1]}"
        path = os.path.join(outdir, f"cems_fire_tasmania_{tag}.nc")
        client.retrieve("cems-fire-historical-v1", request(ys), path + ".part")
        os.replace(path + ".part", path)
        print("wrote", path, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
