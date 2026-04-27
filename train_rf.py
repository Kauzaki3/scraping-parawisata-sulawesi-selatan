"""
Train Random Forest Regressor untuk Predicted Rating.

Tujuan dashboard: "Destinasi Cocok untuk Anda XX%".
Target: rating (1-5). Feature engineering pakai leave-one-out untuk hindari leakage.

Output:
- models/rf_rating.pkl              (model + encoders + feature names)
- models/feature_importance.csv
- append models/training_log.md
"""
import hashlib
import json
import os
from datetime import datetime

import joblib
import numpy as np
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

RANDOM_STATE = 42
DATA_PATH = "dataset_sulsel_cleaned.csv"
MODEL_PATH = os.path.join("models", "rf_rating.pkl")
IMPORTANCE_CSV = os.path.join("models", "feature_importance.csv")
LOG_PATH = os.path.join("models", "training_log.md")


def sha256_of_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    print(f"[1/7] Load {DATA_PATH}")
    df = pd.read_csv(DATA_PATH, encoding="utf-8-sig")
    df = df.dropna(subset=["rating", "user_id", "location_name", "location_category"]).copy()
    df["rating"] = df["rating"].astype(int)
    df = df.reset_index(drop=True)
    n_total = len(df)
    print(f"  baris: {n_total}")

    # Sanity check user sparsity
    user_review_count = df["user_id"].value_counts()
    pct_user_2plus = (user_review_count >= 2).mean() * 100
    n_user_2plus = (user_review_count >= 2).sum()
    print(
        f"  user unik: {len(user_review_count)} | user dgn >=2 ulasan: "
        f"{n_user_2plus} ({pct_user_2plus:.1f}%)"
    )
    if pct_user_2plus < 10:
        print(
            "  [WARN] <10% user punya riwayat. Model akan dominan oleh fitur destinasi, "
            "bukan personalisasi user. Tetap dilatih sebagai bukti pipeline."
        )

    GLOBAL_MEAN = df["rating"].mean()
    print(f"  global mean rating: {GLOBAL_MEAN:.4f}")

    print("[2/7] Feature engineering (leave-one-out)")

    # User-level LOO
    user_count = df.groupby("user_id")["rating"].transform("count")
    user_sum = df.groupby("user_id")["rating"].transform("sum")
    df["user_n_reviews_loo"] = (user_count - 1).astype(float)
    with np.errstate(divide="ignore", invalid="ignore"):
        df["user_avg_rating_loo"] = (user_sum - df["rating"]) / (user_count - 1).replace(0, np.nan)
    df["user_avg_rating_loo"] = df["user_avg_rating_loo"].fillna(GLOBAL_MEAN)

    # Location-level LOO
    df["_is_pos"] = (df["rating"] >= 4).astype(int)
    loc_count = df.groupby("location_name")["rating"].transform("count")
    loc_sum = df.groupby("location_name")["rating"].transform("sum")
    loc_pos_sum = df.groupby("location_name")["_is_pos"].transform("sum")
    df["loc_n_reviews_loo"] = (loc_count - 1).astype(float)
    with np.errstate(divide="ignore", invalid="ignore"):
        df["loc_avg_rating_loo"] = (loc_sum - df["rating"]) / (loc_count - 1).replace(0, np.nan)
        df["loc_pct_positive_loo"] = (loc_pos_sum - df["_is_pos"]) / (loc_count - 1).replace(0, np.nan)
    df["loc_avg_rating_loo"] = df["loc_avg_rating_loo"].fillna(GLOBAL_MEAN)
    df["loc_pct_positive_loo"] = df["loc_pct_positive_loo"].fillna(df["_is_pos"].mean())

    # User × kategori: pernah pos di kategori sama (LOO)?
    uc_pos_count = df[df["_is_pos"] == 1].groupby(["user_id", "location_category"]).size()
    uc_pos_dict = uc_pos_count.to_dict()
    def _user_likes_cat(row):
        cnt = uc_pos_dict.get((row["user_id"], row["location_category"]), 0)
        if row["_is_pos"] == 1:
            cnt -= 1
        return int(cnt > 0)
    df["user_likes_category"] = df.apply(_user_likes_cat, axis=1)

    # Kabupaten frequency encoding
    kab_freq = df["kabupaten_kota"].value_counts(normalize=True).to_dict() if "kabupaten_kota" in df.columns else {}
    df["kabupaten_freq"] = df["kabupaten_kota"].map(kab_freq).fillna(0) if "kabupaten_kota" in df.columns else 0

    # One-hot category
    cat_dummies = pd.get_dummies(df["location_category"], prefix="cat")

    feature_cols_numeric = [
        "user_n_reviews_loo", "user_avg_rating_loo",
        "loc_n_reviews_loo", "loc_avg_rating_loo", "loc_pct_positive_loo",
        "user_likes_category", "kabupaten_freq",
    ]
    X = pd.concat([df[feature_cols_numeric], cat_dummies], axis=1)
    y = df["rating"].values
    feature_names = X.columns.tolist()
    print(f"  jumlah fitur: {len(feature_names)}")
    print(f"  fitur: {feature_names}")

    print("[3/7] Train/test split 80/20 stratify by rating")
    X_train, X_test, y_train, y_test = train_test_split(
        X.values, y, test_size=0.20, stratify=y, random_state=RANDOM_STATE
    )
    print(f"  train={len(X_train)} test={len(X_test)}")

    print("[4/7] Baseline: DummyRegressor mean")
    dummy = DummyRegressor(strategy="mean")
    dummy.fit(X_train, y_train)
    y_pred_base = dummy.predict(X_test)
    rmse_base = float(np.sqrt(mean_squared_error(y_test, y_pred_base)))
    mae_base = float(mean_absolute_error(y_test, y_pred_base))
    r2_base = float(r2_score(y_test, y_pred_base))
    print(f"  RMSE={rmse_base:.4f} MAE={mae_base:.4f} R2={r2_base:.4f}")

    print("[5/7] RandomForestRegressor(n_estimators=300, max_depth=12, min_samples_leaf=5)")
    rf = RandomForestRegressor(
        n_estimators=300, max_depth=12, min_samples_leaf=5,
        random_state=RANDOM_STATE, n_jobs=-1,
    )
    rf.fit(X_train, y_train)
    y_pred = rf.predict(X_test)
    rmse = float(np.sqrt(mean_squared_error(y_test, y_pred)))
    mae = float(mean_absolute_error(y_test, y_pred))
    r2 = float(r2_score(y_test, y_pred))
    print(f"  RMSE={rmse:.4f} MAE={mae:.4f} R2={r2:.4f}")
    improvement_pct = (rmse_base - rmse) / rmse_base * 100
    print(f"  Improvement vs baseline: {improvement_pct:+.2f}% RMSE")

    print("[6/7] Feature importance")
    imp = pd.DataFrame({
        "feature": feature_names,
        "importance": rf.feature_importances_,
    }).sort_values("importance", ascending=False).reset_index(drop=True)
    imp.to_csv(IMPORTANCE_CSV, index=False, encoding="utf-8-sig")
    print(imp.head(10).to_string(index=False))

    print("[7/7] Simpan model")
    joblib.dump({
        "model": rf,
        "feature_names": feature_names,
        "kab_freq": kab_freq,
        "category_columns": cat_dummies.columns.tolist(),
        "global_mean": float(GLOBAL_MEAN),
    }, MODEL_PATH)
    print(f"  {MODEL_PATH}")
    print(f"  {IMPORTANCE_CSV}")

    flag = ""
    if r2 < 0.10:
        flag = "  [WARN] R2 < 0.10 - model nyaris tidak punya predictive power di luar baseline."
    elif rmse >= rmse_base:
        flag = "  [WARN] RMSE tidak lebih baik dari baseline mean."
    else:
        flag = f"  [OK] Improvement {improvement_pct:+.2f}% vs baseline mean."

    dataset_hash = sha256_of_file(DATA_PATH)[:16]
    metrics = {
        "rmse": round(rmse, 4), "mae": round(mae, 4), "r2": round(r2, 4),
        "rmse_baseline_mean": round(rmse_base, 4),
        "improvement_pct": round(improvement_pct, 2),
        "n_train": int(len(X_train)), "n_test": int(len(X_test)),
        "n_features": int(len(feature_names)),
        "pct_user_2plus": round(float(pct_user_2plus), 2),
    }
    log_entry = f"""
## {datetime.now().strftime("%Y-%m-%d %H:%M:%S")} — mode=rf
- dataset: {DATA_PATH} ({n_total} baris cleaned, sha256={dataset_hash}…)
- algoritma: RandomForestRegressor(n_estimators=300, max_depth=12, min_samples_leaf=5)
- metrik: {json.dumps(metrics)}
- top5_feature_importance: {imp.head(5).to_dict(orient='records')}
- artefak: {MODEL_PATH}, {IMPORTANCE_CSV}
"""
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(log_entry)
    print(f"  appended {LOG_PATH}")

    print()
    print("=" * 60)
    print("RINGKAS:")
    print(f"  Train: {len(X_train)} | Test: {len(X_test)} | Features: {len(feature_names)}")
    print(f"  RF       RMSE: {rmse:.4f} | MAE: {mae:.4f} | R²: {r2:.4f}")
    print(f"  Baseline RMSE: {rmse_base:.4f} | MAE: {mae_base:.4f} | R²: {r2_base:.4f}")
    print(f"  Improvement: {improvement_pct:+.2f}%")
    print(f"  Top 3 fitur penting:")
    for _, row in imp.head(3).iterrows():
        print(f"    {row['feature']}: {row['importance']:.4f}")
    print(flag)


if __name__ == "__main__":
    main()
