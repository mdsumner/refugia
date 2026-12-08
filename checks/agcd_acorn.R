## Check: AGCD cell trends against ACORN-SAT station trends (notes/national.md).
##
## Rscript checks/agcd_acorn.R <acorn_csv> <agcd_dir> <outdir> [exposure_rds] [years]
##
## <acorn_csv>     sources/acorn_sat.py output (annual means per station, homogenised)
## <agcd_dir>      combined AGCD sums, agcd_<var>_L10_all.rds: the national run (REGIONS=australia),
##                 or the pilot sums, which hold the 8 stations inside the pilot boxes
## <outdir>        writes agcd_acorn_L10.csv
## [exposure_rds]  agcd_exposure_L10.rds from the same sums, to carry each station cell's IBRA
##                 region, tmax trend percentile and thermal_candidate flag
## [years]         first:last (default 1971:2025)
##
## Each station is compared with the level 10 cell it falls in, as the analysis sees it (a cell
## averages about three AGCD pixels; a coastal cell can include AGCD's values over the sea). AGCD
## v1 uses the unhomogenised records of these same stations among others, so a difference in
## trend is mostly the homogenisation adjustments plus interpolation. Years with both values
## only; a station needs 45 of them. Per station and variable: years, trend per decade of each
## and their difference, mean difference (AGCD minus station), and the correlation of the
## detrended annual series.
if (requireNamespace("pkgload", quietly = TRUE)) pkgload::load_all(quiet = TRUE) else
  invisible(lapply(list.files("R", full.names = TRUE), source))
a <- commandArgs(TRUE)
stopifnot(length(a) >= 3)
years <- if (length(a) > 4) eval(parse(text = a[5])) else 1971:2025
min_years <- 45
dir.create(a[3], recursive = TRUE, showWarnings = FALSE)

st <- utils::read.csv(a[1], colClasses = c(stn_num = "character"), na.strings = "NA")
st <- st[st$year %in% years & is.finite(st$value), ]
loc <- unique(st[c("stn_num", "stn_name", "lat", "lon", "elevation")])
loc$cell <- as.character(s2::s2_cell_parent(s2::as_s2_cell(s2::s2_lnglat(loc$lon, loc$lat)), 10L))

fit <- function(t, y) {
  b <- stats::coef(stats::lm(y ~ t))
  list(slope = 10 * b[[2]], resid = y - (b[[1]] + b[[2]] * t))
}

out <- NULL
for (v in c("tmax", "tmin")) {
  d <- readRDS(file.path(a[2], sprintf("agcd_%s_L10_all.rds", v)))
  d <- d[d$cell %in% loc$cell & d$year %in% years, ]
  if (!nrow(d)) next
  ## a cell split across pilot boxes would be in two regions' rows; add them
  d <- stats::aggregate(cbind(pixdays, sum, npix) ~ cell + year, data = d, FUN = sum)
  g <- agcd_annual(d)
  g$npix <- d$npix
  for (i in seq_len(nrow(loc))) {
    s <- st[st$stn_num == loc$stn_num[i] & st$var == v, c("year", "value")]
    c1 <- g[g$cell == loc$cell[i], c("year", "value", "npix")]
    if (!nrow(c1)) next  # station outside these sums (e.g. the pilot boxes)
    m <- merge(s, c1, by = "year", suffixes = c("_stn", "_agcd"))
    m <- m[is.finite(m$value_stn) & is.finite(m$value_agcd), ]
    row <- data.frame(stn_num = loc$stn_num[i], stn_name = loc$stn_name[i], lat = loc$lat[i],
                      lon = loc$lon[i], elevation = loc$elevation[i], cell = loc$cell[i],
                      npix = max(c1$npix), var = v, years = nrow(m), trend_stn = NA_real_,
                      trend_agcd = NA_real_, bias = NA_real_, r_detrended = NA_real_)
    if (nrow(m) >= min_years) {
      fs <- fit(m$year - 2000, m$value_stn); fa <- fit(m$year - 2000, m$value_agcd)
      row$trend_stn <- fs$slope; row$trend_agcd <- fa$slope
      row$bias <- mean(m$value_agcd - m$value_stn)
      row$r_detrended <- stats::cor(fs$resid, fa$resid)
    }
    out <- rbind(out, row)
  }
}
stopifnot(!is.null(out))
out$trend_diff <- out$trend_agcd - out$trend_stn

if (length(a) > 3 && nzchar(a[4])) {
  w <- readRDS(a[4])
  j <- match(out$cell, w$cell)
  out$ibra <- w$ibra[j]
  out$tmax_trend_pct <- w$slope_decade_tmax_pct[j]
  out$thermal_candidate <- w$thermal_candidate[j]
}
f <- file.path(a[3], "agcd_acorn_L10.csv")
utils::write.csv(out, f, row.names = FALSE)

cat(sprintf("%d stations in these sums; %s; written to %s\n", length(unique(out$stn_num)),
            paste(names(table(out$var)), table(out$var), collapse = ", "), f))
for (v in c("tmax", "tmin")) {
  o <- out[out$var == v & is.finite(out$trend_diff), ]
  if (!nrow(o)) next
  sp <- if (nrow(o) > 2) stats::cor(o$trend_stn, o$trend_agcd, method = "spearman") else NA
  cat(sprintf(paste0("%s, %d stations with %d+ years: trend per decade, station median %.3f, AGCD median %.3f;",
                     " AGCD minus station median %+.3f [10th %+.3f, 90th %+.3f], |diff| > 0.1 at %d;",
                     " rank correlation of trends %.2f; detrended r median %.2f; mean bias median %+.2f C\n"),
              v, nrow(o), min_years, stats::median(o$trend_stn), stats::median(o$trend_agcd),
              stats::median(o$trend_diff), stats::quantile(o$trend_diff, 0.1), stats::quantile(o$trend_diff, 0.9),
              sum(abs(o$trend_diff) > 0.1), sp, stats::median(o$r_detrended), stats::median(o$bias)))
  o <- o[order(-abs(o$trend_diff)), ]
  print(utils::head(o[intersect(c("stn_name", "years", "npix", "trend_stn", "trend_agcd", "trend_diff",
                                  "r_detrended", "ibra", "thermal_candidate"), names(o))], 8),
        row.names = FALSE, digits = 3)
}
