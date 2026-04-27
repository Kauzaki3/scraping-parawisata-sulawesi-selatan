
## 2026-04-26 21:38:28 — mode=svm
- dataset: dataset_sulsel_cleaned.csv (1882 baris cleaned, sha256=207169bf6d6da5cd…)
- algoritma: LinearSVC + TF-IDF (1-2 gram), class_weight=balanced
- metrik: {"accuracy": 0.8871, "macro_f1": 0.3924, "f1_positive": 0.941, "f1_neutral": 0.125, "f1_negative": 0.1111, "n_train": 1523, "n_test": 381}
- confusion_matrix (urut ['positive', 'neutral', 'negative']): [[335, 3, 1], [24, 2, 1], [14, 0, 1]]
- artefak: models\svm_sentiment.pkl

## 2026-04-26 21:45:49 — mode=kmeans
- dataset: dataset_sulsel_cleaned.csv (1888 baris cleaned, sha256=207169bf6d6da5cd…)
- destinasi unik: 101 | fitur: 10
- K_final: 8 | silhouette: 0.5276
- semua_K_scores: [{"k": 2, "silhouette": 0.2897, "inertia": 825.09}, {"k": 3, "silhouette": 0.3264, "inertia": 676.68}, {"k": 4, "silhouette": 0.3549, "inertia": 571.73}, {"k": 5, "silhouette": 0.3853, "inertia": 461.97}, {"k": 6, "silhouette": 0.4406, "inertia": 359.55}, {"k": 7, "silhouette": 0.4928, "inertia": 261.48}, {"k": 8, "silhouette": 0.5276, "inertia": 192.63}]
- artefak: models\kmeans_destinasi.pkl, models\destinasi_clusters.csv

## 2026-04-26 21:48:44 — mode=lda
- dataset: dataset_sulsel_cleaned.csv (1729 dokumen >=5 token, sha256=207169bf6d6da5cd…)
- vocab: 1617 | n_topics: 8
- perplexity_scan: {"5": 837.03, "8": 864.99, "10": 867.4, "12": 906.38}
- date_parsed: 1335/1729
- artefak: models\lda_model.pkl, models\topic_per_destinasi.csv, models\topic_per_month.csv, models\topic_keywords.txt

## 2026-04-26 22:03:03 — mode=rf
- dataset: dataset_sulsel_cleaned.csv (1888 baris cleaned, sha256=207169bf6d6da5cd…)
- algoritma: RandomForestRegressor(n_estimators=300, max_depth=12, min_samples_leaf=5)
- metrik: {"rmse": 0.7214, "mae": 0.4454, "r2": 0.2778, "rmse_baseline_mean": 0.8489, "improvement_pct": 15.02, "n_train": 1510, "n_test": 378, "n_features": 13, "pct_user_2plus": 13.69}
- top5_feature_importance: [{'feature': 'loc_avg_rating_loo', 'importance': 0.461570218958555}, {'feature': 'loc_pct_positive_loo', 'importance': 0.28812127467244864}, {'feature': 'user_avg_rating_loo', 'importance': 0.09822410151893429}, {'feature': 'cat_Bahari', 'importance': 0.040932610275722266}, {'feature': 'cat_Alam', 'importance': 0.03448878334424153}]
- artefak: models\rf_rating.pkl, models\feature_importance.csv

## 2026-04-27 02:08:26 — mode=kmeans
- dataset: dataset_sulsel_cleaned.csv (1888 baris cleaned, sha256=9b96459212f9823e…)
- destinasi unik: 101 | fitur: 10
- K_final: 8 | silhouette: 0.5276
- semua_K_scores: [{"k": 2, "silhouette": 0.2897, "inertia": 825.09}, {"k": 3, "silhouette": 0.3264, "inertia": 676.68}, {"k": 4, "silhouette": 0.3549, "inertia": 571.73}, {"k": 5, "silhouette": 0.3853, "inertia": 461.97}, {"k": 6, "silhouette": 0.4406, "inertia": 359.55}, {"k": 7, "silhouette": 0.4928, "inertia": 261.48}, {"k": 8, "silhouette": 0.5276, "inertia": 192.63}]
- artefak: models\kmeans_destinasi.pkl, models\destinasi_clusters.csv

## 2026-04-27 02:08:39 — mode=rf
- dataset: dataset_sulsel_cleaned.csv (1888 baris cleaned, sha256=9b96459212f9823e…)
- algoritma: RandomForestRegressor(n_estimators=300, max_depth=12, min_samples_leaf=5)
- metrik: {"rmse": 0.6864, "mae": 0.4236, "r2": 0.3462, "rmse_baseline_mean": 0.8489, "improvement_pct": 19.14, "n_train": 1510, "n_test": 378, "n_features": 13, "pct_user_2plus": 13.69}
- top5_feature_importance: [{'feature': 'loc_avg_rating_loo', 'importance': 0.4163073407291941}, {'feature': 'loc_pct_positive_loo', 'importance': 0.2367267368396572}, {'feature': 'kabupaten_freq', 'importance': 0.16090994687808352}, {'feature': 'user_avg_rating_loo', 'importance': 0.08280696445297699}, {'feature': 'cat_Alam', 'importance': 0.029266423053502907}]
- artefak: models\rf_rating.pkl, models\feature_importance.csv
