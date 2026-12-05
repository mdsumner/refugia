"""Prototype: a virtual Icechunk store over BARRA2 on BoM's public bucket (notes/icechunk.md).

    python3 sources/barra_icechunk.py REPO FIRST_YM LAST_YM [BARRA-R2|BARRA-C2]

Writes, or adds to, an Icechunk repository at REPO (a local folder) that holds references to
the chunks inside the NetCDF files in s3://bom-opendata-climate: no pixel data is copied. The
variables are the ones the fire-weather pipeline reads (gadi/ffdi_daily.py):

    fx/sftlf                    land area fraction (%)
    day/tasmax/<YYYYMM>         daily maximum temperature
    day/sfcWindmax/<YYYYMM>     daily maximum 10 m wind
    1hr/hurs/<YYYYMM>           hourly relative humidity

One group per month, as in BoM's files, because the months cannot be joined into one Zarr
array: the daily files are chunked a whole month in time (28 to 31 days) and the hourly ones
16 hours (696 and 744 hours are not multiples of 16), while Zarr needs a regular chunk grid.
VirtualiZarr 2.8 refuses the join even with zarr's experimental rectilinear_chunks on.
Coordinates are copied in (small); values stay packed as in the files (scale_factor and
add_offset in the attributes). One commit per month; months already there are skipped, so a
stopped run resumes. Read with open_barra() below, or GDAL >= 3.14 (Icechunk driver):

    gdal mdim info REPO --config AWS_NO_SIGN_REQUEST=YES --config AWS_REGION=ap-southeast-2
"""
import os
import sys
import time
import warnings
from concurrent.futures import ThreadPoolExecutor

import icechunk
import xarray as xr
import zarr
from obstore.store import S3Store
from virtualizarr import open_virtual_dataset
from virtualizarr.parsers import HDFParser

try:
    from obspec_utils.registry import ObjectStoreRegistry
except ImportError:  # older VirtualiZarr
    from virtualizarr.registry import ObjectStoreRegistry

BUCKET, REGION = "bom-opendata-climate", "ap-southeast-2"
DOMAIN = {"BARRA-R2": "AUS-11", "BARRA-C2": "AUST-04"}
VERSION = {"day": "v20250528", "1hr": "v20250528", "fx": "v20231001"}   # latest on 2026-12-05
VARS = [("day", "tasmax"), ("day", "sfcWindmax"), ("1hr", "hurs")]
LOADED = ["time", "lat", "lon", "bnds", "time_bnds", "height", "crs", "level_height",
          "model_level_number", "sigma"]


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def config():
    c = icechunk.RepositoryConfig.default()
    c.set_virtual_chunk_container(icechunk.VirtualChunkContainer(
        f"s3://{BUCKET}/", icechunk.s3_store(region=REGION, anonymous=True)))
    return c


def open_repo(path, create=False):
    storage = icechunk.local_filesystem_storage(path)
    cred = icechunk.containers_credentials({f"s3://{BUCKET}/": icechunk.s3_anonymous_credentials()})
    if create and not icechunk.Repository.exists(storage):
        return icechunk.Repository.create(storage, config(), authorize_virtual_chunk_access=cred)
    return icechunk.Repository.open(storage, config(), authorize_virtual_chunk_access=cred)


def url(name, freq, var, ym=None):
    base = (f"BARRA2/output/reanalysis/{DOMAIN[name]}/BOM/ERA5/historical/hres/{name}/v1/"
            f"{freq}/{var}/{VERSION[freq]}/{var}_{DOMAIN[name]}_ERA5_historical_hres_BOM_{name}_v1")
    return f"s3://{BUCKET}/{base}" + (f"_{freq}_{ym}-{ym}.nc" if ym else ".nc")


def months(first, last):
    y, m = int(first[:4]), int(first[4:])
    while f"{y}{m:02d}" <= last:
        yield f"{y}{m:02d}"
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def has_group(repo, path):
    try:
        zarr.open_group(repo.readonly_session("main").store, path=path, mode="r")
        return True
    except Exception:
        return False


def main(path, first, last, name="BARRA-R2"):
    warnings.filterwarnings("ignore", message=".*fill_value.*")
    reg = ObjectStoreRegistry({f"s3://{BUCKET}": S3Store(BUCKET, region=REGION, skip_signature=True)})
    virtual = lambda u: open_virtual_dataset(u, registry=reg, parser=HDFParser(),
                                             loadable_variables=LOADED)
    repo = open_repo(path, create=True)
    if not has_group(repo, "fx/sftlf"):
        s = repo.writable_session("main")
        virtual(url(name, "fx", "sftlf")).vz.to_icechunk(s.store, group="fx/sftlf")
        s.commit(f"{name} fx sftlf {VERSION['fx']}")
        log("fx/sftlf")
    with ThreadPoolExecutor(len(VARS)) as pool:
        for ym in months(first, last):
            todo = [(f, v) for f, v in VARS if not has_group(repo, f"{f}/{v}/{ym}")]
            if not todo:
                continue
            t0 = time.time()
            parts = list(pool.map(lambda fv: virtual(url(name, fv[0], fv[1], ym)), todo))
            s = repo.writable_session("main")
            for (f, v), vds in zip(todo, parts):
                vds.vz.to_icechunk(s.store, group=f"{f}/{v}/{ym}")
            s.commit(f"{name} {ym}: " + ", ".join(v for _, v in todo))
            log(ym, ", ".join(v for _, v in todo), f"{time.time() - t0:.0f} s")
    log("done:", path)


def open_barra(path, freq, var, first, last):
    """One variable over months first to last (YYYYMM) as a lazy xarray Dataset, decoded."""
    store = open_repo(path).readonly_session("main").store
    parts = [xr.open_zarr(store, group=f"{freq}/{var}/{ym}", consolidated=False, chunks={})
             for ym in months(first, last)]
    return xr.concat(parts, "time", data_vars="minimal", coords="minimal", compat="override",
                     combine_attrs="override")


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
