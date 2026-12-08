## Gate: the national AGCD cell sums reproduce the pilot sums (notes/national.md).
##
## Rscript checks/agcd_national_regression.R <pilot_dir> <national_dir> [years]
##
## <pilot_dir>     combined pilot sums, agcd_<var>_L10_all.rds (regions tasmania, macdonnell)
## <national_dir>  combined national sums from REGIONS=australia (region australia)
## [years]         first:last compared (default 1971:2025)
##
## A cell whose pixels all fall inside a pilot box has the same pixels in both runs, so npix,
## pixdays, sum and sumsq must agree (to rounding: the pixels are added in the same order). A
## cell on a box edge has only some of its pixels in the pilot run (smaller npix) and is
## reported, not compared. Passes when every cell with equal npix agrees within 1e-9 relative,
## no pilot cell has more pixels than the national one, and every pilot cell is in the national
## run.
a <- commandArgs(TRUE)
stopifnot(length(a) >= 2)
years <- if (length(a) > 2) eval(parse(text = a[3])) else 1971:2025
cols <- c("cell", "year", "npix", "pixdays", "sum", "sumsq")
ok_all <- TRUE
for (v in c("tmax", "tmin", "precip")) {
  p <- readRDS(file.path(a[1], sprintf("agcd_%s_L10_all.rds", v)))
  n <- readRDS(file.path(a[2], sprintf("agcd_%s_L10_all.rds", v)))
  p <- p[p$year %in% years, ]; n <- n[n$year %in% years, ]
  ## a cell in both pilot boxes would be counted twice; there is none, but add to be safe
  p <- stats::aggregate(cbind(npix, pixdays, sum, sumsq) ~ cell + year, data = p[cols], FUN = sum)
  m <- merge(p, n[cols], by = c("cell", "year"), suffixes = c("_p", "_n"), all.x = TRUE)
  missing <- sum(is.na(m$npix_n))
  m <- m[!is.na(m$npix_n), ]
  more <- sum(m$npix_p > m$npix_n)
  same <- m$npix_p == m$npix_n
  rel <- function(x, y) ifelse(x == y, 0, abs(x - y) / pmax(abs(x), abs(y)))
  worst <- with(m[same, ], max(rel(pixdays_p, pixdays_n), rel(sum_p, sum_n), rel(sumsq_p, sumsq_n)))
  edge <- unique(m$cell[!same])
  pass <- missing == 0 && more == 0 && worst <= 1e-9
  ok_all <- ok_all && pass
  cat(sprintf("%-6s cells %d (cell-years %d): equal npix %d cell-years, worst relative difference %.2g;",
              v, length(unique(m$cell)), nrow(m), sum(same), worst),
      sprintf("box-edge cells %d; missing from national %d; pilot npix larger %d -> %s\n",
              length(edge), missing, more, if (pass) "PASS" else "FAIL"))
}
if (!ok_all) quit(status = 1)
