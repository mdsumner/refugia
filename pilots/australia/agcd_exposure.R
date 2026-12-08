## Climate exposure per S2 level 10 cell from AGCD (1971-2025).
##
## Rscript pilots/australia/agcd_exposure.R <agcd_dir> <outdir> [ibra]
##
## [ibra] IBRA regions layer (default regions/ibra7/ibra7_regions_pilot.geojson). With the pilot
## layer a cell goes to the region under its centre and FUR (which reaches Wilsons Promontory) is
## dropped, as in the pilot results. With any other layer, such as the national
## regions/ibra7/ibra7_regions_national.geojson over the sums of REGIONS=australia
## (notes/national.md), every region is kept and a coastal cell centred over water takes the
## nearest region within 5 km, as the fire-weather scoring does; sea cells are dropped before the
## velocity, so a coastal cell's gradient comes from land cells only.
##
## Per cell and variable: climatology, trend per decade, signal-to-noise, and
## for temperature the climate velocity (trend over local spatial gradient of
## the climatology, km per decade). Each metric is scored as a percentile
## within the cell's IBRA region (by cell centre). A candidate thermal refugium
## is in the lowest quarter of its region for both the tmax trend and the tmax
## velocity.

if (requireNamespace("pkgload", quietly = TRUE)) pkgload::load_all(quiet = TRUE) else
  invisible(lapply(list.files("R", full.names = TRUE), source))
a <- commandArgs(TRUE)
indir <- if (length(a) > 0) a[1] else "data/agcd_L10"
outdir <- if (length(a) > 1) a[2] else "data"
ibra7 <- if (length(a) > 2) a[3] else "regions/ibra7/ibra7_regions_pilot.geojson"
pilot <- grepl("_pilot[.]geojson$", ibra7)
years <- 1971:2025
ibra_v <- terra::vect(ibra7)

## IBRA region per cell. Nationally AGCD has values over the sea too (every pixel of the grid,
## checked 2026-12-08), so most cells are open sea: only those within two edge steps (about
## 17 km) of a cell centred on land are offered the nearest region, which keeps the distance
## search to the coast. An islet with no cell centred on land near it is lost either way.
assign_ibra <- function(cells, nearest_km) {
  out <- cells_in_polygons(cells, ibra_v, "REG_CODE_7")
  if (nearest_km <= 0) return(out)
  land <- cells[!is.na(out)]
  cc <- s2::as_s2_cell(cells)
  near <- rep(FALSE, length(cells))
  for (e in 0:3) {
    nb <- s2::s2_cell_edge_neighbour(cc, e)
    near <- near | as.character(nb) %in% land
    for (f in 0:3) near <- near | as.character(s2::s2_cell_edge_neighbour(nb, f)) %in% land
  }
  i <- which(is.na(out) & near)
  if (!length(i)) return(out)
  ## in 10 degree boxes, each against the regions cropped to its cells plus a margin wider than
  ## nearest_km (0.3 deg is 16 km of longitude at 44 S), so the distance search stays small and
  ## the projection in cells_in_polygons() is centred near the cells
  ctr <- s2::s2_cell_center(cc[i])
  lon <- s2::s2_x(ctr); lat <- s2::s2_y(ctr)
  box <- paste(floor(lon / 10), floor(lat / 10))
  for (b in unique(box)) {
    k <- which(box == b)
    vs <- terra::crop(ibra_v, terra::ext(min(lon[k]) - 0.3, max(lon[k]) + 0.3,
                                         min(lat[k]) - 0.3, max(lat[k]) + 0.3))
    if (nrow(vs) == 0) next
    out[i[k]] <- cells_in_polygons(cells[i[k]], vs, "REG_CODE_7", nearest_km = nearest_km)
  }
  out
}

out <- NULL
cell_ibra <- NULL
for (v in c("tmax", "tmin", "precip")) {
  d <- readRDS(file.path(indir, sprintf("agcd_%s_L10_all.rds", v)))
  for (rg in unique(d$region)) {
    dd <- d[d$region == rg, ]
    tr <- cell_trends(agcd_annual(dd, total = v == "precip"), years)
    if (!pilot) {
      ## the gradient for velocity from land cells only, not AGCD's values over the sea
      new <- setdiff(tr$cell, cell_ibra$cell)
      if (length(new)) cell_ibra <- rbind(cell_ibra, data.frame(cell = new, ibra = assign_ibra(new, 5)))
      sea <- is.na(cell_ibra$ibra[match(tr$cell, cell_ibra$cell)])
      tr <- tr[!sea, ]
    }
    tr$velocity_km_decade <- if (v == "precip") NA_real_ else
      tr$slope_decade / cell_gradient(tr$cell, tr$clim)
    tr$var <- v; tr$region <- rg
    out <- rbind(out, tr)
  }
}
w <- reshape(out[c("cell", "region", "var", "clim", "slope_decade", "snr", "velocity_km_decade")],
             idvar = c("cell", "region"), timevar = "var", direction = "wide", sep = "_")
ctr <- s2::s2_cell_center(s2::as_s2_cell(w$cell)); w$lon <- s2::s2_x(ctr); w$lat <- s2::s2_y(ctr)
w$ibra <- if (pilot) cells_in_polygons(w$cell, ibra_v, "REG_CODE_7") else
  cell_ibra$ibra[match(w$cell, cell_ibra$cell)]
cat(sum(is.na(w$ibra)), "of", nrow(w), "cells outside every IBRA region, dropped\n")
w <- w[!is.na(w$ibra) & (!pilot | w$ibra != "FUR"), ]
## precip relative trend, % of climatology per decade
w$precip_rel_decade <- 100 * w$slope_decade_precip / w$clim_precip
for (m in c("slope_decade_tmax", "velocity_km_decade_tmax", "slope_decade_tmin", "velocity_km_decade_tmin"))
  w[[paste0(m, "_pct")]] <- group_percentile(abs(w[[m]]), w$ibra)
w$thermal_candidate <- w$slope_decade_tmax_pct <= 0.25 & w$velocity_km_decade_tmax_pct <= 0.25
saveRDS(w, file.path(outdir, "agcd_exposure_L10.rds"))
write.csv(w, file.path(outdir, "agcd_exposure_L10.csv"), row.names = FALSE)
q <- function(x) sprintf("%.2f [%.2f, %.2f]", stats::median(x, na.rm = TRUE), stats::quantile(x, 0.1, na.rm = TRUE), stats::quantile(x, 0.9, na.rm = TRUE))
summ <- do.call(rbind, lapply(split(w, w$ibra), function(d) data.frame(
  ibra = d$ibra[1], cells = nrow(d),
  tmax_trend = q(d$slope_decade_tmax), tmin_trend = q(d$slope_decade_tmin),
  tmax_velocity = q(d$velocity_km_decade_tmax), precip_rel = q(d$precip_rel_decade),
  thermal_candidates = sum(d$thermal_candidate, na.rm = TRUE))))
print(summ, row.names = FALSE)
write.csv(summ, file.path(outdir, "agcd_exposure_summary.csv"), row.names = FALSE)
