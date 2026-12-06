"""Check our KBDI, drought factor and FFDI against Copernicus CEMS fire danger (GEFF on ERA5).

    python3 checks/ffdi_cems.py OURS_025.nc CEMS_DIR OUT_STEM

OURS_025.nc is from gadi/ffdi_grid025.py (our daily values as means over the AGCD land pixels of
each 0.25 degree cell); CEMS_DIR holds cems_fire_tasmania_<YYYY>.nc and
cems_fire_tasmania_<FIRST>-<LAST>.nc from sources/cems_fire.py. Cells at least half land
(npix >= 13 of 25), days present in both. The two are independent apart from the method: ours
is AGCD rain and Tmax for the drought factor and BARRA-C2 weather (4 km) for FFDI; CEMS is ERA5
(31 km) throughout. Agreement in seasonal cycle, year-to-year variation and trend is the test,
not equal values: GEFF takes the weather at 12:00 local time and sets FFDI to 0 on days with
more than 1.5 mm of rain or with snow (notes/fire_weather.md, "CEMS against ours").

Writes OUT_STEM_summary.csv (per variable: means, bias, daily correlation pooled and per cell,
the day offset that best aligns the two Tasmania-mean series, correlation of the monthly
climatology and of fire-year means, December-February means, 99th percentiles, and the trend of
the Tasmania fire-year means as a percent of their mean; for FFDI also the share of days at
exactly 0 and at 12 or more, and the
cumulative FFDI's mean, trend and trend relative to the mean over Tasmania, with the correlation
of the per-cell trends) and OUT_STEM_cells.csv (per cell: daily correlations, means, and
cumulative FFDI per fire year, its mean, OLS trend per decade and that trend as a percent of
the mean in each). Prints both in short.
"""
import glob
import os
import sys
import warnings

import numpy as np
import pandas as pd
import xarray as xr

# our name: (substrings of the CEMS long_name, CEMS short names seen or likely)
MATCH = {"kbdi": (["keetch"], ["kbdi"]),
         "drought_factor": (["drought factor"], ["df", "drtfac", "drought_factor"]),
         "ffdi": (["fire danger index", "forest fire danger"], ["fdi", "ffdi", "mark5_fdi", "fire_danger_index"])}


def cems_open(cems_dir):
    files = sorted(glob.glob(os.path.join(cems_dir, "cems_fire_tasmania_*.nc")))
    if not files:
        sys.exit(f"no cems_fire_tasmania_*.nc in {cems_dir}")
    parts = []
    for f in files:   # small files: read each into memory (no dask)
        with xr.open_dataset(f) as d:
            d = d.rename({k: v for k, v in {"valid_time": "time", "latitude": "lat", "longitude": "lon"}.items()
                          if k in d.variables})
            parts.append(d.drop_vars([v for v in ("number", "surface", "expver") if v in d.variables]).load())
    ds = xr.concat(parts, "time", data_vars="all").sortby("time")
    out = {}
    for ours, (longs, shorts) in MATCH.items():
        hit = [v for v in ds.data_vars if v.lower() in shorts or
               any(s in str(ds[v].attrs.get("long_name", "")).lower() for s in longs)]
        if ours == "drought_factor":   # "Keetch-Byram drought index" is not the drought factor
            hit = [v for v in hit if "keetch" not in str(ds[v].attrs.get("long_name", "")).lower()]
        if len(hit) != 1:
            sys.exit(f"cannot tell which CEMS variable is {ours} (candidates {hit}); variables:\n" +
                     "\n".join(f"  {v}: {ds[v].attrs.get('long_name', '')}" for v in ds.data_vars))
        out[ours] = ds[hit[0]]
    c = xr.Dataset(out)
    c = c.assign_coords(time=c.time.dt.floor("D")).sortby("lat")
    print("CEMS variables:", {k: f"{v.name} ({v.attrs.get('long_name', '')})" for k, v in out.items()})
    return c


def fire_year(t):
    t = pd.DatetimeIndex(t)
    return np.where(t.month >= 7, t.year + 1, t.year)


def ols_decade(y, x):
    ok = np.isfinite(y)
    if ok.sum() < 3:
        return np.nan
    return np.polyfit(x[ok], y[ok], 1)[0] * 10


def main(ours_path, cems_dir, stem):
    warnings.filterwarnings("ignore", "Mean of empty slice")   # days with no value in either
    o = xr.open_dataset(ours_path).load()
    c = cems_open(cems_dir).sel(lat=o.lat, lon=o.lon, method="nearest", tolerance=0.01)
    c = c.assign_coords(lat=o.lat, lon=o.lon)
    days = np.intersect1d(o.time.values, c.time.values)
    o, c = o.sel(time=days), c.sel(time=days).load()
    cells = (o.npix >= 13).values
    fy = fire_year(days)
    full = [y for y in np.unique(fy) if (fy == y).sum() >= 365]   # complete fire years only
    print(f"{len(days)} days in both ({str(days[0])[:10]} to {str(days[-1])[:10]}), "
          f"{len(full)} complete fire years, {int(cells.sum())} cells at least half land")
    years = np.array(full, dtype=float)
    summer = np.isin(pd.DatetimeIndex(days).month, [12, 1, 2])
    summary, per_cell = [], {"lat": [], "lon": [], "npix": []}
    ii, jj = np.where(cells)
    per_cell["lat"] = o.lat.values[ii]; per_cell["lon"] = o.lon.values[jj]; per_cell["npix"] = o.npix.values[ii, jj]
    for v in MATCH:
        a = o[v].values[:, ii, jj].astype("float64")      # (time, cell)
        b = c[v].values[:, ii, jj].astype("float64")
        ok = np.isfinite(a) & np.isfinite(b)
        a, b = np.where(ok, a, np.nan), np.where(ok, b, np.nan)
        ta, tb = np.nanmean(a, 1), np.nanmean(b, 1)           # Tasmania-mean daily series
        lags = {}
        for k in range(-3, 4):   # CEMS k days later than ours
            x, y = (ta[:len(ta) - k], tb[k:]) if k >= 0 else (ta[-k:], tb[:len(tb) + k])
            m = np.isfinite(x) & np.isfinite(y)
            lags[k] = np.corrcoef(x[m], y[m])[0, 1]
        best = max(lags, key=lags.get)
        mon = pd.DatetimeIndex(days).month
        ca = pd.Series(ta).groupby(mon).mean(); cb = pd.Series(tb).groupby(mon).mean()
        ya = pd.Series(ta).groupby(fy).mean().loc[full]; yb = pd.Series(tb).groupby(fy).mean().loc[full]
        rc = np.array([np.corrcoef(a[ok[:, j], j], b[ok[:, j], j])[0, 1] if ok[:, j].sum() > 30 else np.nan
                       for j in range(a.shape[1])])
        summary.append(dict(variable=v, cells=a.shape[1], pixel_days=int(ok.sum()),
                            mean_ours=np.nanmean(a), mean_cems=np.nanmean(b), bias_cems_minus_ours=np.nanmean(b - a),
                            r_daily_pooled=np.corrcoef(a[ok], b[ok])[0, 1],
                            r_daily_cell_median=np.nanmedian(rc), r_daily_cell_p10=np.nanpercentile(rc, 10),
                            r_daily_cell_p90=np.nanpercentile(rc, 90),
                            r_tasmania_lag0=lags[0], best_lag_days=best, r_tasmania_best=lags[best],
                            r_monthly_climatology=np.corrcoef(ca, cb)[0, 1],
                            r_fire_year_means=np.corrcoef(ya, yb)[0, 1] if len(full) >= 3 else np.nan,
                            mean_dec_feb_ours=np.nanmean(a[summer]), mean_dec_feb_cems=np.nanmean(b[summer]),
                            p99_ours=np.nanpercentile(a, 99), p99_cems=np.nanpercentile(b, 99),
                            fire_year_mean_trend_pct_decade_ours=100 * ols_decade(ya.values, years) / ya.mean(),
                            fire_year_mean_trend_pct_decade_cems=100 * ols_decade(yb.values, years) / yb.mean()))
        per_cell[f"r_{v}"] = rc
        per_cell[f"mean_{v}_ours"] = np.nanmean(a, 0); per_cell[f"mean_{v}_cems"] = np.nanmean(b, 0)
        if v == "ffdi":   # cumulative FFDI per fire year, as pilots/australia/ffdi_exposure.R
            for tag, arr in (("ours", a), ("cems", b)):
                summary[-1][f"share_zero_days_{tag}"] = np.mean(arr[ok] == 0)
                summary[-1][f"share_ge12_days_{tag}"] = np.mean(arr[ok] >= 12)
                cum = np.stack([np.nansum(arr[fy == y], 0) for y in full])   # (fire year, cell)
                per_cell[f"cffdi_{tag}"] = cum.mean(0)
                per_cell[f"cffdi_trend_decade_{tag}"] = np.array([ols_decade(cum[:, j], years) for j in range(cum.shape[1])])
                per_cell[f"cffdi_rel_trend_decade_{tag}"] = 100 * per_cell[f"cffdi_trend_decade_{tag}"] / per_cell[f"cffdi_{tag}"]
                tas = cum.mean(1)
                summary[-1][f"cffdi_tasmania_{tag}"] = tas.mean()
                summary[-1][f"cffdi_trend_decade_tasmania_{tag}"] = ols_decade(tas, years)
                summary[-1][f"cffdi_rel_trend_decade_tasmania_{tag}"] = 100 * ols_decade(tas, years) / tas.mean()
    s = pd.DataFrame(summary); p = pd.DataFrame(per_cell)
    if len(full) >= 3:
        s.loc[s.variable == "ffdi", "r_cell_cffdi_trend"] = np.corrcoef(p.cffdi_trend_decade_ours, p.cffdi_trend_decade_cems)[0, 1]
        s.loc[s.variable == "ffdi", "spearman_cell_cffdi_trend"] = p.cffdi_trend_decade_ours.rank().corr(p.cffdi_trend_decade_cems.rank())
        s.loc[s.variable == "ffdi", "r_cell_cffdi_rel_trend"] = np.corrcoef(p.cffdi_rel_trend_decade_ours, p.cffdi_rel_trend_decade_cems)[0, 1]
        s.loc[s.variable == "ffdi", "spearman_cell_cffdi_rel_trend"] = p.cffdi_rel_trend_decade_ours.rank().corr(p.cffdi_rel_trend_decade_cems.rank())
    s.to_csv(stem + "_summary.csv", index=False, float_format="%.4g")
    p.to_csv(stem + "_cells.csv", index=False, float_format="%.4g")
    pd.set_option("display.width", 200)
    print(s.set_index("variable").T.to_string(float_format=lambda x: f"{x:.3f}"))
    print("wrote", stem + "_summary.csv", "and", stem + "_cells.csv")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
