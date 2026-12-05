## Map of the fire-weather scoring, Tasmania (pilots/australia/ffdi_exposure.R).
##
## Rscript pilots/australia/ffdi_map.R [dir] [outdir] [r2dir]
##
## Reads <dir>/ffdi_exposure_L10.rds and, for the cells not scored, one file of <dir>/ffdi_L10/.
## Writes <outdir>/fig_ffdi_tasmania.png (default <dir>/results): three panels on S2 level 10
## cells in EPSG:3577, fire years 1980-2025:
##   1. trend in cumulative FFDI as a share of the cell's climatology, % per decade (the warm arm
##      of a diverging scale centred on zero; no cell has a falling trend), cells whose total
##      change is at least twice the year-to-year sd outlined
##   2. share of days below FFDI 12 in the IBRA region's five worst fire years
##   3. fire-weather candidates (fire_candidate, the relative trend), with the kunanyi test site
## and <outdir>/fig_ffdi_tasmania_compare.png, two panels:
##   1. trend in cumulative FFDI per decade, absolute
##   2. candidates by the relative trend (fire_candidate) against the absolute one
##      (fire_candidate_abs): both, relative only, absolute only
## and, if <r2dir> (default <dir>/ffdi_r2) holds ffdi_exposure_L10.rds from BARRA-R2 weather
## (checks/ffdi_barra_r2.R), <outdir>/fig_ffdi_tasmania_barra_r2.png, three panels:
##   1. mean cumulative FFDI, BARRA-R2 against BARRA-C2, % difference (diverging, centred on 0)
##   2. relative trend, BARRA-R2 minus BARRA-C2, percentage points per decade (diverging)
##   3. candidates (fire_candidate) with each: both, BARRA-C2 only, BARRA-R2 only
## Each panel has IBRA 7 region outlines, a 100 km scale bar and a true-north arrow.

Sys.setenv(PROJ_NETWORK = "OFF")
a <- commandArgs(TRUE)
dir <- if (length(a) > 0) a[1] else "data"
outdir <- if (length(a) > 1) a[2] else file.path(dir, "results")
r2dir <- if (length(a) > 2) a[3] else file.path(dir, "ffdi_r2")
dir.create(outdir, recursive = TRUE, showWarnings = FALSE)
w <- readRDS(file.path(dir, "ffdi_exposure_L10.rds"))
all_cells <- readRDS(list.files(file.path(dir, "ffdi_L10"), "[.]rds$", full.names = TRUE)[1])$cell
TEST_SITE <- c(147.262, -42.923)
crs <- "EPSG:3577"

ink <- "#2b2b29"; muted <- "#8a8984"; land <- "#d9d8d3"; unscored <- "#efeeeb"; bg <- "#fcfcfb"; panel <- "#ffffff"
frame <- "#c9c8c3"; cand <- "#1757ac"
red <- c("#f4a08f", "#ec7a69", "#e0524a", "#c8302f", "#a11f1c", "#741512")   # validated ramps
blue <- c("#84b9f3", "#519ced", "#2370cd", "#1757ac", "#0e3d7e")
cell_poly <- function(cells) {
  terra::project(terra::vect(s2::s2_as_text(s2::s2_cell_polygon(s2::as_s2_cell(cells))), crs = "EPSG:4326"), crs)
}
v <- cell_poly(w$cell)
rest <- cell_poly(setdiff(all_cells, w$cell))
ibra <- terra::project(terra::vect("regions/ibra7/ibra7_regions_pilot.geojson"), crs)
ibra <- ibra[ibra$REG_CODE_7 %in% unique(w$ibra)]
e <- terra::ext(terra::union(terra::ext(v), terra::ext(rest)))
px <- 0.04 * (e[2] - e[1]); py <- 0.05 * (e[4] - e[3])
site <- terra::project(cbind(TEST_SITE[1], TEST_SITE[2]), from = "EPSG:4326", to = crs)

scalebar <- function(km) {
  u <- par("usr"); x0 <- u[1] + 0.05 * (u[2] - u[1]); y0 <- u[3] + 0.05 * (u[4] - u[3])
  segments(x0, y0, x0 + km * 1000, y0, col = ink, lwd = 2, lend = 1)
  segments(c(x0, x0 + km * 1000), y0, c(x0, x0 + km * 1000), y0 + 0.012 * (u[4] - u[3]), col = ink, lwd = 1)
  text(x0 + km * 500, y0, sprintf("%d km", km), pos = 3, cex = 0.7, col = ink, offset = 0.35)
}
north <- function() {
  ## true north at the arrow's own position: project a short step north along the meridian
  u <- par("usr"); x0 <- u[2] - 0.07 * (u[2] - u[1]); y0 <- u[3] + 0.07 * (u[4] - u[3])
  ll <- terra::project(cbind(x0, y0), from = crs, to = "EPSG:4326")
  p <- terra::project(rbind(ll, ll + c(0, 0.5)), from = "EPSG:4326", to = crs)
  d <- p[2, ] - p[1, ]; d <- d / sqrt(sum(d^2)) * 0.09 * (u[4] - u[3])
  arrows(x0, y0, x0 + d[1], y0 + d[2], length = 0.07, col = ink, lwd = 1.6)
  text(x0 + 1.25 * d[1], y0 + 1.25 * d[2], "N", cex = 0.75, col = ink, font = 2)
}
map_panel <- function(col, title, sub, outline = NULL, codes = FALSE) {
  plot(NA, xlim = c(e[1] - px, e[2] + px), ylim = c(e[3] - py, e[4] + py), asp = 1, axes = FALSE,
       xlab = "", ylab = "", xaxs = "i", yaxs = "i")
  u <- par("usr"); rect(u[1], u[3], u[2], u[4], col = panel, border = NA)
  terra::plot(rest, col = unscored, border = NA, add = TRUE)
  terra::plot(v, col = col, border = NA, add = TRUE)
  if (!is.null(outline) && any(outline))
    terra::plot(terra::aggregate(v[outline]), col = NA, border = ink, lwd = 0.9, add = TRUE)
  terra::plot(ibra, col = NA, border = "#6f6e6a", lwd = 0.6, add = TRUE)
  if (codes) {
    ctr <- terra::crds(terra::centroids(ibra, inside = TRUE))
    halo(ctr[, 1], ctr[, 2], ibra$REG_CODE_7, cex = 0.62, font = 2)
  }
  scalebar(100); north()
  rect(u[1], u[3], u[2], u[4], col = NA, border = frame, lwd = 1, xpd = NA)
  mtext(title, side = 3, line = 1.25, adj = 0, cex = 0.82, font = 2, col = ink)
  mtext(sub, side = 3, line = 0.25, adj = 0, cex = 0.62, col = ink)
}
halo <- function(x, y, labels, ...) {
  for (a in seq(0, 2 * pi, length.out = 13)[-13])
    text(x + strwidth("M", cex = 0.6) * 0.09 * cos(a), y + strheight("M", cex = 0.6) * 0.14 * sin(a), labels,
         col = "#ffffff", ...)
  text(x, y, labels, col = ink, ...)
}
key <- function(cols, labs, title) {
  par(mar = c(0, 0.8, 0, 0.8)); plot.new()
  n <- length(cols); x <- seq(0.02, 0.98, length.out = n + 1)
  rect(x[-(n + 1)], 0.42, x[-1] - 0.006, 0.7, col = cols, border = NA)
  text((x[-(n + 1)] + x[-1]) / 2, 0.3, labs, cex = 0.62, col = ink)
  text(0.02, 0.88, title, adj = 0, cex = 0.64, col = ink)
}

rb <- c(0, 3, 4, 5, 6, 8, Inf)
rl <- c("< 3", "3-4", "4-5", "5-6", "6-8", ">= 8")
tb <- c(0, 25, 50, 75, 100, 125, Inf)
tl <- c("0-25", "25-50", "50-75", "75-100", "100-125", "> 125")
pb <- c(0, 0.85, 0.9, 0.95, 0.98, 1)
pl <- c("< 0.85", "0.85-0.90", "0.90-0.95", "0.95-0.98", ">= 0.98")
stopifnot(all(w$slope_decade_cffdi > 0))
snr2 <- abs(w$snr_cffdi) >= 2   # the same for the absolute and relative trend
nc <- sum(w$fire_candidate)
site_ring <- function() {
  points(site[1], site[2], pch = 21, cex = 1.6, lwd = 1.4, col = ink, bg = NA)
  halo(site[1], site[2], "kunanyi test site", pos = 4, cex = 0.62, offset = 0.7)
}
foot <- function(extra, src = "BARRA-C2") mtext(paste("S2 level 10 cells (about 8 km); McArthur FFDI (Mk5) from", src, "and AGCD v1-0-4, daily.",
                                    extra, "EPSG:3577."),
                              side = 1, outer = TRUE, line = 0.5, cex = 0.55, col = muted, adj = 0.01)

of <- file.path(outdir, "fig_ffdi_tasmania.png")
png(of, width = 3000, height = 1420, res = 220)
layout(matrix(c(1, 2, 3, 4, 5, 6), 2, 3, byrow = TRUE), heights = c(1, 0.17))
par(bg = bg, mar = c(0.6, 0.8, 2.6, 0.8), oma = c(1.6, 0.2, 0.2, 0.2))
map_panel(red[cut(w$slope_rel_decade_cffdi, rb, labels = FALSE, right = FALSE)],
          "Trend in cumulative FFDI relative to climatology, 1980-2025",
          sprintf("Every cell rising; outlined: total change >= 2 x year-to-year sd (%d of %d cells)", sum(snr2), nrow(w)),
          outline = snr2)
map_panel(blue[cut(w$persistence_worst, pb, labels = FALSE, right = FALSE)],
          "Mild days in the worst fire years, 1980-2025",
          "Share of days below FFDI 12 in the IBRA region's five worst fire years")
map_panel(ifelse(w$fire_candidate, cand, land),
          "Fire-weather candidates, 1980-2025",
          sprintf("%d of %d cells: lowest regional quarter for relative trend or velocity, top for mild days", nc, nrow(w)),
          codes = TRUE)
site_ring()
key(red, rl, "Change per decade, % of the cell's mean cumulative FFDI (FFDI summed July to June)")
key(blue, pl, "Fraction of days (pixel-days) below 12, the old High threshold")
key(c(cand, land, unscored), c("candidate", "scored, not a candidate", "not scored"), "IBRA 7 regions outlined and labelled")
foot("Palest grey: land cells not scored (Furneaux).")
invisible(dev.off())
cat("wrote", of, "\n")

## absolute trend, and the two candidate sets
abs_c <- "#f47230"; rel_c <- "#00b894"   # categorical slots 2 and 3; validated all-pairs with cand
both <- w$fire_candidate & w$fire_candidate_abs
ro <- w$fire_candidate & !w$fire_candidate_abs
ao <- !w$fire_candidate & w$fire_candidate_abs
cmp_col <- ifelse(both, cand, ifelse(ro, rel_c, ifelse(ao, abs_c, land)))
of2 <- file.path(outdir, "fig_ffdi_tasmania_compare.png")
png(of2, width = 2050, height = 1420, res = 220)
layout(matrix(c(1, 2, 3, 4), 2, 2, byrow = TRUE), heights = c(1, 0.17))
par(bg = bg, mar = c(0.6, 0.8, 2.6, 0.8), oma = c(1.6, 0.2, 0.2, 0.2))
map_panel(red[cut(w$slope_decade_cffdi, tb, labels = FALSE, right = FALSE)],
          "Trend in cumulative FFDI, absolute, 1980-2025",
          sprintf("Per decade (median %.0f); it grows with the climatology, so ranks mild cells low",
                  stats::median(w$slope_decade_cffdi)))
map_panel(cmp_col, "Fire-weather candidates, relative or absolute trend, 1980-2025",
          sprintf("%d both, %d by the relative trend only, %d by the absolute trend only", sum(both), sum(ro), sum(ao)),
          codes = TRUE)
site_ring()
key(red, tl, "FFDI summed over the fire year (July to June), change per decade")
key(c(cand, rel_c, abs_c, land, unscored), c("both", "relative only", "absolute only", "neither", "not scored"),
    "Candidate by trend (relative or absolute) or velocity, and mild worst years")
foot("IBRA 7 regions outlined.")
invisible(dev.off())
cat("wrote", of2, "\n")

## BARRA-R2 weather (12 km) against BARRA-C2 (4 km): same drought factor and land pixels
f2 <- file.path(r2dir, "ffdi_exposure_L10.rds")
if (file.exists(f2)) {
  r2 <- readRDS(f2); r2 <- r2[match(w$cell, r2$cell), ]
  stopifnot(identical(r2$cell, w$cell))
  div <- c(rev(blue[c(1, 2, 4)]), land, red[c(1, 3, 5)])   # two validated one-hue arms, grey at zero
  d_clim <- 100 * (r2$clim_cffdi / w$clim_cffdi - 1)
  d_trend <- r2$slope_rel_decade_cffdi - w$slope_rel_decade_cffdi
  b1 <- c(-Inf, -10, -5, -2, 2, 5, 10, Inf); l1 <- c("< -10", "-10 to -5", "-5 to -2", "-2 to 2", "2 to 5", "5 to 10", ">= 10")
  b2 <- c(-Inf, -2, -1, -0.25, 0.25, 1, 2, Inf); l2 <- c("< -2", "-2 to -1", "-1 to -0.25", "-0.25 to 0.25", "0.25 to 1", "1 to 2", ">= 2")
  c2_c <- "#00b894"; r2_c <- "#f47230"   # as the comparison figure: validated all-pairs with cand
  bo <- w$fire_candidate & r2$fire_candidate
  co <- w$fire_candidate & !r2$fire_candidate
  ro2 <- !w$fire_candidate & r2$fire_candidate
  of3 <- file.path(outdir, "fig_ffdi_tasmania_barra_r2.png")
  png(of3, width = 3000, height = 1420, res = 220)
  layout(matrix(c(1, 2, 3, 4, 5, 6), 2, 3, byrow = TRUE), heights = c(1, 0.17))
  par(bg = bg, mar = c(0.6, 0.8, 2.6, 0.8), oma = c(1.6, 0.2, 0.2, 0.2))
  map_panel(div[cut(d_clim, b1, labels = FALSE, right = FALSE)],
            "Mean cumulative FFDI, BARRA-R2 against BARRA-C2, 1980-2025",
            sprintf("Median %+.1f%%; red where the 12 km weather gives higher FFDI", stats::median(d_clim)))
  map_panel(div[cut(d_trend, b2, labels = FALSE, right = FALSE)],
            "Relative trend, BARRA-R2 minus BARRA-C2, 1980-2025",
            sprintf("Median %.1f%% a decade with BARRA-R2 against %.1f%% with BARRA-C2",
                    stats::median(r2$slope_rel_decade_cffdi), stats::median(w$slope_rel_decade_cffdi)))
  map_panel(ifelse(bo, cand, ifelse(co, c2_c, ifelse(ro2, r2_c, land))),
            "Fire-weather candidates with each weather source, 1980-2025",
            sprintf("%d both, %d with BARRA-C2 only, %d with BARRA-R2 only", sum(bo), sum(co), sum(ro2)),
            codes = TRUE)
  site_ring()
  key(div, l1, "Difference in mean FFDI summed July to June, % of BARRA-C2")
  key(div, l2, "Difference in trend, percentage points of the climatology per decade")
  key(c(cand, c2_c, r2_c, land, unscored), c("both", "BARRA-C2 only", "BARRA-R2 only", "neither", "not scored"),
      "Candidate (relative trend or velocity, and mild worst years)")
  foot("Drought factor and land pixels the same in both.", src = "BARRA-C2 (4 km) or BARRA-R2 (12 km)")
  invisible(dev.off())
  cat("wrote", of3, "\n")
}
