# =============================================================================
# Geocode 101 destinasi wisata Sulsel via Nominatim (OpenStreetMap, gratis).
# Output: models/destinasi_coords.csv
#
# Rate limit Nominatim: 1 request/detik (kebijakan publik). 101 destinasi
# = ~2 menit. Hasil di-cache, jadi script ini hanya perlu jalan sekali.
#
# Cara jalan: di RStudio buka file ini, klik Source. Atau dari terminal:
#   Rscript geocode_destinations.R
# =============================================================================

suppressPackageStartupMessages({
  library(httr)
  library(jsonlite)
  library(dplyr)
  library(readr)
})

OUT_PATH <- "models/destinasi_coords.csv"

# Bounding box Sulsel kira-kira: lat -7..-2, lon 118..122
# Kita bias hasil ke Sulsel via parameter viewbox + countrycodes=id
SULSEL_VIEWBOX <- "118.0,-7.5,122.0,-2.0"   # left,bottom,right,top

# ---- Load destinasi ----
destinasi <- read_csv("models/destinasi_clusters.csv",
                      locale = locale(encoding = "UTF-8"),
                      show_col_types = FALSE) %>%
  rename_with(~ gsub("^\\ufeff", "", .x))

cat(sprintf("Akan geocode %d destinasi.\n", nrow(destinasi)))

# Resume mode: kalau sudah ada hasil sebelumnya, skip yang sudah berhasil
if (file.exists(OUT_PATH)) {
  done <- read_csv(OUT_PATH, show_col_types = FALSE)
  cat(sprintf("  - sudah ada: %d destinasi (resume mode)\n", nrow(done)))
  destinasi <- destinasi %>%
    anti_join(done %>% filter(!is.na(lat)), by = "location_name")
  cat(sprintf("  - sisa: %d destinasi\n", nrow(destinasi)))
} else {
  done <- tibble(location_name = character(),
                 kabupaten_kota = character(),
                 lat = numeric(), lon = numeric(),
                 source = character())
}

# ---- Helper: query Nominatim ----
geocode_one <- function(name, kab) {
  # Query 1: nama lengkap + kabupaten + Sulawesi Selatan
  query1 <- sprintf("%s, %s, Sulawesi Selatan, Indonesia", name, kab)
  # Query 2 (fallback): nama saja + Sulawesi Selatan
  query2 <- sprintf("%s, Sulawesi Selatan, Indonesia", name)

  for (q in c(query1, query2)) {
    res <- tryCatch({
      r <- GET("https://nominatim.openstreetmap.org/search",
               query = list(q = q, format = "json", limit = 1,
                            countrycodes = "id",
                            viewbox = SULSEL_VIEWBOX,
                            bounded = 1),
               add_headers(`User-Agent` = "PesonaSulsel-Dashboard/1.0 (riset akademik)"),
               timeout(15))
      if (status_code(r) != 200) return(NULL)
      content(r, as = "text", encoding = "UTF-8") %>% fromJSON()
    }, error = function(e) NULL)

    if (!is.null(res) && length(res) > 0 && nrow(res) > 0) {
      return(list(lat = as.numeric(res$lat[1]),
                  lon = as.numeric(res$lon[1]),
                  source = ifelse(q == query1, "nominatim_full", "nominatim_short")))
    }
    Sys.sleep(1.1)   # rate limit
  }
  list(lat = NA_real_, lon = NA_real_, source = "not_found")
}

# ---- Loop ----
results <- list()
for (i in seq_len(nrow(destinasi))) {
  row <- destinasi[i, ]
  cat(sprintf("[%d/%d] %s (%s) ... ", i, nrow(destinasi),
              row$location_name, row$kabupaten_kota))
  geo <- geocode_one(row$location_name, row$kabupaten_kota)
  cat(sprintf("lat=%s lon=%s [%s]\n",
              ifelse(is.na(geo$lat), "NA", sprintf("%.4f", geo$lat)),
              ifelse(is.na(geo$lon), "NA", sprintf("%.4f", geo$lon)),
              geo$source))
  results[[i]] <- tibble(location_name = row$location_name,
                         kabupaten_kota = row$kabupaten_kota,
                         lat = geo$lat, lon = geo$lon,
                         source = geo$source)
  Sys.sleep(1.1)

  # Save tiap 10 row supaya kalau crash tidak hilang
  if (i %% 10 == 0) {
    partial <- bind_rows(done, bind_rows(results))
    write_csv(partial, OUT_PATH)
    cat(sprintf("  >> saved %d total\n", nrow(partial)))
  }
}

# ---- Final save ----
final <- bind_rows(done, bind_rows(results))
write_csv(final, OUT_PATH)

n_ok <- sum(!is.na(final$lat))
cat(sprintf("\nSelesai. Total %d destinasi, %d dapat koordinat (%.0f%%).\n",
            nrow(final), n_ok, 100 * n_ok / nrow(final)))
cat(sprintf("Output: %s\n", OUT_PATH))
