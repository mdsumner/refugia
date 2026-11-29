test_that("cells_in_polygons assigns by centre, and nearest within a distance", {
  sq <- function(x0, y0, x1, y1) sprintf("POLYGON ((%s %s, %s %s, %s %s, %s %s, %s %s))",
                                          x0, y0, x1, y0, x1, y1, x0, y1, x0, y0)
  v <- terra::vect(c(sq(146, -43, 147, -42), sq(147.5, -43, 148.5, -42)), crs = "EPSG:4326")
  v$code <- c("A", "B")
  ## inside A; inside B; 0.1 deg (about 8 km) east of A; 0.2 deg (about 16 km) east of A, 0.3 from B
  ll <- rbind(c(146.5, -42.5), c(148, -42.5), c(147.1, -42.5), c(147.2, -42.5))
  cells <- as.character(s2::as_s2_cell(s2::s2_lnglat(ll[, 1], ll[, 2]), level = 20))
  expect_equal(cells_in_polygons(cells, v, "code"), c("A", "B", NA, NA))
  expect_equal(cells_in_polygons(cells, v, "code", nearest_km = 10), c("A", "B", "A", NA))
  expect_equal(cells_in_polygons(cells, v, "code", nearest_km = 25), c("A", "B", "A", "A"))
})

test_that("nearest_km measures to the right polygon on IBRA (no lon/lat distance error)", {
  ## a coastal cell among the Furneaux islands, 0.7 km from FUR and about 170 km from TSE
  skip_if_not(file.exists(test_path("../../regions/ibra7/ibra7_regions_pilot.geojson")))
  v <- terra::vect(test_path("../../regions/ibra7/ibra7_regions_pilot.geojson"))
  cell <- as.character(s2::as_s2_cell(s2::s2_lnglat(147.96, -40.103), level = 20))
  expect_true(is.na(cells_in_polygons(cell, v, "REG_CODE_7")))
  expect_equal(cells_in_polygons(cell, v, "REG_CODE_7", nearest_km = 5), "FUR")
})
