# Fire weather

A third land variable for the Australian pilot, Tasmania first: is the
weather that lets forests burn changing, where has the change emerged from
year-to-year noise, and which cells hold on to mild fire weather? Same sums,
same metrics, same scoring within IBRA as the AGCD exposure pilot. Decided
2026-11-26 (see `framework.md`).

The first use is local: fire weather at a test site on kunanyi/Mount
Wellington, above Hobart. That work reads the cell tables; slope-scale and
hourly work (wind on high-danger hours, case-study days) belongs with it, not
here.

## Index

McArthur Forest Fire Danger Index (FFDI, Mk5) from
[xclim](https://xclim.readthedocs.io) (Apache-2.0):
`keetch_byram_drought_index` (KBDI, from daily rain, Tmax and annual mean
rain), then `griffiths_drought_factor`, then
`mcarthur_forest_fire_danger_index` (drought factor, daily Tmax, daily
minimum RH, daily maximum 10 m wind). These are the functions the
Australian Climate Service uses for its CMIP6 fire-weather layers
([AusClimateService/hazard_fire](https://github.com/AusClimateService/hazard_fire),
no licence, so not copied; read 2026-11-26), so observed and projected
series come from the same code.

- Call it a fire-weather index, never a rating. The current Fire Danger
  Ratings use the AFDRS Fire Behaviour Index, which has no open historical
  archive and is fuel-specific; FFDI and FBI thresholds do not convert.
- Daily FFDI from daily extremes overstates co-occurrence (Tmax, minimum RH
  and maximum wind need not fall in the same hour; BoM report BRR-116 calls
  this "can be misleading"). Kept because the projections only have daily
  extremes; trends and percentiles within a cell are less affected than
  absolute values. Measured 2026-12-06 ("Noon weather"): BARRA-C2 weather at
  12:00 AEST gives FFDI a third lower but a trend of 5.0% of the mean a
  decade against 5.3%, and the same within-region ranks (Spearman 0.98).

## Inputs

Observed, fire years 1980 to 2025 (BARRA2 starts January 1979; KBDI needs
spin-up):

| input | source | note |
|---|---|---|
| daily Tmax | BARRA-C2 `day/tasmax` | K, packed (scale and offset in the file) |
| daily max 10 m wind | BARRA-C2 `day/sfcWindmax` | m/s, to km/h for FFDI |
| daily min RH | BARRA-C2 `1hr/hurs`, minimum per local day | no `day/hursmin` is published; the hourly read dominates the cost |
| daily rain and Tmax for KBDI and DF | AGCD v1-0-4 `precip` and `tmax` | decided 2026-11-26: observed, and KBDI spins up from 1970, before BARRA2 starts |

Grid: BARRA-C2 is 0.04 deg; regrid to the AGCD 0.05 deg r005 grid (bilinear
for Tmax, RH and wind; rain is AGCD's own). Land is BARRA-C2 `fx/sftlf` >= 50%
after interpolation: AGCD has values over the sea, so it cannot be the mask. The bias-adjusted projections
(`AUST-05i`) are on that grid too, so observed and projected FFDI share the
level 10 mapping already built for AGCD (`gadi/agcd_sums.R`).

Projected, 1960 to 2099: NCI `kj66` bias-adjusted CORDEX-CMIP6 `AUST-05i`
daily `tasmax`, `pr`, `hursmin`, `sfcWindmax` for BARPA-R and CCAM,
SSP1-2.6 and SSP3-7.0 (UQ-DEC has no corrected wind). Compare with the
National Climate Risk Assessment layers in `/g/data/ia39/ncra/bushfire/`
and McGloin et al. 2026 (npj Natural Hazards, doi:10.1038/s44304-026-00193-9).

## Sums per cell and fire year

Fire year = July to June, labelled by the June (2019 = July 2018 to June
2019), so a summer is never split. Per pixel, then summed to level 10 cells
with `sum_to_cells()`, all additive:

- `ndays`, `sum`, `sumsq` of daily FFDI (cumulative FFDI is `sum`)
- `spring_n`, `spring_sum` (September to November; spring is where
  south-east Tasmanian change shows first)
- `n_ge12`, `n_ge25`, `n_ge50`: days at or above the old High, Very High and
  Severe category bounds. Fixed thresholds keep counts mergeable; local
  percentiles would need a second pass over a baseline. Severe (50) is rare
  in south-east Tasmania (Hobart about 0.2 days a year), so 12 and 25 carry
  the signal.
- `n_mild`: days below 12; persistence of mild fire weather is the
  refugium state

## Metrics

From the annual series per cell (`R/sums.R`), into the shared vocabulary:

| metric | from | refugium reading |
|---|---|---|
| `clim` | mean annual cumulative FFDI, days >= 25 | context |
| `trend_decade`, `snr` | annual cumulative and spring FFDI, days >= 25 | low trend relative to region |
| `velocity_km_decade` | cumulative FFDI trend over its spatial gradient | low |
| `persistence` | `n_mild / ndays`, overall and in the region's five worst fire years | high |
| `toe` (new, projections only) | first year the projected change exceeds 1 and 2 baseline interannual sd and stays | late |

`toe` needs adding to `schema_metric_vocab`. Noise for signal-to-noise is
each run's own baseline interannual sd, not the spread between models
(McGloin's stippled ratio is model agreement). Expect low snr: published
work finds interannual variability (ENSO, SAM, IOD) still larger than the
trend in observed FFDI (Harris and Lucas 2019).

A fire-weather refugium is a cell in the favourable quarter of its IBRA
region for trend or velocity and for persistence, as for the thermal
candidates. Wet forest like that on kunanyi's lower slopes is a conditional refugium: it
protects in ordinary years and becomes fuel in extreme ones, so the
worst-years persistence is the number that matters there.

## Scale

Level 10 cells (about 8 km) and a 4.4 km reanalysis describe regional fire
weather, not slope, aspect or gully scale. The kunanyi test site falls in
one or two cells. Validate against stations 094087 (kunanyi summit, 1260 m; BoM warns
its wind record is sometimes badly affected) and 094029 (Hobart, Ellerslie
Road).

## Gates and checks

1. Cell-sum annual cumulative FFDI over Tasmania equals a direct per-pixel
   computation (as for WOfS, sea ice and SST).
2. KBDI and drought factor against Copernicus CEMS `cems-fire-historical-v1`
   (0.25 deg, daily, 1940 on); seasonal FFDI against the Harris and Lucas
   station set (Mendeley Data `xf5bv3hcvw`, 1973-2017, CC BY 4.0).
3. BARRA-R2 (12 km) against BARRA-C2 for the same years.
4. BARRA-C2 weather at 12:00 local time, as CEMS takes it, against the day's extremes.

Set up 2026-11-29 for 2 and 3 (see "Checks: BARRA-R2 and CEMS"); BARRA-R2 done 2026-12-03
("BARRA-R2 against BARRA-C2"), CEMS 2026-12-06 ("CEMS against ours"), noon weather 2026-12-06
("Noon weather"); Harris and Lucas 2026-12-06 ("Stations").

## Access probe (2026-11-26, checked)

`sources/barra2_probe.py`, from a cloud session against public S3:

- `s3://bom-opendata-climate/BARRA2/output/reanalysis/AUST-04/BOM/ERA5/historical/hres/BARRA-C2/v1/{day,1hr}/<var>/v20250528/`,
  one netCDF per month, `197901` to `202601`, no credentials
  (`AWS_NO_SIGN_REQUEST=YES`, region `ap-southeast-2`). Daily variables
  include `tasmax`, `tasmin`, `pr`, `sfcWind`, `sfcWindmax`, `hurs` (daily
  mean only), `wsgsmax`; hourly include `hurs`, `tas`, `uas`, `vas`,
  `sfcWindmax`, `flashrate`.
- Grid 1018 x 1298 at 0.04 deg, DEFLATE, values packed with scale and
  offset. Daily `tasmax` is about 35 MB a month for the whole domain.
- Chunks: daily `[2, 318, 412]`, hourly `hurs` `[12, 130, 168]` (time,
  lat, lon).
- Tasmania box (143.5 to 149 E, 44 to 39.3 S; 117 x 138 pixels) read
  through GDAL multidimensional `/vsis3/`: about 6 to 10 s per month per
  daily variable, 118 s per month for hourly `hurs`. Over 47 years that is
  about 4 hours for the three daily inputs and 18 hours for `hurs` from a
  single process; on Gadi (`/g/data/ob53`, needs membership) it is a local
  read.
- kunanyi test pixel (42.930 S, 147.260 E), January 2025: daily Tmax 288.2 to
  302.3 K (15 to 29 C); daily max wind 2.8 to 10.9 m/s (10 to 39 km/h);
  rain mean 1.1e-05 kg m-2 s-1, times 86400 = 0.96 mm/day (about 30 mm for
  the month, wettest day 9.8 mm); hourly RH 30.1 to 99.6%.

## One-year test (2026-11-26)

`gadi/ffdi_daily.py` and `gadi/ffdi_sums.R`, unchanged, on Tasmania-sized
copies laid out as on Gadi: AGCD 2022-2025 from NCI THREDDS (OPeNDAP) and
BARRA-C2 July 2024 to June 2025 from S3, KBDI spun up from 2022, xclim
1.0.1 (imports from `xclim.compute.fire`; older xclim from `xclim.indices`).

- 2,965 land pixels of 10,545 in the box; 1,082,225 pixel-days.
- FFDI recomputed by hand from Noble et al. (1980) with the drought factor,
  Tmax, minimum RH and wind in km/h matches xclim to 0.0000.
- Input ranges: Tmax -1.3 to 37.9 C, minimum RH 13 to 100%, max wind 4.6
  to 118 km/h, drought factor 0 to 10, rain 0 to 193 mm/day.
- Tasmania: FFDI median 2.5, 99th percentile 15.1, maximum 43.1. Highest
  mean FFDI and most days >= 12 in the Midlands and Derwent Valley, lowest
  in the west, as expected.
- kunanyi test pixel (42.900 S, 147.250 E): mean 3.6, maximum 20.6 on
  2025-03-20 (26.4 C, 23% RH, 29 km/h, DF 7.6), 13 days >= 12, none >= 25;
  1,246 mm of rain over the fire year.
- Gate: per-cell sums over 1,092 level 10 cells equal the direct pixel totals
  for npix, ndays, sum, sumsq, spring sum and every count (largest relative
  difference 1.5e-15).
- Sizes: 23 MB per fire year; 32 MB of KBDI cache for four years (about
  450 MB for 1970-2025).

## Gadi probe (2026-11-26)

`bash gadi/ffdi_probe.sh` on a Gadi login node:

- Projects gv90, jk72, zv2, ob53 and xp65 all joined.
- BARRA-C2 at the default path under `/g/data/ob53`: day/tasmax,
  day/sfcWindmax and 1hr/hurs v20250528, 571 monthly files each, 197901 to
  202607; fx/sftlf v20240516.
- AGCD v1-0-4 precip 1900-2025 and tmax 1910-2025, so the 1970 spin-up is
  covered. Fire year 2026 (July 2025 to June 2026) has BARRA-C2 but waits
  for an AGCD 2026 file, so LAST stays 2025.
- Python: xp65 `conda/analysis3` has xclim 0.61.1 and xarray 2026.1.0; the
  GDAL container has no xclim, so stage 1 uses xp65 (the default).

The one-year test rerun locally with xclim 0.61.1 and xarray 2026.1.0
(imports from `xclim.indices`) gives output identical to the 1.0.1 run:
every variable in `kbdi_df_2022_2025.nc` and `ffdi_fy2025.nc` has the same
missing-value pattern and a largest absolute difference of 0. xclim returns
`ffdi` as (lat, lon, time); terra reads that file correctly (the kunanyi test
pixel through terra, as `gadi/ffdi_sums.R` reads it, gives the same maximum
of 20.62 on 2025-03-20 and 13 days >= 12 as xarray).

## Container python (2026-11-29)

The GDAL container (`gdal-r-python-extras`, sif pulled 2026-11-27 14:32 AEDT)
now has xclim 1.0.1, xarray 2026.4.1.dev32, netCDF4 1.7.5.1 and scipy 1.18.1;
its R has terra 1.9.60 and s2 1.1.13 (`gadi/ffdi_probe.sh` on Gadi). So stage
1 runs in the container by default (`PYENV=sif`), and `xp65` is needed only
for `-v PYENV=xp65`. Locally, the same image run on the Gadi-layout test
copies gives files identical to those from xclim 0.61.1, KBDI included
(`gadi/ffdi_compare.py`: same missing pattern, largest difference 0, every
variable). The 1980-2025 files on Gadi came from xp65 (0.61.1); they are not
rerun.

On Gadi (job 185504961, fire year 2025 with KBDI from 1970, container): the
same summary as the xp65 run (FFDI median 2.5, 99th percentile 15.0, maximum
43.3; 1,092 cells, mean 3.43). `gadi/ffdi_compare.py` against the xp65 files:
same missing pattern everywhere; largest differences 7.6e-06 for FFDI (about
one float32 step at FFDI 40), 3.3e-06 for the drought factor and 4.8e-05 for
KBDI in the fire-year file, 6.2e-04 for the drought factor and 7.3e-04 mm for
the annual-mean rain (about 1,000 mm) in the 1970-2025 cache; rain and Tmax
identical. Locally, where only xclim changed, the difference is 0, so this is
the rest of the stack (numpy, scipy 1.17.1 against 1.18.1, numbagg in the
container), rounding float32 sums and interpolation differently, not xclim.
Walltime 10 min 20 s, about as for xp65 computing the same KBDI (job
185350539: 6.5 min to read AGCD in both; AGCD stores each day of the whole
continent as one compressed chunk, 1 x 691 x 886, so a Tasmania read
decompresses all of it, about 12 GB of files for 1970-2025). "Memory Used"
16.0 GB in both, mostly that file cache.
The level 10 sums for fire year 2025 agree: every count (npix, ndays,
spring_n, n_ge12, n_ge25, n_ge50, n_mild) identical in all 1,092 cells, and
sum, sumsq and spring_sum within a relative 1.3e-07.

`sources/barra2_probe.py` (BARRA-C2 over public S3, January 2025) gives the
same values in the container and with a local GDAL master build, but the
container is about 5 times faster: 29 s against 141 s for the probe, 21 s
against 123 s for the month of hourly `hurs` over Tasmania (GDAL 3.13.3,
netCDF 4.9.3, curl 8.18 against GDAL 3.14.0dev, netCDF 4.9.2, curl 8.5; not
yet separated). Without NCI, the hourly humidity for 1979-2025 is then about
3 hours over S3 in the container, against the 18 hours estimated above.

## First Gadi test (2026-11-27 AEDT)

The one-year test finished KBDI for 1970-2025 (7.7 minutes, `kbdi_df_1970_2025.nc` written)
and then stopped after reading the fire year's BARRA-C2 months: the full BARRA-C2 files carry
scalar coordinates (`height` 1.5 m for tasmax and hurs, 10 m for sfcWindmax; `crs`; and model
level coordinates on hurs) that the local cropped copies had lost, so putting tasmax and
sfcwindmax in one dataset raised `MergeError: conflicting values for variable 'height'`. The
readers now drop non-index coordinates. Rerun locally on copies with those coordinates restored:
FFDI and every other variable identical to the earlier run, with the cached KBDI and from scratch,
and the level 10 cell sums identical. Reading the Tasmania box from full-domain files (S3
originals) uses under 600 MB for an hourly month. PBS reported 16.0 GB used of 16 GB; the KBDI
step scales from a measured 50 bytes per pixel-day to about 11 GB for 1970-2025, so the PBS
figure probably includes file cache from reading 112 AGCD files. The full run reuses the cached
KBDI (2.6 GB in memory).

## Full run on Gadi (2026-11-27 AEDT)

With the scalar-coordinate fix: the one-year test (job 185351169) passed in 1 min 56 s (6.8 GB),
FFDI median 2.5, 99th percentile 15.0, maximum 43.3, against 2.5, 15.1 and 43.1 from the local
test with KBDI spun up from 2022; cell sums for the same 1,092 cells with identical npix and
ndays, Tasmania mean 3.426 against 3.432, cell means within 0.37. The full run (job 185351366)
wrote fire years 1980-2024 in 1 h 37 min (68 to 349 s a fire year, mostly reading BARRA-C2) and
the cell sums for all 46 in under a minute; exit status 0. PBS reported 16.0 GB used of 16 GB
without killing the job, which supports file cache being counted. About 3 SU.

Checks on the 46 level 10 files (`data/ffdi_L10/`, not in git): 1,092 cells every fire year,
2,965 land pixels and the same npix every year, ndays = npix x days everywhere (no missing
days), n_ge12 + n_mild = ndays, cell-mean FFDI 0.74 to 8.71. The kunanyi test cell (`aa6e77`) has 4
land pixels.

First look (not the framework's trend or scoring): Tasmania-wide mean FFDI by decade 2.57
(1980s), 2.60 (1990s), 3.23 (2000s), 3.04 (2010s), 2.96 (2020-2025); ordinary least squares
over fire years 1980-2025 +0.15 per decade (naive standard error 0.05) for mean FFDI and +1.4
days per decade (0.6) for days >= 12 per pixel; kunanyi test cell +0.14 (0.06) and +1.0 (0.5). The
worst fire years by days >= 12 are 2003, 2008, 2007, 2001, 2016, 2019 and 2013; the mildest
2011, 1986, 1985 and 1987.

## IBRA scoring (2026-11-29)

`Rscript pilots/australia/ffdi_exposure.R data/ffdi_L10 data` (10 s) scores the 46 fire years
of level 10 sums; `pilots/australia/ffdi_map.R data` draws `data/results/fig_ffdi_tasmania.png`.
Values are per land pixel and fire year: cumulative FFDI is the sum of daily FFDI over the
fire year, days >= 25 a count. Trends are OLS per decade over 1980-2025 from the sums
(`cell_trends()`; equal to `lm()` to the last digit on three cells checked); snr is the total
change over the 45 years divided by the residual sd. Percentiles are within IBRA regions.
Candidate: lowest quarter of the region for the cumulative FFDI trend or its velocity, and
top quarter for the share of mild days (FFDI < 12) in the region's five worst fire years.

Lead flag (decided 2026-11-29): the trend is ranked as a share of the cell's climatology
(`fire_candidate`, 92 cells; see "Relative-trend variant" below). The candidate counts in
this section were written first and rank the absolute trend; that flag is kept as
`fire_candidate_abs` (134 cells), and its candidates are drawn against the lead's in
`data/results/fig_ffdi_tasmania_compare.png`.

Regions by cell centre; the 83 coastal cells centred over water take the nearest region
(`cells_in_polygons(nearest_km = 5)`; all within 3.7 km, median 0.8 km): 61 go to KIN, TSE,
TSR and TWE and are scored (column `ibra_nearest`), 22 go to Furneaux. Furneaux (97 cells) is
dropped as in `agcd_exposure.R`. 995 of 1,092 cells are scored. Distances are planar, in an
azimuthal equidistant projection centred on those cells. terra 1.9.60's `distance()` from
points to lines or polygons, with its default `method = "haversine"` (or `"cosine"`), measures
a zero-length edge (a repeated vertex, which the IBRA TSE polygon has) as the distance to the
meridian through it: 0.39 km to TSE from a cell among the Furneaux islands about 170 km away.
`method = "geo"` is right. (`nearest()` measures to polygon centroids unless
`centroids = FALSE`, which is why it looked wrong too.)

| IBRA | cells | cumulative FFDI a year | trend per decade | snr | cells snr >= 2 | days >= 25 a year | mild share, worst years | candidates, absolute trend |
|---|---|---|---|---|---|---|---|---|
| TWE | 241 | 677 [599, 750] | 32 [21, 44] | 1.23 [0.86, 1.80] | 9 | 0.12 [0.00, 0.38] | 0.984 [0.976, 0.992] | 28 |
| TSE | 175 | 1522 [1155, 1870] | 98 [73, 133] | 1.58 [1.06, 2.44] | 30 | 1.60 [0.45, 4.02] | 0.896 [0.846, 0.958] | 14 |
| TSR | 121 | 879 [675, 1176] | 45 [32, 87] | 1.44 [1.13, 2.34] | 22 | 0.19 [0.05, 0.89] | 0.971 [0.938, 0.987] | 12 |
| TCH | 114 | 644 [520, 1061] | 34 [20, 51] | 1.25 [0.93, 1.58] | 0 | 0.00 [0.00, 0.10] | 0.987 [0.949, 0.996] | 19 |
| BEL | 99 | 1161 [876, 1362] | 52 [21, 93] | 1.14 [0.65, 1.64] | 2 | 0.14 [0.02, 0.72] | 0.957 [0.925, 0.989] | 21 |
| TNS | 96 | 994 [738, 1277] | 40 [33, 59] | 1.09 [0.94, 1.26] | 0 | 0.03 [0.00, 0.28] | 0.974 [0.939, 0.991] | 17 |
| KIN | 83 | 957 [850, 1159] | 45 [35, 73] | 1.43 [1.08, 1.65] | 0 | 0.03 [0.00, 1.16] | 0.980 [0.960, 0.993] | 10 |
| TNM | 66 | 1812 [1382, 2044] | 74 [44, 100] | 1.02 [0.79, 1.28] | 0 | 1.83 [0.40, 3.73] | 0.827 [0.791, 0.911] | 13 |

Median [10th, 90th percentile] over the region's cells. The five worst fire years (highest
region-mean cumulative FFDI) are 2007, 2008, 2016 and 2019 in most regions, with 1998, 2000,
2001, 2003, 2013, 2018, 2022, 2024 and 2025 filling the rest (`data/ffdi_worst_years.csv`).

- Fire weather has risen in every cell: cumulative FFDI +13 to +167 a decade (median 44),
  most in the south-east (TSE median 98) and Midlands (TNM 74), least in the west and the
  Central Highlands (TWE 32, TCH 34). As a share of each cell's climatology the regions are
  closer: 4.1% a decade (TNM) to 6.8% (TSE), 4.9% overall.
- The trend has not emerged from year-to-year noise in most places: median snr 1.27, and
  63 of 995 cells reach 2, nearly all in TSE (30), TSR (22) and TWE (9), along the south and
  south-east coasts.
- 134 candidates by the absolute trend (115 by trend, 19 by velocity only; 7 of them coastal cells placed by
  nearest region), 10 to 28 a region by construction: clusters in the north-west and the
  west-central highlands, on the Ben Lomond plateau (BEL) and in the far south (TSR). In
  TSE: five on and south of kunanyi (147.2 to 147.3 E), three on the Tasman Peninsula, four
  in the Eastern Tiers and two on the east coast.
- The kunanyi test cell (`aa6e77`, TSE, 4 land pixels) is a candidate: cumulative FFDI 1,031
  a fire year, trend +51 a decade (lowest 1% of TSE, snr 1.27), 0.51 days >= 25 a year,
  mild share 0.980 overall and 0.961 in TSE's worst years (top 9%).

Caveats for reading the candidates:

- Within a region, worst-years persistence follows the climatology (r = -0.94 in TSE), so
  the flag picks largely the region's mildest cells that are also warming least: the
  intended reading, but read it beside `clim_cffdi`.
- Absolute trends grow with the climatology (r = 0.19 in TWE and 0.25 in TSE, 0.59 to 0.84
  in the other regions), so ranked absolute the trend arm partly repeats the persistence arm:
  see "Relative-trend variant" below.
- Velocity is missing for 19 small island cells (fewer than two neighbours).
- Level 10 cells hold 1 to 4 AGCD pixels (5 km): regional fire weather, as in "Scale".

In the shared schema since 2026-12-05 (`pilots/export_cells.R`, through `ffdi_schema()` in
`R/ffdi_export.R`): domain `australia_fire_weather`, level 10, IBRA7. Metrics from the
BARRA-C2 run: `cffdi` (clim, trend_decade, snr, velocity_km_decade and their percentiles),
`cffdi_rel` (trend_decade, percent of clim, and its percentile), `ffdi_ge25_days` (clim,
trend_decade, snr), `ffdi_mild` and `ffdi_mild_worst_years` (persistence; the latter with its
percentile). Three candidate kinds: `fire_weather` (`fire_candidate`, 92), `fire_weather_abs`
(`fire_candidate_abs`, 134) and `fire_weather_robust` (a candidate with both BARRA-C2 and
BARRA-R2 weather, 60), with a row each in `rules.csv`. Fire weather is its own domain because
`bridge_summary.csv` takes one main exposure variable per domain (`cffdi` here; `tmax` for
`australia_land`); the COG export (`pilots/export_cogs.R`) does not read it. The export needs
`ffdi_exposure_L10.rds` and `ffdi_r2/ffdi_exposure_L10.rds` in its project folder beside the
other pilots' outputs. The other inputs are not on this machine, so the whole export was
tested with stand-ins for them (right columns, six rows each) and the real fire-weather
scoring: 2,985 flag rows and 13,750 metric rows for fire weather, candidates 92, 134 and 60,
`snr2_share` 0.063, the same in the parquet files (`sources/cells_parquet.py`).

## Relative-trend variant (2026-11-29)

The same flag with the cumulative FFDI trend as a share of the cell's own climatology
(`slope_rel_decade_cffdi`, % a decade). It is the lead flag, `fire_candidate`; the absolute
ranking is kept as `fire_candidate_abs`. (In PR #36 the two were `fire_candidate_rel` and
`fire_candidate`.) The signal-to-noise ratio does not change (a constant per cell). Velocity
is not re-ranked: the relative trend over the gradient of log climatology is the same quantity
to first order, and computed that way it is the absolute velocity again (ratio median 0.996,
10th to 90th percentile 0.910 to 1.097; Spearman 0.995). `ffdi_exposure.R` also writes
`data/ffdi_trend_comparison.csv`. `ffdi_map.R` draws the relative trend and the lead flag in
`data/results/fig_ffdi_tasmania.png`, and the absolute trend and where the two flags differ in
`data/results/fig_ffdi_tasmania_compare.png`.

| IBRA | cells | r, climatology and trend | r, climatology and relative trend | rank r, mild share and trend | rank r, mild share and relative trend | candidates, absolute | candidates, relative (lead) | both | absolute only | relative only |
|---|---|---|---|---|---|---|---|---|---|---|
| TWE | 241 | 0.19 | -0.13 | -0.17 | -0.09 | 28 (19) | 26 (15) | 26 | 2 | 0 |
| TSE | 175 | 0.25 | -0.46 | -0.03 | 0.58 | 14 (10) | 8 (2) | 8 | 6 | 0 |
| TSR | 121 | 0.83 | 0.40 | -0.49 | -0.06 | 12 (11) | 3 (0) | 3 | 9 | 0 |
| TCH | 114 | 0.77 | -0.07 | -0.84 | -0.12 | 19 (17) | 8 (6) | 8 | 11 | 0 |
| BEL | 99 | 0.74 | 0.56 | -0.90 | -0.78 | 21 (20) | 19 (18) | 19 | 2 | 0 |
| TNS | 96 | 0.79 | -0.22 | -0.88 | 0.11 | 17 (16) | 7 (2) | 7 | 10 | 0 |
| KIN | 83 | 0.84 | 0.55 | -0.79 | -0.63 | 10 (9) | 10 (9) | 9 | 1 | 1 |
| TNM | 66 | 0.59 | 0.10 | -0.58 | -0.22 | 13 (13) | 11 (9) | 11 | 2 | 0 |

r: Pearson correlation within the region, of the climatology (mean cumulative FFDI a fire
year) with each trend. Rank r: Spearman correlation of the worst-years mild share with each
trend; strongly negative means a low trend and a high mild share go together, so the two arms
of the flag pick the same cells. Candidates in brackets: those that pass on the trend arm (the
rest pass on velocity alone).

- Relative trends are 1.6% to 10.9% a decade (median 4.9%): highest along the south-east and
  east coasts and in the far south (TSE median 6.8%), lowest in the north-east and parts of
  the west.
- 92 candidates against 134: 91 in both, 43 absolute only and 1 relative only (`aa7c31`, a
  coastal KIN cell placed by nearest region, near the cut-off either way: trend percentile
  0.26 absolute, 0.21 relative).
- The 43 absolute-only cells are among the mildest of their regions (median climatology
  percentile 0.08 within the region), and their relative trends are middling (median
  percentile 0.43): their low absolute trend mostly restates their low climatology, which the
  persistence arm already rewards.
- Ranked absolute, the two arms pick the same mild cells: rank r -0.79 to -0.90 in KIN, TCH,
  TNS and BEL. Ranked relative, that link is near zero in TCH, TNS, TSR and TWE and reverses
  in TSE (+0.58: TSE's mildest cells have its highest relative trends). So few cells pass both
  on trend: 61 relative (115 absolute), none in TSR and two each in TSE and TNS; 31 more pass
  on velocity.
- BEL and KIN barely change: there the relative trend still rises with the climatology (r 0.56
  and 0.55), so it still ranks the mild cells low.
- The kunanyi test cell (`aa6e77`) is a candidate either way: relative trend 5.0% a decade,
  percentile 0.17 in TSE (0.009 absolute). It and its neighbour to the north (`aa6e73`) are
  TSE's only candidates on the relative trend; the other six pass on velocity.

## Checks: BARRA-R2 and CEMS (2026-11-29, set up; BARRA-R2 done 2026-12-03, CEMS 2026-12-06)

Both are in `gadi/ffdi.pbs`, as `gadi/README.md` says. Every run now also writes
`ffdi_025.nc`: daily KBDI, drought factor and FFDI as means over the AGCD land pixels in each
0.25 degree cell (`gadi/ffdi_grid025.py`; each cell holds exactly 5 x 5 pixels; 158 cells have
land, 119 at least half). A run with `PAIR_WITH` and `BARRA_DIR` set to BARRA-R2 reuses the main
run's KBDI and drought factor (linked), keeps BARRA-C2's land mask (`FFDI_LAND_DIR`), and ends
with `gadi/ffdi_pair.py`: per fire year and variable, the means, the mean and sd of R2 - C2, the
daily correlation and FFDI days >= 12 and 25 in each and in both (`pair.csv`), and per-pixel
means and the daily FFDI correlation (`pair.nc`). `ffdi_daily.py` now finds its inputs by
pattern, so the same code reads BARRA-R2 (`AUS-11`); its interpolation margin is 0.25 degrees
(one BARRA-R2 grid step outside the box).

Tested here on the fire year 2025 (July 2024 to June 2025), with Tasmania copies of BARRA-R2
from the public bucket (`bom-opendata-climate`, `AUS-11`, version `v20250528`, land fraction
`v20231001`):

- BARRA-C2 with the changed code against the earlier test output: identical (largest
  difference 0 in every variable).
- BARRA-R2 against BARRA-C2, 1,082,225 pixel-days: FFDI mean 3.56 against 3.43 (+4%), daily
  correlation 0.95; Tmax +0.2 C (r 0.98), minimum RH +0.2% (r 0.93), maximum wind +1.6 km/h
  (r 0.86); the drought factor identical, as designed. Pixel-days >= 12: 32,431 against 27,199,
  21,077 in both; >= 25: 941 against 840, 471 in both. Per pixel the mean FFDI differs by
  -8.6% to +16.8% (10th to 90th percentile, median +4.7%), daily correlation median 0.96
  (lowest 0.71). The largest R2 excess is in the Furneaux Group (148.10 E, 40.35 S), the largest
  deficit on the east coast near Swansea (148.05 E, 42.10 S).
- kunanyi test pixel: FFDI 3.82 (R2) against 3.65 (C2); R2's 12 km grid gives weaker
  maximum wind (19.4 against 24.4 km/h) and a warmer Tmax (16.1 against 14.5 C) there, as
  expected where the mountain is smoothed out.
- Level 10 sums of the R2 run: the same 1,092 cells, npix and ndays; cumulative FFDI per
  pixel 1,301 against 1,253, cell correlation 0.955.
- 0.25 degree grid: three cells (inland, west, a coastal cell with 11 land pixels) recomputed
  by hand match; 2,965 land pixels in all.

CEMS (`cems-fire-historical-v1`, GEFF on ERA5, CC BY 4.0) has `keetch_byram_drought_index`,
`drought_factor` and `fire_danger_index` (McArthur Mark 5), reanalysis, consolidated, system
4.1, 1940 to 2026, at 0.25/0.25 with an area subset. The service allows 3,720 fields a request,
so `sources/cems_fire.py` asks for up to three calendar years at a time (3,288 fields; checked
against the service's public costing endpoint), because the wait in the EWDS queue is per request
(2026-12-05: 2 minutes for 1979, 49 for 1980). It needs an EWDS account, the dataset's licence
accepted and the personal access token (`EWDS_KEY`, or the file `~/.ewds_key` so that it stays
off the command line). Download started 2026-12-05; the dataset's updates stopped on 2026-11-16
pending a new archive layout at ECMWF, which does not affect 1979-2025.
`checks/ffdi_cems.py` finds the CEMS variables by long name, aligns the grids and days, and
reports bias, daily correlation (pooled and per cell), the day offset that best aligns the
Tasmania-mean series, the correlation of the monthly climatology and of fire-year means, and
per-cell cumulative FFDI and its trend in each. Tested on a fake CEMS file made from our own
2025 values (scaled, noisy and one day late): it recovered the scaling and the one-day offset.
CEMS's daily time convention is to be read from the real files (done: the real files align
with ours at no offset; "CEMS against ours").

`checks/ffdi_barra_r2.R` compares the scoring: run `pilots/australia/ffdi_exposure.R` on the
BARRA-R2 cell sums, then per IBRA region the R2/C2 ratios of climatology and trend, the
correlation of climatology and trends across cells, Spearman of the percentiles the flag uses,
worst years in common, and the candidates in each and in both. Tested on a fake R2 set (C2
sums times 1.04 with noise): it recovered the ratio.

### First BARRA-R2 run on Gadi (2026-11-29 AEDT)

Each job was submitted twice, three minutes apart. The two main jobs had nothing to compute but
`ffdi_025.nc`, which the main job rewrote on 2026-12-03 (16,802 days, fire years 1980-2025). The
first BARRA-R2 job (185519832) computed all 46 fire years in 23 minutes (24 to 45 s each; memory
used 16.0 of 16 GB). The second (185519949) skipped 1980-1983, which the first had written, then
opened the temporary file the first was writing for 1984 and stopped; the first renamed that
damaged file into place, and its cell sums stopped at 1984 ("not recognized as being in a
supported file format"; HDF5 reports an incorrect metadata checksum). The four cell-sum files
written, 1980-1983, are sound (FFDI sums 3% above BARRA-C2 for 1983; pixels and days identical).

Since then every output is written under a temporary name unique to the job and renamed into
place, a file already there is skipped only if it reads in full, and `gadi/ffdi.pbs` stops a
second job on the same OUTDIR while the first is queued or running (lock file
`OUTDIR/.running`). Tested here: the damaged 1984 file and an unreadable cell-sum file in
place of fire year 2025 were each computed again, identical to the earlier output; two runs at
once on one folder left one good file and no temporary files; and the lock, with stand-ins for
`singularity` and `qstat`, stopped a second job, took over a lock left by an ended job, refused
when `qstat` was missing, and was removed when a job failed. Resubmitted 2026-12-03 with the
1984 file removed.

## BARRA-R2 against BARRA-C2 (2026-12-03)

The BARRA-R2 run finished on Gadi (job 185873054, after the 1984 file above was removed; 4.5
minutes, 5.1 GB): 12 km weather with the main run's drought factor and land pixels, fire years
1980-2025. Brought back to `data/ffdi_L10_r2/` and `data/ffdi_r2/`, then
`Rscript pilots/australia/ffdi_exposure.R data/ffdi_L10_r2 data/ffdi_r2`,
`Rscript checks/ffdi_barra_r2.R` and `Rscript pilots/australia/ffdi_map.R`, whose third figure,
`fig_ffdi_tasmania_barra_r2.png`, maps the differences.

Daily values, 2,965 land pixels, 46 fire years (`pair.csv`):

| | BARRA-C2 | BARRA-R2 | R2 - C2 | change in R2 - C2 a decade | daily r, median of years |
|---|---|---|---|---|---|
| FFDI | 2.87 | 2.98 | +0.11 | +0.019 | 0.956 |
| Tmax (C) | 14.10 | 14.27 | +0.18 | +0.035 | 0.980 |
| minimum RH (%) | 58.06 | 57.99 | -0.08 | +0.041 | 0.932 |
| maximum wind (km/h) | 21.17 | 22.71 | +1.53 | +0.041 | 0.856 |
| drought factor | 4.39 | 4.39 | 0 | 0 | 1 |

- Daily FFDI correlation 0.943 to 0.962 across fire years (lowest 1985). Mean 99th percentile
  15.1 (C2) and 15.8 (R2). Pixel-days >= 12: 1,144,038 and 1,274,147 (+11%), 914,373 in both
  (80% of C2's); >= 25: 87,231 and 115,453 (+32%), 67,143 in both (77%).
- The 12 km maximum wind is 1.5 km/h stronger on average; at the Mk5 wind coefficient (0.0234
  per km/h) that alone raises FFDI by about 3.6%, most of the difference in the mean.
- The yearly difference in FFDI grows: +0.07 in the first ten fire years, +0.14 in the last ten.
- Per pixel (`pair.nc`): mean FFDI -8.3% to +17.1% (10th to 90th percentile, median +5.1%),
  from -38% at 147.50 E, 43.00 S to +55% in the Furneaux Group (148.10 E, 40.35 S); daily
  correlation median 0.968, 10th percentile 0.948, lowest 0.706. Tmax -0.6 to +1.0 C, minimum
  RH -2.5 to +2.6%, maximum wind -2.6 to +6.3 km/h (10th to 90th).
- kunanyi test pixel (147.25 E, 42.90 S): FFDI 2.98 (C2) and 3.14 (R2), Tmax 13.1 and 14.8 C,
  minimum RH 56.1 and 53.5%, maximum wind 24.0 and 18.6 km/h, daily correlation 0.93: the
  12 km grid smooths the mountain, so it is warmer, drier and less windy there.

Scoring, 995 cells (`data/ffdi_r2/ffdi_barra_r2_summary.csv`): ratios are medians of R2/C2 over
cells, r the correlation across cells, Spearman that of the within-region percentiles the flag
uses, worst years the IBRA region's five worst fire years in common.

| IBRA | cells | cFFDI R2/C2 | trend R2/C2 | relative trend C2, R2 (% a decade) | r, cFFDI | Spearman, relative trend | Spearman, persistence | worst years | candidates C2, R2, both |
|---|---|---|---|---|---|---|---|---|---|
| TWE | 241 | 1.080 | 1.174 | 4.85, 5.13 | 0.757 | 0.954 | 0.742 | 5 | 26, 22, 11 |
| TSE | 175 | 1.041 | 1.078 | 6.76, 6.55 | 0.797 | 0.716 | 0.852 | 5 | 8, 28, 7 |
| TSR | 121 | 1.007 | 1.152 | 5.31, 6.14 | 0.915 | 0.813 | 0.917 | 5 | 3, 8, 2 |
| TCH | 114 | 1.050 | 1.208 | 4.64, 5.39 | 0.985 | 0.962 | 0.950 | 4 | 8, 11, 6 |
| BEL | 99 | 1.008 | 1.400 | 4.34, 5.83 | 0.916 | 0.972 | 0.901 | 5 | 19, 19, 15 |
| TNS | 96 | 1.035 | 1.249 | 4.42, 5.32 | 0.940 | 0.910 | 0.915 | 3 | 7, 10, 5 |
| KIN | 83 | 1.109 | 1.174 | 4.95, 4.96 | 0.807 | 0.704 | 0.714 | 5 | 10, 17, 6 |
| TNM | 66 | 0.985 | 1.115 | 4.13, 4.77 | 0.917 | 0.927 | 0.913 | 4 | 11, 10, 8 |
| all | 995 | 1.043 | 1.174 | 4.91, 5.60 | 0.966 | 0.871 | 0.848 | | 92, 125, 60 |

- Every cell's trend is still rising (relative trend 2.2 to 9.5% a decade with R2). The
  relative trend is larger with R2 in 802 of 995 cells (median +0.6 percentage points a
  decade; +1.5 in BEL); of the 193 cells where it is smaller, 87 are in TSE (median there 0.0).
- Cells whose total change is at least twice the year-to-year sd: 63 (C2) and 85 (R2), 60 in
  both. Absolute-trend flag: 134 and 168, 93 in both.
- Each arm of the flag keeps most of its cells: the lowest quarter by relative trend has the
  same cell in 194 of 250, by velocity 163 of 246, the top quarter for persistence 188 of 250.
  The flag needs one of the first two and the third, so the losses compound: 60 of the 92
  BARRA-C2 candidates are candidates with BARRA-R2. Of the 32 C2-only cells, with R2 weather
  13 fail the trend-or-velocity arm, 12 the persistence arm and 7 both; of the 65 R2-only
  cells, with C2 weather 23, 27 and 15.
- TSE goes from 8 to 28. Within TSE, persistence and relative trend rank together with
  BARRA-C2 (Spearman 0.58: the mild cells have the steeper relative trends, so few pass
  both) and much less with BARRA-R2 (0.17).
- kunanyi test cell `aa6e77`: a candidate with both; relative trend 5.0% (C2, percentile 0.17)
  and 6.0% a decade (R2, percentile 0.37, so with R2 it passes on velocity, percentile 0.09);
  worst-years persistence percentile 0.91 and 0.80.

Reading: the fire-weather climatology, its geography, the rising trend everywhere and the
regional ranking of trends hold with the coarser weather; the 12 km run is about 4% higher
and its trends about 17% larger. The candidate set is only moderately robust, because it
intersects two quarter-tails: the 60 cells that are candidates with both are the firmer set.

## CEMS against ours (2026-12-06)

The CEMS download finished at 04:50 UTC on 2026-12-06: calendar years 1979-2025 in 17 files (two
single years, then three-year requests), 36 MB. Each request waited 47 to 194 minutes in the
EWDS queue on 2026-12-05 and about 50 overnight; the retrieval itself took 1 to 3 minutes (the
service's job list). Then

    python3 -I checks/ffdi_cems.py data/ffdi_025.nc data/cems data/cems_check/ffdi_cems_1980-2025

over the 119 cells at least half land and 16,802 days (July 1979 to June 2025, 46 fire years).
Ours is the BARRA-C2 run. Pairs are ours / CEMS:

| | KBDI | drought factor | FFDI |
|---|---|---|---|
| mean | 11.9 / 2.07 | 4.39 / 5.29 | 2.88 / 1.53 |
| December-February mean | 22.6 / 3.57 | 5.36 / 5.56 | 5.13 / 2.44 |
| 99th percentile | 78.7 / 17.4 | 8.81 / 7.74 | 15.3 / 7.16 |
| daily r, pooled | 0.64 | 0.59 | 0.71 |
| daily r per cell, median (10th-90th percentile) | 0.75 (0.69-0.80) | 0.56 (0.50-0.60) | 0.72 (0.60-0.78) |
| daily r, Tasmania means (best offset) | 0.90 (0 days) | 0.68 (0 days) | 0.82 (0 days) |
| monthly climatology r | 0.992 | 0.968 | 0.994 |
| fire-year means r | 0.88 | 0.87 | 0.90 |
| trend of the fire-year means, % of the mean a decade | 5.2 / 5.0 | 0.9 / 0.3 | 5.3 / 1.2 |

- FFDI is exactly 0 on 30.7% of CEMS cell-days and never in ours; at least 12 on 2.2% of ours
  and 0.1% of CEMS. On the CEMS zero days ours averages 1.31.
- Cumulative FFDI, Tasmania mean: 1,052 a year (ours) and 558 (CEMS), trend +56 and +6.7 a
  decade (5.3% and 1.2% of the mean).
- Across cells (`ffdi_cems_1980-2025_cells.csv`) the climatologies agree: cumulative FFDI r 0.82,
  Spearman 0.85, both higher in the east. The trends do not. The relative trend is a median 5.0%
  a decade in ours (10th to 90th percentile 3.6 to 7.1; all 119 cells rising) and 1.8% in CEMS
  (-0.2 to 2.8; 86% rising); across cells r -0.05, Spearman 0.03 (absolute trend r -0.25). Ours
  rises most in the east (r +0.40 with longitude), CEMS in the west and south (r -0.51 with
  longitude, -0.38 with latitude). Within the west (31 cells, west of 146 E) and the east (88)
  Spearman is 0.06 and 0.05, and the lowest quarters share 2 of 8 and 5 of 22 cells, about
  what chance gives.
- Five worst fire years (Tasmania mean FFDI): ours 2007, 2008, 2016, 2019, 2013; CEMS 2000,
  2007, 2001, 1983, 2016.

How GEFF differs, from its code (`src/geff.f90` in
[ecmwf-projects/geff](https://github.com/ecmwf-projects/geff/blob/77bee78eb0d36115550b264d0e03c57d99b80617/src/geff.f90#L918-L992),
lines 918-992, commit 77bee78) and the CEMS user guide:

1. **Weather at 12:00 local solar time**, a collage of ERA5 hours (user guide; Vitolo et al.
   2020), where ours uses BARRA-C2's daily maximum temperature, daily minimum of hourly
   humidity and daily maximum 10 m wind. All three make ours higher.
2. **FFDI set to 0 on any day with more than 1.5 mm of rain or with snow** (lines 988-990).
3. **Drought factor by Noble et al. (1980)**, without Griffiths' limit, with days since rain
   counted from days of 5 mm or more and the day's own rain where Noble has the last rain
   event's. With KBDI near 0 it levels off at 0.191 (KBDI + 104) / 3.52, about 5.6, after a dry
   spell, but reaches 0.191 (KBDI + 104) / 2.52, about 7.9, on the first dry day after a day of
   5 mm or more. Both hold in the data: with KBDI below 1 the largest drought factor is 7.96,
   with KBDI 1 to 5 it is 8.26, the formula's bounds. Of the cell-days with KBDI below 1 and a
   drought factor above 6.4 (5.8%), 96% follow a CEMS zero-FFDI day (41% of the others), and
   their FFDI averages 2.44 against 0.85: GEFF's fire danger rises on the first dry day after
   heavy rain.
4. **KBDI after Crane (1982)**, in mm (0 to 203.2), from ERA5 rain and daily maximum
   temperature and a rain climatology; rain lowers it only beyond 5 mm after a dry day.
5. **ERA5 at about 31 km**, delivered on the 0.25 degree grid.

The code is today's; system 4.1 was produced with an earlier version, but the bounds in 3 hold
exactly in the data.

What explains what:

- **Level.** The zero rule takes 31% of days to 0, where ours averages 1.31: 0.40 of the 1.35
  gap in the mean. On the other days CEMS is 0.60 of ours, from the noon weather against the
  day's extremes and ERA5's smoothing. The drought factor works the other way (CEMS +0.9).
- **Trend.** Not the zero rule: on the days CEMS is not 0, ours rises 5.8% a decade and CEMS
  1.2%, and CEMS's share of zero days falls by 0.5 percentage points a decade, which would raise
  its trend. Not the drought: the KBDI trends agree (5.2% and 5.0% a decade) and the drought
  factor's are small (0.9% and 0.3%). So the difference is in the temperature, humidity and
  wind: their time of day (noon against the extremes) or the reanalysis (ERA5 against BARRA-C2;
  BARRA2 is nested in ERA5 but assimilates its own observations at 12 and 4 km). The noon run
  ("Noon weather", below) rules out the time of day: it leaves the reanalysis.
- **KBDI level.** Not explained; ERA5's rain and temperature against AGCD's are the likely
  cause (not tested). The timing and the trend agree.

Reading: CEMS confirms the timing of our fire weather (seasons r 0.99, year-to-year r 0.90,
daily Tasmania means r 0.82 at no offset), the geography of its mean and the trend in drought.
It does not confirm the size of the rise in FFDI (1.2% against 5.3% a decade) or where it is
largest: the within-region trend ranks the candidate flag uses are unrelated in the two, in the
west and the east alike. The methods differ by design (time of day, rain rule, drought factor,
resolution), so CEMS cannot say which trend is right. FFDI from BARRA-C2 weather at 12:00 local
time tests whether the time of day explains the gap (it does not: "Noon weather"); the
station-based seasonal FFDI of Harris and Lucas can say which trend is right (it splits:
"Stations").

## Noon weather (2026-12-06)

Does the time of day explain why CEMS's FFDI rises a quarter as fast as ours? `gadi/ffdi_daily.py`
with `FFDI_WEATHER=noon` takes BARRA-C2's hourly `tas`, `hurs` and `sfcWind` at 02:00 UTC in
place of daily `tasmax`, the minimum of hourly `hurs` and daily `sfcWindmax`. All three are
instantaneous values on the hour ("time: point"). 02:00 UTC is 12:00 AEST, GEFF's noon for the
150 E time band, and within 26 minutes of solar noon over the box. The drought factor, land
pixels and grid are the main run's (`PAIR_WITH`), so differences are the time of day alone.
GEFF's FFDI of 0 above 1.5 mm of rain is not applied: it does not explain the trend ("CEMS
against ours").

Checked here first on January 2020 from BOM's public S3 copy: one stamp a day, all at 02:00;
noon temperature below the daily maximum on every cell-day (by 1.4 deg C on average), noon
humidity at or above the daily minimum on every cell-day (by 8 points), noon wind 30% below the
daily maximum (above it on 0.5% of cell-days). A run stops if its folder holds fire years made
with the other weather, and `gadi/ffdi.pbs` refuses the main folder for it.

    qsub -P gv90 -l storage=gdata/zv2+gdata/ob53+gdata/jk72 -l mem=24GB -l walltime=04:00:00 \
      -v FFDI_WEATHER=noon,OUTDIR=/g/data/jk72/$USER/refugia/ffdi_noon,PAIR_WITH=/g/data/jk72/$USER/refugia/ffdi \
      gadi/ffdi.pbs

Job 186130597: 1 hour 15 minutes (about 1.6 minutes a fire year), 15 SU, "Memory Used" 24.0 of
24 GB (file cache, as for BARRA-R2; 4 GB early in the run). Brought back `ffdi_025.nc` to
`data/ffdi_025_noon.nc`, `L10/` to `data/ffdi_L10_noon/`, `pair.csv` and `pair.nc` to
`data/ffdi_noon/`. Then

    python3 -I checks/ffdi_cems.py data/ffdi_025_noon.nc data/cems data/cems_check/ffdi_cems_noon_1980-2025
    python3 -I checks/ffdi_noon.py data/cems_check/ffdi_cems_1980-2025 data/cems_check/ffdi_cems_noon_1980-2025 \
      data/ffdi_noon/pair.csv data/ffdi_noon/ffdi_noon
    Rscript pilots/australia/ffdi_exposure.R data/ffdi_L10_noon data/ffdi_noon
    Rscript checks/ffdi_barra_r2.R data data/ffdi_noon noon

On the 119 CEMS cells at least half land, 16,802 days (`ffdi_noon_summary.csv`):

| | ours, daily extremes | ours, noon | CEMS |
|---|---|---|---|
| FFDI mean | 2.88 | 1.89 | 1.53 |
| December-February mean | 5.13 | 3.32 | 2.44 |
| 99th percentile | 15.3 | 9.97 | 7.16 |
| cell-days at 12 or more | 2.2% | 0.5% | 0.1% |
| daily r with CEMS, Tasmania means / per cell (median) | 0.82 / 0.72 | 0.85 / 0.75 | |
| fire-year means r with CEMS | 0.90 | 0.92 | |
| cumulative FFDI a fire year, Tasmania | 1,052 | 690 | 558 |
| its trend, % of the mean a decade | 5.3 | 5.0 | 1.2 |
| per-cell relative trend, median (10th-90th percentile) | 5.0 (3.6-7.1) | 4.6 (3.2-6.7) | 1.8 (-0.2-2.8) |
| cells rising | 100% | 100% | 86% |

Across cells the relative trends of the two runs of ours agree (r 0.99, Spearman 0.985; 0.995
in the west, 0.985 in the east), and both are unrelated to CEMS's (Spearman 0.03 daily
extremes, 0.07 noon; within the west and the east 0.09 and 0.08 for noon).

Per land pixel, 2,965 pixels (`pair.csv`, `ffdi_noon_weather.csv`): noon FFDI is 66% of the
daily-extremes FFDI (daily r 0.93, median of years); pixel-days at 12 or more fall to 26% and at
25 or more to 21%. Trends of the Tasmania fire-year means, a decade:

| | daily extremes | noon |
|---|---|---|
| temperature (deg C) | +0.24 | +0.23 |
| relative humidity (points) | -0.71 | -0.66 |
| wind (km/h) | +0.04 | -0.01 |
| drought factor | +0.041 (0.9%) | the same |
| FFDI | +0.153 (5.3%) | +0.094 (5.0%) |

In the FFDI formula (ln FFDI changes by -0.0345 per point of humidity, +0.0338 per deg C,
+0.0234 per km/h, 0.987 per unit of ln drought factor) the fall in humidity carries about three
times the weight of the rise in temperature, at either time of day; wind adds nothing.

Holdouts at level 10 (`ffdi_barra_noon_summary.csv`): 104 candidates with noon weather against
92; 69 of the 92 are candidates with both (60 with BARRA-R2; 52 with all three, 15 with only the
main run). Within-region percentiles agree more than with BARRA-R2: Spearman 0.978 for the
relative trend and 0.936 for worst-years mild days (BARRA-R2 0.871 and 0.848). Median relative
trend 4.6% against 4.9% a decade. The kunanyi test cell is a candidate with noon weather too
(632 against 1,031 a fire year; trend 5.3% against 5.0% a decade).

Reading: the time of day sets the level (noon FFDI a third lower, and most of the way to CEMS's)
but hardly the trend: 0.3 of the 4.1 points a decade between ours and CEMS (8%). Nor does it
move the cells: the holdouts and their ranks hold. The gap is therefore between the reanalyses:
ERA5's noon weather over Tasmania warms or dries less than BARRA-C2's (BARRA-R2, nested in ERA5
at 12 km, rises faster still: a median 5.6% a decade per level 10 cell against 4.9%). Which is
right is for the station record: the seasonal FFDI of Harris and Lucas, and the stations' own
humidity and temperature. A direct test
of the reanalyses is ERA5's 2 m temperature and humidity at 02:00 UTC over the box against
BARRA-C2's (not done). The station check is in "Stations", below.

## Stations (2026-12-06)

Harris and Lucas (2019, PLOS ONE, doi:10.1371/journal.pone.0222328), Mendeley Data
`xf5bv3hcvw` version 2 (CC BY 4.0): one NetCDF-3 file, `data/harris_lucas/harris_lucas_2019_ffdi.nc`
(795 kB, not in git). Per station and season (DJF, MAM, JJA, SON, DJF labelled by its January,
as the paper says), the 10th to 97th percentiles of daily FFDI and the season's top and bottom,
the number of observations, and the seasonal mean, variance and skew of its inputs, with rain
total and rain days. No station names; the coordinates match the paper's Table 1. Their FFDI uses
the daily maximum temperature and the relative humidity and wind at 15:00 local time, and the
Griffiths drought factor from KBDI on 9 am rain (Lucas 2010); FFDI90 is homogenised for changes
in wind measurement, the inputs are not. The file reproduces the paper's Table 4 FFDI90 trends,
1973-2017, at both Tasmanian stations to within 0.07 points a decade (autumn exactly).

Two of the 39 stations are in Tasmania: Hobart (-42.89, 147.33) and Launceston Airport (-41.54,
147.20). `gadi/ffdi_points.pbs` (job 186140490, 1.4 minutes, 0.09 SU) runs
`gadi/ffdi_points.py`: each run's daily values at the nearest land pixel (2.9 km from Hobart, 1.7
km from Launceston) and the mean of the land pixels in the 3 x 3 around it. A first try on a
login node read every file four times and was stopped before the CPU limit. Brought back
`stations/ffdi_points.csv` to `data/harris_lucas/`, then

    python3 -I checks/ffdi_stations.py data/harris_lucas/harris_lucas_2019_ffdi.nc \
      data/harris_lucas/ffdi_points.csv data/cems data/harris_lucas/ffdi_stations

Seasons SON 1979 to MAM 2017; "year" is the mean of the four seasons December to November, 1980
to 2016 (37 at Hobart, 35 at Launceston, which misses seasons in 1985 and 2008). The station
seasons align with ours at no offset: seasonal Tmax r 0.994 and 0.996 and rain r 0.975 and
0.976, against rain r 0.00 to 0.21 a year either way. CEMS is the nearest 0.25 degree cell (14
and 6 km away).

FFDI90, year (`ffdi_stations_summary.csv`):

| | Hobart | Launceston Airport |
|---|---|---|
| mean: station / ours / noon / CEMS | 7.8 / 7.5 / 4.7 / 3.6 | 8.2 / 9.3 / 5.9 / 3.6 |
| r with the station: ours / noon / BARRA-R2 / CEMS | 0.83 / 0.80 / 0.80 / 0.79 | 0.83 / 0.85 / 0.79 / 0.71 |
| trend, % of the mean a decade (2 sigma): station | +7.4 (4.9) | +1.2 (5.6) |
| ours | +7.7 (5.1) | +6.5 (4.7) |
| noon | +7.7 (5.0) | +6.2 (4.6) |
| BARRA-R2 | +8.2 (5.1) | +7.8 (5.0) |
| CEMS | +3.4 (3.0) | -0.9 (4.0) |
| paired difference from the station (2 sigma): ours | +0.3 (3.3) | **+5.3 (2.6)** |
| noon | +0.3 (3.6) | **+5.0 (2.4)** |
| BARRA-R2 | +0.8 (3.6) | **+6.6 (2.8)** |
| CEMS | **-4.0 (3.3)** | -2.2 (3.9) |

The paired difference is the trend of (source / its mean - station / its mean), so the weather
the two share cancels; bold where it exceeds its 2-sigma interval (which assumes independent
years). The 3 x 3 mean changes our year trend by at most 0.5 (seasons by up to 1.2). FFDI50 tells the same story with smaller
gaps: ours against the station +0.4 (2.4) and +1.9 (2.9), CEMS -4.1 (2.9) and -3.6 (3.7). By
season, Launceston's gap is in summer (+6.8 (3.4)) and autumn (+4.8 (3.6)).

Inputs, year means, trend a decade (2 sigma); station at 15:00, ours the daily extreme (noon
in brackets):

| | Hobart station | ours | Launceston station | ours |
|---|---|---|---|---|
| Tmax (deg C) | +0.23 (0.14) | +0.36 (+0.33) | +0.30 (0.15) | +0.30 (+0.26) |
| relative humidity (points) | -1.26 (0.52) | -1.58 (-1.57) | -0.74 (0.65) | -1.06 (-0.97) |
| wind (km/h) | +1.20 (0.35) | +0.16 (+0.11) | +0.93 (0.35) | +0.07 (-0.06) |
| drought factor | +0.06 (0.16) | -0.02 | -0.09 (0.15) | -0.05 |
| rain (mm a season) | +1.6 (8.3) | +3.7 | +7.6 (8.3) | +3.3 |

Ours minus station by nine-year block: at Launceston FFDI90 is 10.8% below the station in
1980-1988 and level with or above it from 1989 (the largest before/after split is at 1992), so
the gap is more a shift around 1990 than a steady drift; station wind also gains about 2 km/h on
BARRA's around 2007 (possibly an instrument change; FFDI90 is homogenised for such changes, the
wind statistics are not). At Hobart the FFDI90 difference moves about by block (-2, -1, +7 and -1%)
without a lasting shift.

Reading: the station record neither confirms nor rejects either reanalysis for Tasmania. At
Hobart it matches ours and CEMS's rise is significantly too small; at Launceston CEMS matches
and ours is significantly too large, mostly from a shift around 1990 that could be in the
station or in BARRA's early years. Averaged over the two, FFDI90 rises 4.3% of its mean a
decade at the stations, 7.1% in ours and 1.2% in CEMS: the truth here is probably between, and
ours on the high side. The drying behind our rise is real: station afternoon humidity falls 1.3
and 0.7 points a decade, against BARRA's 1.6 and 1.1, and Tmax rises 0.23 and 0.30 deg C,
against 0.36 and 0.30. The levels match ours (FFDI90 7.8 and 8.2 against 7.5 and 9.3), as they
should: the station method, Tmax with 15:00 humidity and wind, is close to our daily extremes.
Two stations, both in the east, cannot settle the island: more stations
with 3 pm humidity and wind would.

## Open decisions

- Decided 2026-12-05: the export carries a robust flag, `fire_weather_robust` (a candidate
  with both BARRA-C2 and BARRA-R2 weather, 60 cells), beside `fire_weather` (92) and
  `fire_weather_abs` (134).
- Decided 2026-11-29: the fire flag ranks the trend as a share of the climatology
  (`fire_candidate`, 92 cells), because the absolute ranking mostly counts mildness twice;
  the absolute flag stays as `fire_candidate_abs` (134), and both go in the export.
- Decided 2026-11-26: AGCD rain (and Tmax) for KBDI and the drought factor;
  run on Gadi (`gadi/ffdi_probe.sh`, `gadi/ffdi.pbs`, see `gadi/README.md`).
- Whether an hourly FFDI for the kunanyi test site alone (exact
  co-occurrence) belongs with the local work as the check on the daily
  index (proposed: yes).
