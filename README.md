# refugia

A framework for identifying climate refugia within Australia and within
Antarctica, with one pilot for each, checked against the biodiversity
literature and protection goals.

A climate refugium is a place where change is buffered relative to its
surroundings, so the conditions a biota depends on persist longer than they
do nearby. The definition is the same on land, at sea and in Antarctica;
only the variable and the spatial grain change. This repo therefore uses one
scoring scheme on a shared S2 cell grid, fed by domain-specific inputs, and
always reports a cell against a reference region.

Pilot results: <https://mdsumner.github.io/refugia/> (built from [`site/`](site/)).

Framework notes: [`notes/framework.md`](notes/framework.md).
First data sources: [`notes/data_sources.md`](notes/data_sources.md).

Built on:

- the [trend family](https://australianantarcticdivision.github.io/trend/)
  (trend.sst, trend.sla, trend.chl, trend.ice): daily records stored as
  mergeable sufficient statistics on S2 cells
- [imos-sor](https://github.com/mdsumner/imos-sor): region sets (EEZ, AMPs,
  IMCRA) and coverage tables, Australia + AAT frame
- [raad.virtualize](https://github.com/mdsumner/raad.virtualize): byte
  reference stores for archival netCDF/HDF5 sources
- [controlledburn](https://www.hypertidy.org/posts/2026-08-19_antarctica-icefree-rasterizing/):
  sparse polygon rasterization, used for the Antarctic ice-free layer

## Metrics

Per cell, each computable from mergeable sums so that any union of cells or
years aggregates exactly:

| metric | measures | refugium signal |
|---|---|---|
| trend | rate of change per decade | low relative to reference region |
| signal-to-noise | trend over interannual sd (time-of-emergence proxy) | low |
| velocity | trend over local spatial gradient (km per decade) | low |
| persistence | fraction of observations in the habitat state, and stability in extreme years | high |

Scores are percentiles within a reference region (IBRA, IMCRA, ACBR, CCAMLR
area). Metrics stay separate so the literature check can say which kind of
refugium each candidate is.

## Spatial units

| use | S2 level | approx. cell |
|---|---|---|
| Australian land, DEA inputs | 13 | ~1 km |
| Australian land, AGCD climate (0.05 deg) | 10 | ~8 km |
| Australian land, fire weather (BARRA-C2 regridded to the AGCD grid) | 10 | ~8 km |
| Antarctic sea ice (NSIDC 25 km) | 9 | ~16 km |
| Antarctic ice-free land | 13 or finer | ~1 km |
| cross-check with trend.* | 5 | ~290 km |

Cell sizes are approximate and will be confirmed from the registry.

## Layout

| path | what |
|---|---|
| `R/` | registry, pixel-to-cell mapping, metrics and scores on sums |
| `sources/` | one script per input (wofs, fc, agcd, trend_ice, icefree, era5) |
| `regions/` | IBRA, CAPAD, ACBR, ASPA, CCAMLR boundaries and coverage tables |
| `pilots/australia/` | DEA terrestrial pilot |
| `pilots/antarctica/` | sea ice, ocean and ice-free land pilot |
| `checks/` | literature and protected-area comparison tables |
| `notes/` | framework, data source notes, decisions |
| `tests/` | gates and unit checks |

Large or regenerable outputs go to `data/` (gitignored) or object storage.

## Task map

### Australia (DEA terrestrial first)

Results and caveats: [`pilots/australia/README.md`](pilots/australia/README.md);
map: `refugia_candidates_map.png` from `pilots/australia/candidate_map.R`.

- [x] choose test regions: Tasmania (thermal/topographic) and the MacDonnell Ranges IBRA region (arid, hydrological)
- [x] IBRA 7 region polygons for the 9 Tasmanian regions and MAC (`regions/ibra7/`)
- [x] pixel-to-cell mapping for the DEA tile grid at level 13 (cells are taken from the mappings; no separate registry)
- [x] WOfS per-cell, per-year sums and per-pixel persistent-water counts, 1987-2025, IBRA land mask
- [x] Fractional Cover green persistence against each pilot's five driest years (AGCD)
- [x] AGCD v1-0-4 Tmax, Tmin and precipitation trend, signal-to-noise and velocity at level 10, 1971-2025 (run on Gadi, `gadi/`)
- [x] artificial-water mask from Overture Maps (OSM) polygons; stricter water flag
- [x] score within IBRA; joined candidate table per level 13 cell (rds/csv) and small-multiple map
- [x] candidate layer as COG and cell table as parquet (see shared outputs below)
- [ ] gate: one IBRA subregion's cell-sum wet fraction equals a direct WOfS summary
- [ ] hand-checked exclusions for unmapped artificial water near Alice Springs
- [ ] Tasmanian replacement for the green flag (dry years are greener there)

### Fire weather (Tasmania first)

Design, inputs and the access probe: [`notes/fire_weather.md`](notes/fire_weather.md).
Daily McArthur FFDI from xclim (as the Australian Climate Service), per cell and fire year
(July to June); first use is local, a test site on kunanyi/Mount Wellington.

- [x] decide the domain, index, grid, sums and metrics (2026-11-26)
- [x] probe BARRA-C2 on public S3: layout, chunking, packing, Tasmania read times (`sources/barra2_probe.py`)
- [x] rain for KBDI: AGCD v1-0-4 (precip and Tmax, spin-up from 1970); run on Gadi
- [x] scripts: `gadi/ffdi_probe.sh`, `gadi/ffdi_daily.py`, `gadi/ffdi_sums.R`, `gadi/ffdi.pbs`; one fire year (2025) tested end to end from public copies (see `notes/fire_weather.md`)
- [x] daily FFDI per pixel (BARRA-C2 Tmax, max wind, min RH from hourly; bilinear to AGCD r005), fire years 1980-2025, on Gadi (2026-11-27; kept on Gadi, `/g/data/jk72/<user>/refugia/ffdi/daily/`)
- [x] per-cell, per-fire-year sums at level 10: ndays, sum, sumsq, spring sum, days >= 12, 25, 50, mild days (46 rds, 1,092 cells each; `data/ffdi_L10/`, not in git)
- [ ] gate: cell-sum cumulative FFDI equals a direct per-pixel computation (passed on the local 2025 test; repeat on the Gadi daily files)
- [x] checks: KBDI and drought factor against CEMS `cems-fire-historical-v1`; seasonal FFDI against Harris and Lucas stations; BARRA-R2 against BARRA-C2 (BARRA-R2 done 2026-12-03: climatology r 0.966 across cells, about 4% higher, trends about 17% larger, 60 of the 92 candidates kept; CEMS done 2026-12-06: same timing, fire-year means r 0.90; FFDI about half, by design; its rise 1.2% of the mean a decade against our 5.3%, and the cell trend ranks unrelated; noon weather done 2026-12-06: BARRA-C2 at 12:00 AEST rises 5.0% a decade, so the gap with CEMS is the reanalysis, not the time of day; 69 of the 92 candidates kept; Harris and Lucas done 2026-12-06: station FFDI90 rises 7.4% a decade at Hobart (ours 7.7%, CEMS 3.4%) and 1.2% at Launceston (ours 6.5%, CEMS -0.9%))
- [x] trend, signal-to-noise, velocity and persistence (overall and in the five worst fire years), scored within IBRA (`pilots/australia/ffdi_exposure.R`, map `pilots/australia/ffdi_map.R`; 2026-11-29, 92 candidates of 995 cells with the trend ranked relative to climatology, the lead flag; 134 with the absolute trend, 91 shared; coastal cells by nearest region)
- [x] fire-weather candidates into the shared schema (`pilots/export_cells.R`, `R/ffdi_export.R`; 2026-12-05): domain `australia_fire_weather`, kinds `fire_weather` (92), `fire_weather_abs` (134) and `fire_weather_robust` (60, a candidate with both BARRA-C2 and BARRA-R2 weather); needs `ffdi_exposure_L10.rds` and `ffdi_r2/ffdi_exposure_L10.rds` in the project folder; tested end to end with stand-ins for the other pilots
- [ ] data as Icechunk stores (prototype 2026-12-05, `sources/barra_icechunk.py`, `notes/icechunk.md`): virtual BARRA-R2 on BoM's public bucket, one fire year, values identical and about ten times faster for the Tasmania box; public on Acacia (`https://projects.pawsey.org.au/refugia/icechunk/BARRA-R2.icechunk`); the full build to come
- [ ] projections: `kj66` AUST-05i BARPA-R and CCAM, SSP1-2.6 and SSP3-7.0, same code; `toe` added to the metric vocabulary

### National (Australia)

Plan and run notes: [`notes/national.md`](notes/national.md). Order: thermal, fire weather, DEA
water and green cover, projections.

- [x] all 89 IBRA 7 regions, simplified to about 100 m (`regions/ibra7/ibra7_regions_national.geojson`, `regions/fetch_ibra7.py --all`)
- [ ] thermal: AGCD sums over the whole grid on Gadi (`REGIONS=australia` in `gadi/agcd_sums.pbs`), exposure with the national IBRA layer (sea cells dropped before the velocity)
- [ ] gate: national sums equal the pilot sums for cells inside the pilot boxes (`checks/agcd_national_regression.R`)
- [ ] check: AGCD tmax trends against ACORN-SAT v2.7.0 stations (`sources/acorn_sat.py`, `checks/agcd_acorn.R`; station annual means done 2026-12-08); station density beside the trends
- [ ] fire weather in blocks, daily minimum humidity once, monthly sums, forest mask
- [ ] DEA water and green cover: decide where it runs

### Antarctica

- [x] sea ice: daycount, duration, advance and retreat trend, signal-to-noise, velocity and persistence from trend.ice at level 9, scored within the five trend.ice sectors (CCAMLR area carried per cell); see `pilots/antarctica/README.md`
- [x] gate: Southern Ocean mean duration trend from cell sums matches a direct per-pixel computation from the trend.ice COGs
- [x] external check: integrated ice days from the cell sums against NSIDC Sea Ice Index v4 daily extent (anomaly r = 0.99); daycount adjusted for CDR missing days (1984-1986)
- [x] ocean: summer (Jan-Mar) open-water SST trend, signal-to-noise and velocity south of 60S at level 9 from OISST v2.1 pixels (trend.sst sums are level 5 only); gate passes; see `pilots/antarctica/README.md`
- [x] land: ice-free fraction per level 13 cell from the rock outcrop v7.3 polygons (exact spherical intersection, no raster)
- [x] land: exposure from ERA5 summer 2 m temperature (DJF 1980-2026, NSF NCAR copy on AWS) at level 9, scored within sectors; level 13 ice-free cells take their parent's values
- [x] land: scored within ACBR v2 (Terauds 2016, 16 regions); `pilots/antarctica/acbr_score.R`
- [x] check: candidate overlap with ASPAs (2024 layer), `checks/aspa_overlap.R`
- [ ] land: compare with the AADC ice-free layer (Toth and Terauds 2023) and the controlledburn burn
- [ ] confirm best current ice-free source with colleagues (see `notes/data_sources.md`)

### Shared outputs (both domains)

- [x] one long cell schema for every pilot (`R/schema.R`, `pilots/export_cells.R`): `cells_metrics` (domain, source, period, level, cell, lon, lat, region_set, region, variable, metric, value, units) and `cells_flags` (candidate kind per cell), as parquet (`sources/cells_parquet.py`); the candidate rule per domain in `rules.csv`; `bridge_summary.csv` gives cells, candidates and the share of cells with abs(snr) >= 2 per domain
- [x] figures: `pilots/bridge_map.R` (one exhibit, both domains) and `pilots/results_figures.R` (one framed figure each: Australian thermal holdouts with IBRA regions, Antarctic land trend and holdouts with ACBR labels, the rule in both domains, ERA5 against six stations)
- [x] candidate layers as COGs (`pilots/export_cogs.R`): Tasmania and MacDonnell at 250 m in EPSG:3577, Antarctica at 5 km in EPSG:3031 (flags and trends)

Same rule, different variable (`bridge_summary.csv`, 2026-11-20). Exposure
candidates are the favourable quarter of trend and velocity within a
region; snr is that of the main exposure variable:

| domain | kind | level | cells | candidates | median trend per decade | share abs(snr) >= 2 |
|---|---|---|---|---|---|---|
| Australia land | thermal (Tmax) | 10 | 1,521 | 140 | +0.18 deg C | 0.45 |
| Antarctic sea ice | holdout (ice days) | 9 | 47,839 | 7,584 | -1.4 days | 0.05 |
| Southern Ocean | holdout (summer SST) | 9 | 44,862 | 11,004 | +0.015 deg C | 0.02 |
| Antarctic ice-free land | holdout (summer 2 m T, within ACBR v2) | 9 | 3,346 | 803 | +0.06 deg C | 0.15 |

The Australian warming signal has emerged from interannual noise in about
half the cells; in the Antarctic domains it has in 2 to 15%, so there the
candidates are rankings within the noise rather than detected holdouts.

### Checks

- [ ] candidate overlap with CAPAD and CCAMLR MPAs (ASPAs done, see `checks/README.md`)
- [ ] agreement with published refugia studies (references to verify)
