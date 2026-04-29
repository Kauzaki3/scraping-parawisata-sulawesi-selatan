# =============================================================================
# Train Random Forest Regressor (R port) untuk Predicted Rating
# Mirror dari train_rf.py — feature engineering identik (leave-one-out),
# hyperparameter sama, target metrik mendekati versi Python.
#
# Output:
#   models_r/rf_rating.rds
#     list(model, feature_names, kab_freq, cat_levels, global_mean, metrics)
#
# Cara jalan:
#   - Buka file ini di RStudio
#   - Set working directory ke folder proyek (Session > Set Working Directory)
#   - Klik "Source" atau Ctrl+Shift+S
# =============================================================================

# ---- 1. Setup ----
suppressPackageStartupMessages({
  library(readr)
  library(dplyr)
  library(tidyr)
  library(caret)
  library(ranger)
})

set.seed(42)
RANDOM_STATE <- 42
DATA_PATH <- "dataset_sulsel_cleaned.csv"
MODEL_PATH <- "models_r/rf_rating.rds"

if (!dir.exists("models_r")) dir.create("models_r")

# ---- 2. Load data ----
cat("[1/7] Load", DATA_PATH, "\n")
df <- read_csv(DATA_PATH, locale = locale(encoding = "UTF-8"),
               show_col_types = FALSE)
df <- df %>%
  filter(!is.na(rating), !is.na(user_id),
         !is.na(location_name), !is.na(location_category)) %>%
  mutate(rating = as.integer(rating))
cat("  baris:", nrow(df), "\n")

# Sanity check user sparsity (sama dengan Python script)
user_counts <- df %>% count(user_id) %>% pull(n)
pct_user_2plus <- mean(user_counts >= 2) * 100
n_user_2plus <- sum(user_counts >= 2)
cat(sprintf("  user unik: %d | user >=2 ulasan: %d (%.1f%%)\n",
            length(user_counts), n_user_2plus, pct_user_2plus))

GLOBAL_MEAN <- mean(df$rating)
cat(sprintf("  global mean rating: %.4f\n", GLOBAL_MEAN))

# ---- 3. Feature engineering (leave-one-out) ----
cat("[2/7] Feature engineering (leave-one-out)\n")

df <- df %>%
  group_by(user_id) %>%
  mutate(
    .user_count = n(),
    .user_sum = sum(rating),
    user_n_reviews_loo = .user_count - 1,
    user_avg_rating_loo = ifelse(.user_count > 1,
                                 (.user_sum - rating) / (.user_count - 1),
                                 NA_real_)
  ) %>%
  ungroup() %>%
  mutate(user_avg_rating_loo = ifelse(is.na(user_avg_rating_loo),
                                       GLOBAL_MEAN, user_avg_rating_loo))

df <- df %>%
  mutate(.is_pos = as.integer(rating >= 4)) %>%
  group_by(location_name) %>%
  mutate(
    .loc_count = n(),
    .loc_sum = sum(rating),
    .loc_pos_sum = sum(.is_pos),
    loc_n_reviews_loo = .loc_count - 1,
    loc_avg_rating_loo = ifelse(.loc_count > 1,
                                 (.loc_sum - rating) / (.loc_count - 1),
                                 NA_real_),
    loc_pct_positive_loo = ifelse(.loc_count > 1,
                                   (.loc_pos_sum - .is_pos) / (.loc_count - 1),
                                   NA_real_)
  ) %>%
  ungroup()

global_pct_pos <- mean(df$.is_pos)
df <- df %>%
  mutate(
    loc_avg_rating_loo = ifelse(is.na(loc_avg_rating_loo),
                                 GLOBAL_MEAN, loc_avg_rating_loo),
    loc_pct_positive_loo = ifelse(is.na(loc_pct_positive_loo),
                                   global_pct_pos, loc_pct_positive_loo)
  )

# user_likes_category (LOO): apakah user pernah review pos di kategori sama?
uc_pos <- df %>%
  filter(.is_pos == 1) %>%
  count(user_id, location_category, name = ".uc_pos_count")

df <- df %>%
  left_join(uc_pos, by = c("user_id", "location_category")) %>%
  mutate(
    .uc_pos_count = ifelse(is.na(.uc_pos_count), 0, .uc_pos_count),
    user_likes_category = as.integer((.uc_pos_count - .is_pos) > 0)
  )

# Frequency encoding kabupaten
kab_freq <- df %>%
  count(kabupaten_kota) %>%
  mutate(freq = n / nrow(df)) %>%
  select(kabupaten_kota, freq)

df <- df %>%
  left_join(kab_freq, by = "kabupaten_kota") %>%
  mutate(kabupaten_freq = ifelse(is.na(freq), 0, freq)) %>%
  select(-freq)

# One-hot encoding location_category
cat_levels <- sort(unique(df$location_category))
for (cat_l in cat_levels) {
  col <- paste0("cat_", cat_l)
  df[[col]] <- as.integer(df$location_category == cat_l)
}

feature_cols <- c(
  "user_n_reviews_loo", "user_avg_rating_loo",
  "loc_n_reviews_loo", "loc_avg_rating_loo", "loc_pct_positive_loo",
  "user_likes_category", "kabupaten_freq",
  paste0("cat_", cat_levels)
)
cat("  jumlah fitur:", length(feature_cols), "\n")
cat("  fitur:", paste(feature_cols, collapse = ", "), "\n")

X <- df %>% select(all_of(feature_cols)) %>% as.data.frame()
y <- df$rating

# ---- 4. Train/test split 80/20 stratify ----
cat("[3/7] Train/test split 80/20 stratify by rating\n")
idx_train <- caret::createDataPartition(y, p = 0.8, list = FALSE, times = 1)
X_train <- X[idx_train, ]
X_test  <- X[-idx_train, ]
y_train <- y[idx_train]
y_test  <- y[-idx_train]
cat(sprintf("  train=%d test=%d\n", nrow(X_train), nrow(X_test)))

# ---- 5. Baseline: predict mean ----
cat("[4/7] Baseline: predict global mean\n")
y_pred_base <- rep(mean(y_train), length(y_test))
rmse_base <- sqrt(mean((y_test - y_pred_base)^2))
mae_base  <- mean(abs(y_test - y_pred_base))
r2_base   <- 1 - sum((y_test - y_pred_base)^2) /
                 sum((y_test - mean(y_test))^2)
cat(sprintf("  RMSE=%.4f MAE=%.4f R2=%.4f\n", rmse_base, mae_base, r2_base))

# ---- 6. Random Forest (ranger) ----
cat("[5/7] ranger::ranger(num.trees=300, max.depth=12, min.node.size=5)\n")
rf <- ranger::ranger(
  y = y_train, x = X_train,
  num.trees = 300,
  max.depth = 12,
  min.node.size = 5,
  importance = "impurity",
  seed = RANDOM_STATE,
  num.threads = parallel::detectCores()
)
y_pred <- predict(rf, data = X_test)$predictions
rmse <- sqrt(mean((y_test - y_pred)^2))
mae  <- mean(abs(y_test - y_pred))
r2   <- 1 - sum((y_test - y_pred)^2) / sum((y_test - mean(y_test))^2)
improvement_pct <- (rmse_base - rmse) / rmse_base * 100
cat(sprintf("  RMSE=%.4f MAE=%.4f R2=%.4f\n", rmse, mae, r2))
cat(sprintf("  Improvement vs baseline: %+.2f%% RMSE\n", improvement_pct))

# ---- 7. Feature importance ----
cat("[6/7] Feature importance (top 10)\n")
imp <- data.frame(
  feature = names(rf$variable.importance),
  importance = unname(rf$variable.importance)
) %>%
  arrange(desc(importance))

# Normalize ke proporsi (mirip sklearn)
imp$importance <- imp$importance / sum(imp$importance)
print(head(imp, 10))

write_csv(imp, "models_r/feature_importance.csv")

# ---- 8. Save artifact ----
cat("[7/7] Simpan model\n")
artifact <- list(
  model = rf,
  feature_names = feature_cols,
  kab_freq = kab_freq,
  cat_levels = cat_levels,
  global_mean = GLOBAL_MEAN,
  global_pct_pos = global_pct_pos,
  metrics = list(rmse = rmse, mae = mae, r2 = r2,
                 rmse_baseline = rmse_base, improvement_pct = improvement_pct,
                 n_train = nrow(X_train), n_test = nrow(X_test))
)
saveRDS(artifact, MODEL_PATH)
cat("  ", MODEL_PATH, "\n", sep = "")

cat("\n", strrep("=", 60), "\n", sep = "")
cat("RINGKAS:\n")
cat(sprintf("  Train: %d | Test: %d | Features: %d\n",
            nrow(X_train), nrow(X_test), length(feature_cols)))
cat(sprintf("  RF       RMSE: %.4f | MAE: %.4f | R2: %.4f\n", rmse, mae, r2))
cat(sprintf("  Baseline RMSE: %.4f | MAE: %.4f | R2: %.4f\n",
            rmse_base, mae_base, r2_base))
cat(sprintf("  Improvement: %+.2f%%\n", improvement_pct))
cat("  Top 3 fitur penting:\n")
for (i in 1:3) {
  cat(sprintf("    %s: %.4f\n", imp$feature[i], imp$importance[i]))
}
flag <- if (r2 < 0.10) {
  "  [WARN] R2 < 0.10"
} else if (rmse >= rmse_base) {
  "  [WARN] tidak lebih baik dari baseline"
} else {
  sprintf("  [OK] Improvement %+.2f%% vs baseline mean.", improvement_pct)
}
cat(flag, "\n")
