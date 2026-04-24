---
name: jalankan-scraper
description: Jalankan scraper_pariwisata.py dengan preset siap pakai (headless, resume dari lokasi yang belum lengkap, batch per region, atau rerun lokasi minim data). Gunakan saat user ingin menjalankan scraping tanpa harus ingat flag, atau melanjutkan scraping dari hasil sebelumnya.
---

# Jalankan Scraper dengan Preset

Skill ini memudahkan menjalankan `scraper_pariwisata.py` dengan konfigurasi yang tepat sesuai kondisi (fresh run, resume, rerun lokasi bermasalah).

## Mode yang Didukung

Tanyakan user mode mana jika tidak jelas dari permintaan. Mode:

### 1. `fresh` — Scrape dari nol
```bash
python scraper_pariwisata.py -n 50 -o dataset_sulsel_final.csv
```
Konfirmasi ke user apakah file output akan ditimpa. Jika ada file lama, sarankan rename dulu.

### 2. `headless` — Sama dengan fresh tapi tanpa GUI
```bash
python scraper_pariwisata.py -n 50 -o dataset_sulsel_final.csv --headless
```
**Peringatkan user:** headless lebih rentan kena CAPTCHA Google Maps (lihat PANDUAN.md §4c).

### 3. `resume` — Lanjutkan lokasi yang belum ada atau minim ulasan
1. Baca CSV yang ada (`dataset_sulsel_final.csv`).
2. Hitung jumlah ulasan per `location_name`.
3. Baca `DESTINATIONS` di `scraper_pariwisata.py`.
4. Daftar lokasi yang **belum ada** di CSV ATAU **< 10 ulasan**.
5. Generate perintah:
   ```bash
   python scraper_pariwisata.py --only "Lokasi 1" "Lokasi 2" -n 50
   ```

**Catatan:** Flag `--only` belum ada di `scraper_pariwisata.py` saat ini (PANDUAN.md menyebutnya tapi kode tidak punya). Jika belum ada, beritahu user dan tawarkan untuk menambahkan flag ini dulu sebelum lanjut.

### 4. `region` — Scrape satu region saja
User pilih salah satu grup region (lihat komentar `# --- XXX ---` di file). Ekstrak nama-nama destinasi di grup itu, jalankan dengan `--only`.

### 5. `target-kategori` — Scrape per kategori
Filter `DESTINATIONS` berdasarkan `category` (Bahari/Alam/Budaya/dll), lalu pakai `--only`.

## Sebelum Menjalankan

Selalu verifikasi:
- [ ] `requirements.txt` sudah di-install (`pip show selenium`)
- [ ] Chrome ter-install
- [ ] Tidak ada proses chromedriver lain yang jalan (`tasklist | findstr chrome`)

Jika user belum install deps, sarankan:
```bash
pip install -r requirements.txt
```

## Menjalankan

Gunakan `Bash` dengan `run_in_background: true` karena scraping bisa memakan waktu lama (menit hingga jam). Beri user:
- ID background task
- Cara monitor: `tail -f scraper.log` atau Monitor tool
- Cara stop: Ctrl+C aman — data incremental sudah tersimpan

## Output Estimasi

Sebelum jalan, estimasi durasi: **~30-60 detik per lokasi × jumlah lokasi**. Laporkan ke user:
```
📍 Akan scrape N lokasi × 50 ulasan
⏱️  Estimasi: X menit
💾 Output: dataset_sulsel_final.csv (append mode)
```

## Anti-Pattern

Jangan:
- Jalankan tanpa konfirmasi user kalau akan menimpa file besar
- Jalankan `fresh` 120+ lokasi sekaligus tanpa warning soal CAPTCHA risk
- Skip cek apakah Chrome berjalan atau ada driver stuck
