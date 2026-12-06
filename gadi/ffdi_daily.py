"""Daily McArthur FFDI on the AGCD r005 grid for the Tasmania pilot (notes/fire_weather.md).

    python3 gadi/ffdi_daily.py AGCD_DIR BARRA_DIR OUTDIR [FIRST LAST [SPINUP]]

AGCD_DIR   AGCD version folder holding precip/ and tmax/ (Gadi: /g/data/zv2/agcd/v1-0-4)
BARRA_DIR  BARRA2 folder holding day/ and 1hr/ (Gadi: /g/data/ob53/BARRA2/output/reanalysis/
           AUST-04/BOM/ERA5/historical/hres/BARRA-C2/v1; or the 12 km BARRA-R2, .../AUS-11/BOM/
           ERA5/historical/hres/BARRA-R2/v1, as the check against BARRA-C2)
FIRST LAST fire years, labelled by the June (default 1980 2025): fire year Y runs 1 July Y-1 to
           30 June Y, so a summer is never split
SPINUP     first calendar year of AGCD used to spin up KBDI (default 1970)

1. KBDI and the Griffiths drought factor (xclim, after Finkele et al. 2006, as the Australian
   Climate Service computes them) from AGCD daily precip and tmax, SPINUP to the end of fire year
   LAST. Mean annual rain for KBDI is the AGCD 1981-2010 mean (or the whole span when it does
   not cover 1981-2010). Land pixels only. Cached as OUTDIR/kbdi_df_<SPINUP>_<LAST>.nc.
2. For each fire year not yet written: BARRA2 daily tasmax and sfcWindmax, and the minimum of
   hourly hurs per UTC day, interpolated bilinearly to the AGCD grid; FFDI from those and the
   drought factor. Writes OUTDIR/ffdi_fy<YYYY>.nc with ffdi, drought_factor, kbdi, tasmax
   (degC), hursmin (%), sfcwindmax (km/h) and pr (mm/day), float32, compressed, land pixels only
   (BARRA-C2 fx/sftlf >= 50%; AGCD has values over the sea). Resumable: a file already there is
   skipped if it reads in full and computed again if not (gadi/ffdi_io.py, which also writes
   every file under a name unique to the job, so two jobs on one OUTDIR cannot damage a file).

The land mask comes from environment variable FFDI_LAND_DIR if set, otherwise BARRA_DIR: set it
to the BARRA-C2 folder for a BARRA-R2 run, so that both cover the same pixels.

Environment variable FFDI_WEATHER=noon (default daily) takes the weather at 12:00 local time
instead, as Copernicus CEMS (GEFF) does: BARRA2 hourly tas, hurs and sfcWind, which are
instantaneous values on the hour, at 02:00 UTC. That is 12:00 Australian Eastern Standard Time,
GEFF's noon for the 150 E time band, and within 26 minutes of solar noon over the box (02:04 UTC
at 149 E, 02:26 at 143.5 E). The variables keep their names (tasmax, hursmin, sfcwindmax) so the
other scripts read them unchanged; their long_name and the file's weather attribute say noon.
Write it to its own OUTDIR: a run stops if OUTDIR holds a fire year made with the other weather.
The drought factor is unchanged, and so is the rain: GEFF's FFDI of 0 above 1.5 mm is not applied.

Days are calendar dates. AGCD stamps a day at 09:00 (rain is the 24 h to 9 am); BARRA2 days
are UTC (10 am to 10 am AEST, so the afternoon humidity minimum falls inside one day). The
offsets are under a day and are not corrected.
"""
import datetime as dt
import glob
import os
import sys
import time

import numpy as np
import pandas as pd
import xarray as xr

try:  # xclim < 1.0
    from xclim.indices import (griffiths_drought_factor, keetch_byram_drought_index,
                               mcarthur_forest_fire_danger_index)
except ImportError:  # xclim >= 1.0
    from xclim.compute.fire import (griffiths_drought_factor, keetch_byram_drought_index,
                                    mcarthur_forest_fire_danger_index)
import xclim

from ffdi_io import existing, log, write_atomic

TASMANIA = (143.5, 149.0, -44.0, -39.3)   # lon min, lon max, lat min, lat max (as gadi/agcd_sums.R)
MARGIN = 0.25                              # extra BARRA2 border (deg) for interpolation: at least
                                           # one grid step of BARRA-R2 (0.11 deg) outside the box
AGCD_FILE = {"precip": "precip/total/r005/01day/agcd_v1_precip_total_r005_daily_{y}.nc",
             "tmax": "tmax/mean/r005/01day/agcd_v1_tmax_mean_r005_daily_{y}.nc"}
WEATHER = os.environ.get("FFDI_WEATHER") or "daily"   # daily (extremes) or noon
NOON_UTC = 2                               # hour (UTC) of 12:00 AEST, for FFDI_WEATHER=noon


def as_dates(da):
    """Daily time stamps (AGCD 09:00, BARRA 12:00) floored to midnight."""
    return da.assign_coords(time=da["time"].dt.floor("D"))


def agcd(agcd_dir, var, years):
    lon0, lon1, lat0, lat1 = TASMANIA
    parts = []
    for y in years:
        ds = xr.open_dataset(os.path.join(agcd_dir, AGCD_FILE[var].format(y=y)))
        parts.append(ds[var].reset_coords(drop=True).sortby("lat")
                     .sel(lat=slice(lat0, lat1), lon=slice(lon0, lon1)).load())
    return as_dates(xr.concat(parts, "time"))


def drought(agcd_dir, barra_dir, outdir, spinup, last):
    path = os.path.join(outdir, f"kbdi_df_{spinup}_{last}.nc")
    d = existing(path)
    if d is not None:
        return d
    years = range(spinup, last + 1)
    log("AGCD precip and tmax", spinup, "to", last)
    pr = agcd(agcd_dir, "precip", years)
    land = land_mask(land_dir(barra_dir), dict(lat=pr.lat, lon=pr.lon))   # skip the sea
    pr = pr.where(land).assign_attrs(units="mm/d")
    tx = agcd(agcd_dir, "tmax", years).where(land).assign_attrs(units="degC")
    clim = pr.sel(time=slice("1981-01-01", "2010-12-31"))
    if clim.time.size < 365 * 30:
        clim = pr.sel(time=slice(f"{spinup}-01-01", f"{last - 1}-12-31"))
    pr_annual = (clim.groupby("time.year").sum("time", min_count=1).mean("year")
                 .assign_attrs(units="mm/year"))
    log("KBDI")
    kbdi = keetch_byram_drought_index(pr, tx, pr_annual)
    log("drought factor")
    df = griffiths_drought_factor(pr, kbdi)
    out = xr.Dataset({"pr": pr.astype("float32"), "kbdi": kbdi.astype("float32"),
                      "drought_factor": df.astype("float32"), "pr_annual": pr_annual.astype("float32")})
    out.attrs.update(source="AGCD v1-0-4 precip and tmax", method="xclim keetch_byram_drought_index, "
                     "griffiths_drought_factor (xlim)", xclim=xclim.__version__)
    enc = {v: {"zlib": True, "complevel": 4} for v in out.data_vars}
    write_atomic(path, lambda p: out.to_netcdf(p, encoding=enc))
    return out


def barra_name(barra_dir):
    """BARRA-C2 or BARRA-R2, from a folder laid out as .../<name>/v1."""
    return os.path.basename(os.path.dirname(os.path.normpath(barra_dir)))


def barra_month(barra_dir, freq, var, ym, hour=None):
    # the same layout for BARRA-C2 (AUST-04) and BARRA-R2 (AUS-11); only the domain and name differ
    pat = os.path.join(barra_dir, freq, var, "v*", f"{var}_*_{freq}_{ym}-{ym}.nc")
    files = sorted(glob.glob(pat))
    if not files:
        raise FileNotFoundError(pat)
    lon0, lon1, lat0, lat1 = TASMANIA
    # latest version folder; drop the scalar coordinates (height 1.5 m for tasmax and hurs, 10 m
    # for sfcWindmax, crs, model level), which conflict when the variables share one dataset
    with xr.open_dataset(files[-1]) as ds:
        da = ds[var].reset_coords(drop=True)
        if hour is not None:   # the value at hour:00 UTC each day, chosen before reading
            t = da.time.dt.round("min")   # stamps in days since 1949 decode a little off the hour
            keep = np.flatnonzero(((t.dt.hour == hour) & (t.dt.minute == 0)).values)
            ndays = pd.Period(f"{ym[:4]}-{ym[4:]}").days_in_month
            if keep.size != ndays:
                raise ValueError(f"{os.path.basename(files[-1])}: {keep.size} stamps at {hour:02d}:00 UTC "
                                 f"for {ndays} days")
            da = da.isel(time=keep)
        return (da.sortby("lat")
                .sel(lat=slice(lat0 - MARGIN, lat1 + MARGIN), lon=slice(lon0 - MARGIN, lon1 + MARGIN))
                .load())


def barra_fire_year(barra_dir, fy, weather="daily"):
    months = [f"{fy - 1}{m:02d}" for m in range(7, 13)] + [f"{fy}{m:02d}" for m in range(1, 7)]
    tx, ws, rh = [], [], []
    for ym in months:
        if weather == "noon":
            tx.append(barra_month(barra_dir, "1hr", "tas", ym, NOON_UTC))
            ws.append(barra_month(barra_dir, "1hr", "sfcWind", ym, NOON_UTC))
            rh.append(barra_month(barra_dir, "1hr", "hurs", ym, NOON_UTC))
            continue
        tx.append(barra_month(barra_dir, "day", "tasmax", ym))
        ws.append(barra_month(barra_dir, "day", "sfcWindmax", ym))
        rh.append(barra_month(barra_dir, "1hr", "hurs", ym).resample(time="1D").min())
    tx = as_dates(xr.concat(tx, "time")) - 273.15
    ws = as_dates(xr.concat(ws, "time")) * 3.6
    rh = as_dates(xr.concat(rh, "time"))
    return tx, ws, rh


def land_dir(barra_dir):
    return os.environ.get("FFDI_LAND_DIR") or barra_dir


def land_mask(barra_dir, grid):
    """Land on the AGCD grid: BARRA-C2 land area fraction (fx/sftlf, %) >= 50 after bilinear
    interpolation. AGCD itself has values over the sea, so it cannot be the mask."""
    files = sorted(glob.glob(os.path.join(barra_dir, "fx", "sftlf", "v*", "sftlf_*.nc")))
    if not files:
        raise FileNotFoundError(os.path.join(barra_dir, "fx", "sftlf"))
    lon0, lon1, lat0, lat1 = TASMANIA
    with xr.open_dataset(files[-1]) as ds:
        f = (ds["sftlf"].reset_coords(drop=True).sortby("lat")
             .sel(lat=slice(lat0 - MARGIN, lat1 + MARGIN), lon=slice(lon0 - MARGIN, lon1 + MARGIN))
             .load())
    return f.interp(**grid, method="linear") >= 50


def main(agcd_dir, barra_dir, outdir, first=1980, last=2025, spinup=1970):
    first, last, spinup = int(first), int(last), int(spinup)
    if WEATHER not in ("daily", "noon"):
        sys.exit(f"FFDI_WEATHER is {WEATHER!r}: use daily or noon")
    os.makedirs(outdir, exist_ok=True)
    d = drought(agcd_dir, barra_dir, outdir, spinup, last)
    grid = dict(lat=d.lat, lon=d.lon)
    land = land_mask(land_dir(barra_dir), grid)
    log(f"{barra_name(barra_dir)} weather ({WEATHER}); land pixels {int(land.sum())} of {land.size} "
        f"({barra_name(land_dir(barra_dir))} land fraction)")
    for fy in range(first, last + 1):
        path = os.path.join(outdir, f"ffdi_fy{fy}.nc")
        e = existing(path)
        if e is not None:   # files from before FFDI_WEATHER carry no weather attribute: daily
            if e.attrs.get("weather", "daily") != WEATHER:
                sys.exit(f"{path} was made with {e.attrs.get('weather', 'daily')} weather, this run is "
                         f"{WEATHER}: give each its own OUTDIR")
            continue
        t0 = time.time()
        tx, ws, rh = barra_fire_year(barra_dir, fy, WEATHER)
        days = d.time.sel(time=slice(f"{fy - 1}-07-01", f"{fy}-06-30"))
        tx, ws, rh = (v.interp(**grid, method="linear").reindex(time=days) for v in (tx, ws, rh))
        df = d.drought_factor.sel(time=days)
        ffdi = mcarthur_forest_fire_danger_index(df, tx.assign_attrs(units="degC"),
                                                 rh.assign_attrs(units="%"),
                                                 ws.assign_attrs(units="km/h"))
        out = xr.Dataset({"ffdi": ffdi.where(land), "drought_factor": df.where(land),
                          "kbdi": d.kbdi.sel(time=days).where(land),
                          "tasmax": tx.where(land).assign_attrs(units="degC"),
                          "hursmin": rh.where(land).assign_attrs(units="%"),
                          "sfcwindmax": ws.where(land).assign_attrs(units="km/h"),
                          "pr": d.pr.sel(time=days).where(land).assign_attrs(units="mm/d")}).astype("float32")
        if WEATHER == "noon":   # same names, so gadi/ffdi_pair.py and the rest read them unchanged
            at = f"at {NOON_UTC:02d}:00 UTC (12:00 AEST)"
            out["tasmax"].attrs["long_name"] = f"air temperature (1.5 m) {at}, not the daily maximum"
            out["hursmin"].attrs["long_name"] = f"relative humidity (1.5 m) {at}, not the daily minimum"
            out["sfcwindmax"].attrs["long_name"] = f"wind speed (10 m) {at}, not the daily maximum"
        weather = (f"hourly tas, hurs and sfcWind at {NOON_UTC:02d}:00 UTC (12:00 AEST)" if WEATHER == "noon"
                   else "daily tasmax and sfcWindmax, minimum of hourly hurs")
        out.attrs.update(
            title=f"Daily McArthur FFDI (Mk5), fire year {fy} (1 July {fy - 1} to 30 June {fy})"
                  + (", weather at 12:00 local time" if WEATHER == "noon" else ""),
            weather=WEATHER,
            source=f"{barra_name(barra_dir)} (BoM) {weather}, "
                   "bilinear to the AGCD r005 grid; drought factor from AGCD v1-0-4 precip and tmax; "
                   f"land from {barra_name(land_dir(barra_dir))} sftlf >= 50%",
            method="xclim mcarthur_forest_fire_danger_index, griffiths_drought_factor, "
                   "keetch_byram_drought_index, as the Australian Climate Service hazard_fire",
            xclim=xclim.__version__, history=f"{dt.date.today()} gadi/ffdi_daily.py (refugia)",
            note="A fire-weather index, not a Fire Danger Rating (AFDRS)")
        enc = {v: {"zlib": True, "complevel": 4} for v in out.data_vars}
        write_atomic(path, lambda p: out.to_netcdf(p, encoding=enc))
        f = out.ffdi.values
        log(f"fire year {fy}: {np.isfinite(f).sum()} pixel-days, FFDI median {np.nanmedian(f):.1f}, "
            f"99th pct {np.nanpercentile(f, 99):.1f}, max {np.nanmax(f):.1f}; {time.time() - t0:.0f} s")


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
