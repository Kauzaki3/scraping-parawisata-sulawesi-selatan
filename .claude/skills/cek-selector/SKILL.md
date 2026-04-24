---
name: cek-selector
description: Verifikasi apakah CSS selector Google Maps yang dipakai scraper_pariwisata.py masih valid, dan sarankan selector alternatif jika sudah berubah. Gunakan saat hasil scraping kosong, banyak user_id u_anonim, review_text kosong, atau user curiga UI Google Maps berubah.
---

# Cek Selector Google Maps

Skill ini mengaudit CSS selector di `scraper_pariwisata.py` terhadap UI Google Maps terkini. Jalankan saat ada indikasi ekstraksi gagal.

## Gejala yang Memicu

Indikasi selector stale:
- `user_id` massal `u_anonim` (selector `div.d4r55` stale)
- `review_text` banyak kosong (selector `span.wiI7pd` stale)
- `rating` default ke 5 semua (selector `span.kvpxbe` stale)
- `review_date` banyak "Baru-baru ini" (selector `span.rsqaWe` stale)
- Scraper tidak pernah masuk tab ulasan (selector di `open_reviews_tab` stale)
- Scroll tidak load ulasan baru (selector `div.m6QErb.DxyBCb` stale)

## Selector yang Dipakai Saat Ini

Audit selector-selector ini (baca `scraper_pariwisata.py` untuk konfirmasi):

| Fungsi | Selector | Untuk Apa |
|---|---|---|
| `open_reviews_tab` | `button[aria-label*='Ulasan']`, `div.R61m6b`, `button.hh7vgc` | Tombol tab Ulasan |
| `scroll_to_load_reviews` | `div.m6QErb.DxyBCb.kaS6X.item-list-container`, `div.m6QErb.DxyBCb` | Panel scroll |
| `extract_reviews` | `div.jftiEf` | Card per ulasan |
| `extract_reviews` | `button.w8Bnu` | Tombol "Lainnya" |
| `extract_reviews` | `span.wiI7pd` | Teks ulasan |
| `extract_reviews` | `span.kvpxbe` | Rating (aria-label) |
| `extract_reviews` | `span.rsqaWe` | Tanggal |
| `extract_reviews` | `div.d4r55` | Nama user |

## Prosedur Audit

### Opsi A: Audit Statis (cepat)
Baca `scraper_pariwisata.py`, ekstrak semua selector, tampilkan tabel di atas ke user. Jangan klaim selector valid — hanya list yang perlu dicek.

### Opsi B: Audit Live (akurat)
Generate skrip Python pendek yang:
1. Buka Chrome (non-headless) ke 1 lokasi test (default: `Pantai Losari`).
2. Untuk tiap selector, `find_elements` dan lapor count.
3. Print HTML snippet dari card ulasan pertama untuk inspeksi manual.

Tanyakan user mode mana. Default ke Opsi A kalau tidak jelas.

## Skrip Audit Live

Tulis ke file sementara `audit_selector.py` di working directory, jalankan, lalu **hapus file setelah selesai**:

```python
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
import time

SELECTORS = {
    "Tab Ulasan (aria)": "button[aria-label*='Ulasan']",
    "Tab Ulasan (class)": "button.hh7vgc",
    "Panel scroll": "div.m6QErb.DxyBCb",
    "Card ulasan": "div.jftiEf",
    "Teks ulasan": "span.wiI7pd",
    "Rating": "span.kvpxbe",
    "Tanggal": "span.rsqaWe",
    "Nama user": "div.d4r55",
}

opts = Options()
opts.add_argument("--window-size=1920,1080")
driver = webdriver.Chrome(options=opts)
driver.get("https://www.google.com/maps/search/Pantai+Losari")
time.sleep(8)
input("Buka tab Ulasan secara manual, lalu tekan Enter...")

print("\n=== HASIL AUDIT ===")
for name, sel in SELECTORS.items():
    n = len(driver.find_elements(By.CSS_SELECTOR, sel))
    status = "OK" if n > 0 else "STALE"
    print(f"[{status:5}] {name:25} ({sel}) → {n} elemen")

cards = driver.find_elements(By.CSS_SELECTOR, "div.jftiEf")
if cards:
    print("\n=== HTML CARD PERTAMA (200 char) ===")
    print(cards[0].get_attribute("outerHTML")[:200])

driver.quit()
```

**Mode interaktif** (human klik tab Ulasan) menghindari kegagalan selector tombol tab menggagalkan audit selector isi ulasan.

## Setelah Audit

Jika ada selector stale:
1. Lapor ke user selector mana yang bermasalah.
2. Jika user minta fix, inspeksi HTML current (dari output `outerHTML`) dan sarankan selector baru.
3. **Jangan langsung edit `scraper_pariwisata.py`** — tunjukkan diff ke user untuk approval dulu, karena perubahan selector berpengaruh ke semua run scraping.

## Output

```
🔍 AUDIT SELECTOR
[OK   ] Tab Ulasan (aria)  → 1 elemen
[STALE] Teks ulasan        → 0 elemen  ⚠️
...

❌ Selector bermasalah: span.wiI7pd
💡 Saran: Inspeksi HTML card ulasan, cari span/div dengan aria-label 'Review text' atau class yang masih aktif.
```
