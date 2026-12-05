#' Fire-weather scoring in the shared schema
#'
#' Reshapes the fire-weather scoring (pilots/australia/ffdi_exposure.R) to the long metrics and
#' flags tables of [schema_metrics()] and [schema_flags()]: domain `australia_fire_weather`,
#' S2 level 10, IBRA7 regions (coastal cells by the nearest region). The metrics are those of
#' the BARRA-C2 run. Three candidate kinds:
#'
#' - `fire_weather`: `fire_candidate`, the lead flag (trend relative to the climatology)
#' - `fire_weather_abs`: `fire_candidate_abs` (absolute trend)
#' - `fire_weather_robust`: `fire_candidate` with BARRA-C2 weather and with BARRA-R2 weather
#'   (the same drought factor and land pixels; notes/fire_weather.md, "BARRA-R2 against
#'   BARRA-C2")
#'
#' @param c2,r2 ffdi_exposure_L10.rds of the BARRA-C2 and the BARRA-R2 run (the same cells
#'   and fire years)
#' @return list: `metrics` and `flags` (schema columns) and `rules` (one row per kind, the
#'   columns of rules.csv in pilots/export_cells.R)
#' @export
ffdi_schema <- function(c2, r2) {
  stopifnot(!anyDuplicated(c2$cell), setequal(c2$cell, r2$cell),
            identical(unique(c2$period), unique(r2$period)), length(unique(c2$period)) == 1)
  r2 <- r2[match(c2$cell, r2$cell), ]
  c2$fire_candidate_robust <- (c2$fire_candidate %in% TRUE) & (r2$fire_candidate %in% TRUE)
  S <- spec_rows
  u <- "FFDI summed over the fire year"
  metrics <- schema_metrics(c2, rbind(
    S(c("clim_cffdi", "cffdi", "clim", u)), S(c("slope_decade_cffdi", "cffdi", "trend_decade", u)),
    S(c("snr_cffdi", "cffdi", "snr", "1")),
    S(c("velocity_km_decade_cffdi", "cffdi", "velocity_km_decade", "km")),
    S(c("slope_decade_cffdi_pct", "cffdi", "pct_trend_decade", "1")),
    S(c("velocity_km_decade_cffdi_pct", "cffdi", "pct_velocity_km_decade", "1")),
    S(c("slope_rel_decade_cffdi", "cffdi_rel", "trend_decade", "percent of clim")),
    S(c("slope_rel_decade_cffdi_pct", "cffdi_rel", "pct_trend_decade", "1")),
    S(c("clim_d25", "ffdi_ge25_days", "clim", "days")),
    S(c("slope_decade_d25", "ffdi_ge25_days", "trend_decade", "days")),
    S(c("snr_d25", "ffdi_ge25_days", "snr", "1")),
    S(c("persistence_all", "ffdi_mild", "persistence", "fraction")),
    S(c("persistence_worst", "ffdi_mild_worst_years", "persistence", "fraction")),
    S(c("persistence_worst_pct", "ffdi_mild_worst_years", "pct_persistence", "1"))),
    domain = "australia_fire_weather", source = "BARRA-C2 + AGCD v1-0-4 (McArthur FFDI Mk5)",
    period = c2$period[1], level = 10, region_set = "IBRA7", region = "ibra")
  flags <- schema_flags(c2, c(fire_weather = "fire_candidate", fire_weather_abs = "fire_candidate_abs",
                              fire_weather_robust = "fire_candidate_robust"),
                        "australia_fire_weather", 10, "IBRA7", "ibra")
  mild <- "share of days below FFDI 12 in the region's five worst fire years in the region's top quarter"
  rules <- data.frame(
    domain = "australia_fire_weather",
    kind = c("fire_weather", "fire_weather_abs", "fire_weather_robust"), level = 10,
    exposure = c("cumulative FFDI trend as a share of its climatology in the region's lowest quarter OR its velocity in the lowest quarter",
                 "cumulative FFDI trend (absolute) in the region's lowest quarter OR its velocity in the lowest quarter",
                 "fire_weather with BARRA-C2 weather AND with BARRA-R2 weather (same drought factor and land pixels)"),
    persistence = c(mild, mild, paste(mild, "(in both)")),
    region_set = "IBRA7")
  list(metrics = metrics, flags = flags, rules = rules)
}
