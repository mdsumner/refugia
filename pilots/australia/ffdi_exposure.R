## Fire-weather exposure per S2 level 10 cell from daily McArthur FFDI, fire years 1980-2025.
##
## Rscript pilots/australia/ffdi_exposure.R [indir] [outdir]
##
## <indir> (default data/ffdi_L10) holds ffdi_tasmania_fy<YYYY>_L10.rds from gadi/ffdi_sums.R.
## Values are per land pixel, so cells with different numbers of pixels compare. A fire year
## runs July to June and is labelled by the June. Per cell:
##
##   clim_cffdi, clim_spring, clim_d12, clim_d25  mean per fire year of cumulative FFDI (the sum
##       of daily FFDI over the fire year), spring (September to November) cumulative FFDI, and
##       days at or above 12 (the old High) and 25 (Very High)
##   slope_decade_*, snr_*  OLS trend per decade of those, and signal-to-noise: total change over
##       the record divided by the residual sd of the annual values (R/exposure.R)
##   velocity_km_decade_cffdi  cumulative FFDI trend over the local spatial gradient of its
##       climatology: how fast, in km per decade, the cell's fire weather is moving across the
##       landscape (signed: negative where fire weather is easing)
##   persistence_all  share of pixel-days below 12 (mild), all fire years
##   persistence_worst  the same in the five worst fire years of the cell's IBRA region (highest
##       region-mean cumulative FFDI)
##
## Each is scored as a percentile within the cell's IBRA region: by cell centre, or for a coastal
## cell centred over water the nearest region within 5 km (all are within 4 km); FUR is dropped,
## as in agcd_exposure.R. A fire-weather candidate is in the favourable quarter of its region
## for the cumulative FFDI trend or velocity (lowest) and for worst-years persistence (highest).
## Trend and velocity are ranked signed, not as magnitudes (unlike tmax, FFDI trends take both
## signs, and an easing trend is favourable).
##
## Relative variant: the same flag with the trend as a share of the cell's own climatology
## (slope_rel_decade_cffdi, % a decade), because absolute trends grow with the climatology and
## so does the persistence arm: ranked absolute, the lowest trends are mostly the mildest cells
## again. Velocity is not re-ranked: the relative trend over the gradient of log climatology is
## the same quantity to first order (it is checked here). fire_candidate_rel uses the relative
## trend; fire_candidate is unchanged. Writes ffdi_exposure_L10.rds/.csv,
## ffdi_exposure_summary.csv, ffdi_trend_comparison.csv and ffdi_worst_years.csv to <outdir>
## (default data).

if (requireNamespace("pkgload", quietly = TRUE)) pkgload::load_all(quiet = TRUE) else
  invisible(lapply(list.files("R", full.names = TRUE), source))
a <- commandArgs(TRUE)
indir <- if (length(a) > 0) a[1] else "data/ffdi_L10"
outdir <- if (length(a) > 1) a[2] else "data"
files <- sort(list.files(indir, "^ffdi_tasmania_fy[0-9]{4}_L10[.]rds$", full.names = TRUE))
stopifnot(length(files) > 0)
d <- do.call(rbind, lapply(files, readRDS))
years <- sort(unique(d$fire_year))
stopifnot(all(diff(years) == 1), !anyDuplicated(d[c("cell", "fire_year")]),
          all(d$ndays == d$npix * d$days))   # no missing days
cat(length(files), "fire years", min(years), "to", max(years), ";", length(unique(d$cell)), "cells\n")

## IBRA region of each cell, and the region's five worst fire years
cells <- sort(unique(d$cell))
ibra7 <- "regions/ibra7/ibra7_regions_pilot.geojson"
by_centre <- cells_in_polygons(cells, ibra7, "REG_CODE_7")
ib <- cells_in_polygons(cells, ibra7, "REG_CODE_7", nearest_km = 5)
cat("cells centred over water:", sum(is.na(by_centre)), "; given the nearest region:", sum(is.na(by_centre) & !is.na(ib)),
    "; outside IBRA:", sum(is.na(ib)), "; in FUR (dropped):", sum(ib %in% "FUR"), "\n")
keep <- cells[!is.na(ib) & ib != "FUR"]
d$ibra <- ib[match(d$cell, cells)]
d <- d[d$cell %in% keep, ]
reg <- stats::aggregate(cbind(sum, npix) ~ ibra + fire_year, data = d, FUN = sum)
reg$cffdi <- reg$sum / reg$npix
worst <- do.call(rbind, lapply(split(reg, reg$ibra), function(r) {
  r <- r[order(-r$cffdi), ][1:5, ]
  data.frame(ibra = r$ibra[1], rank = 1:5, fire_year = r$fire_year, cffdi = round(r$cffdi, 1))
}))
d$worst <- paste(d$ibra, d$fire_year) %in% paste(worst$ibra, worst$fire_year)

## trends per cell, on per-pixel annual values
annual <- function(v) data.frame(cell = d$cell, year = d$fire_year, value = v / d$npix)
w <- NULL
for (v in list(c("cffdi", "sum"), c("spring", "spring_sum"), c("d12", "n_ge12"), c("d25", "n_ge25"))) {
  tr <- cell_trends(annual(d[[v[2]]]), years)[c("cell", "n", "clim", "slope_decade", "snr")]
  names(tr)[-1] <- paste(names(tr)[-1], v[1], sep = "_")
  w <- if (is.null(w)) tr else merge(w, tr, by = "cell")
}
stopifnot(all(w$n_cffdi == length(years)))
w$n_spring <- w$n_d12 <- w$n_d25 <- NULL
names(w)[names(w) == "n_cffdi"] <- "n_years"
w$velocity_km_decade_cffdi <- w$slope_decade_cffdi / cell_gradient(w$cell, w$clim_cffdi)
w$slope_rel_decade_cffdi <- 100 * w$slope_decade_cffdi / w$clim_cffdi   # % of climatology a decade
## velocity of the relative trend, (slope / clim) / |grad log clim|: the same to first order
v_rel <- (w$slope_rel_decade_cffdi / 100) / cell_gradient(w$cell, log(w$clim_cffdi))
r <- v_rel / w$velocity_km_decade_cffdi
cat(sprintf("relative velocity / velocity: median %.3f [10th %.3f, 90th %.3f]; Spearman %.3f\n",
            stats::median(r, na.rm = TRUE), stats::quantile(r, 0.1, na.rm = TRUE), stats::quantile(r, 0.9, na.rm = TRUE),
            stats::cor(v_rel, w$velocity_km_decade_cffdi, use = "complete.obs", method = "spearman")))

## persistence of mild fire weather
S <- function(v, k = rep(TRUE, nrow(d))) as.vector(tapply(v[k], factor(d$cell[k], levels = w$cell), sum))
w$npix <- as.vector(tapply(d$npix, factor(d$cell, levels = w$cell), max))
w$persistence_all <- persistence_from_counts(S(d$n_mild), S(d$ndays))
w$persistence_worst <- persistence_from_counts(S(d$n_mild, d$worst), S(d$ndays, d$worst))

ctr <- s2::s2_cell_center(s2::as_s2_cell(w$cell)); w$lon <- s2::s2_x(ctr); w$lat <- s2::s2_y(ctr)
w$ibra <- ib[match(w$cell, cells)]
w$ibra_nearest <- is.na(by_centre[match(w$cell, cells)])   # assigned by nearest region
for (m in c("slope_decade_cffdi", "slope_rel_decade_cffdi", "velocity_km_decade_cffdi", "slope_decade_spring",
            "slope_decade_d25", "persistence_all", "persistence_worst"))
  w[[paste0(m, "_pct")]] <- group_percentile(w[[m]], w$ibra)
w$fire_candidate <- (w$slope_decade_cffdi_pct <= 0.25 | w$velocity_km_decade_cffdi_pct <= 0.25) &
  w$persistence_worst_pct >= 0.75
w$fire_candidate <- w$fire_candidate %in% TRUE
w$fire_candidate_rel <- (w$slope_rel_decade_cffdi_pct <= 0.25 | w$velocity_km_decade_cffdi_pct <= 0.25) &
  w$persistence_worst_pct >= 0.75
w$fire_candidate_rel <- w$fire_candidate_rel %in% TRUE
w$period <- sprintf("%d-%d", min(years), max(years))

dir.create(outdir, recursive = TRUE, showWarnings = FALSE)
saveRDS(w, file.path(outdir, "ffdi_exposure_L10.rds"))
write.csv(w, file.path(outdir, "ffdi_exposure_L10.csv"), row.names = FALSE)
write.csv(worst, file.path(outdir, "ffdi_worst_years.csv"), row.names = FALSE)

q <- function(x, f = "%.1f") sprintf(paste0(f, " [", f, ", ", f, "]"), stats::median(x, na.rm = TRUE),
                                     stats::quantile(x, 0.1, na.rm = TRUE), stats::quantile(x, 0.9, na.rm = TRUE))
summ <- do.call(rbind, lapply(split(w, w$ibra), function(x) data.frame(
  ibra = x$ibra[1], cells = nrow(x), cffdi = q(x$clim_cffdi, "%.0f"),
  cffdi_trend = q(x$slope_decade_cffdi, "%.0f"), cffdi_rel_trend = q(x$slope_rel_decade_cffdi, "%.1f"),
  cffdi_snr = q(x$snr_cffdi, "%.2f"),
  d25 = q(x$clim_d25, "%.2f"), d25_trend = q(x$slope_decade_d25, "%.2f"),
  mild_all = q(x$persistence_all, "%.3f"), mild_worst = q(x$persistence_worst, "%.3f"),
  snr_ge2 = sum(abs(x$snr_cffdi) >= 2), candidates = sum(x$fire_candidate),
  candidates_rel = sum(x$fire_candidate_rel))))
summ <- summ[order(-summ$cells), ]
print(summ, row.names = FALSE)
write.csv(summ, file.path(outdir, "ffdi_exposure_summary.csv"), row.names = FALSE)

## absolute against relative trend, per region: how each follows the climatology and the
## worst-years persistence (a strongly negative Spearman means the two arms of the flag pick
## the same mild cells), and the flags
by_trend <- function(x, m) x[[m]] <= 0.25 & x$persistence_worst_pct >= 0.75
cmp <- do.call(rbind, lapply(split(w, w$ibra), function(x) data.frame(
  ibra = x$ibra[1], cells = nrow(x),
  r_clim_trend = round(stats::cor(x$clim_cffdi, x$slope_decade_cffdi), 2),
  r_clim_rel_trend = round(stats::cor(x$clim_cffdi, x$slope_rel_decade_cffdi), 2),
  r_clim_persistence_worst = round(stats::cor(x$clim_cffdi, x$persistence_worst), 2),
  spearman_trend_rel = round(stats::cor(x$slope_decade_cffdi, x$slope_rel_decade_cffdi, method = "spearman"), 2),
  spearman_persistence_trend = round(stats::cor(x$persistence_worst, x$slope_decade_cffdi, method = "spearman"), 2),
  spearman_persistence_rel_trend = round(stats::cor(x$persistence_worst, x$slope_rel_decade_cffdi, method = "spearman"), 2),
  candidates = sum(x$fire_candidate), candidates_rel = sum(x$fire_candidate_rel),
  both = sum(x$fire_candidate & x$fire_candidate_rel), absolute_only = sum(x$fire_candidate & !x$fire_candidate_rel),
  relative_only = sum(!x$fire_candidate & x$fire_candidate_rel),
  by_trend = sum(by_trend(x, "slope_decade_cffdi_pct") %in% TRUE),
  by_rel_trend = sum(by_trend(x, "slope_rel_decade_cffdi_pct") %in% TRUE))))
cmp <- cmp[order(-cmp$cells), ]
cat("\nAbsolute against relative cumulative FFDI trend (r: Pearson within the region):\n")
print(cmp, row.names = FALSE)
write.csv(cmp, file.path(outdir, "ffdi_trend_comparison.csv"), row.names = FALSE)
cat(sprintf("candidates: %d absolute, %d relative, %d both; by trend %d and %d, the rest by velocity only\n",
            sum(w$fire_candidate), sum(w$fire_candidate_rel), sum(w$fire_candidate & w$fire_candidate_rel),
            sum(cmp$by_trend), sum(cmp$by_rel_trend)))
cat("\nWorst fire years per IBRA region (region-mean cumulative FFDI per pixel):\n")
print(stats::aggregate(fire_year ~ ibra, data = worst, FUN = function(y) paste(y, collapse = " ")), row.names = FALSE)
