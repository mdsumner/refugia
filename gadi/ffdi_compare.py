"""Compare two runs of gadi/ffdi_daily.py file by file (for example the container against xp65).

    python3 gadi/ffdi_compare.py DIR_A DIR_B

For every .nc file present in both folders (ffdi_fy<YYYY>.nc, kbdi_df_*.nc): the xclim version
each was made with, then per variable whether the grid, dates and missing-value pattern match and
the largest absolute difference. Exits 1 if any variable differs by more than TOL.
"""
import glob
import os
import sys

import xarray as xr

TOL = 1e-3   # FFDI is read to one decimal; float32 storage


def main(a, b):
    names = sorted({os.path.basename(p) for p in glob.glob(os.path.join(a, "*.nc"))}
                   & {os.path.basename(p) for p in glob.glob(os.path.join(b, "*.nc"))})
    if not names:
        sys.exit(f"no .nc file is in both {a} and {b}")
    bad = 0
    for n in names:
        with xr.open_dataset(os.path.join(a, n)) as x, xr.open_dataset(os.path.join(b, n)) as y:
            print(f"{n}: xclim {x.attrs.get('xclim', '?')} vs {y.attrs.get('xclim', '?')}")
            for v in sorted(set(x.data_vars) | set(y.data_vars)):
                if v not in x.data_vars or v not in y.data_vars:
                    print(f"  {v}: in one file only"); bad += 1; continue
                try:
                    xv, yv = xr.align(x[v], y[v].transpose(*x[v].dims), join="exact")
                except ValueError as e:
                    print(f"  {v}: grid or dates differ ({e})"); bad += 1; continue
                same_na = bool((xv.isnull() == yv.isnull()).all())
                d = float(abs(xv - yv).max()) if bool(xv.notnull().any()) else 0.0
                ok = same_na and d <= TOL
                bad += not ok
                print(f"  {v}: missing pattern {'same' if same_na else 'DIFFERS'}, "
                      f"largest difference {d:.3g}{'' if ok else '  <-- differs'}")
    print("identical within", TOL if bad == 0 else f"{TOL}: NO, {bad} variable(s) differ")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
