## Map of the fire-weather scoring, Tasmania (pilots/australia/ffdi_exposure.R).
##
## Rscript pilots/australia/ffdi_map.R [dir] [outdir]
##
## Reads <dir>/ffdi_exposure_L10.rds and, for the cells not scored, one file of <dir>/ffdi_L10/.
## Writes <outdir>/fig_ffdi_tasmania.png (default <dir>/results): three panels on S2 level 10
## cells in EPSG:3577, fire years 1980-2025:
##   1. trend in cumulative FFDI per decade (the warm arm of a diverging scale centred on zero;
##      no cell has a falling trend), cells whose total change is at least twice the
##      year-to-year sd outlined
##   2. share of days below FFDI 12 in the IBRA region's five worst fire years
##   3. fire-weather candidates, with the kunanyi test site
## and <outdir>/fig_ffdi_tasmania_relative.png, two panels:
##   1. trend in cumulative FFDI as a share of the cell's climatology, % per decade
##   2. candidates by the absolute trend (fire_candidate) against the relative one
##      (fire_candidate_rel): both, absolute only, relative only
## Each panel has IBRA 7 region outlines, a 100 km scale bar and a true-north arrow.

Sys.setenv(PROJ_NETWORK = "OFF")
a <- commandArgs(TRUE)
dir <- if (length(a) > 0) a[1] else "data"
outdir <- if (length(a) > 1) a[2] else file.path(dir, "results")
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

tb <- c(0, 25, 50, 75, 100, 125, Inf)
tl <- c("0-25", "25-50", "50-75", "75-100", "100-125", "> 125")
pb <- c(0, 0.85, 0.9, 0.95, 0.98, 1)
pl <- c("< 0.85", "0.85-0.90", "0.90-0.95", "0.95-0.98", ">= 0.98")
stopifnot(all(w$slope_decade_cffdi >= 0))
snr2 <- abs(w$snr_cffdi) >= 2
nc <- sum(w$fire_candidate)

of <- file.path(outdir, "fig_ffdi_tasmania.png")
png(of, width = 3000, height = 1420, res = 220)
layout(matrix(c(1, 2, 3, 4, 5, 6), 2, 3, byrow = TRUE), heights = c(1, 0.17))
par(bg = bg, mar = c(0.6, 0.8, 2.6, 0.8), oma = c(1.6, 0.2, 0.2, 0.2))
map_panel(red[cut(w$slope_decade_cffdi, tb, labels = FALSE, right = FALSE)],
          "Trend in cumulative FFDI, fire years 1980-2025",
          sprintf("Every cell rising; outlined: total change >= 2 x year-to-year sd (%d of %d cells)", sum(snr2), nrow(w)),
          outline = snr2)
map_panel(blue[cut(w$persistence_worst, pb, labels = FALSE, right = FALSE)],
          "Mild days in the worst fire years, 1980-2025",
          "Share of days below FFDI 12 in the IBRA region's five worst fire years")
map_panel(ifelse(w$fire_candidate, cand, land),
          "Fire-weather candidates, 1980-2025",
          sprintf("%d of %d cells: lowest quarter of their region for trend or velocity, top quarter for mild days", nc, nrow(w)),
          codes = TRUE)
points(site[1], site[2], pch = 21, cex = 1.6, lwd = 1.4, col = ink, bg = NA)
halo(site[1], site[2], "kunanyi test site", pos = 4, cex = 0.62, offset = 0.7)
key(red, tl, "FFDI summed over the fire year (July to June), change per decade")
key(blue, pl, "Fraction of days (pixel-days) below 12, the old High threshold")
key(c(cand, land, unscored), c("candidate", "scored, not a candidate", "not scored"), "IBRA 7 regions outlined and labelled")
mtext(paste("S2 level 10 cells (about 8 km); McArthur FFDI (Mk5) from BARRA-C2 and AGCD v1-0-4, daily.",
            "Palest grey: land cells not scored (Furneaux). EPSG:3577."),
      side = 1, outer = TRUE, line = 0.5, cex = 0.55, col = muted, adj = 0.01)
invisible(dev.off())
cat("wrote", of, "\n")

## relative trend, and the two candidate sets
abs_c <- "#f47230"; rel_c <- "#00b894"   # categorical slots 2 and 3; validated all-pairs with cand
rb <- c(0, 3, 4, 5, 6, 8, Inf)
rl <- c("< 3", "3-4", "4-5", "5-6", "6-8", ">= 8")
stopifnot(all(w$slope_rel_decade_cffdi > 0))
both <- w$fire_candidate & w$fire_candidate_rel
ao <- w$fire_candidate & !w$fire_candidate_rel
ro <- !w$fire_candidate & w$fire_candidate_rel
cmp_col <- ifelse(both, cand, ifelse(ao, abs_c, ifelse(ro, rel_c, land)))
of2 <- file.path(outdir, "fig_ffdi_tasmania_relative.png")
png(of2, width = 2050, height = 1420, res = 220)
layout(matrix(c(1, 2, 3, 4), 2, 2, byrow = TRUE), heights = c(1, 0.17))
par(bg = bg, mar = c(0.6, 0.8, 2.6, 0.8), oma = c(1.6, 0.2, 0.2, 0.2))
map_panel(red[cut(w$slope_rel_decade_cffdi, rb, labels = FALSE, right = FALSE)],
          "Trend in cumulative FFDI relative to climatology, 1980-2025",
          sprintf("Per decade, as a share of the cell's mean fire year (median %.1f%%)", stats::median(w$slope_rel_decade_cffdi)))
map_panel(cmp_col, "Fire-weather candidates, absolute or relative trend, 1980-2025",
          sprintf("%d both, %d by the absolute trend only, %d by the relative trend only", sum(both), sum(ao), sum(ro)),
          codes = TRUE)
points(site[1], site[2], pch = 21, cex = 1.6, lwd = 1.4, col = ink, bg = NA)
halo(site[1], site[2], "kunanyi test site", pos = 4, cex = 0.62, offset = 0.7)
key(red, rl, "Change per decade, % of the cell's mean cumulative FFDI (FFDI summed July to June)")
key(c(cand, abs_c, rel_c, land, unscored), c("both", "absolute only", "relative only", "neither", "not scored"),
    "Candidate by trend (absolute or relative) or velocity, and mild worst years")
mtext(paste("S2 level 10 cells (about 8 km); McArthur FFDI (Mk5) from BARRA-C2 and AGCD v1-0-4, daily.",
            "IBRA 7 regions outlined. EPSG:3577."),
      side = 1, outer = TRUE, line = 0.5, cex = 0.55, col = muted, adj = 0.01)
invisible(dev.off())
cat("wrote", of2, "\n")
