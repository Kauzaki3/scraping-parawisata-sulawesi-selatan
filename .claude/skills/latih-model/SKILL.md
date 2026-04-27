---
name: latih-model
description: Latih model ML untuk dashboard pariwisata Sulsel sesuai kerangka 5-metode — Unsupervised (K-Means klaster destinasi, LDA topic modeling ulasan) + Supervised (Random Forest predicted rating, SVM sentimen baseline, BERT sentimen deep). Gunakan saat user ingin training/evaluasi model dari `dataset_sulsel_cleaned.csv` untuk fitur dashboard (peta klaster destinasi, word cloud topik trending, "Kecocokan Anda 95%", grafik sentimen real-time).
---

# Latih Model ML untuk Dashboard Pariwisata Sulsel

Skill ini menangani 5 mode sesuai kerangka instruktur: **2 Unsupervised** (eksplorasi/segmentasi) + **3 Supervised** (prediksi/klasifikasi). Pilih mode sesuai permintaan user. Jika user tidak menyebut mode, **tanyakan dulu** sebelum lanjut.

## Peta Mode → Output Dashboard

| Paradigma | Mode | Tujuan | Output Dashboard | Artefak |
|-----------|------|--------|------------------|---------|
| Unsupervised | `kmeans` | Klaster destinasi 24 Kab/Kota | "Peta Sebaran Klaster Destinasi" | `models/kmeans_destinasi.pkl`, `models/destinasi_clusters.csv` |
| Unsupervised | `lda` | Topic modeling ulasan | "Word Cloud Topik Trending" + tren bulanan | `models/lda_model.pkl`, `models/topic_per_destinasi.csv`, `models/topic_per_month.csv` |
| Supervised | `rf` | Predicted rating user × destinasi | "Destinasi Cocok untuk Anda 95%" | `models/rf_rating.pkl`, `models/feature_importance.csv` |
| Supervised | `svm` | Klasifikasi sentimen (baseline) | "Grafik Sentimen Real-time" | `models/svm_sentiment.pkl` |
| Supervised | `bert` | Klasifikasi sentimen (deep) | "Grafik Sentimen Real-time" akurasi tinggi | `models/bert_sentiment/` (HF format) |

Mode `bundle`: jalankan kelimanya berurutan (untuk laporan akhir / sidang).

---

## Pre-Flight Wajib (semua mode)

1. **Cek file input**: `dataset_sulsel_cleaned.csv` harus ada di working dir. Kalau tidak, jalankan dulu `py preprocess_pariwisata.py`.
2. **Validasi minimal**:
   - Total baris ≥ 500 (untuk `bert` ≥ 2000 ideal — kalau kurang, peringatkan risk overfit).
   - `clean_text` non-kosong ≥ 80%.
   - Untuk `rf`: persentase user dengan ≥ 2 ulasan harus > 10%. Kalau di bawah, peringatkan model akan condong jadi "popularity predictor".
3. **Buat folder output**: `mkdir -p models`
4. **Cek dependency** sesuai mode (tabel di bawah). **Jangan auto-install** package besar tanpa konfirmasi user.
5. **Catat metadata run**: tanggal, mode, dataset hash sha256, metrik utama → append ke `models/training_log.md`.

### Dependency per Mode

| Mode | Wajib | Cek | Opsional |
|------|-------|-----|----------|
| `kmeans` | `scikit-learn pandas joblib` | `py -c "import sklearn"` | `matplotlib` (plot elbow & PCA 2D) |
| `lda` | `scikit-learn pandas joblib` | `py -c "import sklearn"` | `Sastrawi` (stopwords ID), `wordcloud` |
| `rf` | `scikit-learn pandas joblib` | `py -c "import sklearn"` | `xgboost` (alternatif lebih akurat) |
| `svm` | `scikit-learn pandas joblib` | `py -c "import sklearn"` | — |
| `bert` | `transformers torch datasets accelerate` (~2 GB) | `py -c "import transformers"` | GPU CUDA |

**Catatan environment Windows**: di mesin ini `python` ke-redirect ke Microsoft Store alias. Gunakan `py` (Python launcher) untuk semua perintah. Confirmed working: Python 3.12.2 di `C:\Users\ZAKI\AppData\Local\Programs\Python\Python312\`.

GPU (untuk `bert`): cek `py -c "import torch; print(torch.cuda.is_available())"`. Tanpa GPU, fine-tuning IndoBERT di CPU ≈ 1–3 jam untuk 2000 ulasan, 3 epoch.

---

## Mode 1: `kmeans` — Klaster Destinasi (Unsupervised)

**Tujuan dashboard**: "Peta Sebaran Klaster Destinasi" — bantu turis pilih *tipe* liburan (Bahari Premium / Budaya / Alam Terpencil / Wisata Kota dll).

### Langkah

1. Load `dataset_sulsel_cleaned.csv` (`encoding='utf-8-sig'`). Aggregate per `location_name`:
   - `avg_rating` (mean rating)
   - `n_reviews` (popularitas)
   - `pct_positive_rating` (% rating ≥ 4)
   - `pct_negative_rating` (% rating ≤ 2)
   - One-hot `location_category` (Budaya/Alam/Bahari/Sejarah/Religi/Hiburan)
   - Frequency-encode `kabupaten_kota` (24 Kab/Kota Sulsel)
2. **Standardisasi WAJIB** dengan `StandardScaler` — KMeans sensitif skala (`n_reviews` 1–500 vs `avg_rating` 1–5).
3. **Pilih K**: jalankan KMeans untuk K=2..8, hitung **silhouette score** + **inertia (elbow)**. Default rekomendasi K=4 (sesuai kerangka dosen), tapi laporkan K terbaik dari silhouette.
4. Fit final dengan K terpilih: `KMeans(n_clusters=K, random_state=42, n_init=10)`.
5. **Interpret klaster**: untuk setiap klaster, hitung mean tiap fitur + tampilkan top 3 destinasi terdekat ke centroid → user beri label deskriptif manual.
6. Simpan:
   - `models/kmeans_destinasi.pkl` (model + scaler dalam satu pickle dict)
   - `models/destinasi_clusters.csv` (kolom: `location_name, kabupaten_kota, location_category, cluster_id, distance_to_centroid`)

### Output ke User

```
✅ K-Means Klaster Destinasi
- K terpilih: 4 (silhouette=0.XX, inertia=XX)
- Distribusi: Klaster 0 (X dest) | 1 (Y) | 2 (Z) | 3 (W)
- Sample tiap klaster (top-3 terdekat ke centroid):
  Klaster 0 (avg_rating=4.X, kategori dominan=Bahari): Tanjung Bira, Pantai Apparalang, Pulau Samalona
  Klaster 1 (...)
- Artefak: models/kmeans_destinasi.pkl, models/destinasi_clusters.csv
```

### Anti-Pattern
- Jangan skip `StandardScaler` — KMeans akan didominasi `n_reviews`.
- Jangan paksa K=4 kalau silhouette mengarah ke K lain. Laporkan keduanya, biar user putuskan.
- Jangan auto-label klaster ("Bahari Premium" dll) — selalu tampilkan fitur mentah, user yang labeli.

---

## Mode 2: `lda` — Topic Modeling Ulasan (Unsupervised)

**Tujuan dashboard**: Word Cloud topik trending + tren topik per bulan.

### Langkah

1. Load `clean_text` dari `dataset_sulsel_cleaned.csv`. Buang baris kosong / < 5 token.
2. **Stopwords**:
   - Default: list manual `STOPWORDS_ID` inline (~150 kata: yang, di, ke, dari, pada, untuk, dengan, dan, atau, ini, itu, juga, sangat, banget, bgt, sih, lah, kok, nya, lebih, paling, sekali, banyak, sedikit, ada, tidak, tdk, tak, ga, gak, gk, sudah, udah, masih, akan, sebagai, oleh, jadi, kalau, kalo, klo, jika, karena, krn, bisa, gimana, gmn, dll).
   - Opsional: kalau `Sastrawi` tersedia, pakai stopword removernya. Sarankan install ke user, **jangan auto-install**.
3. **Vectorize**: `CountVectorizer(max_df=0.9, min_df=5, max_features=2000, stop_words=STOPWORDS_ID)`. LDA prefer count, **bukan TF-IDF**.
4. **Pilih n_topics**: coba [5, 8, 10, 12], evaluasi dengan **perplexity** (`lda.perplexity()`). Default n_topics=8.
5. Train: `LatentDirichletAllocation(n_components=n_topics, learning_method='batch', random_state=42, max_iter=20)`.
6. **Output topik**: untuk tiap topik, ambil top 10 kata. **Jangan auto-label** — tampilkan kata mentah.
7. **Distribusi per destinasi**: hitung `transform()` rata-rata per `location_name` → topik dominan tiap destinasi.
8. **Tren bulanan**: parse `review_date`. Catatan: sebagian baris masih format relative ("2 bulan lalu") — buang atau coba parse heuristik. Groupby bulan × topik.
9. Simpan:
   - `models/lda_model.pkl` (model + vectorizer dalam satu pickle dict)
   - `models/topic_per_destinasi.csv`
   - `models/topic_per_month.csv`
   - `models/topic_keywords.txt` (untuk Word Cloud frontend)

### Output ke User

```
✅ LDA Topic Modeling
- Dokumen: X | Vocab: Y | n_topics=8 | Perplexity: 0.XX
- Top words per topik (user yang labeli):
  Topik 0: pantai, pasir, sunset, indah, ombak, biru, bersih, ...
  Topik 1: macet, parkir, jauh, jalan, akses, sulit, ...
  Topik 2: kopi, harga, mahal, enak, tempat, nongkrong, ...
  ...
- Top destinasi per topik:
  Topik 0 → Tanjung Bira, Pantai Apparalang, ...
- Artefak: models/lda_model.pkl, models/topic_per_destinasi.csv, models/topic_per_month.csv
```

### Anti-Pattern
- **Jangan pakai TF-IDF untuk LDA** — secara matematis tidak cocok, hasil topik kacau.
- Jangan biarkan `min_df=1` — topik akan didominasi typo & kata langka.
- Jangan klaim auto-label topik — tampilkan kata mentah, validasi domain ke user.

---

## Mode 3: `rf` — Predicted Rating (Supervised, Random Forest / XGBoost)

**Tujuan dashboard**: "Destinasi Cocok untuk Anda 95%" — prediksi rating yang user akan kasih ke destinasi tertentu.

### Pre-check Tambahan

- Hitung **% user dengan ≥ 2 ulasan**. Untuk dataset 1888 ini rata-rata 1,2 ulasan/user → kemungkinan < 10%. Peringatkan user sebelum lanjut: model akan dominan oleh fitur destinasi, bukan personalisasi user.
- Saran ke user: kalau ingin RF/XGBoost yang benar-benar personalized, scrape ulang untuk dapatkan user dengan riwayat lebih panjang.

### Langkah

1. Load `dataset_sulsel_cleaned.csv`. Buang baris dengan `rating` null.
2. **Feature engineering** (hindari leakage — pakai leave-one-out untuk fitur user):
   - **User features** (compute di train, transfer ke test; user baru → pakai global mean):
     - `user_avg_rating` (rata-rata rating historis user **kecuali ulasan target**)
     - `user_n_reviews` (jumlah ulasan historis)
     - `user_top_category` (kategori paling sering)
   - **Destinasi features**:
     - `loc_avg_rating`, `loc_n_reviews`, `loc_pct_positive`
     - One-hot `location_category`
     - Frequency-encode `kabupaten_kota`
   - **Interaksi**:
     - `user_likes_category` (1 kalau user pernah review kategori sama & kasih ≥ 4)
3. **Split**: 80/20 stratify by rating bucket, `random_state=42`. Sarankan ke user opsi **leave-one-user-out** untuk evaluasi rekomendasi yang lebih realistis (untuk user dengan ≥ 3 ulasan).
4. **Model default**: `RandomForestRegressor(n_estimators=300, max_depth=12, min_samples_leaf=5, random_state=42, n_jobs=-1)`.
5. **Alternatif** kalau user minta `xgboost`: `XGBRegressor(n_estimators=500, max_depth=6, learning_rate=0.05, random_state=42)`. Perlu `pip install xgboost` — **konfirmasi dulu**.
6. Evaluasi: **RMSE**, **MAE**, **R²** di test set. Baseline pembanding: predict global mean rating. Kalau RF tidak jauh lebih baik dari baseline → fitur lemah.
7. Simpan:
   - `models/rf_rating.pkl` (model + feature pipeline + encoders dalam satu pickle dict)
   - `models/feature_importance.csv` (sorted desc)

### Output ke User

```
✅ Random Forest Predicted Rating
- Train: X | Test: Y
- RMSE: 0.XX | MAE: 0.XX | R²: 0.XX
- Baseline (global mean) RMSE: 0.XX → improvement: XX%
- Top 5 fitur paling penting:
  1. loc_avg_rating (importance=0.XX)
  2. user_avg_rating (0.XX)
  3. ...
- Artefak: models/rf_rating.pkl, models/feature_importance.csv
```

Flag jika **R² < 0,1** atau RMSE tidak lebih baik dari baseline → sarankan tambah ulasan per user dulu.

### Anti-Pattern
- **Leakage `user_avg_rating`**: jangan compute dengan include rating target. Pakai leave-one-out — exclude ulasan target saat agregat.
- Jangan bikin fitur "user × destination cosine similarity" sebagai input RF — itu sudah CF, dan dataset terlalu sparse.
- Jangan pakai `max_depth=None` (default) — overfit cepat di 1888 baris.
- Jangan hapus mode ini meskipun warning data sparse — tetap dilatih sebagai bukti pipeline berfungsi, eksplisit catat keterbatasan di laporan.

---

## Mode 4: `svm` — Klasifikasi Sentimen (Supervised, Baseline)

**Tujuan dashboard**: "Grafik Sentimen Real-time" — apakah destinasi sedang turun kualitas layanan.

### Langkah

1. Load `dataset_sulsel_cleaned.csv`. **Buat label**:
   - **Pseudo-label dari rating** (default): 4–5 → `positive`, 1–2 → `negative`, 3 → `neutral`.
   - **Atau** pakai kolom `label_manual` kalau user sudah hand-label sebagian (skill auto-detect kolom ini).
   - Tetap sertakan 22 contoh hardcode dari `build_model.py:13-35` sebagai seed kuat.
2. **Cek class imbalance**: dataset 1888 ini punya ~90% positive, ~7% neutral, ~3% negative. **Wajib** pakai `class_weight='balanced'`.
3. Train/test split 80/20, `stratify=y`, `random_state=42`.
4. Pipeline:
   ```python
   from sklearn.feature_extraction.text import TfidfVectorizer
   from sklearn.svm import LinearSVC
   from sklearn.pipeline import Pipeline

   pipe = Pipeline([
       ('tfidf', TfidfVectorizer(max_features=10000, ngram_range=(1,2), min_df=2, sublinear_tf=True)),
       ('clf', LinearSVC(C=1.0, class_weight='balanced'))
   ])
   ```
5. Fit, evaluasi: `classification_report` + confusion matrix.
6. Simpan: `joblib.dump(pipe, 'models/svm_sentiment.pkl')`.

### Output ke User

```
✅ SVM Sentiment Model
- Train: X | Test: Y
- Accuracy: 0.XX | Macro-F1: 0.XX
- Per-kelas F1: pos=0.XX neg=0.XX neu=0.XX
- Confusion matrix: [[...]]
- Artefak: models/svm_sentiment.pkl
```

Flag jika **Macro-F1 < 0,55** (threshold ketat karena negatif kecil) → sarankan hand-label minimal 200 ulasan negatif untuk evaluasi proper.

### Anti-Pattern
- Jangan pakai `SVC(kernel='linear')` — `LinearSVC` 10–100× lebih cepat, hasil setara.
- Jangan skip `class_weight='balanced'` — kelas negatif F1 akan jadi 0.
- Jangan tune C di test set — pakai cross-validation di train.

---

## Mode 5: `bert` — Klasifikasi Sentimen (Supervised, Deep)

**Tujuan dashboard**: sama dengan `svm` tapi akurasi lebih tinggi untuk publikasi akademik.

**Default model**: `indobenchmark/indobert-base-p1` (alternatif: `indolem/indobert-base-uncased`).

### Langkah

1. Labeling: sama seperti `svm` (rating-based pseudo-label, atau `label_manual` kalau ada). **Peringatkan**: dataset 1888 di bawah threshold ideal BERT (2000) → risk overfit.
2. Train/val/test 70/15/15, `stratify`, `random_state=42`, `transformers.set_seed(42)`.
3. Tokenize: `AutoTokenizer.from_pretrained(model_name)`, `max_length=128`, `truncation=True`, `padding='max_length'`.
4. Training arguments:
   ```python
   epochs=3, batch_size=16,             # turunkan ke 8 atau 4 jika OOM
   learning_rate=2e-5, weight_decay=0.01, warmup_ratio=0.1,
   eval_strategy='epoch', save_strategy='epoch',
   load_best_model_at_end=True, metric_for_best_model='f1_macro',
   greater_is_better=True, seed=42,
   logging_dir='./logs', report_to='none',
   ```
5. `Trainer` dari `transformers`. Compute metrics: accuracy + macro-F1 + per-kelas F1.
6. Simpan **model + tokenizer**:
   ```python
   trainer.save_model('models/bert_sentiment')
   tokenizer.save_pretrained('models/bert_sentiment')
   ```

### Sebelum Mulai
- Konfirmasi user: install `transformers torch datasets accelerate` (~2 GB), durasi (CPU 1–3 jam, GPU 5–20 menit untuk 1888 ulasan).
- Disk space: model BERT base ~500 MB.
- Jalankan dengan `Bash run_in_background: true`, redirect ke `bert_train.log`.

### Output ke User

```
✅ BERT Sentiment Model
- Best epoch: N | Val Macro-F1: 0.XX
- Test Accuracy: 0.XX | Macro-F1: 0.XX
- Per-kelas F1: pos=0.XX neg=0.XX neu=0.XX
- Confusion matrix: [[...]]
- Artefak: models/bert_sentiment/ (tokenizer + model)
```

### Anti-Pattern
- Jangan train BERT di CPU dengan dataset > 10k tanpa peringatkan durasi.
- Jangan skip `load_best_model_at_end=True` — tanpa ini, model akhir = epoch terakhir (bukan terbaik).
- Jangan tune hyperparameter di test set.
- OOM: turunkan `batch_size` (16 → 8 → 4), atau pakai `gradient_accumulation_steps=4` daripada terus turun batch.

---

## Mode `bundle` — Jalankan 5 Berurutan

Untuk akhir riset / sidang. Urutan default: `kmeans` → `lda` → `svm` → `rf` → `bert`.

1. Pre-flight semua mode dulu (gagal-cepat kalau ada blocker).
2. Jalankan `kmeans` & `lda` (cepat, < 5 menit).
3. Jalankan `svm` (< 1 menit).
4. Jalankan `rf` (1–5 menit).
5. **Konfirmasi user** untuk lanjut `bert` (mahal: ~2 GB install + 1–3 jam CPU). Kalau tidak, stop di sini dengan ringkasan 4 mode.
6. Tulis ringkasan semua metrik ke `models/bundle_summary.md`.

---

## Setelah Training (semua mode)

1. **Jangan otomatis update `build_model.py`**. Tanyakan ke user mau:
   - **Diganti total** dengan pipeline baru, ATAU
   - **Bikin file terpisah** per mode (`train_kmeans.py`, `train_lda.py`, `train_rf.py`, `train_svm.py`, `train_bert.py`).
2. Setelah `svm`/`bert` siap: tawarkan re-run aggregation untuk update `master_dashboard_data.csv` (logika gabung BPS di `build_model.py:74-96` masih reusable).
3. Append ringkasan ke `models/training_log.md`:
   ```
   ## 2026-04-26 14:30 — mode=svm
   - dataset: dataset_sulsel_cleaned.csv (1888 baris, sha256=...)
   - macro-F1: 0.XX | accuracy: 0.XX
   - artefak: models/svm_sentiment.pkl
   ```

## Anti-Pattern Umum

Jangan:
- Pakai `python` di Windows ini — pakai `py` (Microsoft Store alias memblokir `python`).
- Auto-install package besar (`transformers` ~2 GB, `xgboost` ~200 MB) — selalu konfirmasi user.
- Skip train/test split. `build_model.py` lama melakukan ini — jangan diulang.
- Hardcode random seed beda-beda per run — `random_state=42` & `seed=42` konsisten.
- Simpan model di root project — selalu ke `models/`.
- Klaim "model siap pakai" tanpa eval set proper.
- Auto-label klaster KMeans atau topik LDA — selalu serahkan interpretasi ke user (domain expert).

## Catatan Teknis

- **Encoding CSV**: `utf-8-sig` (sama dengan output scraper).
- **Python launcher**: gunakan `py`, bukan `python` (Windows MS Store alias issue di mesin user ini).
- **Reproducibility**: `random_state=42` di sklearn, `seed=42` di transformers, `np.random.seed(42)`.
- **Class imbalance**: dataset 1888 ulasan ~90% positive — semua model klasifikasi sentimen wajib pakai class weighting / metric per-kelas (jangan cuma accuracy).
- **Sparsity user**: rata-rata 1,2 ulasan/user → CF tidak feasible, RF hanya bisa belajar dari fitur destinasi. Eksplisit catat di laporan.
- **Dataset hash**: hitung sha256 file CSV → masuk ke `training_log.md` untuk audit trail antar-run.
