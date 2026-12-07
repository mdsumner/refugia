"""Seasonal FFDI and its inputs at the Tasmanian stations of Harris and Lucas (2019) against our
runs and Copernicus CEMS at the same places (notes/fire_weather.md, "Stations").

    python3 checks/ffdi_stations.py HL.nc POINTS.csv CEMS_DIR OUT_STEM

HL.nc        the Harris and Lucas data (Mendeley Data xf5bv3hcvw v2, CC BY 4.0): per station and
             season, percentiles of daily FFDI and the seasonal mean of its inputs (daily maximum
             temperature, relative humidity and wind speed at 15:00 local time, drought factor,
             KBDI) and rain total; FFDI90 homogenised for changes in wind measurement
POINTS.csv   gadi/ffdi_points.py output: daily values of our runs at the stations (nearest land
             pixel, and the mean of the land pixels in the 3 x 3 around it)
CEMS_DIR     cems_fire_tasmania_*.nc (sources/cems_fire.py); the nearest 0.25 degree cell with data

Stations are those of checks/harris_lucas_stations.csv, found in HL.nc by position (the file
has no names). Seasons are DJF, MAM, JJA, SON, DJF labelled by its January (as the paper); a
station season with fewer than 80 observations is left out, and so is a season of ours or CEMS
with fewer than 80 days. "year" is the mean of the four seasons December to November. Before
anything else the alignment of the station seasons is checked: the correlation of station
seasonal Tmax and rain with ours, for year offsets -1, 0 and +1; the run stops unless offset 0
is the best for both.

Writes OUT_STEM_seasons.csv (every seasonal value: station, source, variable, season,
season_year, value) and OUT_STEM_summary.csv: per station, source, variable and season over the
seasons all sources share (SON 1979 to MAM 2017): n, mean, OLS trend a decade with its 2-sigma
interval, the trend as a percent of the mean, the correlation with the station, and the trend
of the difference from the station in percent of each one's mean (source / its mean - station /
its mean), with its 2-sigma interval: the paired test, in which the year-to-year weather they
share cancels. Prints the FFDI90 and inputs tables.
"""
import os
import sys

import numpy as np
import pandas as pd
import xarray as xr

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ffdi_cems import cems_open  # noqa: E402

SEASON = {12: "DJF", 1: "DJF", 2: "DJF", 3: "MAM", 4: "MAM", 5: "MAM", 6: "JJA", 7: "JJA", 8: "JJA",
          9: "SON", 10: "SON", 11: "SON"}
ORDER = ["DJF", "MAM", "JJA", "SON"]
FIRST, LAST = ("SON", 1979), ("MAM", 2017)   # seasons wholly inside our record and the station's
MIN_N = 80
# station variable: (HL.nc name, index of the statistic or None)
HL = {"ffdi_p90": ("d90", None), "ffdi_p50": ("d50", None), "tmax": ("tmax", 0), "rh": ("rh", 0),
      "wind": ("wspd", 0), "drought_factor": ("df", 0), "kbdi": ("kbdi", 0), "rain": ("rain", 0)}
# ours: variable -> (column, how)
OURS = {"ffdi_p90": ("ffdi", "p90"), "ffdi_p50": ("ffdi", "p50"), "tmax": ("tasmax", "mean"),
        "rh": ("hursmin", "mean"), "wind": ("sfcwindmax", "mean"), "drought_factor": ("drought_factor", "mean"),
        "kbdi": ("kbdi", "mean"), "rain": ("pr", "sum")}
RUN = {"ffdi": "main", "ffdi_noon": "noon", "ffdi_r2": "r2"}


def season_keys(dates):
    t = pd.DatetimeIndex(dates)
    return [SEASON[m] for m in t.month], np.where(t.month == 12, t.year + 1, t.year)


def in_window(season, year):
    k = lambda s, y: y * 4 + ORDER.index(s)   # DJF first in its year
    return k(*FIRST) <= k(season, year) <= k(*LAST)


def seasonal(df, cols):
    """df: date index, columns of daily values -> long table of seasonal statistics."""
    s, y = season_keys(df.index)
    g = df.assign(season=s, season_year=y).groupby(["season", "season_year"])
    n = g.size()
    out = []
    for var, (col, how) in cols.items():
        if col not in df:
            continue
        if how == "p90":
            v = g[col].quantile(0.9)
        elif how == "p50":
            v = g[col].quantile(0.5)
        elif how == "sum":
            v = g[col].sum(min_count=1)
        else:
            v = g[col].mean()
        v = v.where(n >= MIN_N)
        out.append(v.rename("value").reset_index().assign(variable=var))
    return pd.concat(out, ignore_index=True)


def station_table(hl, i, offset=0):
    yr = hl.year.values.astype(int) + offset
    se = np.array(ORDER)[hl.season.values.astype(int) - 1]
    ok = hl.num.values[:, i] >= MIN_N
    out = []
    for var, (name, k) in HL.items():
        a = hl[name].values
        v = (a[:, i] if k is None else a[k, :, i]).astype(float)
        v = np.where((v > -900) & ok, v, np.nan)
        out.append(pd.DataFrame(dict(season=se, season_year=yr, value=v, variable=var)))
    return pd.concat(out, ignore_index=True)


def ols(y, x):
    """Trend a decade and its 2-sigma interval."""
    ok = np.isfinite(y) & np.isfinite(x)
    x, y = np.asarray(x, float)[ok], np.asarray(y, float)[ok]
    if len(y) < 10:
        return np.nan, np.nan
    b, a = np.polyfit(x, y, 1)
    r = y - (a + b * x)
    se = np.sqrt(r.var(ddof=2) / ((x - x.mean()) ** 2).sum())
    return 10 * b, 20 * se


def main(hl_path, points, cems_dir, stem):
    stations = pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "harris_lucas_stations.csv"))
    hl = xr.open_dataset(hl_path).load()
    pts = pd.read_csv(points, parse_dates=["time"])
    cems = cems_open(cems_dir)
    rows = []
    for st in stations.itertuples():
        d = np.hypot(hl.lat.values - st.lat, hl.lon.values - st.lon)
        i = int(np.argmin(d))
        if d[i] > 0.02:
            sys.exit(f"no station in {hl_path} within 0.02 degrees of {st.station}")
        tabs = {}
        for (run, kind), t in pts[pts.station == st.station].groupby(["run", "kind"]):
            name = RUN.get(run, run) + ("" if kind == "nearest" else "_3x3")
            tabs[name] = seasonal(t.set_index("time"), OURS)
        # alignment: station Tmax and rain against ours (main, nearest pixel), year offsets -1, 0, +1
        ref = tabs["main"]
        fit = {}
        for off in (-1, 0, 1):
            s = station_table(hl, i, off)
            m = s.merge(ref, on=["season", "season_year", "variable"], suffixes=("_st", "_us")).dropna()
            fit[off] = {v: np.corrcoef(g.value_st, g.value_us)[0, 1] for v, g in m.groupby("variable") if v in ("tmax", "rain")}
        print(f"{st.station}: station {i} at {float(hl.lat[i]):.2f} {float(hl.lon[i]):.2f}; seasonal r with ours "
              "by year offset: " + "; ".join(f"{o:+d}: Tmax {f['tmax']:.3f}, rain {f['rain']:.3f}" for o, f in fit.items()))
        if any(max(fit, key=lambda o: fit[o][v]) != 0 for v in ("tmax", "rain")):
            sys.exit("the station seasons do not align with ours at offset 0: check the year labels")
        tabs["station"] = station_table(hl, i, 0)
        # CEMS: nearest 0.25 degree cell with data
        has = cems.ffdi.notnull().any("time").values
        la, lo = np.meshgrid(cems.lat.values, cems.lon.values, indexing="ij")
        dd = np.where(has, np.hypot(la - st.lat, (lo - st.lon) * np.cos(np.radians(st.lat))), np.inf)
        a, b = np.unravel_index(np.argmin(dd), dd.shape)
        c = cems.isel(lat=a, lon=b).to_dataframe()[["ffdi", "drought_factor", "kbdi"]]
        tabs["cems"] = seasonal(c, {k: v for k, v in OURS.items() if v[0] in c})
        print(f"  CEMS cell {float(cems.lat[a]):.2f} {float(cems.lon[b]):.2f} ({dd[a, b] * 111:.0f} km); "
              f"our nearest pixel {pts[pts.station == st.station].pixel_lat.iloc[0]:.2f} "
              f"{pts[pts.station == st.station].pixel_lon.iloc[0]:.2f} ({pts[pts.station == st.station].pixel_km.iloc[0]:.1f} km)")
        for src, t in tabs.items():
            rows.append(t.assign(station=st.station, source=src))
    allv = pd.concat(rows, ignore_index=True)
    allv = allv[[in_window(s, y) for s, y in zip(allv.season, allv.season_year)]]
    # year: mean of the four seasons, December to November, where all four are present
    yr = (allv.groupby(["station", "source", "variable", "season_year"]).value
          .agg(["mean", "count"]).reset_index())
    yr = yr[yr["count"] == 4].drop(columns="count").rename(columns={"mean": "value"}).assign(season="year")
    allv = pd.concat([allv, yr], ignore_index=True)
    # common seasons: present for the station and every source that has the variable
    w = allv.pivot_table(index=["station", "variable", "season", "season_year"], columns="source", values="value")
    summ = []
    for (st, var, season), g in w.groupby(level=[0, 1, 2]):
        g = g.dropna(axis=1, how="all").dropna()
        if "station" not in g or len(g) < 10:
            continue
        x = g.index.get_level_values("season_year").values
        s0 = g["station"]
        for src in g.columns:
            v = g[src]
            tr, ci = ols(v.values, x)
            dtr, dci = ols(100 * (v / v.mean() - s0 / s0.mean()).values, x) if src != "station" else (np.nan, np.nan)
            summ.append(dict(station=st, variable=var, season=season, source=src, n=len(v), mean=v.mean(),
                             trend_decade=tr, trend_2se=ci, trend_pct_decade=100 * tr / v.mean() if var != "tmax" else np.nan,
                             r_with_station=np.corrcoef(v, s0)[0, 1] if src != "station" else np.nan,
                             diff_trend_pct_decade=dtr, diff_trend_pct_2se=dci))
    s = pd.DataFrame(summ)
    allv.to_csv(stem + "_seasons.csv", index=False, float_format="%.5g")
    s.to_csv(stem + "_summary.csv", index=False, float_format="%.4g")
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
    f = lambda v: f"{v:.2f}"
    for var in ("ffdi_p90", "ffdi_p50"):
        print(f"\n{var}: trend % of the mean a decade (2-sigma), and the paired difference from the station")
        t = s[(s.variable == var) & s.source.isin(["station", "main", "noon", "r2", "cems", "main_3x3"])]
        t = t.assign(trend=[f"{a:+.1f} ({b:.1f})" for a, b in zip(t.trend_pct_decade, 100 * t.trend_2se / t["mean"])],
                     diff=[("" if np.isnan(a) else f"{a:+.1f} ({b:.1f})") for a, b in zip(t.diff_trend_pct_decade, t.diff_trend_pct_2se)])
        print(t.pivot_table(index=["station", "season"], columns="source", values="trend", aggfunc="first")
              .reindex(columns=["station", "main", "main_3x3", "noon", "r2", "cems"]).to_string())
        print("paired difference from the station, % of the mean a decade (2-sigma):")
        print(t[t.source != "station"].pivot_table(index=["station", "season"], columns="source", values="diff", aggfunc="first")
              .reindex(columns=["main", "main_3x3", "noon", "r2", "cems"]).to_string())
    print("\ninputs, year (December to November): mean; trend a decade (2-sigma); r with the station")
    t = s[(s.season == "year") & ~s.variable.str.startswith("ffdi") & s.source.isin(["station", "main", "noon", "r2", "cems"])]
    t = t.assign(cell=[f"{m:.1f}; {a:+.2f} ({b:.2f})" + ("" if np.isnan(r) else f"; r {r:.2f}")
                       for m, a, b, r in zip(t["mean"], t.trend_decade, t.trend_2se, t.r_with_station)])
    print(t.pivot_table(index=["station", "variable"], columns="source", values="cell", aggfunc="first")
          .reindex(columns=["station", "main", "noon", "r2", "cems"]).to_string())
    print("wrote", stem + "_seasons.csv", "and", stem + "_summary.csv")


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    main(*sys.argv[1:])
