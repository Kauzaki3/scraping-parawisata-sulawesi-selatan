"""
generate_vibe_data.py — Deteksi "vibe" destinasi: International Friendly,
Local Vibe, atau Local Favorite, berdasar ada-tidaknya ulasan English.

Strategi deteksi English (tanpa dependency tambahan):
  Pakai 50+ "function words" English (the, is, and, of, to, in, ...) yang
  hampir TIDAK PERNAH muncul di teks Bahasa Indonesia. Sebuah ulasan
  dianggap English kalau punya >= 3 unique function words → reliable
  hindari false positive dari loanword (mis. "the best" tunggal).

Cara jalan:
    py generate_vibe_data.py

Output: vibe_data.csv (location_name, vibe_label, n_total, n_english, pct_english)
"""
import re
from pathlib import Path

import pandas as pd

INPUT  = "dataset_sulsel_cleaned.csv"
OUTPUT = "vibe_data.csv"

# Threshold rule (dari spec user)
ENGLISH_PCT_THRESHOLD     = 5    # >5% review English → International Friendly
LOCAL_VIBE_MAX_REVIEWS    = 50   # < 50 ulasan + 0% English → 100% Local Vibe

# Function words English yang hampir TIDAK PERNAH ada di Bahasa Indonesia.
# Dipakai sebagai "fingerprint" deteksi bahasa — minimal 3 unique = English.
ENGLISH_FUNCTION_WORDS = {
    # Articles & determiners
    "the", "an", "this", "that", "these", "those",
    # Be verbs
    "is", "are", "was", "were", "been", "being", "am",
    # Modals / aux verbs
    "have", "has", "had", "do", "does", "did", "will", "would",
    "can", "could", "should", "must", "may", "might", "shall",
    # Pronouns (English-specific)
    "he", "she", "they", "we", "his", "her", "their", "them", "us",
    "him", "myself", "yourself", "themselves", "ourselves",
    # Function prepositions / conjunctions
    "and", "but", "because", "while", "though", "although",
    "with", "from", "of", "for", "into", "onto", "upon",
    "between", "among", "through", "during",
    # Wh-words (English)
    "what", "when", "where", "who", "which", "how", "why", "whose", "whom",
    # Common English-only words
    "very", "really", "quite", "much", "many", "most", "more",
    "also", "again", "still", "even", "ever", "never",
    # Tourism-specific English vocab common
    "beautiful", "amazing", "stunning", "gorgeous", "wonderful",
    "recommend", "recommended", "definitely", "absolutely",
    "experience", "tourists", "tourist", "visit", "visited", "visiting",
    "spot", "place", "places", "trip", "travel", "traveler",
}


def count_english_function_words(text: str) -> int:
    """Return jumlah unique English function words dalam teks."""
    if not isinstance(text, str) or not text.strip():
        return 0
    # Tokenize alfabet saja (skip angka & punctuation)
    tokens = set(re.findall(r"\b[a-z]+\b", text.lower()))
    return len(tokens & ENGLISH_FUNCTION_WORDS)


def is_english_review(text: str, min_unique: int = 3) -> bool:
    """True kalau ulasan terdeteksi English (≥ min_unique function words)."""
    return count_english_function_words(text) >= min_unique


def assign_vibe_label(pct_english: float, n_total: int) -> str:
    """Aturan dari spec user."""
    if pct_english > ENGLISH_PCT_THRESHOLD:
        return "🌍 International Friendly"
    if pct_english == 0 and n_total < LOCAL_VIBE_MAX_REVIEWS:
        return "🧭 100% Local Vibe"
    return "🇮🇩 Local Favorite"


def main() -> None:
    in_path = Path(INPUT)
    if not in_path.exists():
        raise SystemExit(f"File input tidak ditemukan: {INPUT}")

    print(f"[1/3] Load {INPUT} ...")
    df = pd.read_csv(INPUT, encoding="utf-8-sig")
    df = df.dropna(subset=["clean_text", "location_name"])
    print(f"      {len(df)} ulasan dari {df['location_name'].nunique()} destinasi")

    print("[2/3] Deteksi bahasa per ulasan ...")
    df["is_english"] = df["clean_text"].apply(is_english_review)
    n_eng = df["is_english"].sum()
    print(f"      Total ulasan English: {n_eng} ({100*n_eng/len(df):.1f}%)")

    print("[3/3] Agregat per destinasi + assign vibe label ...")
    agg = (df.groupby("location_name")
             .agg(n_total   = ("is_english", "size"),
                  n_english = ("is_english", "sum"))
             .reset_index())
    agg["pct_english"] = (100 * agg["n_english"] / agg["n_total"]).round(1)
    agg["vibe_label"]  = agg.apply(
        lambda r: assign_vibe_label(r["pct_english"], r["n_total"]), axis=1
    )

    # Output: 5 kolom (extra info untuk transparansi, R cuma butuh 2 kolom utama)
    out = agg[["location_name", "vibe_label", "n_total", "n_english", "pct_english"]]
    out.to_csv(OUTPUT, index=False, encoding="utf-8-sig")

    # Stats ringkasan
    print(f"\n✓ Selesai. {len(out)} destinasi tersimpan di {OUTPUT}")
    counts = out["vibe_label"].value_counts()
    print("\nDistribusi vibe label:")
    for lbl, n in counts.items():
        print(f"  {lbl}: {n} destinasi")

    # Preview top destinasi International Friendly
    intl = out[out["vibe_label"].str.contains("International")] \
            .sort_values("pct_english", ascending=False).head(8)
    if len(intl) > 0:
        print("\nTop 8 International Friendly (paling banyak ulasan English):")
        for _, r in intl.iterrows():
            print(f"  {r['location_name']:35s}  {r['pct_english']:>5.1f}%  ({r['n_english']}/{r['n_total']})")


if __name__ == "__main__":
    main()
