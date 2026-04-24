# Panduan Menjalankan Scraper Pariwisata Sulsel

## 1. Persiapan (sekali saja)

### a. Pastikan sudah terpasang:
- **Python 3.9+** → cek: `python --version`
- **Google Chrome** (versi terbaru). Selenium 4.10+ otomatis mengunduh chromedriver yang cocok, jadi Anda **tidak perlu** mendownload manual.

### b. Install dependency
```bash
cd "C:\web scraping parawisata"
pip install -r requirements.txt
```

---

## 2. Menjalankan Script

### a. Default — scrape semua 14 destinasi, target 300 ulasan per lokasi
```bash
python scraper_pariwisata.py
```

### b. Dengan parameter
```bash
# Target 500 ulasan per lokasi, file output custom
python scraper_pariwisata.py -n 500 -o dataset_bert.csv

# Tanpa GUI (lebih ringan untuk server / background)
python scraper_pariwisata.py --headless

# Hanya scrape destinasi tertentu
python scraper_pariwisata.py --only "Pantai Losari" "Ke'te Kesu"
```

### c. Argumen yang tersedia
| Argumen       | Default              | Keterangan                              |
|---------------|----------------------|-----------------------------------------|
| `-o/--output` | `reviews_sulsel.csv` | Nama file CSV output                    |
| `-n/--target` | `300`                | Target jumlah ulasan per destinasi      |
| `--headless`  | `False`              | Jalankan Chrome tanpa tampilan          |
| `--only`      | —                    | Filter destinasi (gunakan nama persis)  |

---

## 3. Output CSV

File `reviews_sulsel.csv` (encoding **UTF-8-BOM**, siap dibuka di Excel & R) berisi kolom:

| Kolom              | Keterangan                                         |
|--------------------|----------------------------------------------------|
| `user_id`          | Hash MD5 10 char dari nama pengguna (anonymized)   |
| `location_name`    | Nama destinasi                                     |
| `review_text`      | Isi ulasan mentah (karakter spesial dipertahankan) |
| `rating`           | 1–5                                                |
| `review_date`      | ISO `YYYY-MM-DD` (dikonversi dari relative date)   |
| `location_category`| Budaya / Alam / Bahari / Sejarah / Religi          |

Contoh loading di **R**:
```r
library(readr)
df <- read_csv("reviews_sulsel.csv", locale = locale(encoding = "UTF-8"))
```

---

## 4. Menangani Error

### a. `WebDriverException: session not created`
Chrome Anda lebih tua dari driver. **Update Google Chrome** ke versi terbaru, lalu jalankan ulang.

### b. Error koneksi (`ERR_INTERNET_DISCONNECTED`, timeout)
Script sudah memiliki **auto-retry 3×** per destinasi dengan driver fresh. Jika masih gagal:
- Cek koneksi internet.
- Jalankan ulang — data yang sudah tersimpan di CSV **tidak hilang** karena ditulis secara incremental (`append mode`). Anda bisa melanjutkan dengan `--only` untuk destinasi yang tersisa.

### c. Google Maps menampilkan CAPTCHA / halaman kosong
Artinya IP Anda sedang dicurigai. Solusi:
1. Tutup script, tunggu 10–30 menit.
2. Jalankan **tanpa** `--headless` (bot detection Google lebih agresif pada headless).
3. Kurangi `--target` menjadi 200 untuk mengurangi beban request.
4. Gunakan VPN / jaringan berbeda.

### d. Selector berubah (Google update UI)
Jika ekstraksi mendadak kosong, selector CSS mungkin berubah. Perbaiki di fungsi-fungsi:
- `extract_reviews()` — kelas `div.jftiEf`, `div.d4r55`, `span.wiI7pd`, `span.rsqaWe`.
- `_scrollable_panel()` — kelas `div.m6QErb.DxyBCb`.

### e. Ctrl+C saat berjalan
Aman — data sampai destinasi terakhir yang selesai sudah tersimpan.

---

## 5. Fitur Anti-Blocking yang Sudah Diimplementasikan

- ✅ **User-Agent rotator** (5 UA terbaru Chrome/Firefox, Win/Mac/Linux)
- ✅ **Random sleep** pada setiap scroll, klik, dan jeda antar-destinasi
- ✅ **Disable `navigator.webdriver`** flag (bypass bot-detection dasar)
- ✅ **Retry otomatis** dengan driver fresh saat crash
- ✅ **Incremental write** — data aman meski script terhenti

---

## 6. Rekomendasi untuk Riset Akademik

- **Hindari** menjalankan 14 destinasi sekaligus pada IP/akun yang sama dalam 1 hari. Pecah menjadi 2–3 sesi.
- Setelah dataset terkumpul, bersihkan **duplikasi** via `(user_id, location_name, review_date)` sebelum training BERT.
- Untuk **Collaborative Filtering**, pastikan matriks `user × location` cukup padat — jika terlalu sparse, kurangi jumlah destinasi atau tambah ulasan per destinasi.
