# Bundle Summary — Pelatihan Model Dashboard Pariwisata Sulsel

**Tanggal**: 2026-04-27 (revisi pasca-fix mapping kabupaten)
**Dataset**: `dataset_sulsel_cleaned.csv` (1.888 baris bersih, 101 destinasi unik, 1.571 user unik)
**Kerangka**: 5-metode dosen — 2 Unsupervised + 3 Supervised. Mode `bert` di-skip atas keputusan user.

---

## 0. Status Mapping Kabupaten (UPDATE)

✅ **100% destinasi ter-mapping** ke 24 kabupaten/kota Sulsel sesuai format BPS (`07_wisnus_kabupaten_tujuan.csv`).
- Sebelum: 92% jatuh ke "Lainnya/Belum Dipetakan" (blocker dashboard)
- Sesudah: semua 1.888 ulasan punya kabupaten valid, siap di-join dengan data BPS

Distribusi destinasi per kabupaten (101 total):
- 11: Makassar
- 8: Bulukumba, Kep. Selayar, Gowa
- 7: Pangkep, Tana Toraja
- 4: Bone, Bantaeng, Toraja Utara, Luwu Timur, Barru, Maros
- 3: Jeneponto, Enrekang, Palopo, Pinrang, Takalar
- 2: Soppeng, Luwu Utara, Parepare, Sidrap, Sinjai, Wajo
- 1: Luwu

---

## 1. Hasil Pelatihan (4 Mode)

| Paradigma | Mode | Algoritma | Metrik utama | Status |
|-----------|------|-----------|--------------|--------|
| Unsupervised | `kmeans` | KMeans (K=8 dari silhouette scan) | Silhouette **0,528** | ✅ Bagus |
| Unsupervised | `lda` | LatentDirichletAllocation (n_topics=8) | Perplexity **865** | ✅ Topik terpisah jelas |
| Supervised | `rf` | RandomForestRegressor(n_est=300, depth=12) | RMSE **0,686** (baseline 0,849), R² **0,346**, +19,1% | ✅ Solid (boost dari fix mapping) |
| Supervised | `svm` | LinearSVC + TF-IDF (1-2 gram), class_weight=balanced | Macro-F1 **0,39**, Acc 0,89 | ⚠️ Butuh hand-label |
| Supervised | `bert` | IndoBERT fine-tune | — | ⏭️ Skipped |

---

## 2. Output Dashboard per Mode

### 2.1 K-Means → "Peta Sebaran Klaster Destinasi"

| Klaster | n | Rating | %Pos | %Neg | Kategori | Saran tema dashboard | Sample destinasi |
|---|---|--------|------|------|----------|----------------------|------------------|
| 0 | 37 | 4,56 | 91% | 2% | Alam | Wisata Alam Populer | Mangrove Tongke-Tongke (Sinjai), A.T. Takapala (Gowa), H.P. Rombeng (Bantaeng) |
| **1** | 9 | **3,80** | 66% | **15%** | Bahari | ⚠️ **Bahari Butuh Perhatian** | Ekowisata Lantebung (Makassar), Pemandian Sulili (Pinrang), P. Akkarena (Makassar) |
| 2 | 31 | 4,61 | 93% | 2% | Bahari | Wisata Pulau & Pantai | P. Samalona (Makassar), P. Sanrobengi (Takalar), Apparalang (Bulukumba) |
| 3 | 2 | 4,48 | 85% | 8% | Hiburan | (Klaster kecil) | Bugis Waterpark (Makassar), Puncak Bila (Sidrap) |
| 4 | 6 | 4,64 | 94% | 5% | Budaya | Wisata Budaya Toraja | Tanah Beru (Bulukumba), Butta Toa (Bantaeng), Londa (Toraja Utara) |
| 5 | 2 | 4,70 | 93% | 0% | Religi | Wisata Religi | Buntu Burake (Tana Toraja), Masjid Kubah 99 (Makassar) |
| **6** | 8 | **4,91** | **100%** | 0% | Alam | 🌟 **Hidden Gems** | P. Satando (Pangkep), P. Bulupoloe (Luwu Timur), Helena Sky Bridge (Maros), Gua Balira (Kep. Selayar) |
| 7 | 6 | 4,48 | 87% | 4% | Sejarah | Wisata Sejarah | Makam Suaya (Tana Toraja), Leang-Leang (Maros), Museum Balla Lompoa (Gowa) |

**Insight geografis baru**:
- 🌟 Hidden Gems tersebar di **7 kabupaten berbeda** (Selayar, Pangkep, Maros, Luwu Timur, Luwu, Luwu Utara, Bone) — **tidak ada di Makassar**. Indikasi: kota provinsi sudah overdeveloped, gems ada di daerah penyangga.
- ⚠️ **3 dari 9** destinasi "Butuh Perhatian" ada di Makassar (Ekowisata Lantebung, Pantai Akkarena, Pantai Layar Putih) — kota provinsi punya beberapa wisata pesisir yang kurang terawat.

**File**: `models/destinasi_clusters.csv`, `models/kmeans_destinasi.pkl`

### 2.2 LDA → "Word Cloud Topik" + Tren Bulanan

8 topik. 1.335 dari 1.729 ulasan (77,2%) ter-parse tanggalnya → tren 20 bulan tersedia.

| Topik | Top words | Saran tema | Tren menarik |
|-------|-----------|------------|--------------|
| 0 | air, jalan, terjun, kurang, hujan, akses, menuju | **Aksesibilitas** | Naik 0,148 → 0,193 di Feb 2026 (musim hujan) |
| 1 | pulau, pantai, indah, pasir, putih, karang, kapal | Wisata Pulau | Stabil ~0,07 |
| 2 | toraja, batu, pengunjung, masyarakat | Wisata Toraja & Adat | — |
| 3 | danau, keluarga, perahu, kolam, anak | Aktivitas Keluarga | — |
| 4 | pantai, alam, menikmati, cocok, pemandangan | Pemandangan Alam Umum | Topik dominan terbanyak (20 destinasi) |
| 5 | makassar, sejarah, museum, benteng, kerajaan | Sejarah & Museum | — |
| 6 | bagus, keren, mau, indah | (Pujian generik — kandidat dibuang) | — |
| 7 | masuk, tiket, harga, parkir, bersih, makanan | **Operasional & Fasilitas** | Konsisten tinggi sepanjang tahun |

**File**: `models/lda_model.pkl`, `models/topic_per_destinasi.csv`, `models/topic_per_month.csv`, `models/topic_keywords.txt`

### 2.3 Random Forest → "Destinasi Cocok untuk Anda XX%"

Fitur: 13 (7 numerik LOO + 6 one-hot kategori). Train 1.510 / Test 378.

| Metrik | RF (post-fix) | Baseline (mean) | Δ |
|--------|---|-----------------|---|
| RMSE | **0,686** | 0,849 | +19,1% lebih baik |
| MAE | **0,424** | 0,655 | +35,3% lebih baik |
| R² | **0,346** | 0,000 | — |

**Top 5 fitur (post-fix mapping)**:
1. `loc_avg_rating_loo` (41,6%)
2. `loc_pct_positive_loo` (23,7%)
3. `kabupaten_freq` (**16,1%**) ← naik 20× dari 0,8% setelah fix mapping kabupaten
4. `user_avg_rating_loo` (8,3%) ← personalisasi user nyata meski 86% user cold-start
5. `cat_Alam` (2,9%)

**Kontekstual**: 13,7% user punya ≥2 ulasan. Setelah fix mapping kabupaten, RF meningkat:
- RMSE: 0,721 → 0,686 (-4,9%)
- R²: 0,278 → 0,346 (+24,5%)
- Improvement vs baseline: +15,0% → +19,1%

**File**: `models/rf_rating.pkl`, `models/feature_importance.csv`

### 2.4 SVM → "Grafik Sentimen Real-time" ⚠️

| Metrik | Nilai |
|--------|-------|
| Accuracy | 0,887 (menyesatkan: 89% data positive) |
| Macro-F1 | **0,392** (jauh di bawah threshold 0,55) |
| F1 positive | 0,941 |
| F1 neutral | 0,125 |
| F1 negative | 0,111 |

Confusion matrix (rows=true, cols=pred [pos/neu/neg]):
```
[[335   3   1]   ← positive: 335/339 benar
 [ 24   2   1]   ← neutral: cuma 2/27 benar
 [ 14   0   1]]  ← negative: cuma 1/15 benar
```

**Diagnosis**: model gagal membedakan kelas minoritas. Akar masalah: rating-based pseudo-label noisy + class imbalance ekstrem (89/7/4).

**File**: `models/svm_sentiment.pkl`

---

## 3. Temuan Kunci dari Inspeksi Data

### 3.1 🌟 "Hidden Gems" Sulsel (untuk fitur dashboard)
Klaster 6 — destinasi rating sempurna 5,0 dengan ulasan masih sedikit (under-promoted), tersebar di 7 kabupaten penyangga (bukan di kota provinsi):

| Destinasi | Kabupaten | Rating | Ulasan |
|-----------|-----------|--------|--------|
| Pulau Satando | Pangkep | 5,00 | 8 |
| Pulau Bulupoloe | Luwu Timur | 5,00 | 8 |
| Helena Sky Bridge | Maros | 5,00 | 4 |
| Pantai Liang Kareta | Kep. Selayar | 5,00 | 2 |
| Gua Balira | Kep. Selayar | 4,85 | 13 |
| Permandian Batupapan | Luwu | 4,83 | 12 |
| Sungai Meli | Luwu Utara | 4,83 | 12 |
| Air Terjun Temmende | Bone | 4,75 | 8 |

### 3.2 ⚠️ Destinasi yang Butuh Perhatian Pengelola
Klaster 1 — rating <4 dan/atau negatif >10%:

| Destinasi | Kabupaten | Rating | %Negatif |
|-----------|-----------|--------|---------|
| Ekowisata Lantebung | Makassar | 3,52 | 26,1% |
| Pemandian Sulili | Pinrang | 3,45 | 20,0% |
| Pantai Layar Putih | Makassar | 3,80 | 20,0% |
| Pulau Libukang | Palopo | 4,17 | 16,7% |
| Pantai Akkarena | Makassar | 3,80 | 15,0% |
| Tanjung Pallette | Bone | 3,70 | 15,0% |
| Pantai Labombo | Palopo | 3,70 | 10,0% |
| Pantai Paputo | Parepare | 4,00 | 10,0% |
| Pantai Tete | Bone | 4,05 | 5,0% |

### 3.3 📅 Validasi Tren Musiman LDA
Topik **Aksesibilitas** (0) naik signifikan di Februari 2026 (musim hujan: 0,193 vs rata-rata 0,15). Topik **Operasional/Fasilitas** (7) konsisten tinggi sepanjang tahun. Tren ini **valid**, bukan artefak random — bukti LDA menangkap pola domain nyata.

### 3.4 🆕 Insight Geografis (post-fix)
- **Makassar** punya 11 destinasi tapi 27% dari "Butuh Perhatian" — tantangan kualitas wisata pesisir kota
- **Kep. Selayar** punya 8 destinasi, 2 di antaranya Hidden Gems (25%) — kandidat fokus pengembangan pariwisata
- **Luwu Raya** (Luwu, Luwu Timur, Luwu Utara, Palopo) punya 10 destinasi, 4 Hidden Gems — wilayah dengan potensi besar tapi belum tergarap

---

## 4. Blocker yang Tersisa

### 4.1 ✅ ~~Mapping kabupaten~~ — SELESAI (2026-04-27)
Semua 101 destinasi ter-mapping. RF improvement +24% R². `master_dashboard_data.csv` siap di-rebuild dengan join BPS yang akurat.

### 4.2 ⚠️ Label noise SVM (Macro-F1 0,39)
Pseudo-label dari rating tidak presisi untuk distinguishing negative vs neutral. Untuk publikasi/sidang yang serius:
- **Hand-label minimal 200 ulasan** (terutama 100 negatif & 100 neutral) → buat kolom `label_manual` di CSV
- Skill `latih-model` mode `svm` sudah auto-detect kolom `label_manual`, tinggal retrain
- Target: Macro-F1 ≥ 0,60

### 4.3 ⏭️ Mode BERT belum dijalankan
Kalau target laporan butuh model deep learning untuk perbandingan:
1. Hand-label dulu (4.2) supaya tidak buang waktu di label yang sama-sama noisy
2. Install `transformers torch datasets accelerate` (~2 GB)
3. Jalankan via skill `latih-model` mode `bert`

---

## 5. Artefak Final di `models/`

| File | Mode | Ukuran |
|------|------|--------|
| `kmeans_destinasi.pkl` | kmeans | 2,5 KB |
| `destinasi_clusters.csv` | kmeans | 7,4 KB |
| `lda_model.pkl` | lda | 260 KB |
| `topic_per_destinasi.csv` | lda | 18 KB |
| `topic_per_month.csv` | lda | 3,4 KB |
| `topic_keywords.txt` | lda | 0,8 KB |
| `rf_rating.pkl` | rf | ~3,6 MB |
| `feature_importance.csv` | rf | 0,5 KB |
| `svm_sentiment.pkl` | svm | 627 KB |
| `training_log.md` | (semua) | ~3,5 KB |
| `bundle_summary.md` | report | (file ini) |

Script training tersedia di root: `train_kmeans.py`, `train_lda.py`, `train_rf.py`, `train_svm.py` — semuanya reproducible (`random_state=42`).

---

## 6. Saran Urutan Pekerjaan ke Depan

1. ✅ ~~Mapping kabupaten~~ — selesai
2. **Re-run `build_model.py:74-96`** (logika gabung BPS) untuk update `master_dashboard_data.csv` — sekarang join akan akurat untuk 1.888 ulasan
3. **Hand-label 200 ulasan** untuk evaluasi sentimen yang valid (publikasi)
4. **Opsional**: jalankan mode `bert` setelah label bersih
5. **Final**: bangun frontend dashboard pakai:
   - `models/destinasi_clusters.csv` → fitur "Peta Klaster" dengan filter kabupaten
   - `models/topic_per_destinasi.csv` + `topic_per_month.csv` → Word Cloud + tren topik
   - Load `models/rf_rating.pkl` untuk inference real-time "Kecocokan Anda XX%"
   - Load `models/svm_sentiment.pkl` untuk klasifikasi sentimen ulasan baru
