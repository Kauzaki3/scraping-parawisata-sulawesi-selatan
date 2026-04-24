---
name: tambah-destinasi
description: Tambah destinasi wisata baru ke list DESTINATIONS di scraper_pariwisata.py dengan format konsisten (name, query, category). Gunakan saat user ingin menambahkan 1 atau lebih objek wisata Sulsel ke scraper, atau menanyakan cara memasukkan destinasi baru.
---

# Tambah Destinasi ke Scraper

Skill ini menambahkan destinasi wisata baru ke `DESTINATIONS` di `scraper_pariwisata.py` dengan format, kategori, dan pengelompokan region yang konsisten.

## Input dari User

Terima input dalam bentuk apa pun (satu nama, daftar, atau deskripsi bebas). Yang kamu butuhkan per destinasi:
- `name` — nama tampil (mis. "Pantai Tanjung Bayang")
- `query` — string pencarian Google Maps (default: `"<name> <kabupaten>"`)
- `category` — salah satu dari: `Budaya`, `Alam`, `Bahari`, `Sejarah`, `Religi`, `Hiburan`
- `region` — kabupaten/kota, untuk pengelompokan di file

Jika user hanya kasih nama, **tanyakan kategori & region** sebelum menulis, jangan tebak.

## Aturan Penempatan

File `scraper_pariwisata.py` mengelompokkan destinasi per region dengan komentar seperti:
```
# --- MAKASSAR (Urban & Maritim) ---
# --- GOWA & TAKALAR ---
# --- MAROS & PANGKEP (Geopark UNESCO) ---
# --- TANA TORAJA & TORAJA UTARA ---
# --- BULUKUMBA & SELAYAR ---
# --- BONE, SOPPENG, WAJO, SINJAI (BOSOWASIPPU) ---
# --- SIDRAP, PINRANG, PAREPARE, BARRU ---
# --- LUWU RAYA & ENREKANG ---
# --- JENEPONTO & BANTAENG ---
```

Sisipkan destinasi baru di grup region yang tepat, **di akhir grup** (sebelum grup berikutnya). Jangan buat grup baru kecuali region tidak cocok dengan grup mana pun — lalu tanyakan dulu ke user.

## Format Baris

Samakan persis dengan baris lain:
```python
{"name": "Pantai X", "query": "Pantai X Kabupaten", "category": "Bahari"},
```

- Gunakan double quotes
- Ada koma di akhir
- Indentasi 4 spasi
- Tidak ada trailing whitespace

## Cek Duplikasi

Sebelum menulis, grep nama destinasi di file. Jika sudah ada (case-insensitive match di `name`), **batalkan & beritahu user** — jangan tambah duplikat.

## Output ke User

Setelah edit, lapor:
```
✅ Ditambahkan: [Nama] → grup [REGION]
Total destinasi sekarang: N (sebelumnya M)
```

Jika user menambahkan banyak sekaligus, lapor list singkat + total.

## Catatan

- Jangan ubah baris lain di file.
- Untuk destinasi dengan ID Google Maps spesifik (CID), user bisa kasih URL `https://www.google.com/maps?cid=...` sebagai `query`. Pertahankan apa adanya.
