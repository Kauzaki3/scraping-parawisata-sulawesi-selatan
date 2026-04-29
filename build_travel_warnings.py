"""
build_travel_warnings.py — Hasilkan ringkasan kelebihan & kekurangan
per destinasi wisata berdasarkan ulasan online.

Output: travel_warning_data.csv (location_name, pros_text, cons_text)
        siap di-load dari R Shiny untuk fitur "Honest Travel Warning".

Algoritma (extractive, tanpa LLM):
  1. Pisahkan ulasan per destinasi jadi 2 bucket:
        - Positif (rating >= 4) -> sumber pros
        - Negatif (rating <= 2) -> sumber cons
  2. Ekstrak top 3 frasa khas (bigram + unigram, weighted) dari tiap bucket
     setelah buang stopwords Indonesia.
  3. Pilih 1 kalimat sample pendek (30-120 char) yang mengandung frasa top
     sebagai bukti naratif.
  4. Format sebagai bullet markdown ringkas + kutipan sample.
  5. Fallback: kalau bucket kosong, pakai pesan default.

Cara jalan:
    py build_travel_warnings.py

Output dicetak ke stdout + tersimpan di travel_warning_data.csv
"""
import re
from collections import Counter
from pathlib import Path

import pandas as pd

# -------- Konfigurasi -------------------------------------------------------
INPUT_CSV  = "dataset_sulsel_cleaned.csv"
OUTPUT_CSV = "travel_warning_data.csv"

# Stopwords Indonesia + kata generik yang tidak informatif untuk pros/cons.
# Sengaja inline (bukan dari Sastrawi) supaya script self-contained.
STOPWORDS = {
    # Function words
    "yang", "di", "ke", "dari", "pada", "untuk", "dengan", "dan", "atau",
    "ini", "itu", "juga", "sangat", "banget", "bgt", "sih", "lah", "kok",
    "nya", "lebih", "paling", "sekali", "banyak", "sedikit", "ada", "tidak",
    "tdk", "tak", "ga", "gak", "gk", "sudah", "udah", "masih", "akan",
    "sebagai", "oleh", "jadi", "kalau", "kalo", "klo", "jika", "karena",
    "krn", "bisa", "saja", "aja", "buat", "bikin", "lagi", "nih", "tuh",
    "deh", "harus", "perlu", "kayak", "kaya", "seperti", "biasa", "biasanya",
    "ketika", "saat", "pas", "lalu", "kemudian", "memang", "ya", "yaa",
    "punya", "miliki", "lihat", "melihat", "pengen", "ingin", "mau", "akan",
    "kira", "rasa", "merasa", "begitu", "sekitar", "sekitarnya",
    # Pronouns / orang
    "saya", "kami", "anda", "kita", "kamu", "mereka", "dia", "aku",
    # Kata generik tempat — kurangi noise
    "tempat", "tempatnya", "kesini", "kesana", "wisata", "lokasi",
    "lokasinya", "objek", "tujuan", "kunjungan", "destinasi", "spot",
    "sini", "sana", "tempo", "waktu", "hari", "datang",
    # Filler
    "kalo", "agak", "cukup", "cukupan", "rada", "memang", "tentu", "tentunya",
    "pokoknya", "intinya", "bener", "benar", "iya", "iyaa",
}


def tokenize(text: str) -> list[str]:
    """Lowercase, buang tanda baca, split, filter stopwords + token pendek."""
    text = re.sub(r"[^\w\s]", " ", text.lower())
    return [t for t in text.split() if len(t) > 2 and t not in STOPWORDS]


def get_bigrams(tokens: list[str]) -> list[str]:
    return [f"{tokens[i]} {tokens[i + 1]}" for i in range(len(tokens) - 1)]


def extract_phrases(reviews: list[str], top_n: int = 3) -> list[str]:
    """Ambil top N frasa khas. Bigram diutamakan, unigram pelengkap."""
    if not reviews:
        return []

    all_unigrams: list[str] = []
    all_bigrams: list[str] = []
    for r in reviews:
        toks = tokenize(str(r))
        all_unigrams.extend(toks)
        all_bigrams.extend(get_bigrams(toks))

    bigram_counts = Counter(all_bigrams)
    word_counts   = Counter(all_unigrams)

    # Bigram threshold: minimal muncul 2x supaya tidak random.
    # Untuk destinasi ulasan sedikit (< 5), turunkan threshold ke 1.
    min_count = 2 if len(reviews) >= 5 else 1
    bigrams_sorted = [b for b, c in bigram_counts.most_common(20) if c >= min_count]

    phrases: list[str] = []
    used_tokens: set[str] = set()

    # 1) Bigram dulu (lebih kontekstual)
    for b in bigrams_sorted:
        if len(phrases) >= top_n:
            break
        toks = b.split()
        # Skip bigram yang overlap signifikan dengan frasa sebelumnya
        if any(t in used_tokens for t in toks):
            continue
        phrases.append(b)
        used_tokens.update(toks)

    # 2) Lengkapi dengan unigram yang belum terpakai
    for w, _ in word_counts.most_common(20):
        if len(phrases) >= top_n:
            break
        if w not in used_tokens:
            phrases.append(w)
            used_tokens.add(w)

    return phrases


def extract_sample_sentence(reviews: list[str], phrases: list[str],
                             min_len: int = 30, max_len: int = 120) -> str:
    """Pilih kalimat pendek representatif yang mengandung frasa top."""
    if not reviews or not phrases:
        return ""
    candidates = []
    for r in reviews:
        # Split jadi kalimat berdasarkan tanda baca
        sents = re.split(r"[.!?]+\s*", str(r))
        for s in sents:
            s = s.strip()
            if min_len <= len(s) <= max_len:
                score = sum(1 for p in phrases if p.lower() in s.lower())
                if score > 0:
                    candidates.append((score, -len(s), s))
    if not candidates:
        return ""
    # Sort: skor tertinggi, lalu kalimat lebih panjang (-len negatif → desc)
    candidates.sort(key=lambda x: (-x[0], x[1]))
    chosen = candidates[0][2]
    # Capitalize huruf pertama
    return chosen[0].upper() + chosen[1:] if chosen else ""


def format_section(phrases: list[str], sample: str, fallback: str) -> str:
    """Bentuk bullet list + kutipan kalimat sample."""
    if not phrases:
        return fallback
    bullets = "\n".join(f"• {p.capitalize()}" for p in phrases[:3])
    if sample:
        bullets += f'\n\n"{sample}"'
    return bullets


def main() -> None:
    in_path = Path(INPUT_CSV)
    if not in_path.exists():
        raise SystemExit(f"File input tidak ditemukan: {INPUT_CSV}\n"
                         "Jalankan dulu preprocess_pariwisata.py")

    print(f"[1/3] Load {INPUT_CSV} ...")
    df = pd.read_csv(INPUT_CSV, encoding="utf-8-sig")
    df = df.dropna(subset=["clean_text", "rating"])
    df["rating"] = df["rating"].astype(int)
    print(f"      total {len(df)} ulasan dari {df['location_name'].nunique()} destinasi")

    print("[2/3] Ekstrak pros & cons per destinasi ...")
    results = []
    for loc, group in df.groupby("location_name"):
        pos_reviews = group.loc[group["rating"] >= 4, "clean_text"].tolist()
        neg_reviews = group.loc[group["rating"] <= 2, "clean_text"].tolist()

        # Pros (kelebihan)
        pros_phrases = extract_phrases(pos_reviews, top_n=3)
        pros_sample  = extract_sample_sentence(pos_reviews, pros_phrases)
        pros_text = format_section(
            pros_phrases, pros_sample,
            fallback="Belum ada ulasan positif yang cukup untuk diringkas.")

        # Cons (kekurangan)
        cons_phrases = extract_phrases(neg_reviews, top_n=3)
        cons_sample  = extract_sample_sentence(neg_reviews, cons_phrases)
        cons_text = format_section(
            cons_phrases, cons_sample,
            fallback="Tidak ada keluhan signifikan.")

        results.append({
            "location_name": loc,
            "pros_text":     pros_text,
            "cons_text":     cons_text,
        })

    out_df = pd.DataFrame(results, columns=["location_name", "pros_text", "cons_text"])

    print(f"[3/3] Simpan ke {OUTPUT_CSV} ...")
    out_df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")

    # Stats ringkas
    n_no_cons = (out_df["cons_text"] == "Tidak ada keluhan signifikan.").sum()
    n_no_pros = out_df["pros_text"].str.startswith("Belum ada").sum()
    print(f"\n✓ Selesai. {len(out_df)} destinasi tersimpan.")
    print(f"  - {n_no_cons} destinasi tanpa keluhan signifikan")
    print(f"  - {n_no_pros} destinasi belum punya ulasan positif spesifik")

    # Preview 3 contoh acak
    print("\n=== Sample 3 destinasi ===")
    for _, row in out_df.sample(min(3, len(out_df)), random_state=7).iterrows():
        print(f"\n[{row['location_name']}]")
        print("  PROS:")
        for line in row["pros_text"].split("\n"):
            print(f"    {line}")
        print("  CONS:")
        for line in row["cons_text"].split("\n"):
            print(f"    {line}")


if __name__ == "__main__":
    main()
