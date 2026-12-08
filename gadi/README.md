# gadi

Scripts to run on NCI Gadi, pulled via git. Outputs are small cell-sum files; bring them back by rsync to Nectar, git, or Acacia.

- `agcd_probe.sh`: find AGCD daily 0.05 deg files and variable names (login node)
- `agcd_sums.R`, `agcd_sums.pbs`: AGCD to S2 level 10 cell sums per region and year
- `aad_layers.sh`: ACBR, ASPA/ASMA (and later ACBR v2 and the Toth and Terauds ice-free layer) from data.aad.gov.au to GeoParquet and GeoPackage; data.aad.gov.au is blocked from the cloud sessions but open from Gadi (login node or copyq, inside the GDAL container)
- `ice_sums.R`, `ice_sums.pbs`: trend.ice ice season COGs (Acacia) to S2 level 9 cell sums per ice year (copyq, needs network)

The container image and project defaults follow imos-sor/nci (`jk72`, `gdal-r-python-extras` sif). AGCD layout on Gadi (from the NCI catalogue, 2026-11-18): `/g/data/zv2/agcd/<version>/<variable>/<mode>/<grid>/<frequency>/`, so `AGCD_DIR=/g/data/zv2/agcd/<version>` with `<mode>` = mean (tmax, tmin) or total (precip), `<grid>` = r005, `<frequency>` = 01day. Needs zv2 membership (applied for 2026-11-18). The version and file names are to be confirmed with the probe.

## AGCD versions on Gadi (probe, 2026-11-18)

- `v1-0-4`: daily r005 tmax and tmin 1910-2025, precip (total, calib, weight) 1900-2025, vapour pressure 1971-2025. Use this one.
- `v1`, `v1-0-1` to `v1-0-3`: the same layout, ending 2020 to 2024.
- `v2`, `v2-0-1` to `v2-0-4`: monthly precip only, at r005 and r001.
- NetCDF variable names match the folder names (`tmax`, `tmin`, `precip`). The grid is 886 x 691, lon/lat.

    qsub -P gv90 -l storage=gdata/zv2+gdata/jk72 \
      -v AGCD_DIR=/g/data/zv2/agcd/v1-0-4,VARS=tmax+tmin+precip \
      gadi/agcd_sums.pbs

National (2026-12-08, `notes/national.md`): the same job over the whole grid, into its own folder,

    qsub -P gv90 -l storage=gdata/zv2+gdata/jk72 -l mem=32GB -l walltime=12:00:00 \
      -v AGCD_DIR=/g/data/zv2/agcd/v1-0-4,VARS=tmax+tmin+precip,REGIONS=australia,AGCD_FIRST=1970,OUTDIR=/g/data/jk72/$USER/refugia/agcd_L10_national \
      gadi/agcd_sums.pbs

## Fire weather (FFDI)

Daily McArthur FFDI for the Tasmania pilot and its level 10 cell sums, fire
years 1980-2025 (July to June; design in `notes/fire_weather.md`). Needs
`gv90`, `jk72`, `zv2` (AGCD) and `ob53` (BARRA2); `xp65` (NCI's shared
`conda/analysis3`) only if you choose `-v PYENV=xp65`. First, on a login node:

    bash gadi/ffdi_probe.sh

It lists your memberships, the BARRA-C2 and AGCD files the job will read, and
which python imports xclim, and gives a verdict per stage. Then a one-year test, then the lot:

    qsub -P gv90 -l storage=gdata/zv2+gdata/ob53+gdata/jk72 \
      -l walltime=01:00:00 -v FIRST=2025,LAST=2025 gadi/ffdi.pbs
    qsub -P gv90 -l storage=gdata/zv2+gdata/ob53+gdata/jk72 gadi/ffdi.pbs

Stage 1 runs in the container's python by default (`PYENV=sif`, xclim 1.0.1
since the image of 2026-11-27). `-v PYENV=xp65`, with `+gdata/xp65` added to
`storage`, uses xp65's `conda/analysis3` (xclim 0.61.1) instead; the 1980-2025
run of 2026-11-27 used that. The two give identical files: to check, write a
test to another folder and compare,

    qsub -P gv90 -l storage=gdata/zv2+gdata/ob53+gdata/jk72 -l walltime=01:00:00 \
      -v FIRST=2025,LAST=2025,OUTDIR=/g/data/jk72/$USER/refugia/ffdi_sif gadi/ffdi.pbs
    module load singularity
    singularity exec -B /g/data /g/data/jk72/$USER/sif_lib/gdal-r-python-extras_latest.sif \
      python3 gadi/ffdi_compare.py /g/data/jk72/$USER/refugia/ffdi/daily /g/data/jk72/$USER/refugia/ffdi_sif/daily

The test also writes `kbdi_df_1970_2025.nc` (KBDI and drought factor
for 1970-2025, about 450 MB), which the full run reuses because SPINUP and
LAST are the same. Check the test's "Memory Used" in the job log: it includes
the full KBDI, so it is the peak for the full run (default 16 GB; rerun with
`-l mem=32GB` if it was killed). Output:
`/g/data/jk72/$USER/refugia/ffdi/daily/` (about 23 MB a fire year, 1 GB in
all; keep on Gadi) and `.../ffdi/L10/ffdi_tasmania_fy<YYYY>_L10.rds` (small; bring back).
Both stages skip finished fire years, so rerun the same `qsub` after a
walltime stop or a failure; a file that does not read in full is computed again.
Submit each job once: a second job on the same output folder stops at the start
while the first is queued or running (lock file `.running` in the folder, holding
the job id; a lock left by a job that has ended is taken over). Every file is
written under a temporary name unique to the job and renamed into place, so even
two jobs at once cannot damage one (`gadi/ffdi_io.py`).

Checks (2026-11-29). Every run also writes `ffdi_025.nc` (daily KBDI, drought factor
and FFDI on the 0.25 degree CEMS grid, about 50 MB), so after `git pull` rerunning the
main job adds it in a few minutes (stages 1 and 2 skip). The BARRA-R2 check runs the same
job on 12 km weather, with the main run's drought factor and land pixels:

    R2=/g/data/ob53/BARRA2/output/reanalysis/AUS-11/BOM/ERA5/historical/hres/BARRA-R2/v1
    BARRA_DIR=$R2 bash gadi/ffdi_probe.sh      # the BARRA-R2 files are there
    qsub -P gv90 -l storage=gdata/zv2+gdata/ob53+gdata/jk72 gadi/ffdi.pbs
    qsub -P gv90 -l storage=gdata/zv2+gdata/ob53+gdata/jk72 \
      -v BARRA_DIR=$R2,OUTDIR=/g/data/jk72/$USER/refugia/ffdi_r2,PAIR_WITH=/g/data/jk72/$USER/refugia/ffdi \
      gadi/ffdi.pbs

The full BARRA-R2 run on 2026-11-29 peaked at the 16 GB requested: add
`-l mem=24GB` to its `qsub` for another full run. Bring back `ffdi/ffdi_025.nc` to `data/`, and from `ffdi_r2/` the `L10/` folder to
`data/ffdi_L10_r2/` and `pair.csv`, `pair.nc` to `data/ffdi_r2/`. Then
`checks/ffdi_barra_r2.R` and, with the CEMS download, `checks/ffdi_cems.py`.

The noon check (2026-12-06) runs the same job on BARRA-C2's hourly weather at 02:00 UTC (12:00
AEST, as Copernicus CEMS takes it) in place of the daily extremes, again with the main run's
drought factor; it took 1 hour 15 minutes and 15 SU:

    qsub -P gv90 -l storage=gdata/zv2+gdata/ob53+gdata/jk72 -l mem=24GB -l walltime=04:00:00 \
      -v FFDI_WEATHER=noon,OUTDIR=/g/data/jk72/$USER/refugia/ffdi_noon,PAIR_WITH=/g/data/jk72/$USER/refugia/ffdi \
      gadi/ffdi.pbs

Bring back `ffdi_noon/ffdi_025.nc` to `data/ffdi_025_noon.nc`, `L10/` to `data/ffdi_L10_noon/`
and `pair.csv`, `pair.nc` to `data/ffdi_noon/`; the local steps are in `notes/fire_weather.md`,
"Noon weather".

The station check (2026-12-06) takes each run's daily values at the Tasmanian stations of
Harris and Lucas (`checks/harris_lucas_stations.csv`), about a minute:

    qsub -P gv90 -l storage=gdata/jk72 gadi/ffdi_points.pbs

Bring back `stations/ffdi_points.csv` to `data/harris_lucas/`; the rest is
`checks/ffdi_stations.py` (`notes/fire_weather.md`, "Stations").

## Sea ice (trend.ice)

    qsub -P gv90 -l storage=gdata/jk72 gadi/ice_sums.pbs

Reads `https://projects.pawsey.org.au/aad-derived/trend-ice/iceseason_t15/`
(manifest plus one 25 km COG per ice year, 1979-2025, no 1987). Each 25 km
pixel is split into 5 x 5 sub-pixels of weight 1/25 so that level 9 cells
(about 18 km, smaller than a pixel) get area-weighted shares. Bring
`/g/data/jk72/$USER/refugia/ice_L9/` back whole (under 100 MB); the
analysis is `pilots/antarctica/ice_exposure.R`, which also runs the gate.
`ice_sums.R` downloads each COG with retries and also runs from the cloud
sessions (about 8 minutes for 46 years), since Acacia is reachable there.

## AAD region layers

    module load singularity
    SIF=${SIF:-/g/data/jk72/$USER/sif_lib/gdal-r-python-extras_latest.sif}
    singularity exec -B /g/data "$SIF" bash gadi/aad_layers.sh /g/data/jk72/$USER/refugia/aad

Reads the shapefiles over HTTP (`/vsicurl/` on single objects at the EDS
`object/download?prefix=` URLs) and writes `<name>.parquet` and
`<name>.gpkg` per layer. The Terauds et al. 2012 dataset holds ACBR v1 (15
regions, 24,464 polygons); prefer ACBR v2 (Terauds and Lee 2016) once its
EDS path is filled in. Bring the folder back to the project (a few MB) and
`pilots/antarctica` scores the ice-free cells within ACBRs instead of
sectors.

## Antarctic Ecosystem Inventory to cells

    qsub -P gv90 -l storage=gdata/jk72 gadi/aei.pbs

Finishes the inventory COG downloads (`STEPS="tiers abiotic"` in
`aad_layers.sh`, which skips finished COGs) and runs `gadi/aei_cells.R`:
per S2 level 13 cell, area of each Tier 1/2/3 class and area-weighted sums
of the 2014-15 mean temperature and degree days. Pixel areas are true areas
(checked against `terra::cellSize` on a synthetic polar stereographic
grid). Output `/g/data/jk72/$USER/refugia/aad/aei_L13/` is a few MB, so it
can come back through the project chat or git instead of moving the 680 MB
of temperature COGs.
