"""File writing and skipping shared by the gadi/ffdi_*.py scripts.

Every output is written under a temporary name unique to the job and process, then renamed into
place, so two jobs on the same folder (a double submit) can never write into the same file; the
rename is atomic, so a reader sees either the old file or the whole new one. A file that is
already there is skipped only if it reads in full: one left damaged is computed again.
"""
import os
import time

import xarray as xr


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def tmp_path(path):
    job = os.environ.get("PBS_JOBID", "").split(".")[0] or "local"
    return f"{path}.{job}-{os.getpid()}.part"


def write_atomic(path, write):
    """Call write(tmp) on a temporary name, then rename tmp to path."""
    tmp = tmp_path(path)
    try:
        write(tmp)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def existing(path):
    """The NetCDF dataset at path read in full, or None if it is missing or does not read."""
    if not os.path.exists(path):
        return None
    try:
        with xr.open_dataset(path) as ds:
            return ds.load()
    except Exception as e:
        log(f"{os.path.basename(path)} does not read ({type(e).__name__}: {e}); computing it again")
        return None
