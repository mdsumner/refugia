"""Daily values of one or more gadi/ffdi_daily.py runs at points, such as weather stations.

    python3 gadi/ffdi_points.py POINTS.csv OUT.csv DAILY_DIR [DAILY_DIR ...]

POINTS.csv has columns station, lat, lon (checks/harris_lucas_stations.csv: the Tasmanian
stations of Harris and Lucas 2019). Each DAILY_DIR holds ffdi_fy<YYYY>.nc; the run is named by
its parent folder (ffdi, ffdi_noon, ffdi_r2). For each point and run, two series: "nearest", the
nearest land pixel (pixels over the sea are empty), and "mean3x3", the mean of the land pixels
among the 3 x 3 around it (about 15 km). Writes OUT.csv, one row per run, station, kind and day:
ffdi, drought_factor, kbdi, tasmax, hursmin, sfcwindmax (for a noon run the values at 12:00
AEST under the same names), pr, and the nearest pixel's lat, lon and distance (km). Small:
bring it back.
"""
import glob
import os
import re
import sys

import numpy as np
import pandas as pd
import xarray as xr

from ffdi_io import log, write_atomic

VARS = ["ffdi", "drought_factor", "kbdi", "tasmax", "hursmin", "sfcwindmax", "pr"]


def km(lat0, lon0, lat, lon):
    """Distance on a sphere of radius 6371 km."""
    p0, p, dl = np.radians(lat0), np.radians(lat), np.radians(lon - lon0)
    c = np.sin(p0) * np.sin(p) + np.cos(p0) * np.cos(p) * np.cos(dl)
    return 6371 * np.arccos(np.clip(c, -1, 1))


def locate(land, lat, lon, plat, plon):
    """Index of the nearest land pixel, and its distance."""
    la, lo = np.meshgrid(lat, lon, indexing="ij")
    d = np.where(land, km(plat, plon, la, lo), np.inf)
    i, j = np.unravel_index(np.argmin(d), d.shape)
    return i, j, d[i, j]


def main(points, out, *dirs):
    pts = pd.read_csv(points)
    rows = []
    for d in dirs:
        run = os.path.basename(os.path.dirname(os.path.normpath(d)))
        files = sorted(glob.glob(os.path.join(d, "ffdi_fy*.nc")))
        if not files:
            sys.exit(f"no ffdi_fy*.nc in {d}")
        with xr.open_dataset(files[0]) as f0:
            land = f0["ffdi"].notnull().any("time").values
            lat, lon = f0.lat.values, f0.lon.values
            weather = f0.attrs.get("weather", "daily")
        where = [locate(land, lat, lon, p.lat, p.lon) for p in pts.itertuples()]
        log(run, f"({weather} weather):", ", ".join(f"{p.station} at {lat[i]:.2f} {lon[j]:.2f} ({dist:.1f} km)"
                                                     for p, (i, j, dist) in zip(pts.itertuples(), where)))
        for f in files:
            fy = int(re.search(r"ffdi_fy(\d{4})", f).group(1))
            with xr.open_dataset(f) as ds:   # read once, then index in memory: reading a pixel at a
                ds = ds[VARS].load()          # time decompressed the whole file for each
            for p, (i, j, dist) in zip(pts.itertuples(), where):
                box = ds.isel(lat=slice(max(i - 1, 0), i + 2), lon=slice(max(j - 1, 0), j + 2))
                for kind, x in (("nearest", ds.isel(lat=i, lon=j)), ("mean3x3", box.mean(["lat", "lon"]))):
                    t = x.to_dataframe()[VARS].reset_index()
                    t.insert(0, "kind", kind); t.insert(0, "station", p.station); t.insert(0, "run", run)
                    t["fire_year"] = fy; t["weather"] = weather
                    t["pixel_lat"], t["pixel_lon"], t["pixel_km"] = lat[i], lon[j], dist
                    rows.append(t)
        log(run, f"{len(files)} fire years")
    t = pd.concat(rows, ignore_index=True)
    write_atomic(out, lambda p: t.to_csv(p, index=False, float_format="%.5g"))
    log("wrote", out, f"({len(t)} rows)")


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
