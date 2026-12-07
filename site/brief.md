---
title: "Climate refugia pilots: Australia and Antarctica (MVP brief)"
date: 2026-11-20, updated 2026-12-06
---

One pipeline now scores climate holdouts in both terrestrial Australia (Tasmania and the MacDonnell Ranges) and the Australian Antarctic Territory region (sea ice, Southern Ocean surface temperature and ice-free land). It works the same way in both: per-cell sums on S2 cells, trends and velocities computed from those sums, and one holdout rule scored within regions. Since the first brief (20 November) the same machinery also scores fire weather in Tasmania.

- **Australia:** Tmax has warmed by a median 0.12 to 0.25 deg C per decade since 1971, and 45% of cells have a trend at least twice its noise. About 9% of cells pass the thermal holdout rule, and water and green-cover persistence add separate flags.
- **Antarctica:** summer warming of ice-free land is small and mostly within year-to-year noise; only 15% of cells reach twice the noise. A quarter of cells pass the same rule, many of them because they are cooling.
- **Station check:** the ERA5 warming in Dronning Maud Land is not in the station records, and North Victoria Land warming is real but overstated. Both caveats are below.
- **Tasmania fire weather (new):** with BoM's BARRA weather, fire weather has risen in all 995 cells since 1980, by a median 4.9% of its mean a decade, but only 6% of cells have a trend at least twice its noise. 92 cells are fire-weather holdouts, and 60 of them hold with a second, coarser BARRA run. Copernicus's fire danger data (CEMS, on ERA5) agrees on the seasons and the bad years but shows a quarter to a third of the rise, and does not agree on which cells rise least. That gap is not the time of day CEMS takes the weather: BARRA's weather at noon still rises 5.0% a decade. It lies between the two weather sources, and the two long station records in Tasmania split: Hobart's rise matches ours, Launceston's is nearer CEMS's.

The pilots are exploratory and not a product: the rule's thresholds (lowest quarter) are a choice, and nothing has been field-validated. The results are written up in [Where the climate holdouts are](index.html).

## The shared approach

Every source is reduced to per-cell sufficient statistics on S2 cells, so any union of cells adds exactly and every number can be checked against a direct summary.

1. **Cells.** Australia uses S2 level 13 (about 1 km2) for satellite persistence and level 10 (about 80 km2) for gridded climate. Antarctica uses level 9 (about 300 km2) for ERA5, sea ice and SST, and level 13 for ice-free rock and the Ecosystem Inventory.
2. **Sums.** Each pixel goes to the cell holding its centre (finer grids are split for area weights). Per cell and year the pipeline stores counts, sums and sums of squares, and a gate checks the cell totals against the grid totals.
3. **Exposure.** Trend per decade, signal-to-noise (trend over residual noise) and climate velocity (trend over the local spatial gradient, km per decade) are all computed from the sums.
4. **Holdout rule.** Cells are scored within their regions (IBRA7 subregions in Australia, ACBR v2 on Antarctic land, sea ice sectors at sea). A cell is a holdout when its warming trend is in its region's lowest quarter, and it is either cooling or in the slowest quarter of warming velocity. Sea ice uses the same rule with least ice loss in place of least warming.
5. **Shared outputs.** Long tables `cells_metrics.parquet` and `cells_flags.parquet` with one vocabulary across domains, `rules.csv`, `bridge_summary.csv`, and Cloud Optimized GeoTIFFs for each pilot.

## Australia: Tasmania and the MacDonnell Ranges

The Australian pilot flags three kinds of holdout in nine IBRA regions: thermal (AGCD climate, 1971-2025), water (DEA Water Observations, 1987-2025) and green cover (DEA Fractional Cover, 1988-2025). No cell is flagged by all three.

| IBRA | L13 cells | thermal | water | green | water + thermal | green + thermal |
| --- | --- | --- | --- | --- | --- | --- |
| MAC (MacDonnell Ranges) | 37,693 | 4,480 | 252 | 8,759 | 22 | 446 |
| TWE (Tasmanian West) | 14,590 | 1,312 | 1,848 | (not used) | 250 | |
| TSE (Tasmanian South East) | 10,386 | 737 | 1,684 | (not used) | 80 | |
| TCH (Tasmanian Central Highlands) | 7,281 | 912 | 1,846 | (not used) | 64 | |
| TSR (Tasmanian Southern Ranges) | 7,194 | 582 | 1,511 | (not used) | 96 | |
| BEL (Ben Lomond) | 6,391 | 367 | 544 | (not used) | 46 | |
| TNS (Tasmanian Northern Slopes) | 6,032 | 260 | 1,439 | (not used) | 103 | |
| KIN (King) | 4,198 | 0 | 695 | (not used) | 0 | |
| TNM (Tasmanian Northern Midlands) | 3,981 | 81 | 1,183 | (not used) | 23 | |

- **Thermal:** median Tmax trends run from +0.12 (TNS) to +0.25 deg C per decade (MAC), and rainfall has fallen in most regions. 140 of 1,521 level 10 cells are thermal holdouts.
- **Water:** pixels on mapped artificial water (Overture reservoirs, ponds, near-rectangular dams) are removed first. In Tasmania persistent natural water is still found in about 15% of cells, so it discriminates poorly there; in the MacDonnell Ranges it picks out springs and gorge pools.
- **Green cover:** used only in the MacDonnell Ranges. In Tasmania growth is limited by light and temperature, so dry years are greener and the dry-year test means something else.

## Antarctica: sea ice, ocean and ice-free land

The Antarctic pilot covers everything south of 60S with three exposure layers and the same rule, then sets the land holdouts against the region's conservation layers.

| layer | source, period | cells (S2 level 9) | holdouts | cells with abs(snr) >= 2 |
| --- | --- | --- | --- | --- |
| Sea ice (ice days per year) | NSIDC CDR via trend.ice, 1979-2025 | 47,839 | 7,584 (16%) | 5% |
| Summer sea surface temperature | OISST v2.1, 1982-2025 | 44,862 | 11,004 (25%) | 2% |
| Summer 2 m air temperature, ice-free land | ERA5, DJF 1980-2026 | 3,346 | 803 (24%) | 15% |

- **Sea ice:** the Weddell, Indian and Bellingshausen-Amundsen sectors lose ice days in 70-83% of cells, while the Ross and W Pacific sectors are mixed. Cell sums reproduce the NSIDC Sea Ice Index extent (anomaly correlation 0.99).
- **Ice-free land:** the 803 level 9 holdouts hold 39,016 level 13 rock cells and are scored within the 16 ACBR v2 regions. Rock area per ACBR matches the official ACBR v2 areas within 5% in 15 regions (South Orkney Islands 0.66).
- **Protected areas:** candidate land holdouts touch an ASPA at half the rate of ice-free land overall (0.5% against 1.1% of cells). ASPAs sit on coastal sites, while the holdouts lean inland and to the slow-warming ranges.
- **Ecosystem Inventory (Toth et al. 2024):** the inventory maps 89,050 km2 of ice-free land against 72,201 km2 in rock outcrop v7.3. Holdouts carry much less of habitat 31 than ice-free land overall (0.6% against 3.7%). At 100 m, 4,275 level 13 holdout cells are at least 1 deg C cooler than their level 9 parent: micro-scale buffers inside macro-scale holdouts.
- **Class names:** habitat names are still missing; the value tables hold only class numbers.

## Tasmania: fire weather

Fire weather is scored on the same level 10 cells and IBRA regions as Tmax. The daily McArthur Forest Fire Danger Index (FFDI, Mark 5) is computed on the AGCD 5 km grid for 46 fire years (July to June, 1980-2025). The weather comes from BARRA-C2, BoM's 4 km reanalysis: daily maximum temperature and wind, and the minimum of hourly humidity. The drought factor comes from AGCD rain and Tmax. The run takes about 1.5 hours on NCI Gadi, and the results are summed to cells as for every other layer.

- **Exposure:** the trend in cumulative FFDI (daily FFDI summed over the fire year), as a share of the cell's own mean, and its velocity.
- **Persistence:** the share of mild days (FFDI below 12) in the region's five worst fire years.
- **Holdout rule:** a cell is a fire-weather holdout when its relative trend or its velocity is in its region's lowest quarter, and its worst-years share of mild days is in the top quarter.

| IBRA | cells | cumulative FFDI a year | trend, % of mean a decade | cells with snr >= 2 | holdouts | holdouts with BARRA-R2 too |
| --- | --- | --- | --- | --- | --- | --- |
| TWE (Tasmanian West) | 241 | 677 | 4.8 | 9 | 26 | 11 |
| TSE (Tasmanian South East) | 175 | 1,522 | 6.8 | 30 | 8 | 7 |
| TSR (Tasmanian Southern Ranges) | 121 | 879 | 5.3 | 22 | 3 | 2 |
| TCH (Tasmanian Central Highlands) | 114 | 644 | 4.6 | 0 | 8 | 6 |
| BEL (Ben Lomond) | 99 | 1,161 | 4.3 | 2 | 19 | 15 |
| TNS (Tasmanian Northern Slopes) | 96 | 994 | 4.4 | 0 | 7 | 5 |
| KIN (King) | 83 | 957 | 5.0 | 0 | 10 | 6 |
| TNM (Tasmanian Northern Midlands) | 66 | 1,812 | 4.1 | 0 | 11 | 8 |
| all | 995 | | 4.9 | 63 | 92 | 60 |

Values are region medians per land pixel; cumulative FFDI is the mean over 1980-2025.

- **Rising everywhere, emerging in few places:** every cell's fire weather has risen. The rise is largest in the south-east (TSE, a median +98 a decade, 6.8% of its mean). The trend clears twice its year-to-year noise in only 63 cells, along the south and south-east coasts.
- **Worst years:** 2007, 2008, 2016 and 2019 are among the five worst fire years in most regions.
- **Holdouts:** 92 cells, 61 by trend and 31 by velocity only. Within a region the mild-days measure follows the mean, so the rule picks a region's milder cells whose fire weather is rising least. Ranking the absolute trend instead gives 134, but counts mildness twice; the relative ranking is the lead.
- **The kunanyi test site** sits in a holdout cell with BARRA-C2, with BARRA-R2, and with BARRA-C2's weather at noon.
- **Shared outputs:** fire weather is its own domain in the shared tables, with three flags: the lead, the absolute-trend variant and the robust set below.

![Fire weather in Tasmania, 1980-2025: trend in cumulative FFDI relative to each cell's mean, share of mild days in the worst fire years, and the holdouts](figures/fig_ffdi_tasmania.png)

**Checks**

- **BARRA-R2 instead of BARRA-C2.** BoM's 12 km reanalysis, with the same drought factor and land pixels, gives daily FFDI that correlates 0.956 with the 4 km run and is about 4% higher, mostly from stronger maximum wind. Cell means correlate 0.966, every trend still rises (5.6% against 4.9% a decade), and within-region rankings agree (0.87 for the trend, 0.85 for the worst-years mild days). Only 60 of the 92 holdouts hold, though (125 with BARRA-R2). The rule needs a cell in two quarter-tails at once, so moderate disagreement in each compounds. The 60 form the robust set.
- **Copernicus CEMS (GEFF on ERA5, 31 km), 1980-2025.** This is an independent implementation on independent weather. It agrees on timing: the seasonal cycle (r 0.99), year-to-year variation (r 0.90) and daily Tasmania means (r 0.82). It also agrees on where fire weather is highest (r 0.82 across cells) and on the drying trend (KBDI +5.0% a decade against our +5.2%). Its FFDI is about half ours, by design: it takes the weather at local noon rather than the day's extremes, and sets FFDI to 0 on any day with more than 1.5 mm of rain (31% of days). But its FFDI rises much less (1.2% of the mean a decade for Tasmania, against our 5.3%), and the cells it ranks as rising least within a region are unrelated to ours. CEMS cannot say which trend is right; the station record can.
- **BARRA-C2 weather at noon, as CEMS takes it.** Temperature, humidity and wind at 12:00 AEST in place of the day's extremes, with the same drought factor. FFDI is a third lower (most of the way to CEMS's level), but it rises nearly as fast: 5.0% of the mean a decade against 5.3%, while CEMS rises 1.2%. Cell trends rank as ours do (Spearman 0.985) and still unlike CEMS's (0.07), and 69 of the 92 holdouts hold (52 also hold with BARRA-R2). Most of the rise is falling humidity, at noon as in the daily minimum. So the time of day explains under a tenth of the gap with CEMS; the rest lies between ERA5 and BARRA.
- **Weather stations, 1980-2016** ([Harris and Lucas 2019](https://doi.org/10.1371/journal.pone.0222328); [data](https://doi.org/10.17632/xf5bv3hcvw.2), CC BY 4.0). Two of their 39 long records are in Tasmania: Hobart and Launceston Airport. Their FFDI (the 90th percentile of each season, from maximum temperature and 3 pm humidity and wind) matches ours in level and correlates 0.83 with ours year to year. The trends split. At Hobart the station rises 7.4% of its mean a decade, ours 7.7% and CEMS 3.4%: ours agrees and CEMS is significantly low. At Launceston the station rises 1.2%, ours 6.5% and CEMS -0.9%: ours is significantly high, mostly from a shift around 1990, and CEMS agrees. Averaged over the two, the stations rise 4.3% a decade, between ours (7.1%) and CEMS (1.2%). Station afternoon humidity falls too (1.3 and 0.7 points a decade, against BARRA's 1.6 and 1.1), so the drying behind our rise is real, if a little strong in BARRA.

![BARRA-R2 against BARRA-C2: difference in mean cumulative FFDI, difference in relative trend, and holdouts with each source](figures/fig_ffdi_tasmania_barra_r2.png)

**Caveats**

- **The size of the rise depends on the weather source.** Both BARRA runs give about 5% a decade, and so does BARRA's weather at noon; CEMS on ERA5 gives a quarter to a third of that and ranks cells differently. The gap is between the reanalyses, not the time of day. The two long station records sit between them (Hobart agrees with BARRA, Launceston with CEMS), so BARRA's rise may be on the high side. The holdouts rest on BARRA.
- **A daily index.** Daily maximum temperature and wind and daily minimum humidity do not all occur at the same hour.
- **Regional scale.** Level 10 cells hold one to four AGCD pixels: regional fire weather, not a slope or a gully.
- **Weather only.** FFDI is a fire-weather index, not a Fire Danger Rating (AFDRS), and says nothing about fuel or fire behaviour.

Details: [notes/fire_weather.md](https://github.com/mdsumner/refugia/blob/main/notes/fire_weather.md).

## The bridge: one rule, two domains

The same thermal holdout rule picks out about a tenth of Australian cells and a quarter of Antarctic land cells. The difference reflects the signal, not the method: Australian Tmax is warming clearly almost everywhere, while Antarctic summer trends sit close to zero, so many Antarctic cells pass because they are cooling.

| domain | cells | holdouts | share | median trend per decade | cells with abs(snr) >= 2 |
| --- | --- | --- | --- | --- | --- |
| Australia, Tmax (S2 level 10) | 1,521 | 140 | 9% | +0.18 deg C | 45% |
| Antarctic ice-free land, summer 2 m T (level 9) | 3,346 | 803 | 24% | +0.06 deg C | 15% |
| Antarctic ocean, summer SST (level 9) | 44,862 | 11,004 | 25% | +0.015 deg C | 2% |
| Antarctic sea ice, ice days (level 9) | 47,839 | 7,584 | 16% | -1.4 days | 5% |
| Tasmania, fire weather: cumulative FFDI (level 10) | 995 | 92 | 9% | +44 (4.9% of the mean) | 6% |

Fire weather uses the same exposure test with a persistence test added (mild days in the worst years), and ranks the trend relative to each cell's mean.

The figure below shows the trends on one colour scale with the holdouts outlined (top), and the rule as each cell's trend percentile against its velocity percentile within its region (bottom). Two details differ by domain:

- Australia ranks the size of the trend, and it has no cooling cells.
- In Antarctica, cooling cells in the lowest quarter pass on trend alone. They form the strip below the axis.

![Holdout rule in Australia and Antarctica: trend maps with holdouts outlined, and trend percentile against velocity percentile](figures/bridge_exhibit.png)

Script: `pilots/bridge_map.R`.

## Data as cloud-native stores (prototype)

Copernicus Marine publishes its ocean data as Zarr stores that GDAL and xarray open by URL, with no files to download. We tried the same for the data here. A virtual [Icechunk](https://icechunk.io) store over one fire year of BARRA-R2 is public on Pawsey's Acacia: `https://projects.pawsey.org.au/refugia/icechunk/BARRA-R2.icechunk`. It holds 1.6 MB of references, and the values stay in BoM's files on BoM's public bucket.

- **It works:** values are identical to the NetCDF files, and the Tasmania box reads about ten times faster. GDAL 3.14 and Icechunk 2.4 both open it.
- **No single time cube yet:** BoM's monthly files have uneven chunks at month ends, so months cannot be joined into one array without variable-length chunk support in Zarr.
- **Tiny daily chunks:** the daily files are chunked 4 x 8 cells, about 22,000 chunks a file. A rechunked copy, as Copernicus Marine publishes, is what scales.
- **Tool issues:** GDAL's Icechunk driver rejects stores written with VirtualiZarr's defaults (a timestamp check), and Icechunk 2.1 cannot open a bucket that is not listable. Both are recorded for upstream.

Our own outputs fit the same pattern: the daily FFDI, the CEMS subset and the per-run results as versioned stores. Details: [notes/icechunk.md](https://github.com/mdsumner/refugia/blob/main/notes/icechunk.md).

## Checks and caveats

The sums pass every gate set so far. The main limits are the Antarctic temperature source and the coarse scale of the climate layers.

**Checks that passed**

- **Cell sums against direct summaries.** ERA5 (to 2e-13 deg C), sea ice, SST and Australian WOfS tiles all match.
- **WOfS subregion gate.** For King (KIN01, 39 years, 1.7 billion clear observations), the pipeline's cell sums equal a direct read of the DEA rasters exactly.
- **Sea ice.** Cell sums reproduce the NSIDC Sea Ice Index extent (anomaly correlation 0.99, mean ratio 1.03).
- **ACBR areas.** Rock area per ACBR matches the official ACBR v2 areas within 5% in 15 of 16 regions.

**Caveats**

- **ERA5 in Dronning Maud Land.** Its summer warming (+0.32 deg C per decade) is not in the stations. Neumayer (43 summers) and Novolazarevskaya (39) are flat, and ERA5 minus station steps up by 1.4 to 1.9 deg C after 2000. Holdouts there are ranked within the region, but the trend values should not be quoted.
- **ERA5 in North Victoria Land.** Its warming (+0.52) is likely real but overstated: three of four stations warm, by about 0.5 deg C per decade less than ERA5 over the same summers. Records only start after 2000.
- **Elsewhere in Antarctica,** from Syowa round to Dumont d'Urville and on the Peninsula, ERA5 follows the stations well (r 0.7 to 0.94, trends within 0.15 deg C per decade).
- **Scale.** ERA5 at 0.25 deg and AGCD at 5 km describe the regional climate around a site, not the rock or valley floor. These are macro-scale holdouts; the 100 m inventory temperatures show a median spread of 0.35 deg C inside a level 9 cell.
- **Coastal water counts.** Coastal WOfS cells include sea, so cell wet fractions there are inflated (2.65 times the wet count of the King polygon). The water flags use land pixels only and are not affected.
- **Artificial water.** It is removed by mapped features plus a short hand-checked list. One MacDonnell cluster (131.98E, 23.78S, 3 cells) is unverified and flagged for review.
- **The rule is a choice.** Lowest quarter within region means every region has holdouts by construction; a region-free threshold would give a different map.
- **Not validated.** No holdout has been compared with biological records.

## Next steps

1. **A second Antarctic temperature source.** Use station-adjusted or reanalysis-independent records to replace or correct ERA5 in Dronning Maud Land: READER, the AWS archive, or a second reanalysis such as MERRA-2 or JRA-3Q.
2. **Micro-scale buffers.** Use the 100 m Ecosystem Inventory temperature and degree days, and REMA terrain, to rank cells inside the macro-scale holdouts.
3. **Habitat names.** Add the Ecosystem Inventory class names when the lookup table is found, so the habitat make-up of holdouts can be read.
4. **More Australian regions.** Extend beyond the two pilot areas, and add a hand-checked water exclusion step for each new region.
5. **Fire weather.** Settle the size of the rise. FFDI from BARRA at noon ruled out the time of day, and the two Harris and Lucas stations split between BARRA and ERA5 (both done 2026-12-06). Next: more Tasmanian stations, if their 3 pm humidity and wind can be had, and ERA5's and BARRA's noon temperature and humidity trends compared over Tasmania. Then run the same code on projections (BARPA-R and CCAM, SSP1-2.6 and SSP3-7.0).
6. **Data stores.** Build the full BARRA store, and publish the fire-weather outputs as versioned stores.
7. **Embeddings, after the MVP.** AlphaEarth annual embeddings (on source.coop, covering Antarctic land) could test whether holdouts differ in surface character from the cells around them. They describe the surface, not the climate, so they add a check rather than a new exposure layer.
