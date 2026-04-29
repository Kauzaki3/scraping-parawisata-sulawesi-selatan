# =============================================================================
# Geocode destinasi yang masih NA via Photon API (komoot, gratis).
# Photon: https://photon.komoot.io/api/?q=...&limit=1
# Lebih bagus untuk POI lokal Indonesia daripada Nominatim default.
#
# Output: update models/destinasi_coords.csv (merge dengan hasil sebelumnya).
# =============================================================================

suppressPackageStartupMessages({
  library(httr)
  library(jsonlite)
  library(dplyr)
  library(readr)
})

OUT_PATH <- "models/destinasi_coords.csv"

# Load existing
existing <- read_csv(OUT_PATH, show_col_types = FALSE)
to_geocode <- existing %>% filter(is.na(lat))
cat(sprintf("Akan geocode %d destinasi via Photon API.\n", nrow(to_geocode)))

# Bbox Sulsel
SULSEL_BBOX <- "118,-7.5,122,-2.0"

geocode_photon <- function(name, kab) {
  queries <- c(
    sprintf("%s %s Sulawesi Selatan Indonesia", name, kab),
    sprintf("%s %s Indonesia", name, kab),
    sprintf("%s Indonesia", name)
  )
  for (q in queries) {
    res <- tryCatch({
      r <- GET("https://photon.komoot.io/api/",
               query = list(q = q, limit = 5),
               add_headers(`User-Agent` = "PesonaSulsel-Dashboard/1.0"),
               timeout(15))
      if (status_code(r) != 200) return(NULL)
      content(r, as = "text", encoding = "UTF-8") %>% fromJSON(simplifyVector = FALSE)
    }, error = function(e) NULL)

    if (!is.null(res) && length(res$features) > 0) {
      # Cari hasil di Sulsel: country Indonesia + lat dalam bbox Sulsel
      for (feat in res$features) {
        ctry <- feat$properties$country
        if (is.null(ctry) || !grepl("indonesia", tolower(ctry))) next
        coords <- feat$geometry$coordinates
        lon <- coords[[1]]; lat <- coords[[2]]
        # Filter manual ke bbox Sulsel
        if (lat >= -7.5 && lat <= -2.0 && lon >= 118 && lon <= 122) {
          return(list(lat = lat, lon = lon, source = "photon"))
        }
      }
    }
    Sys.sleep(1.0)
  }
  list(lat = NA_real_, lon = NA_real_, source = "photon_not_found")
}

results <- list()
for (i in seq_len(nrow(to_geocode))) {
  row <- to_geocode[i, ]
  cat(sprintf("[%d/%d] %s (%s) ... ", i, nrow(to_geocode),
              row$location_name, row$kabupaten_kota))
  geo <- geocode_photon(row$location_name, row$kabupaten_kota)
  cat(sprintf("lat=%s lon=%s [%s]\n",
              ifelse(is.na(geo$lat), "NA", sprintf("%.4f", geo$lat)),
              ifelse(is.na(geo$lon), "NA", sprintf("%.4f", geo$lon)),
              geo$source))
  results[[i]] <- tibble(location_name = row$location_name,
                         kabupaten_kota = row$kabupaten_kota,
                         lat = geo$lat, lon = geo$lon,
                         source = geo$source)
  Sys.sleep(1.0)
}

# Merge: ganti baris yang dapat hasil baru
new_results <- bind_rows(results)
final <- existing %>%
  filter(!is.na(lat)) %>%   # keep yang sudah ada koordinatnya
  bind_rows(new_results) %>%
  arrange(location_name)

write_csv(final, OUT_PATH)
n_ok <- sum(!is.na(final$lat))
cat(sprintf("\nSelesai. Total %d destinasi, %d dapat koordinat (%.0f%%).\n",
            nrow(final), n_ok, 100 * n_ok / nrow(final)))
