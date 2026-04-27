"""
Build master_dashboard_data.csv dengan join data BPS + sentimen agregat.

Pipeline:
1. Load dataset_sulsel_cleaned.csv (post-fix mapping kabupaten 100%)
2. Load model SVM terlatih dari models/svm_sentiment.pkl
3. Prediksi sentimen tiap ulasan
4. Agregat per kabupaten_kota (total_ulasan_online, skor_sentimen_positif)
5. Join dengan BPS '07_wisnus_kabupaten_tujuan.csv'
6. Tulis master_dashboard_data.csv

Mengganti logika build_model.py:74-96 dengan model SVM yang proper
(train/test split, class_weight=balanced) dari pipeline latih-model.
"""
import glob
import os
import sys

import joblib
import pandas as pd

DATA_PATH = "dataset_sulsel_cleaned.csv"
SVM_PATH = os.path.join("models", "svm_sentiment.pkl")
OUTPUT_PATH = "master_dashboard_data.csv"


def find_bps_file() -> str:
    candidates = glob.glob(
        os.path.join("**", "07_wisnus_kabupaten_tujuan.csv"), recursive=True
    )
    if not candidates:
        sys.exit("ERROR: file BPS '07_wisnus_kabupaten_tujuan.csv' tidak ditemukan.")
    return candidates[0]


def main() -> None:
    print(f"[1/5] Load {DATA_PATH}")
    df = pd.read_csv(DATA_PATH, encoding="utf-8-sig")
    df["clean_text"] = df["clean_text"].fillna("").astype(str)
    print(f"  baris: {len(df)} | kabupaten unik: {df['kabupaten_kota'].nunique()}")

    print(f"[2/5] Load SVM dari {SVM_PATH}")
    pipe = joblib.load(SVM_PATH)
    print(f"  tipe: {type(pipe).__name__}")

    print("[3/5] Prediksi sentimen")
    df["prediksi_sentimen"] = pipe.predict(df["clean_text"])
    sent_dist = df["prediksi_sentimen"].value_counts(normalize=True).round(4) * 100
    print(f"  distribusi: {sent_dist.to_dict()}")

    print("[4/5] Agregat per kabupaten_kota")
    df_agregat = df.groupby("kabupaten_kota").agg(
        total_ulasan_online=("prediksi_sentimen", "count"),
        skor_sentimen_positif=(
            "prediksi_sentimen",
            lambda x: (x.str.lower() == "positive").mean() * 100,
        ),
        avg_rating=("rating", "mean"),
        n_destinasi=("location_name", "nunique"),
    ).round(2).reset_index()
    print(f"  kabupaten teragregat: {len(df_agregat)}")
    print(df_agregat.to_string(index=False))

    print("[5/5] Join dengan BPS")
    bps_file = find_bps_file()
    print(f"  BPS file: {bps_file}")
    df_bps = pd.read_csv(bps_file)
    df_bps["kabupaten_kota"] = df_bps["kabupaten_kota"].str.strip()
    df_agregat["kabupaten_kota"] = df_agregat["kabupaten_kota"].str.strip()

    df_master = pd.merge(df_bps, df_agregat, on="kabupaten_kota", how="left")

    # Imputasi default untuk kabupaten yang tidak punya ulasan online
    df_master["total_ulasan_online"] = df_master["total_ulasan_online"].fillna(0).astype(int)
    df_master["skor_sentimen_positif"] = df_master["skor_sentimen_positif"].fillna(50.00)
    df_master["n_destinasi"] = df_master["n_destinasi"].fillna(0).astype(int)
    df_master["avg_rating"] = df_master["avg_rating"].fillna(0.0)

    df_master.to_csv(OUTPUT_PATH, index=False)
    print(f"\n  output: {OUTPUT_PATH} ({len(df_master)} baris)")

    print()
    print("=" * 60)
    print("RINGKAS:")
    matched = (df_master["total_ulasan_online"] > 0).sum()
    print(f"  Kabupaten BPS total: {len(df_master)}")
    print(f"  Kabupaten dengan data ulasan: {matched}")
    print(f"  Kabupaten tanpa ulasan (imputasi 50%): {len(df_master) - matched}")
    print()
    top = df_master.nlargest(5, "total_ulasan_online")[
        ["kabupaten_kota", "total_ulasan_online", "skor_sentimen_positif", "avg_rating", "n_destinasi"]
    ]
    print("Top-5 kabupaten by jumlah ulasan online:")
    print(top.to_string(index=False))
    print()
    bottom = df_master[df_master["total_ulasan_online"] > 0].nsmallest(5, "skor_sentimen_positif")[
        ["kabupaten_kota", "total_ulasan_online", "skor_sentimen_positif", "avg_rating"]
    ]
    print("Bottom-5 kabupaten by skor sentimen positif:")
    print(bottom.to_string(index=False))


if __name__ == "__main__":
    main()
