---
name: analisis-dataset
description: Analisis kualitas dataset CSV hasil scraping Google Maps untuk riset pariwisata Sulsel. Gunakan saat user ingin memeriksa hasil scraping, cek ulasan per lokasi, deteksi duplikasi, distribusi rating, atau menentukan lokasi mana yang perlu di-scrape ulang sebelum training BERT / Collaborative Filtering.
---

# Analisis Dataset Pariwisata Sulsel

Skill ini menganalisis file CSV hasil `scraper_pariwisata.py` untuk memastikan dataset siap dipakai untuk riset (BERT sentiment analysis & Collaborative Filtering).

## Langkah Analisis

Jika user tidak menyebut file, gunakan default `dataset_sulsel_final.csv` di working directory. Jika tidak ada, tanyakan path CSV-nya.

Jalankan satu skrip Python yang memuat pandas dan melaporkan metrik di bawah. Gunakan `Bash` dengan `python -c "..."` atau buat file sementara — jangan bikin file permanen kecuali user minta.

## Metrik Wajib Dilaporkan

1. **Ringkasan umum**
   - Total baris, total kolom, ukuran file
   - Rentang tanggal ulasan (min–max `review_date`)
   - Jumlah lokasi unik vs jumlah di `DESTINATIONS` (120+)

2. **Kelengkapan per lokasi** (urutkan dari paling sedikit)
   - `location_name` → jumlah ulasan
   - Tandai lokasi dengan < 10 ulasan sebagai **kritis** (perlu scrape ulang)
   - Tandai lokasi yang belum ada sama sekali di CSV

3. **Kualitas data**
   - Baris dengan `review_text` kosong / null → persentase
   - Baris dengan `user_id == "u_anonim"` → persentase (indikator anonymization gagal)
   - Baris dengan `review_date` kosong → persentase
   - Duplikasi berdasarkan `(user_id, location_name, review_date)` — jumlah & persen

4. **Distribusi rating**
   - Count per rating 1–5
   - Rata-rata rating global & per kategori (Budaya/Alam/Bahari/Sejarah/Religi/Hiburan)

5. **Kepadatan matriks user × lokasi** (untuk Collaborative Filtering)
   - Jumlah unique users setelah dedupe
   - Rata-rata ulasan per user
   - Sparsity score = `1 - (non_empty_cells / (n_users * n_locations))`
   - Flag jika sparsity > 0.99 (terlalu sparse untuk CF)

## Format Output ke User

Gunakan bahasa Indonesia. Struktur:

```
📊 RINGKASAN DATASET
- Total ulasan: X
- Lokasi tercakup: Y / 120
- Rentang: YYYY-MM-DD → YYYY-MM-DD

⚠️ LOKASI KRITIS (< 10 ulasan)
1. Nama Lokasi — 3 ulasan
2. ...

❌ LOKASI BELUM DI-SCRAPE
- Nama Lokasi 1
- ...

🔍 KUALITAS DATA
- Review kosong: X%
- User anonim gagal: X%
- Duplikasi: X baris (Y%)

⭐ DISTRIBUSI RATING
- 5★: X (Y%)
- ...

👥 MATRIKS USER × LOKASI
- Unique users: X
- Sparsity: 0.XXX [OK / Terlalu sparse]

💡 REKOMENDASI
- [Saran konkret, mis: "Rerun scraper untuk 15 lokasi kritis dengan --only"]
```

## Perintah Rerun yang Dihasilkan

Di bagian REKOMENDASI, jika ada lokasi kritis/hilang, hasilkan perintah siap-copy:

```bash
python scraper_pariwisata.py --only "Nama Lokasi 1" "Nama Lokasi 2" -n 50
```

## Catatan Penting

- Dataset saat ini sering mengandung `u_anonim` karena nama user gagal ter-ekstrak. Ini bukan sekadar warning — ini **blocker** untuk Collaborative Filtering. Flag dengan jelas jika persentase > 20%.
- Encoding CSV: `utf-8-sig` (ada BOM). Gunakan `pd.read_csv(path, encoding='utf-8-sig')`.
- Jangan modifikasi CSV asli. Jika user minta CSV bersih, tulis ke file baru (`dataset_sulsel_clean.csv`).
