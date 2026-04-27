"""
Train KMeans Klaster Destinasi untuk Dashboard Pariwisata Sulsel.

Aggregate fitur per location_name:
- avg_rating, n_reviews, pct_positive (>=4), pct_negative (<=2)
- One-hot location_category

Output:
- models/kmeans_destinasi.pkl   (model + scaler + feature names)
- models/destinasi_clusters.csv (location_name, cluster_id, distance_to_centroid)
- append models/training_log.md
"""
import hashlib
import json
import os
from datetime import datetime

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

RANDOM_STATE = 42
DATA_PATH = "dataset_sulsel_cleaned.csv"
MODEL_PATH = os.path.join("models", "kmeans_destinasi.pkl")
CLUSTERS_CSV = os.path.join("models", "destinasi_clusters.csv")
LOG_PATH = os.path.join("models", "training_log.md")


def sha256_of_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    print(f"[1/6] Load {DATA_PATH}")
    df = pd.read_csv(DATA_PATH, encoding="utf-8-sig")
    df = df.dropna(subset=["rating", "location_name"]).copy()
    df["rating"] = df["rating"].astype(int)
    print(f"  baris: {len(df)} | lokasi unik: {df['location_name'].nunique()}")

    print("[2/6] Aggregate fitur per destinasi")
    agg = df.groupby("location_name").agg(
        avg_rating=("rating", "mean"),
        n_reviews=("rating", "count"),
        pct_positive=("rating", lambda x: (x >= 4).mean()),
        pct_negative=("rating", lambda x: (x <= 2).mean()),
        location_category=("location_category", lambda s: s.mode().iat[0] if not s.mode().empty else "Unknown"),
        kabupaten_kota=("kabupaten_kota", lambda s: s.mode().iat[0] if not s.mode().empty else "Unknown"),
    ).reset_index()
    print(f"  destinasi: {len(agg)}")

    cat_dummies = pd.get_dummies(agg["location_category"], prefix="cat")
    feat_numeric = agg[["avg_rating", "n_reviews", "pct_positive", "pct_negative"]].copy()
    X_raw = pd.concat([feat_numeric, cat_dummies], axis=1)
    feature_names = X_raw.columns.tolist()
    print(f"  fitur: {feature_names}")

    print("[3/6] StandardScaler")
    scaler = StandardScaler()
    X = scaler.fit_transform(X_raw.values)

    print("[4/6] Cari K terbaik (K=2..8) via silhouette + inertia")
    scores = []
    for k in range(2, 9):
        km = KMeans(n_clusters=k, random_state=RANDOM_STATE, n_init=10)
        labels = km.fit_predict(X)
        sil = silhouette_score(X, labels)
        scores.append({
            "k": k,
            "silhouette": float(round(sil, 4)),
            "inertia": float(round(km.inertia_, 2)),
        })
        print(f"  K={k}: silhouette={sil:.4f}  inertia={km.inertia_:.1f}")

    best_by_sil = max(scores, key=lambda r: r["silhouette"])
    print(f"  Silhouette terbaik: K={best_by_sil['k']} ({best_by_sil['silhouette']})")

    K_FINAL = best_by_sil["k"]
    print(f"  Pakai K={K_FINAL} (silhouette terbaik)")

    print(f"[5/6] Fit final dengan K={K_FINAL}")
    km_final = KMeans(n_clusters=K_FINAL, random_state=RANDOM_STATE, n_init=10)
    cluster_ids = km_final.fit_predict(X)
    distances = np.linalg.norm(X - km_final.cluster_centers_[cluster_ids], axis=1)

    agg["cluster_id"] = cluster_ids
    agg["distance_to_centroid"] = distances.round(4)

    output_cols = [
        "location_name", "kabupaten_kota", "location_category",
        "avg_rating", "n_reviews", "pct_positive", "pct_negative",
        "cluster_id", "distance_to_centroid",
    ]
    agg[output_cols].to_csv(CLUSTERS_CSV, index=False, encoding="utf-8-sig")

    # Profil per klaster (mean fitur asli, sebelum scale)
    print()
    print("Profil klaster (mean fitur asli):")
    profile = agg.groupby("cluster_id").agg(
        n_destinasi=("location_name", "count"),
        avg_rating=("avg_rating", "mean"),
        avg_n_reviews=("n_reviews", "mean"),
        avg_pct_positive=("pct_positive", "mean"),
        avg_pct_negative=("pct_negative", "mean"),
        kategori_dominan=("location_category", lambda s: s.mode().iat[0] if not s.mode().empty else "-"),
    ).round(3)
    print(profile.to_string())
    print()

    # Top-3 destinasi terdekat ke centroid per klaster (sample untuk interpretasi user)
    print("Top-3 destinasi terdekat ke centroid per klaster:")
    for cid in sorted(agg["cluster_id"].unique()):
        sub = agg[agg["cluster_id"] == cid].sort_values("distance_to_centroid").head(3)
        names = ", ".join(sub["location_name"].tolist())
        cat_dom = sub["location_category"].mode().iat[0] if not sub["location_category"].mode().empty else "-"
        print(f"  Klaster {cid} ({cat_dom}): {names}")
    print()

    print("[6/6] Simpan artefak")
    joblib.dump({
        "model": km_final,
        "scaler": scaler,
        "feature_names": feature_names,
        "k": K_FINAL,
    }, MODEL_PATH)
    print(f"  {MODEL_PATH}")
    print(f"  {CLUSTERS_CSV}")

    dataset_hash = sha256_of_file(DATA_PATH)[:16]
    log_entry = f"""
## {datetime.now().strftime("%Y-%m-%d %H:%M:%S")} — mode=kmeans
- dataset: {DATA_PATH} ({len(df)} baris cleaned, sha256={dataset_hash}…)
- destinasi unik: {len(agg)} | fitur: {len(feature_names)}
- K_final: {K_FINAL} | silhouette: {best_by_sil['silhouette']}
- semua_K_scores: {json.dumps(scores)}
- artefak: {MODEL_PATH}, {CLUSTERS_CSV}
"""
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(log_entry)
    print(f"  appended {LOG_PATH}")


if __name__ == "__main__":
    main()
