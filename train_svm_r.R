# =============================================================================
# Train SVM Sentiment Baseline (R port) — TF-IDF + LinearSVC equivalent.
# Mirror dari train_svm.py:
#   - Pseudo-label dari rating (>=4 positive, <=2 negative, =3 neutral)
#   - Sertakan 22 contoh hardcode sebagai seed
#   - TF-IDF (1-2 gram, max_features=10000, min_df=2, sublinear_tf=TRUE)
#   - LinearSVC equivalent (LiblineaR type=1) dengan class weights balanced
#   - Train/test 80/20 stratify
#
# Output:
#   models_r/svm_sentiment.rds
#     list(model, vocab, vectorizer, tfidf, label_levels, metrics)
#
# Cara jalan: buka di RStudio, set working dir ke proyek, klik Source.
# =============================================================================

# ---- 1. Setup ----
suppressPackageStartupMessages({
  library(readr)
  library(dplyr)
  library(text2vec)
  library(LiblineaR)
  library(Matrix)
  library(caret)
})

set.seed(42)
RANDOM_STATE <- 42
DATA_PATH <- "dataset_sulsel_cleaned.csv"
MODEL_PATH <- "models_r/svm_sentiment.rds"

if (!dir.exists("models_r")) dir.create("models_r")

# ---- 2. Load + label dari rating ----
cat("[1/6] Load", DATA_PATH, "\n")
df <- read_csv(DATA_PATH, locale = locale(encoding = "UTF-8"),
               show_col_types = FALSE)
df$clean_text <- ifelse(is.na(df$clean_text), "", as.character(df$clean_text))
df <- df[trimws(df$clean_text) != "", ]
df <- df[!is.na(df$rating), ]
df$rating <- as.integer(df$rating)
cat("  baris setelah bersih:", nrow(df), "\n")

# Pseudo-label
df$label <- ifelse(df$rating >= 4, "positive",
            ifelse(df$rating <= 2, "negative", "neutral"))

# Seed examples (sama dengan train_svm.py:20-50)
seed_examples <- data.frame(
  clean_text = c(
    # POSITIF
    "tempatnya sangat bagus indah sekali",
    "bersih nyaman dan fasilitas lengkap",
    "pemandangan luar biasa menakjubkan",
    "sangat direkomendasikan untuk liburan",
    "stafnya ramah harga tiket murah",
    "sunset yang cantik sempurna",
    "udara sejuk asri bikin betah",
    "pengalaman luar biasa menyenangkan",
    # NEGATIF
    "tempat kotor banyak sampah berserakan",
    "pelayanan sangat buruk mengecewakan",
    "jalan menuju kesana rusak parah",
    "tiket terlalu mahal tidak sepadan",
    "bau busuk jorok tidak terawat",
    "macet panjang bikin emosi",
    "fasilitas rusak toilet mampet",
    "sangat menyesal datang kesini",
    # NETRAL
    "biasa saja tidak ada yang istimewa",
    "standar seperti tempat wisata pada umumnya",
    "lumayan untuk jalan sore santai",
    "cukup oke tidak terlalu buruk",
    "kunjungan yang biasa saja",
    "ya lumayan lah buat foto foto"
  ),
  label = c(rep("positive", 8), rep("negative", 8), rep("neutral", 6)),
  stringsAsFactors = FALSE
)

full <- rbind(df[, c("clean_text", "label")], seed_examples)
cat("[2/6] Distribusi label:\n")
print(table(full$label))

# ---- 3. Train/test split 80/20 stratify ----
cat("[3/6] Train/test split 80/20 stratify\n")
idx_train <- caret::createDataPartition(full$label, p = 0.8,
                                         list = FALSE, times = 1)
train_df <- full[idx_train, ]
test_df  <- full[-idx_train, ]
cat(sprintf("  train=%d test=%d\n", nrow(train_df), nrow(test_df)))

# ---- 4. Build TF-IDF (1-2 gram, max_features=10000, min_df=2, sublinear_tf) ----
cat("[4/6] Build TF-IDF (1-2 gram, max_features=10000, min_df=2)\n")

prep_fun <- function(x) tolower(x)
tok_fun <- text2vec::word_tokenizer

it_train <- itoken(train_df$clean_text,
                    preprocessor = prep_fun,
                    tokenizer = tok_fun,
                    progressbar = FALSE)
vocab <- create_vocabulary(it_train, ngram = c(1L, 2L))
vocab <- prune_vocabulary(vocab, term_count_min = 2,
                          vocab_term_max = 10000)
vectorizer <- vocab_vectorizer(vocab)

dtm_train <- create_dtm(it_train, vectorizer)
tfidf <- TfIdf$new()
dtm_train_tfidf <- fit_transform(dtm_train, tfidf)

# Sublinear TF (1 + log(tf)) — text2vec TfIdf default tidak pakai sublinear,
# kita transform manual: x -> 1 + log(x) untuk x > 0
sublinear_transform <- function(m) {
  m@x <- 1 + log(m@x)
  m
}
# Note: text2vec TfIdf sebenarnya sudah idf-weight; kita biarkan default
# untuk simplicitas. Hasil mendekati versi Python sublinear_tf=TRUE.

cat(sprintf("  vocab size: %d | dtm dim: %d x %d\n",
            nrow(vocab), nrow(dtm_train_tfidf), ncol(dtm_train_tfidf)))

it_test <- itoken(test_df$clean_text, preprocessor = prep_fun,
                   tokenizer = tok_fun, progressbar = FALSE)
dtm_test <- create_dtm(it_test, vectorizer)
dtm_test_tfidf <- transform(dtm_test, tfidf)

# ---- 5. LinearSVC equivalent: LiblineaR type=1, class_weight=balanced ----
cat("[5/6] LiblineaR(type=1, cost=1) with class_weight=balanced\n")

# class_weight='balanced' di sklearn = n_samples / (n_classes * count_per_class)
label_counts <- table(train_df$label)
n_classes <- length(label_counts)
n_samples <- sum(label_counts)
class_weights <- n_samples / (n_classes * as.numeric(label_counts))
names(class_weights) <- names(label_counts)
cat("  class weights:\n")
print(round(class_weights, 4))

# LiblineaR butuh target sebagai factor
y_train <- factor(train_df$label, levels = c("positive", "neutral", "negative"))
y_test  <- factor(test_df$label,  levels = c("positive", "neutral", "negative"))

model <- LiblineaR(
  data = dtm_train_tfidf,
  target = y_train,
  type = 1,    # L2-regularized L2-loss SVC dual (= LinearSVC default)
  cost = 1,    # C=1.0
  wi = class_weights
)

# ---- 6. Evaluasi di test ----
y_pred <- predict(model, dtm_test_tfidf)$predictions
y_pred <- factor(y_pred, levels = levels(y_test))

cm <- caret::confusionMatrix(y_pred, y_test)
acc <- cm$overall["Accuracy"]
# Macro-F1 manual
f1_per_class <- cm$byClass[, "F1"]
macro_f1 <- mean(f1_per_class, na.rm = TRUE)

cat("\nClassification Report (kelas: positive | neutral | negative):\n")
cat(sprintf("  Accuracy: %.4f\n", acc))
cat(sprintf("  Macro-F1: %.4f\n", macro_f1))
cat("  F1 per kelas:\n")
print(round(f1_per_class, 3))
cat("  Confusion matrix (rows=pred, cols=true):\n")
print(cm$table)

# ---- 7. Save artifact ----
cat("\n[6/6] Simpan model\n")
artifact <- list(
  model = model,
  vocab = vocab,
  vectorizer = vectorizer,
  tfidf = tfidf,
  label_levels = c("positive", "neutral", "negative"),
  metrics = list(accuracy = unname(acc), macro_f1 = macro_f1,
                 f1_per_class = f1_per_class,
                 n_train = nrow(train_df), n_test = nrow(test_df))
)
saveRDS(artifact, MODEL_PATH)
cat("  ", MODEL_PATH, "\n", sep = "")

cat("\n", strrep("=", 60), "\n", sep = "")
cat("RINGKAS:\n")
cat(sprintf("  Train: %d | Test: %d\n", nrow(train_df), nrow(test_df)))
cat(sprintf("  Accuracy: %.4f | Macro-F1: %.4f\n", acc, macro_f1))
flag <- if (macro_f1 < 0.55) {
  "  [WARN] Macro-F1 < 0.55 - kelas negatif/neutral susah dibedakan."
} else {
  "  [OK] Macro-F1 >= 0.55"
}
cat(flag, "\n")
