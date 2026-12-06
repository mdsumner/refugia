"""Compare two daily FFDI runs pixel by pixel, such as BARRA-R2 against BARRA-C2 weather, or
weather at noon against the day's extremes (FFDI_WEATHER=noon in gadi/ffdi_daily.py).

    python3 gadi/ffdi_pair.py DIR_A DIR_B OUT_STEM

DIR_A and DIR_B hold ffdi_fy<YYYY>.nc from gadi/ffdi_daily.py (A the reference, BARRA-C2). For
every fire year in both, over the pixel-days present in both, writes OUT_STEM.csv: one row per
fire year and variable (ffdi, tasmax, hursmin, sfcwindmax, drought_factor) with the means of A
and B, the mean and sd of B - A, the correlation of daily values, and for ffdi the 99th
percentiles and days at or above 12 and 25 in A, in B and in both. Also writes OUT_STEM.nc: per
pixel over all fire years, the mean of each variable in A and B and the correlation of daily
FFDI. Small: bring both back with the cell sums.

The drought factor comes from AGCD in both runs, so its rows should show no difference when the
runs share the KBDI file; FFDI differences are then from the weather alone.
"""
import glob
import os
import re
import sys

import numpy as np
import pandas as pd
import xarray as xr

from ffdi_io import write_atomic

VARS = ["ffdi", "tasmax", "hursmin", "sfcwindmax", "drought_factor"]


def fire_years(d):
    return {int(re.search(r"ffdi_fy(\d{4})\.nc$", f).group(1)): f
            for f in glob.glob(os.path.join(d, "ffdi_fy*.nc"))}


def source(ds):
    """BARRA-C2 or BARRA-R2, with " noon" for a run with FFDI_WEATHER=noon."""
    w = ds.attrs.get("weather", "daily")
    return ds.attrs.get("source", "?").split(" ")[0] + ("" if w == "daily" else f" {w}")


def main(dir_a, dir_b, stem):
    fa, fb = fire_years(dir_a), fire_years(dir_b)
    years = sorted(set(fa) & set(fb))
    if not years:
        sys.exit(f"no fire years in both {dir_a} and {dir_b}")
    rows, acc, grid, names = [], {}, None, None
    for fy in years:
        with xr.open_dataset(fa[fy]) as a, xr.open_dataset(fb[fy]) as b:
            a, b = xr.align(a.load(), b.load(), join="exact")
            names = names or (source(a), source(b))
            if grid is None:
                grid = a["ffdi"].isel(time=0, drop=True)
            for v in VARS:
                x = a[v].transpose("time", "lat", "lon").values.astype("float64")
                y = b[v].transpose("time", "lat", "lon").values.astype("float64")
                ok = np.isfinite(x) & np.isfinite(y)
                xs, ys = x[ok], y[ok]
                d = ys - xs
                r = dict(fire_year=fy, variable=v, source_a=names[0], source_b=names[1], n=ok.sum(),
                         mean_a=xs.mean(), mean_b=ys.mean(), diff_mean=d.mean(), diff_sd=d.std(),
                         r=np.corrcoef(xs, ys)[0, 1] if xs.std() > 0 and ys.std() > 0 else np.nan)
                if v == "ffdi":
                    r.update(p99_a=np.percentile(xs, 99), p99_b=np.percentile(ys, 99),
                             ge12_a=(xs >= 12).sum(), ge12_b=(ys >= 12).sum(), ge12_both=((xs >= 12) & (ys >= 12)).sum(),
                             ge25_a=(xs >= 25).sum(), ge25_b=(ys >= 25).sum(), ge25_both=((xs >= 25) & (ys >= 25)).sum())
                rows.append(r)
                # per pixel accumulators over all fire years
                x0, y0 = np.where(ok, x, 0), np.where(ok, y, 0)
                s = acc.setdefault(v, {k: 0 for k in ("n", "sa", "sb", "saa", "sbb", "sab")})
                s["n"] = s["n"] + ok.sum(0); s["sa"] = s["sa"] + x0.sum(0); s["sb"] = s["sb"] + y0.sum(0)
                s["saa"] = s["saa"] + (x0 * x0).sum(0); s["sbb"] = s["sbb"] + (y0 * y0).sum(0)
                s["sab"] = s["sab"] + (x0 * y0).sum(0)
        print(f"fire year {fy}", flush=True)
    t = pd.DataFrame(rows)
    write_atomic(stem + ".csv", lambda p: t.to_csv(p, index=False, float_format="%.6g"))
    out = xr.Dataset(coords={"lat": grid.lat, "lon": grid.lon})
    for v, s in acc.items():
        n = np.where(s["n"] > 0, s["n"], np.nan)
        ma, mb = s["sa"] / n, s["sb"] / n
        out[f"{v}_a"] = (("lat", "lon"), ma.astype("float32"))
        out[f"{v}_b"] = (("lat", "lon"), mb.astype("float32"))
        if v == "ffdi":
            cov = s["sab"] / n - ma * mb
            sd = np.sqrt(np.maximum(s["saa"] / n - ma * ma, 0) * np.maximum(s["sbb"] / n - mb * mb, 0))
            out["ffdi_r"] = (("lat", "lon"), np.where(sd > 0, cov / np.where(sd > 0, sd, 1), np.nan).astype("float32"))
    out.attrs.update(source_a=names[0], source_b=names[1], fire_years=f"{years[0]}-{years[-1]}",
                     note="per-pixel means over all pixel-days present in both; ffdi_r is the "
                          "correlation of daily FFDI")
    write_atomic(stem + ".nc", lambda p: out.to_netcdf(p))
    print(f"\nA = {names[0]}, B = {names[1]}; fire years {years[0]}-{years[-1]} ({len(years)})")
    g = t.groupby("variable", sort=False)
    print(pd.DataFrame({"mean A": g.mean_a.mean(), "mean B": g.mean_b.mean(), "B - A": g.diff_mean.mean(),
                        "sd of B - A": g.diff_sd.mean(), "r (median of years)": g.r.median()}).round(3).to_string())
    f = t[t.variable == "ffdi"]
    print(f"FFDI days >= 12: A {f.ge12_a.sum()}, B {f.ge12_b.sum()}, both {f.ge12_both.sum()}; "
          f">= 25: A {f.ge25_a.sum()}, B {f.ge25_b.sum()}, both {f.ge25_both.sum()} (pixel-days)")
    print("wrote", stem + ".csv", "and", stem + ".nc")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
