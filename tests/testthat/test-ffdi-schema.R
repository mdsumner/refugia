fake_scoring <- function(cells, cand, cand_abs = cand) {
  n <- length(cells)
  d <- data.frame(cell = cells, lon = 146 + seq_len(n) / 10, lat = -42, ibra = "TSE", period = "1980-2025",
                  fire_candidate = cand, fire_candidate_abs = cand_abs)
  for (v in c("clim_cffdi", "slope_decade_cffdi", "snr_cffdi", "velocity_km_decade_cffdi",
              "slope_decade_cffdi_pct", "velocity_km_decade_cffdi_pct", "slope_rel_decade_cffdi",
              "slope_rel_decade_cffdi_pct", "clim_d25", "slope_decade_d25", "snr_d25",
              "persistence_all", "persistence_worst", "persistence_worst_pct")) d[[v]] <- seq_len(n) / n
  d
}

test_that("ffdi_schema flags a robust candidate only when both runs flag it", {
  c2 <- fake_scoring(c("a", "b", "c", "d"), c(TRUE, TRUE, FALSE, FALSE), c(TRUE, FALSE, TRUE, FALSE))
  r2 <- fake_scoring(c("d", "c", "b", "a"), c(FALSE, TRUE, FALSE, TRUE))   # other order: a and c
  x <- ffdi_schema(c2, r2)
  expect_identical(names(x$metrics), schema_metrics_cols)
  expect_identical(names(x$flags), schema_flags_cols)
  f <- x$flags
  expect_equal(f$cell[f$kind == "fire_weather_robust" & f$flag], "a")
  expect_equal(f$cell[f$kind == "fire_weather" & f$flag], c("a", "b"))
  expect_equal(f$cell[f$kind == "fire_weather_abs" & f$flag], c("a", "c"))
  expect_equal(nrow(f), 3 * 4)
  expect_equal(sort(unique(x$rules$kind)), sort(unique(f$kind)))
  expect_true(all(x$metrics$domain == "australia_fire_weather" & x$metrics$level == 10))
  expect_equal(nrow(x$metrics), 14 * 4)
})

test_that("ffdi_schema refuses runs over different cells or periods", {
  c2 <- fake_scoring(c("a", "b"), c(TRUE, FALSE))
  expect_error(ffdi_schema(c2, fake_scoring(c("a", "z"), c(TRUE, FALSE))))
  r2 <- c2; r2$period <- "1990-2025"
  expect_error(ffdi_schema(c2, r2))
})
