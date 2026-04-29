---
name: rapikan-ui
description: Audit & rapikan UI/UX dashboard Shiny `app.R` — deteksi inkonsistensi (hardcoded warna, spacing, missing spinner, empty state, mobile responsiveness) lalu apply fix sistematis. Gunakan saat user merasa dashboard "berantakan", layout tidak rapi, ada elemen yang beda style, atau setelah tambah fitur banyak.
---

# Rapikan UI/UX Dashboard

Skill ini melakukan **audit UI sistematis** pada `app.R` lalu apply fix secara bertahap. Targetnya konsistensi visual, bukan redesign — hanya rapikan yang sudah ada.

## Kapan Pakai

- User bilang "UI berantakan", "layout tidak rapi", "kurang konsisten"
- Setelah tambah 2+ fitur baru (kemungkinan ada style drift)
- Sebelum demo / sidang / handover ke pembimbing
- Setelah merge perubahan dari beberapa session berbeda

**JANGAN** pakai skill ini untuk:
- Redesign total / ganti tema (itu task terpisah)
- Tambah fitur baru
- Performance optimization (UI tidak melambat dari kosmetik)

## Pre-Flight

1. Pastikan dashboard sedang **tidak running** (atau stop dulu via `TaskStop`).
2. **Backup mental**: skill ini boleh apply banyak edit — kalau user gugup, sarankan commit dulu (`git add -A && git commit -m "before ui cleanup"`).
3. Konfirmasi `app.R` ada di working dir (`C:\web scraping parawisata\app.R`).
4. Cek struktur: harus single-file `app.R` dengan `bs4Dash`, palette `PAL` di section 2, custom CSS via `sprintf` chunks.

## Audit Phase — 10 Kategori

Jalankan **semua** audit di bawah, **kumpulkan finding dulu** sebelum apply fix. Laporkan ke user dengan format ringkas (kategori, jumlah issue, sample line) dan **minta konfirmasi** sebelum lanjut fix.

### A1. Hardcoded warna palette
**Pattern:** `Grep` hex codes yang sama dengan PAL tapi ditulis literal.
```regex
#16A085|#0E6B5A|#F39C12|#E74C3C|#27AE60|#F8FAF9|#2C3E50
```
**Issue:** seharusnya pakai `PAL$primary`, `PAL$accent`, dll.
**Pengecualian sah:**
- Hex di dalam string CSS template (`sprintf` content) — itu hex literal yang memang harus diteruskan ke browser.
- Warna semantik fixed (#27AE60 hijau positif, #E74C3C merah negatif) yang sengaja konsisten dengan domain visual (sentimen, status).

Yang SALAH: di R code di luar CSS — mis. `style = "color: #16A085;"` di `tags$div(...)`. Itu harus jadi `sprintf("color:%s;", PAL$primary)`.

### A2. Missing `spinner()` wrapper
**Pattern:** `Grep` `plotlyOutput|leafletOutput|DTOutput|wordcloud2Output|uiOutput` yang TIDAK dibungkus `spinner()`.
**Issue:** UX tidak konsisten — sebagian output kasih loading indicator, sebagian tidak.
**Fix:** bungkus dengan `spinner(...)` (helper sudah ada di section 2).
**Pengecualian:** `valueBoxOutput` (cepat, tidak butuh spinner).

### A3. Section title inconsistent
**Pattern:** `Grep` `<h2|^\s*h2\(` di dalam `bs4TabItem`. Setiap tab harus pakai `h2(class = "section-title", "Judul")`, bukan `h2("Judul")` polos.
**Issue:** beda font weight, color, accent bar.
**Fix:** tambah `class = "section-title"` ke semua h2 di awal tab content.

### A4. Inline style berulang
**Pattern:** `Grep` `style = "..."` yang muncul ≥3× dengan rule sama.
**Issue:** susah update palette, drift cepat.
**Fix:** ekstrak ke CSS class di `.css_main` chunk. Naming convention: kebab-case, prefix domain (`tw-*` untuk travel warning, `vibe-*` untuk vibe match, dll).
**Hati-hati:** `sprintf` punya limit 8192 char per chunk. Kalau CSS template overflow, split lagi jadi chunk baru (lihat `.css_main`/`.css_chatbot`/`.css_vibe` pattern).

### A5. Empty state hilang
**Pattern:** `renderUI`, `renderPlotly`, `renderDT` — cek apakah ada handling untuk kondisi data kosong (filter strict / belum klik tombol / destinasi belum ada data).
**Issue:** UI tampak rusak (chart kosong tanpa konteks, tabel "No data" tanpa saran).
**Fix:** tambah cabang `if (nrow(df) == 0)` atau `if (is.null(input))` yang return UI ramah dengan icon + ajakan tindakan.

Format empty state standar:
```r
div(class = "vibe-empty",   # atau class serupa
    icon("hand-pointer", style = "font-size:24px;color:#BDC3C7;"),
    br(), br(),
    "Pesan ramah + ajakan tindakan spesifik")
```

### A6. Card properties tidak konsisten
**Pattern:** `bs4Card(...)` — cek atribut yang seharusnya konsisten:
- `status`: pakai `"teal"` untuk default, `"warning"` untuk highlight kuning, `"danger"` untuk merah, `"success"` untuk hijau. JANGAN campur dengan `"primary"`/`"info"` random.
- `collapsible`: hampir semua card `TRUE` kecuali yang super core (peta, hero).
- `maximizable`: `TRUE` untuk chart/peta yang user mungkin mau lihat besar.
- `solidHeader`: konsisten `FALSE` (default modern bs4Dash) atau `TRUE`. Jangan campur.

### A7. Chart height drift
**Pattern:** `Grep` `height = \d+` di `plotlyOutput|leafletOutput|wordcloud2Output`.
**Issue:** ada chart 320, 380, 400, 420, 540 px tanpa pola.
**Fix:** standardize ke 3 ukuran:
- `320` — chart pelengkap (Beranda kategori, top-N)
- `400` — chart utama tab (kalender, scatter)
- `540` — peta atau chart immersive

### A8. Icon vs emoji campur
**Pattern:** dalam 1 elemen UI ada `icon("xxx")` campur dengan emoji literal (🌟, ⚠️, 💡).
**Issue:** rendering inconsistent (emoji size beda OS).
**Aturan praktis:**
- **Header tab/card**: `icon("...")` dari Font Awesome
- **Insight/callout body**: emoji OK (lebih warm, sesuai audience masyarakat umum)
- **Tombol**: `icon(...)` selalu (lebih kecil, konsisten lebar)

### A9. Mobile breakpoint hilang
**Pattern:** baca CSS template, cek apakah ada `@media (max-width: 767px)` yang handle layout 3-kolom (`column(4, ...)` × 3).
**Issue:** di mobile, 3 kolom akan crash atau text overflow.
**Fix:** bs4Dash default sudah responsive (col-sm-12), tapi inline style yang fix lebar (e.g. `width:380px`) harus override di mobile.

### A10. Tooltip / hover state hilang
**Pattern:** `actionButton`, `selectInput` complex — cek apakah ada `title` attribute atau tooltip.
**Issue:** tombol non-obvious tanpa hint cara pakainya.
**Fix:** tambah `title = "..."` ke action button penting.

## Audit Output Format

Setelah jalan 10 audit, laporkan ke user format ini (bukan dump raw):

```
🔍 Hasil Audit UI

| Kategori                        | Issue | Severity |
|---------------------------------|-------|----------|
| A1 Hardcoded palette            | 5     | Medium   |
| A2 Missing spinner              | 3     | Low      |
| A3 Section title inconsistent   | 2     | Low      |
| A4 Inline style berulang        | 12    | Medium   |
| A5 Empty state hilang           | 1     | High     |
...

Total: N issue di K kategori.

Saran prioritas (urutan apply fix):
  1. [HIGH] A5 — empty state hilang di renderUI X (line 1234)
  2. [MED]  A4 — extract inline style ke .vibe-stat
  3. [LOW]  A2 — tambah spinner ke leafletOutput line 678

Mau saya kerjakan semuanya, atau pilih kategori tertentu?
```

**Severity guide:**
- **High**: bikin UI patah/bingung (empty state hilang, layout overflow)
- **Medium**: drift estetika (palette tidak konsisten, inline style)
- **Low**: kosmetik (spinner missing, height beda 20px)

## Fix Phase

Apply fix per kategori, **commit di kepala** setelah tiap kategori selesai (mental commit, bukan git):
1. Stop dashboard kalau running.
2. Apply fix untuk **1 kategori** dengan `Edit` tool.
3. **Parse-check** setelah tiap kategori: `Rscript -e "parse('app.R')"`.
4. Kalau parse error → debug sebelum lanjut kategori berikutnya.
5. Setelah semua kategori selesai → smoke test launch (timeout 12 detik).
6. Restart dashboard di port 4848.

**Jangan apply lebih dari 1 kategori sekaligus** kalau jumlah edit >5 — gampang nyasar. Lebih baik beberapa Edit kecil per kategori.

## Smoke Test Standar

```bash
cd "C:/web scraping parawisata"
Rscript -e "parse('app.R'); cat('Parse OK\n')"

# Launch test (12 detik, kill auto)
timeout 12 Rscript -e "options(shiny.port=12345, shiny.host='127.0.0.1', shiny.launch.browser=FALSE); source('app.R')" > smoke.log 2>&1
head -10 smoke.log
```

**Pass criteria:** "Listening on" muncul + tidak ada "Error" di output.

## Restart Dashboard

```r
"C:/Program Files/R/R-4.4.1/bin/x64/Rscript.exe" -e "options(shiny.port=4848, shiny.host='127.0.0.1', shiny.launch.browser=FALSE); shiny::runApp('app.R')"
```
Run via `Bash run_in_background: true`. Tunggu "Listening on" sebelum kasih URL ke user.

## Output ke User

Setelah selesai, lapor ringkas:

```
✅ UI Cleanup Selesai

Yang dirapikan:
  • A1 Palette: 5 hardcoded hex → PAL$primary/accent (line 234, 567, ...)
  • A4 CSS extracted: 12 inline style → 3 class baru (.tw-stat, .tw-row, ...)
  • A5 Empty state: tambah placeholder di renderUI rekomendasi
  ...

Yang TIDAK diutak-atik (sengaja, masih konsisten):
  • Hex literal di sentimen positif/negatif (#27AE60/#E74C3C) — semantik
  • h2 "Beranda" tanpa class — sengaja minimal di hero card

Dashboard di-restart di http://127.0.0.1:4848 — refresh browser untuk lihat hasilnya.
```

## Anti-Pattern

Jangan:
- **Redesign total** — skill ini cleanup, bukan reskin. Jangan ganti palette, font family, atau struktur tab.
- **Hapus fitur** kalau "kelihatan tidak rapi" — tanya user dulu.
- **Tambah CSS framework baru** (Tailwind, custom Bootstrap) — pakai yang sudah ada di bs4Dash.
- **Refactor server logic** — fokus UI saja. Kalau lihat bug di server, catat sebagai temuan terpisah, jangan langsung fix.
- **Apply 10 kategori sekaligus** dalam 1 Edit besar — sulit debug kalau parse error.
- **Skip smoke test** — wajib tiap selesai 1-2 kategori.
- **Pakai hardcoded hex untuk palette warna** padahal `PAL` sudah ada — kontradiksi tujuan skill.
- **Edit `.Renviron`** atau file config lain di luar `app.R`.

## Catatan Teknis Khusus Project Ini

- **CSS template di-split jadi 3 chunk** (`.css_main`, `.css_chatbot`, `.css_vibe`) karena R `sprintf` limit 8192 char. Kalau tambah CSS yang bikin overflow chunk → split lagi.
- **Palette `PAL`** ada 7 entry: `primary`, `primary_dark`, `accent`, `warn`, `ok`, `bg`, `ink`. Pakai itu, jangan invent warna baru kecuali user minta tema baru.
- **`spinner()` helper** sudah didefinisikan di section 2 — bungkus output yang lambat render.
- **Section header `.section-title`** sudah ada CSS-nya — pakai class itu untuk h2 di tiap tab.
- **Mobile breakpoint** standar: `@media (max-width: 767px)` (tablet) dan `@media (max-width: 480px)` (phone).
- **Encoding R Shiny + Windows**: gunakan UTF-8 di file, dan `locale = locale(encoding = "UTF-8")` saat `read_csv`. Karakter unicode dalam CSS string: pakai escape `\\NNNN` (mis. `\\2713` untuk ✓), bukan literal — karena nested double quotes bikin parse error.
