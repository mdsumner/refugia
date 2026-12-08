# National: from two pilots to all of Australia

Started 2026-12-08. The Antarctic layers already cover their whole domain (everything south of
60S). The Australian pilots cover Tasmania and the MacDonnell Ranges. This note is the plan for
running the same holdout rule over every IBRA region, and the record of what each step needs.

## Order

1. **Thermal (AGCD, level 10).** Cheap: the same job over the whole grid. Started here.
2. **Fire weather (BARRA-C2 FFDI, level 10).** Needs a restructure (below) before it scales.
3. **Water and green cover (DEA, level 13).** By far the largest; decide where it runs first.
4. **Projections (`kj66` AUST-05i).** National already, and they carry daily `hursmin`; cheap once 2
   is done.

## 1. Thermal

### What changed (branch `national-thermal`)

- `regions/fetch_ibra7.py --all --offset 0.001` fetches all 89 IBRA 7 regions and 419
  subregions, simplified by the server to about 100 m. `regions/ibra7/ibra7_regions_national.geojson`
  (8.3 MB) is in git; the subregions (14 MB) are not yet needed and are not.
  Check (2026-12-08): total 7,703,997 km2; 88 of 89 regions within 0.5% of `HECTARES` (Coral Sea,
  COS, -2.1%: its islets lose most to the simplification); 411 of 419 subregions within 0.5%
  (SEQ14, the Moreton Bay islands, -20%). Ample for assigning 8 km cells. The four island
  territories' regions (COS, ITI, PSI, SAI) are mostly or wholly outside the AGCD grid.
- `gadi/agcd_sums.R` takes the region boxes as an argument; `australia` is the whole AGCD grid,
  uncropped. `AGCD_FIRST` skips the years before the analysis (the glob holds 1910 on).
- `pilots/australia/agcd_exposure.R` takes the IBRA layer as an argument. With the national
  layer: every region is kept (FUR too), coastal cells centred over water take the nearest
  region within 5 km (as the fire-weather scoring does), and sea cells are dropped before the
  velocity.
- `checks/agcd_national_regression.R`: the gate, below.

### AGCD over the sea

AGCD tmax has a value at every pixel of the 886 x 691 grid, sea included (2020, day 11, every
fifth pixel: 24,742 of 24,742 finite; read over NCI THREDDS 2026-12-08). The pilots' boxes held
sea too, and its cells were dropped only after the velocity, so a coastal pilot cell's gradient
included AGCD's values over the sea. Nationally about two thirds of the grid is sea, so the
national path drops sea cells first. The pilot path is unchanged, so its results stand as
published; the difference is for coastal cells only and will show in the comparison below.

### Run

On Gadi (AGCD is in `zv2`; through THREDDS it would be about 150 GB of transfer):

    cd refugia && git fetch && git checkout national-thermal
    qsub -P gv90 -l storage=gdata/zv2+gdata/jk72 -l mem=32GB -l walltime=12:00:00 \
      -v AGCD_DIR=/g/data/zv2/agcd/v1-0-4,VARS=tmax+tmin+precip,REGIONS=australia,AGCD_FIRST=1970,OUTDIR=/g/data/jk72/$USER/refugia/agcd_L10_national \
      gadi/agcd_sums.pbs

Resumable; rerun the same line if it stops at walltime. Expected (estimates, not measured): each
year is read whole, 612,226 pixels x 365 days, about 1.8 GB as doubles, so a peak of 6 to 8 GB;
168 files (3 variables x 56 years). Check "Memory Used" and the time per file in the log after
the first few files; 24 GB would do if the peak is under 16. Then, on Gadi,

    singularity exec -B /g/data $SIF Rscript gadi/agcd_combine.R \
      /g/data/jk72/$USER/refugia/agcd_L10_national /g/data/jk72/$USER/refugia/agcd_L10_national/combined

and bring `combined/` back (about 240,000 cells with the sea, about 40 million rows in all: some
hundreds of MB as xz rds; or run the next steps on Gadi).

Where the next steps run: the national sums take a few GB in R, so the Tasmania Nectar VM or
Gadi, not the small Pawsey VM (1 CPU, 1 GB).

    Rscript checks/agcd_national_regression.R data/agcd_L10 data/agcd_L10_national
    Rscript pilots/australia/agcd_exposure.R data/agcd_L10_national data/national \
      regions/ibra7/ibra7_regions_national.geojson

### Gate

`checks/agcd_national_regression.R`: every cell whose pixels lie wholly inside a pilot box has
the same pixels in both runs, so its npix, pixdays, sum and sumsq must match (relative 1e-9; they
should be identical, as the pixels are added in the same order). Box-edge cells have fewer pixels
in the pilot run and are counted, not compared. Not run yet: R is not on the Pawsey VM where this
was written, so none of the R changes on this branch has run. Run the gate first.

### Then

- Compare the national scoring inside the pilots with the pilot results (`thermal_candidate`):
  coastal cells will differ (nearest region, land-only gradient); interior cells should agree
  where the region is the same.
- **ACORN-SAT check** (set up 2026-12-08, below).
- **Station density** per cell beside the trend and snr (AGCD v1-0-4 has a precip `weight`
  field; for temperature, station counts from the station list), so a holdout in an empty
  interior reads as interpolation.
- Quartiles within regions flag a quarter of every region's cells by construction. Holdouts need
  two quarters at once; if the pilots are a guide (140 of 1,521, 9%), expect roughly 10,000 of
  the about 110,000 land cells.

### ACORN-SAT check

AGCD v1 is an analysis of unhomogenised station data, and its tmax length scale is about 250 km,
so inland trends rest on few stations and station moves or instrument changes can show as trend.
ACORN-SAT is the Bureau's homogenised daily Tmax and Tmin at 112 stations; comparing each
station's trend with that of its level 10 cell shows where the AGCD trends can be quoted.

- `sources/acorn_sat.py` (standard library; 40 s, 70 MB) reads ACORN-SAT v2.7.0 (daily to
  31 December 2025) from the Bureau's FTP and the station list from its station catalogue, and
  writes annual means to `data/acorn_sat/acorn_sat_v2.7.0_annual.csv`: a month counts with at
  most 10 days missing, a year with all 12 months. All 112 stations are on the AGCD grid; 7 are
  in Tasmania and 1 (Alice Springs) in the MacDonnell box. Run 2026-12-08: Hobart 2020 Tmax
  17.7147 C, the same as from the daily file directly.
- Station trends 1971-2025 (stations with at least 45 of the 55 years): Tmax 106 stations, median
  +0.265 C a decade (10th to 90th percentile +0.145 to +0.377; lowest Grove +0.06, Townsville
  +0.10, Launceston Airport +0.12); Tmin 100 stations, median +0.160 (+0.070 to +0.335).
- `checks/agcd_acorn.R` compares each station with its level 10 cell: trends of both, their
  difference, mean bias and the correlation of the detrended annual series, with the cell's IBRA
  region and holdout flag when the exposure table is given. It runs on the pilot sums now (the 8
  stations inside the boxes) and on the national sums after the Gadi run:

      Rscript checks/agcd_acorn.R data/acorn_sat/acorn_sat_v2.7.0_annual.csv data/agcd_L10 data/acorn_pilot data/agcd_exposure_L10.rds
      Rscript checks/agcd_acorn.R data/acorn_sat/acorn_sat_v2.7.0_annual.csv data/agcd_L10_national data/national data/national/agcd_exposure_L10.rds

  Not run yet (no R where it was written). What to read: the rank correlation of trends across
  stations, since the rule ranks cells within regions; the median difference, for whether AGCD
  trends can be quoted; and the stations with the largest differences, region by region.
- Not used: AGCD at the station pixel over NCI THREDDS. AGCD is chunked one whole grid a day, a
  one-pixel year takes about 11 s, and THREDDS takes one slice of a variable per request, so the
  112 stations would take over a day from outside NCI. On Gadi it is a quick extract if wanted.

## 2. Fire weather (to do)

`gadi/ffdi_daily.py` loads the whole box into memory; nationally KBDI's 1970-2025 rain and tmax
are about 50 GB per variable. Needed:

- Work in blocks of the grid (KBDI is per pixel, so blocks are independent), as a PBS array.
- Daily minimum humidity for the whole BARRA-C2 domain, once (BoM publishes no `day/hursmin`):
  one pass per month over the hourly files, reused by every later run. The Tasmania box already
  reads whole hourly chunks, so the whole domain is perhaps 15 to 20 times the Tasmania read, not
  80 (estimate; one month will tell).
- Monthly sums instead of fire-year sums: July to June splits the northern dry season (April to
  November). Monthly sums add to any season, so the fire year can be chosen per region later.
- FFDI is a forest index: a forest mask (Forests of Australia or NVIS) or the grassland index
  (GFDI) for grassy and arid regions; thresholds 12 and 25 were chosen for south-east Tasmania.

## 3. Water and green cover (to decide)

About 1,000+ DEA tiles (the pilots used 31), about 40,000 tile-years a product, 7 to 8 million
level 13 cells, of the order of a terabyte of COG reads (estimates). Run beside the data (AWS
Sydney, or NCI if it holds the DEA summaries: to check), write parquet partitioned by region,
not rds. The hand-checked water exclusions need a rule (Overture, DEA Waterbodies, the national
land-use map) with hand checks only for what is left; dry years per region from the national
AGCD rain; and the green flag only where green cover follows rain.
