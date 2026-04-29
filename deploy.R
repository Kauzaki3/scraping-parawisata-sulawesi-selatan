# =============================================================================
# deploy.R — Deploy dashboard "Pesona Sulsel" ke shinyapps.io
#
# SETUP SEKALI (tidak perlu diulang lain kali):
#   1. Sign up gratis di https://www.shinyapps.io/admin/#/signup
#   2. Login → klik nama akun pojok kanan atas → Tokens → + Add Token
#   3. Klik "Show" pada token baru, copy 3 nilai: name, token, secret
#   4. Buka file .Renviron di folder proyek (sudah ada untuk GEMINI_API_KEY)
#   5. Tambah 3 baris ini (ganti dengan nilai punya kamu):
#         SHINYAPPS_NAME=isi_name_disini
#         SHINYAPPS_TOKEN=isi_token_disini
#         SHINYAPPS_SECRET=isi_secret_disini
#   6. Restart R / RStudio (Session > Restart R) supaya env var ke-load.
#
# CARA DEPLOY:
#   - Buka file ini di RStudio, klik tombol Source (Ctrl+Shift+S)
#   - Atau dari terminal: Rscript deploy.R
#
# Setelah deploy sukses, dashboard online di:
#   https://<SHINYAPPS_NAME>.shinyapps.io/pesona-sulsel/
# =============================================================================

# ---- 1. Baca credentials dari .Renviron --------------------------------------
SHINYAPPS_NAME   <- Sys.getenv("SHINYAPPS_NAME",   unset = "")
SHINYAPPS_TOKEN  <- Sys.getenv("SHINYAPPS_TOKEN",  unset = "")
SHINYAPPS_SECRET <- Sys.getenv("SHINYAPPS_SECRET", unset = "")

# Nama app (jadi bagian URL: https://<nama_akun>.shinyapps.io/<APP_NAME>/)
APP_NAME <- "pesona-sulsel"

# Gemini API key — akan di-set sebagai env var di server supaya chatbot jalan
GEMINI_API_KEY_FOR_DEPLOY <- Sys.getenv("GEMINI_API_KEY", unset = "")

# ---- 2. Setup ----------------------------------------------------------------
suppressPackageStartupMessages(library(rsconnect))

# Validasi credentials
if (!nzchar(SHINYAPPS_NAME) || !nzchar(SHINYAPPS_TOKEN) || !nzchar(SHINYAPPS_SECRET)) {
  stop("Credentials shinyapps.io belum di-set di .Renviron.\n",
       "Tambahkan 3 baris ini di file .Renviron lalu restart R:\n",
       "  SHINYAPPS_NAME=...\n",
       "  SHINYAPPS_TOKEN=...\n",
       "  SHINYAPPS_SECRET=...\n",
       "Ambil nilainya dari https://www.shinyapps.io/admin/#/tokens")
}
if (!nzchar(GEMINI_API_KEY_FOR_DEPLOY)) {
  warning("GEMINI_API_KEY tidak ke-set di env var. Chatbot tidak akan jalan di server.\n",
          "Set di .Renviron lokal dulu, atau set manual di shinyapps.io dashboard.")
}

# ---- 3. Set akun shinyapps.io ke local rsconnect config ---------------------
setAccountInfo(
  name   = SHINYAPPS_NAME,
  token  = SHINYAPPS_TOKEN,
  secret = SHINYAPPS_SECRET
)

# ---- 4. Whitelist file yang di-deploy ---------------------------------------
# Hanya file yang DIBUTUHKAN saat runtime. Skrip dev (scraper, train_*),
# raw data, log, model Python (.pkl) di-skip → upload lebih cepat & ringan.
files_to_deploy <- c(
  ".Renviron",
  "app.R",
  "dataset_sulsel_cleaned.csv",
  "master_dashboard_data.csv",
  "travel_warning_data.csv",
  "vibe_data.csv",
  "models/destinasi_clusters.csv",
  "models/destinasi_coords.csv",
  "models/topic_per_destinasi.csv",
  "models/topic_per_month.csv",
  "models/topic_keywords.txt",
  "models_r/rf_rating.rds",
  "models_r/svm_sentiment.rds"
)

missing <- files_to_deploy[!file.exists(files_to_deploy)]
if (length(missing) > 0) {
  stop("File yang harus ada tapi tidak ditemukan:\n  - ",
       paste(missing, collapse = "\n  - "))
}

cat("File yang akan di-deploy:\n")
for (f in files_to_deploy) {
  size_kb <- round(file.info(f)$size / 1024, 1)
  cat(sprintf("  %-45s %8.1f KB\n", f, size_kb))
}
cat(sprintf("\nTotal: %.1f MB\n",
            sum(file.info(files_to_deploy)$size) / 1024 / 1024))

# ---- 5. Deploy --------------------------------------------------------------
cat("\nMulai deploy ke shinyapps.io ...\n")

deployApp(
  appDir       = ".",
  appFiles     = files_to_deploy,
  appName      = APP_NAME,
  appTitle     = "Pesona Sulsel — Dashboard Pariwisata Sulawesi Selatan",
  account      = SHINYAPPS_NAME,
  forceUpdate  = TRUE,
  launch.browser = FALSE
)

cat(sprintf("\n✓ Deploy selesai!\nURL: https://%s.shinyapps.io/%s/\n",
            SHINYAPPS_NAME, APP_NAME))
