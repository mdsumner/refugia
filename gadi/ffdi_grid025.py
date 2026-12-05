"""Daily KBDI, drought factor and FFDI on the 0.25 degree grid of Copernicus CEMS fire danger.

    python3 gadi/ffdi_grid025.py DAILY_DIR OUT.nc

DAILY_DIR is the output folder of gadi/ffdi_daily.py (kbdi_df_<SPINUP>_<LAST>.nc and
ffdi_fy<YYYY>.nc). Each 0.25 degree cell, centred on multiples of 0.25 degrees as in CEMS
cems-fire-historical-v1 at grid 0.25/0.25, holds exactly 5 x 5 AGCD 0.05 degree pixels; the value
is the mean over the cell's land pixels, and npix is how many there are. Days span the fire years
present. About 50 MB for 1980-2025: bring it back and compare with checks/ffdi_cems.py.
"""
import glob
import os
import re
import sys

import numpy as np
import xarray as xr

from ffdi_io import write_atomic


def block_sum(a, lat, lon):
    """Sum over each 0.25 degree cell of the last two axes (lat, lon) of a, NaN as 0."""
    il = np.round(np.asarray(lat) * 4).astype(int); io = np.round(np.asarray(lon) * 4).astype(int)
    ul, uo = np.unique(il), np.unique(io)
    a = np.nan_to_num(np.asarray(a, dtype="float64"))
    rows = np.stack([a[..., il == i, :].sum(-2) for i in ul], -2)          # (..., nlat025, nlon)
    out = np.stack([rows[..., io == j].sum(-1) for j in uo], -1)            # (..., nlat025, nlon025)
    return out, ul / 4, uo / 4


def main(daily, out):
    kf = sorted(glob.glob(os.path.join(daily, "kbdi_df_*.nc")))
    ff = sorted(glob.glob(os.path.join(daily, "ffdi_fy*.nc")))
    if not kf or not ff:
        sys.exit(f"no kbdi_df_*.nc or ffdi_fy*.nc in {daily}")
    years = [int(re.search(r"ffdi_fy(\d{4})", f).group(1)) for f in ff]
    k = xr.open_dataset(kf[-1])
    parts, npix = [], None
    for fy, f in zip(years, ff):   # a fire year at a time, to keep memory small
        with xr.open_dataset(f) as d:
            ffdi = d["ffdi"].transpose("time", "lat", "lon").load()
        kd = k[["kbdi", "drought_factor"]].sel(time=ffdi.time).load()
        if npix is None:
            land = ffdi.notnull().any("time").values
            npix, lat, lon = block_sum(land, ffdi.lat, ffdi.lon)
            n = np.where(npix > 0, npix, np.nan)
        part = xr.Dataset(coords={"time": ffdi.time.values, "lat": lat, "lon": lon})
        for name, da in (("kbdi", kd.kbdi), ("drought_factor", kd.drought_factor), ("ffdi", ffdi)):
            v = np.where(land, da.transpose("time", "lat", "lon").values, np.nan)
            part[name] = (("time", "lat", "lon"), (block_sum(v, ffdi.lat, ffdi.lon)[0] / n).astype("float32"))
        parts.append(part)
    k.close()
    ds = xr.concat(parts, "time")
    ds["npix"] = (("lat", "lon"), npix.astype("int16"))
    ds.attrs.update(source=f"gadi/ffdi_daily.py output in {daily}, fire years {years[0]}-{years[-1]}",
                    method="mean of the AGCD 0.05 degree land pixels in each 0.25 degree cell")
    enc = {v: {"zlib": True, "complevel": 4} for v in ("kbdi", "drought_factor", "ffdi")}
    write_atomic(out, lambda p: ds.to_netcdf(p, encoding=enc))
    print(f"{out}: {ds.sizes['time']} days, {int((npix > 0).sum())} cells with land "
          f"({int((npix >= 13).sum())} at least half land), FFDI mean {float(ds.ffdi.mean()):.2f}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
