"""
Train LDA Topic Modeling untuk Dashboard Pariwisata Sulsel.

Input: clean_text dari dataset_sulsel_cleaned.csv
Output:
- models/lda_model.pkl          (model + vectorizer + n_topics)
- models/topic_per_destinasi.csv (topik dominan per location_name)
- models/topic_per_month.csv    (tren topik per bulan, jika tanggal ter-parse)
- models/topic_keywords.txt     (top words per topik untuk Word Cloud)
"""
import hashlib
import json
import os
import re
from datetime import datetime, timedelta

import joblib
import numpy as np
import pandas as pd
from sklearn.decomposition import LatentDirichletAllocation
from sklearn.feature_extraction.text import CountVectorizer

RANDOM_STATE = 42
DATA_PATH = "dataset_sulsel_cleaned.csv"
MODEL_PATH = os.path.join("models", "lda_model.pkl")
TOPIC_PER_DEST = os.path.join("models", "topic_per_destinasi.csv")
TOPIC_PER_MONTH = os.path.join("models", "topic_per_month.csv")
TOPIC_KEYWORDS = os.path.join("models", "topic_keywords.txt")
LOG_PATH = os.path.join("models", "training_log.md")

STOPWORDS_ID = [
    "yang", "di", "ke", "dari", "pada", "untuk", "dengan", "dan", "atau",
    "ini", "itu", "juga", "sangat", "banget", "bgt", "sih", "lah", "kok",
    "nya", "lebih", "paling", "sekali", "banyak", "sedikit", "ada", "tidak",
    "tdk", "tak", "ga", "gak", "gk", "sudah", "udah", "masih", "akan",
    "sebagai", "oleh", "jadi", "kalau", "kalo", "klo", "jika", "karena",
    "krn", "bisa", "gimana", "gmn", "dll", "dlm", "dalam", "saya", "aku",
    "kami", "kita", "kamu", "anda", "dia", "mereka", "ya", "iya", "yaa",
    "saja", "aja", "doang", "harus", "musti", "punya", "tuh", "deh", "dong",
    "kah", "boleh", "bolehlah", "lho", "loh", "wkwk",
    "se", "per", "antara", "sambil", "tanpa", "selama", "selain", "sampai",
    "hingga", "sebelum", "sesudah", "setelah", "ketika", "saat", "pas",
    "begitu", "begini", "demikian", "seperti", "seakan", "semoga", "semua",
    "para", "tiap", "setiap", "kira", "yaitu", "yakni", "tetapi", "tapi",
    "namun", "melainkan", "padahal", "walaupun", "meskipun", "supaya",
    "agar", "biar", "sehingga", "akibat", "sebab",
    "buat", "datang", "lain", "yg", "dg",
    "klu", "trus", "terus", "lalu", "kemudian",
    "tadi", "nanti", "besok", "kemarin", "gue", "gua", "lu", "lo",
    "rt", "ad", "kalian", "om", "tante", "mas", "mba", "mbak",
    "the", "a", "is", "are", "and", "or", "of", "in", "to", "for",
    "rp", "ribu", "juta", "co", "id", "com", "www", "http", "https",
    "saat", "ketika", "bahkan", "seperti", "jangan", "boleh",
]


def parse_review_date(s, today=None):
    """Parse Indonesian relative date or ISO date. Return pd.Timestamp or NaT."""
    if today is None:
        today = pd.Timestamp.today().normalize()
    if pd.isna(s):
        return pd.NaT
    s = str(s).strip().lower()
    # ISO format
    try:
        ts = pd.to_datetime(s, errors="raise")
        return ts
    except Exception:
        pass
    # "X bulan lalu" / "X tahun lalu" / "X minggu lalu" / "X hari lalu"
    m = re.match(r"(\d+)\s*(hari|minggu|bulan|tahun)\s*(yang\s+)?lalu", s)
    if m:
        n = int(m.group(1))
        unit = m.group(2)
        if unit == "hari":
            return today - timedelta(days=n)
        if unit == "minggu":
            return today - timedelta(weeks=n)
        if unit == "bulan":
            return today - pd.DateOffset(months=n)
        if unit == "tahun":
            return today - pd.DateOffset(years=n)
    if "kemarin" in s:
        return today - timedelta(days=1)
    return pd.NaT


def sha256_of_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    print(f"[1/7] Load {DATA_PATH}")
    df = pd.read_csv(DATA_PATH, encoding="utf-8-sig")
    df["clean_text"] = df["clean_text"].fillna("").astype(str)
    df["n_tokens"] = df["clean_text"].str.split().map(len)
    df = df[df["n_tokens"] >= 5].copy()
    print(f"  baris (>=5 token): {len(df)} | lokasi unik: {df['location_name'].nunique()}")

    print("[2/7] Parse review_date (heuristik ID relative + ISO)")
    df["review_date_parsed"] = df["review_date"].map(parse_review_date)
    n_parsed = df["review_date_parsed"].notna().sum()
    print(f"  ter-parse: {n_parsed} / {len(df)} ({n_parsed/len(df)*100:.1f}%)")

    print("[3/7] CountVectorizer (max_df=0.9, min_df=5, max_features=2000)")
    vec = CountVectorizer(
        max_df=0.9, min_df=5, max_features=2000,
        stop_words=STOPWORDS_ID, token_pattern=r"\b[a-z][a-z]{2,}\b",
    )
    X = vec.fit_transform(df["clean_text"])
    vocab = vec.get_feature_names_out()
    print(f"  vocab size: {len(vocab)} | dokumen: {X.shape[0]}")

    print("[4/7] Cari n_topics terbaik (5,8,10,12) via perplexity (lebih kecil = lebih baik)")
    candidate_topics = [5, 8, 10, 12]
    perpl = {}
    for k in candidate_topics:
        m = LatentDirichletAllocation(
            n_components=k, learning_method="batch",
            random_state=RANDOM_STATE, max_iter=20,
        )
        m.fit(X)
        p = m.perplexity(X)
        perpl[k] = float(round(p, 2))
        print(f"  n_topics={k}: perplexity={p:.2f}")

    n_topics = 8  # default per skill (kerangka dosen)
    print(f"  Pakai n_topics={n_topics} (default skill)")

    print(f"[5/7] Fit LDA final n_topics={n_topics}")
    lda = LatentDirichletAllocation(
        n_components=n_topics, learning_method="batch",
        random_state=RANDOM_STATE, max_iter=20,
    )
    doc_topic = lda.fit_transform(X)

    # Top words per topik
    n_top_words = 12
    topic_words = []
    for t_idx in range(n_topics):
        top_indices = lda.components_[t_idx].argsort()[-n_top_words:][::-1]
        words = [vocab[i] for i in top_indices]
        topic_words.append(words)

    print()
    print("Top words per topik (USER YANG LABELI - jangan auto-name):")
    for i, words in enumerate(topic_words):
        print(f"  Topik {i}: {', '.join(words)}")
    print()

    # Tulis topic_keywords.txt
    with open(TOPIC_KEYWORDS, "w", encoding="utf-8") as f:
        for i, words in enumerate(topic_words):
            f.write(f"Topik {i}: {', '.join(words)}\n")
    print(f"  {TOPIC_KEYWORDS}")

    print("[6/7] Topik dominan per destinasi")
    df["topic_dominan"] = doc_topic.argmax(axis=1)
    # Aggregate distribusi rata-rata per location
    by_loc = pd.DataFrame(doc_topic, index=df["location_name"]).groupby(level=0).mean()
    by_loc.columns = [f"topic_{i}" for i in range(n_topics)]
    by_loc["topic_dominan"] = by_loc.values.argmax(axis=1)
    by_loc["n_reviews"] = df.groupby("location_name").size()
    by_loc.reset_index().to_csv(TOPIC_PER_DEST, index=False, encoding="utf-8-sig")
    print(f"  {TOPIC_PER_DEST}")

    # Top destinasi per topik
    print()
    print("Top-3 destinasi per topik (by mean topic weight):")
    for t in range(n_topics):
        col = f"topic_{t}"
        top = by_loc.sort_values(col, ascending=False).head(3)
        names = ", ".join(top.index.tolist())
        print(f"  Topik {t}: {names}")
    print()

    # Tren bulanan
    df_dated = df[df["review_date_parsed"].notna()].copy()
    if len(df_dated) > 0:
        df_dated["bulan"] = df_dated["review_date_parsed"].dt.to_period("M").astype(str)
        topic_cols = [f"topic_{i}" for i in range(n_topics)]
        doc_topic_dated = doc_topic[df["review_date_parsed"].notna().values]
        df_dated_topics = pd.DataFrame(doc_topic_dated, columns=topic_cols)
        df_dated_topics["bulan"] = df_dated["bulan"].values
        monthly = df_dated_topics.groupby("bulan").mean().reset_index()
        monthly["n_reviews"] = df_dated.groupby("bulan").size().values
        monthly.to_csv(TOPIC_PER_MONTH, index=False, encoding="utf-8-sig")
        print(f"  {TOPIC_PER_MONTH} ({len(monthly)} bulan)")
    else:
        print(f"  [SKIP] Tidak ada review_date ter-parse, lewati {TOPIC_PER_MONTH}")

    print("[7/7] Simpan model")
    joblib.dump({
        "model": lda,
        "vectorizer": vec,
        "n_topics": n_topics,
        "topic_words": topic_words,
    }, MODEL_PATH)
    print(f"  {MODEL_PATH}")

    dataset_hash = sha256_of_file(DATA_PATH)[:16]
    log_entry = f"""
## {datetime.now().strftime("%Y-%m-%d %H:%M:%S")} — mode=lda
- dataset: {DATA_PATH} ({len(df)} dokumen >=5 token, sha256={dataset_hash}…)
- vocab: {len(vocab)} | n_topics: {n_topics}
- perplexity_scan: {json.dumps(perpl)}
- date_parsed: {n_parsed}/{len(df)}
- artefak: {MODEL_PATH}, {TOPIC_PER_DEST}, {TOPIC_PER_MONTH}, {TOPIC_KEYWORDS}
"""
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(log_entry)
    print(f"  appended {LOG_PATH}")


if __name__ == "__main__":
    main()
