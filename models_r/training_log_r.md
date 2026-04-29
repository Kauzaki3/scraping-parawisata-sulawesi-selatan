# Training Log — Versi R (untuk dashboard Shiny)

**Tanggal**: 2026-04-27
**Dataset**: `dataset_sulsel_cleaned.csv` (1.888 baris, 101 destinasi, 1.571 user unik)
**R**: 4.4.1 (paket: ranger, LiblineaR, text2vec, caret)

Versi R ini paralel dengan model Python di `models/` — sengaja dibuat *native* R agar bisa di-load langsung dari Shiny tanpa `reticulate`.

---

## 1. Random Forest — `rf_rating.rds`

| Metrik | RF (R, ranger) | RF (Python, sklearn) | Baseline mean |
|--------|----------------|----------------------|---------------|
| RMSE | **0,7526** | 0,686 | 0,9485 |
| MAE | 0,5078 | 0,424 | 0,7034 |
| R² | **0,3677** | 0,346 | -0,0041 |
| Improvement vs baseline | **+20,65%** | +19,1% | — |

**Top 5 feature importance** (R, normalized):
1. `loc_avg_rating_loo` — 0,3281
2. `loc_pct_positive_loo` — 0,2291
3. `kabupaten_freq` — 0,1348
4. `user_avg_rating_loo` — 0,1295
5. `loc_n_reviews_loo` — 0,0561

Konsisten dengan versi Python (top 4 fitur sama, urutan 3–4 ditukar). Improvement sedikit lebih baik karena ranger pakai split rule "variance reduction" yang berbeda nuansa dari sklearn.

**Train/Test**: 1.511 / 377 (stratify by rating, seed=42).

**Artefak**:
- `models_r/rf_rating.rds` — list(model, feature_names, kab_freq, cat_levels, global_mean, global_pct_pos, metrics)
- `models_r/feature_importance.csv` — 13 fitur, sorted desc

**Cara load di Shiny**:
```r
art <- readRDS("models_r/rf_rating.rds")
predict(art$model, data = X_new)$predictions  # X_new harus punya kolom art$feature_names
```

---

## 2. SVM Sentiment — `svm_sentiment.rds`

| Metrik | SVM (R, LiblineaR) | SVM (Python, sklearn LinearSVC) |
|--------|--------------------|----------------------------------|
| Accuracy | 0,8842 | 0,887 |
| Macro-F1 | **0,5528** *(lihat catatan)* | 0,392 |
| F1 positive | 0,943 | 0,941 |
| F1 neutral | 0,162 | 0,125 |
| F1 negative | **NaN** | 0,111 |

⚠️ **Catatan penting**: Macro-F1 R = 0,5528 *menyesatkan*. F1 negative = NaN (caret tidak bisa hitung F1 saat 0 true positive di kelas itu) → `mean(..., na.rm=TRUE)` skip kelas negatif, jadi macro-F1 efektif hanya rata-rata 2 kelas (pos + neu). Versi Python sklearn pakai konvensi "F1 = 0 saat undefined" → macro = (0,941 + 0,125 + 0,111)/3 = 0,39.

**Apel-ke-apel**: kalau pakai konvensi sklearn (F1=0 saat NaN), macro-F1 R = (0,943 + 0,162 + 0)/3 = **0,368** — jadi sama saja dengan Python. Jangan klaim "model R lebih baik" di laporan.

**Confusion matrix** (rows=pred, cols=true):
```
              positive  neutral  negative
positive         333       22       13
neutral            5        3        2
negative           0        2        0
```

Kelas negatif tidak ada satupun yang benar diprediksi → konsisten dengan diagnosis Python: rating-based pseudo-label tidak presisi untuk distinguishing negative.

**Train/Test**: 1.524 / 380 (stratify by label, seed=42; +22 seed examples hardcode).

**Artefak**:
- `models_r/svm_sentiment.rds` — list(model, vocab, vectorizer, tfidf, label_levels, metrics)

**Cara load di Shiny**:
```r
art <- readRDS("models_r/svm_sentiment.rds")
prep <- function(x) tolower(x)
it <- text2vec::itoken(text_baru, preprocessor = prep,
                       tokenizer = text2vec::word_tokenizer, progressbar = FALSE)
dtm <- text2vec::create_dtm(it, art$vectorizer)
dtm_tfidf <- text2vec::transform(dtm, art$tfidf)
predict(art$model, dtm_tfidf)$predictions
```

---

## 3. Yang Belum Di-port ke R

KMeans dan LDA tetap pakai output Python (CSV pre-compute) karena dashboard hanya butuh hasilnya, bukan inference real-time:
- `models/destinasi_clusters.csv` (klaster per destinasi) — siap di-load via `read_csv` di Shiny
- `models/topic_per_destinasi.csv`, `models/topic_per_month.csv`, `models/topic_keywords.txt` — siap di-load

Tidak perlu retrain di R.

---

## 4. Status Akhir untuk Dashboard

| Komponen Dashboard | Sumber Data |
|--------------------|-------------|
| Peta Klaster Destinasi | `models/destinasi_clusters.csv` (Python pre-compute) |
| Word Cloud Topik + Tren | `models/topic_per_destinasi.csv` + `models/topic_per_month.csv` (Python) |
| "Kecocokan Anda XX%" (RF) | `models_r/rf_rating.rds` (R native, runtime) |
| Sentimen Real-time (SVM) | `models_r/svm_sentiment.rds` (R native, runtime) |
| Hidden Gems / Butuh Perhatian | derivasi dari `destinasi_clusters.csv` |
| Statistik Kabupaten (BPS) | `master_dashboard_data.csv` |

Semua siap untuk Fase 2 (scaffold `app.R` bs4Dash).
