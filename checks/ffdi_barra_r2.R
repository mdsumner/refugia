## Fire-weather scoring with BARRA-R2 weather against BARRA-C2 (notes/fire_weather.md, "Checks").
##
## Rscript checks/ffdi_barra_r2.R [c2_dir] [r2_dir] [label]
##
## <c2_dir> (default data) and <r2_dir> (default data/ffdi_r2) each hold ffdi_exposure_L10.rds and
## ffdi_worst_years.csv from pilots/australia/ffdi_exposure.R; for BARRA-R2, run it on the cell
## sums of the BARRA-R2 job (gadi/ffdi.pbs with PAIR_WITH) first:
##
##   Rscript pilots/australia/ffdi_exposure.R data/ffdi_L10_r2 data/ffdi_r2
##
## The drought factor and land pixels are the same in both, so differences are Tmax, humidity and
## wind at 12 km (BARRA-R2) against 4 km (BARRA-C2). Per IBRA region and overall: median R2/C2
## ratio of cell climatology (mean cumulative FFDI a fire year) and of its trend, correlation
## across cells of the climatology and of the absolute and relative trends, Spearman correlation
## of the within-region percentiles that the flag uses (relative trend, worst-years persistence),
## the worst fire years in common, and the candidates (lead flag) in each and in both. Writes
## <r2_dir>/ffdi_barra_r2_summary.csv and ffdi_barra_r2_cells.csv.
##
## Any second run of the same job compares the same way: <label> (default r2) replaces "r2" in the
## column and file names, as for the run with the weather at noon (notes/fire_weather.md, "Noon weather"):
##
##   Rscript checks/ffdi_barra_r2.R data data/ffdi_noon noon

a <- commandArgs(TRUE)
c2_dir <- if (length(a) > 0) a[1] else "data"
r2_dir <- if (length(a) > 1) a[2] else "data/ffdi_r2"
lab <- if (length(a) > 2) a[3] else "r2"
c2 <- readRDS(file.path(c2_dir, "ffdi_exposure_L10.rds"))
r2 <- readRDS(file.path(r2_dir, "ffdi_exposure_L10.rds"))
stopifnot(setequal(c2$cell, r2$cell), identical(unique(c2$period), unique(r2$period)))
r2 <- r2[match(c2$cell, r2$cell), ]
stopifnot(identical(c2$ibra, r2$ibra), identical(c2$npix, r2$npix))
wy <- lapply(c(c2_dir, r2_dir), function(d) read.csv(file.path(d, "ffdi_worst_years.csv")))

sp <- function(x, y) stats::cor(x, y, method = "spearman", use = "complete.obs")
row <- function(k, label) {
  x <- c2[k, ]; y <- r2[k, ]
  shared <- if (label == "all") NA else
    length(intersect(wy[[1]]$fire_year[wy[[1]]$ibra == label], wy[[2]]$fire_year[wy[[2]]$ibra == label]))
  data.frame(
    ibra = label, cells = nrow(x),
    cffdi_ratio = round(stats::median(y$clim_cffdi / x$clim_cffdi), 3),
    trend_ratio = round(stats::median(y$slope_decade_cffdi / x$slope_decade_cffdi), 3),
    rel_trend_c2 = round(stats::median(x$slope_rel_decade_cffdi), 2),
    rel_trend_r2 = round(stats::median(y$slope_rel_decade_cffdi), 2),
    r_clim = round(stats::cor(x$clim_cffdi, y$clim_cffdi), 3),
    r_trend = round(stats::cor(x$slope_decade_cffdi, y$slope_decade_cffdi), 3),
    r_rel_trend = round(stats::cor(x$slope_rel_decade_cffdi, y$slope_rel_decade_cffdi), 3),
    spearman_rel_trend_pct = round(sp(x$slope_rel_decade_cffdi_pct, y$slope_rel_decade_cffdi_pct), 3),
    spearman_persistence_worst_pct = round(sp(x$persistence_worst_pct, y$persistence_worst_pct), 3),
    snr_ge2_c2 = sum(abs(x$snr_cffdi) >= 2), snr_ge2_r2 = sum(abs(y$snr_cffdi) >= 2),
    worst_years_shared = shared,
    candidates_c2 = sum(x$fire_candidate), candidates_r2 = sum(y$fire_candidate),
    both = sum(x$fire_candidate & y$fire_candidate))
}
regions <- names(sort(-table(c2$ibra)))
summ <- rbind(do.call(rbind, lapply(regions, function(r) row(c2$ibra == r, r))), row(rep(TRUE, nrow(c2)), "all"))
cells <- data.frame(cell = c2$cell, ibra = c2$ibra, lon = c2$lon, lat = c2$lat, npix = c2$npix,
                    clim_cffdi_c2 = c2$clim_cffdi, clim_cffdi_r2 = r2$clim_cffdi,
                    slope_rel_decade_cffdi_c2 = c2$slope_rel_decade_cffdi, slope_rel_decade_cffdi_r2 = r2$slope_rel_decade_cffdi,
                    fire_candidate_c2 = c2$fire_candidate, fire_candidate_r2 = r2$fire_candidate)
relabel <- function(d) stats::setNames(d, sub("_r2$", paste0("_", lab), names(d)))
out <- file.path(r2_dir, sprintf("ffdi_barra_%s_%s.csv", lab, c("summary", "cells")))
write.csv(relabel(summ), out[1], row.names = FALSE)
write.csv(relabel(cells), out[2], row.names = FALSE)
options(width = 200)
print(relabel(summ), row.names = FALSE)
k <- cells$cell == "aa6e77"   # the kunanyi test cell
if (any(k)) cat(sprintf("\nkunanyi test cell: cumulative FFDI %.0f (C2) and %.0f (%s) a fire year; relative trend %.1f%% and %.1f%% a decade; candidate %s and %s\n",
                        cells$clim_cffdi_c2[k], cells$clim_cffdi_r2[k], lab, cells$slope_rel_decade_cffdi_c2[k],
                        cells$slope_rel_decade_cffdi_r2[k], cells$fire_candidate_c2[k], cells$fire_candidate_r2[k]))
cat("wrote", out[1], "and", basename(out[2]), "\n")
