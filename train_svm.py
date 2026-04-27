"""
Train SVM Sentiment Baseline untuk Dashboard Pariwisata Sulsel.

Dataset: dataset_sulsel_cleaned.csv (output preprocess_pariwisata.py)
Output:
- models/svm_sentiment.pkl  (Pipeline TF-IDF + LinearSVC)
- models/training_log.md    (append metric run)
"""
import hashlib
import json
import os
from datetime import datetime

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

RANDOM_STATE = 42
DATA_PATH = "dataset_sulsel_cleaned.csv"
MODEL_PATH = os.path.join("models", "svm_sentiment.pkl")
LOG_PATH = os.path.join("models", "training_log.md")


SEED_EXAMPLES = pd.DataFrame({
    "clean_text": [
        # POSITIF
        "tempatnya sangat bagus indah sekali",
        "bersih nyaman dan fasilitas lengkap",
        "pemandangan luar biasa menakjubkan",
        "sangat direkomendasikan untuk liburan",
        "stafnya ramah harga tiket murah",
        "sunset yang cantik sempurna",
        "udara sejuk asri bikin betah",
        "pengalaman luar biasa menyenangkan",
        # NEGATIF
        "tempat kotor banyak sampah berserakan",
        "pelayanan sangat buruk mengecewakan",
        "jalan menuju kesana rusak parah",
        "tiket terlalu mahal tidak sepadan",
        "bau busuk jorok tidak terawat",
        "macet panjang bikin emosi",
        "fasilitas rusak toilet mampet",
        "sangat menyesal datang kesini",
        # NETRAL
        "biasa saja tidak ada yang istimewa",
        "standar seperti tempat wisata pada umumnya",
        "lumayan untuk jalan sore santai",
        "cukup oke tidak terlalu buruk",
        "kunjungan yang biasa saja",
        "ya lumayan lah buat foto foto",
    ],
    "label": (
        ["positive"] * 8 + ["negative"] * 8 + ["neutral"] * 6
    ),
})


def rating_to_label(r: float) -> str:
    if r >= 4:
        return "positive"
    if r <= 2:
        return "negative"
    return "neutral"


def sha256_of_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    print(f"[1/6] Load {DATA_PATH}")
    df = pd.read_csv(DATA_PATH, encoding="utf-8-sig")
    df["clean_text"] = df["clean_text"].fillna("").astype(str)
    df = df[df["clean_text"].str.strip() != ""].copy()
    df = df.dropna(subset=["rating"]).copy()
    df["rating"] = df["rating"].astype(int)
    print(f"  baris setelah bersih: {len(df)}")

    print("[2/6] Bangun label dari rating + seed examples")
    df["label"] = df["rating"].apply(rating_to_label)
    full = pd.concat(
        [df[["clean_text", "label"]], SEED_EXAMPLES],
        ignore_index=True,
    )
    print("  distribusi label:")
    print(full["label"].value_counts().to_string())

    print("[3/6] Train/test split 80/20 stratify")
    X_train, X_test, y_train, y_test = train_test_split(
        full["clean_text"],
        full["label"],
        test_size=0.20,
        stratify=full["label"],
        random_state=RANDOM_STATE,
    )
    print(f"  train={len(X_train)} test={len(X_test)}")

    print("[4/6] Fit Pipeline TF-IDF (1-2 gram) + LinearSVC class_weight=balanced")
    pipe = Pipeline([
        (
            "tfidf",
            TfidfVectorizer(
                max_features=10000,
                ngram_range=(1, 2),
                min_df=2,
                sublinear_tf=True,
            ),
        ),
        (
            "clf",
            LinearSVC(C=1.0, class_weight="balanced", random_state=RANDOM_STATE),
        ),
    ])
    pipe.fit(X_train, y_train)

    print("[5/6] Evaluasi di test set")
    y_pred = pipe.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    macro_f1 = f1_score(y_test, y_pred, average="macro")
    labels_order = ["positive", "neutral", "negative"]
    per_class_f1 = f1_score(
        y_test, y_pred, labels=labels_order, average=None
    )
    cm = confusion_matrix(y_test, y_pred, labels=labels_order)
    report = classification_report(y_test, y_pred, digits=3)

    print()
    print("Classification Report:")
    print(report)
    print(f"Confusion Matrix (rows=true {labels_order}, cols=pred):")
    print(cm)
    print()

    print("[6/6] Simpan artefak")
    joblib.dump(pipe, MODEL_PATH)
    print(f"  {MODEL_PATH}")

    dataset_hash = sha256_of_file(DATA_PATH)[:16]
    metrics = {
        "accuracy": float(round(acc, 4)),
        "macro_f1": float(round(macro_f1, 4)),
        "f1_positive": float(round(per_class_f1[0], 4)),
        "f1_neutral": float(round(per_class_f1[1], 4)),
        "f1_negative": float(round(per_class_f1[2], 4)),
        "n_train": int(len(X_train)),
        "n_test": int(len(X_test)),
    }

    log_entry = f"""
## {datetime.now().strftime("%Y-%m-%d %H:%M:%S")} — mode=svm
- dataset: {DATA_PATH} ({len(df)} baris cleaned, sha256={dataset_hash}…)
- algoritma: LinearSVC + TF-IDF (1-2 gram), class_weight=balanced
- metrik: {json.dumps(metrics)}
- confusion_matrix (urut {labels_order}): {cm.tolist()}
- artefak: {MODEL_PATH}
"""
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(log_entry)
    print(f"  appended {LOG_PATH}")

    flag = "" if macro_f1 >= 0.55 else "  [WARN] Macro-F1 < 0.55 - kelas negative kemungkinan susah dibedakan."

    print()
    print("=" * 60)
    print("RINGKAS:")
    print(f"  Train: {len(X_train)} | Test: {len(X_test)}")
    print(f"  Accuracy: {acc:.4f} | Macro-F1: {macro_f1:.4f}")
    print(
        f"  Per-kelas F1: pos={per_class_f1[0]:.3f} "
        f"neu={per_class_f1[1]:.3f} neg={per_class_f1[2]:.3f}"
    )
    print(f"  Artefak: {MODEL_PATH}")
    if flag:
        print(flag)


if __name__ == "__main__":
    main()
