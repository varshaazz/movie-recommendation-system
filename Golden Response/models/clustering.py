"""
clustering.py
-------------
Movie Clustering using K-Means.

Why K-Means:
------------
K-Means partitions movies into K groups by minimizing the within-cluster
variance of numeric features (popularity, runtime, rating, vote_count).
It's a good fit here because:
  - It's fast and scales well even as the dataset grows.
  - The resulting clusters are easy to interpret and label (e.g.
    "Mainstream Blockbusters" vs "Niche Highly-Rated Films") by looking at
    each cluster's feature averages.
  - It complements the content-based recommender: TF-IDF/cosine similarity
    captures *what a movie is about*, while K-Means clusters capture
    *how a movie performs / feels* (popular vs. niche, long vs. short,
    critically loved vs. divisive).
"""

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.logger import get_logger

logger = get_logger(__name__)

CLUSTER_FEATURES = ["popularity", "runtime", "vote_average", "vote_count"]


def _label_cluster(profile: pd.Series) -> str:
    """
    Produces a human-readable label for a cluster based on its mean feature
    values relative to the overall dataset (passed in via z-scores already
    computed upstream is avoided here for simplicity -- we use rank-based
    heuristics instead).
    """
    labels = []

    if profile["popularity_rank"] >= 0.66:
        labels.append("Blockbuster / High-Buzz")
    elif profile["popularity_rank"] <= 0.33:
        labels.append("Niche / Low-Buzz")
    else:
        labels.append("Moderately Popular")

    if profile["vote_average_rank"] >= 0.66:
        labels.append("Critically Acclaimed")
    elif profile["vote_average_rank"] <= 0.33:
        labels.append("Mixed/Lower Rated")

    if profile["runtime_rank"] >= 0.66:
        labels.append("Long Runtime")
    elif profile["runtime_rank"] <= 0.33:
        labels.append("Short Runtime")

    return " · ".join(labels)


def run_clustering(df: pd.DataFrame, n_clusters: int = 5, random_state: int = 42):
    """
    Fits K-Means on standardized [popularity, runtime, vote_average,
    vote_count] features.

    Returns:
        df_clustered: original dataframe with added 'cluster' and
                       'cluster_label' columns.
        cluster_summary: dataframe summarizing each cluster's profile.
        model: the fitted KMeans instance (for inspection/testing).
    """
    df = df.copy()
    feature_data = df[CLUSTER_FEATURES].fillna(0).astype(float)

    n_clusters = max(2, min(n_clusters, len(df) - 1)) if len(df) > 2 else 2

    scaler = StandardScaler()
    scaled = scaler.fit_transform(feature_data)

    logger.info("Running KMeans with k=%d on %d movies", n_clusters, len(df))
    model = KMeans(n_clusters=n_clusters, random_state=random_state, n_init=10)
    df["cluster"] = model.fit_predict(scaled)

    # Build cluster summary with percentile ranks (0-1) for interpretability.
    summary_rows = []
    ranks = df[CLUSTER_FEATURES].rank(pct=True)
    ranks.columns = [f"{c}_rank" for c in CLUSTER_FEATURES]
    df_with_ranks = pd.concat([df, ranks], axis=1)

    for cluster_id in sorted(df["cluster"].unique()):
        subset = df_with_ranks[df_with_ranks["cluster"] == cluster_id]
        profile = subset[[f"{c}_rank" for c in CLUSTER_FEATURES]].mean()
        label = _label_cluster(profile)
        summary_rows.append({
            "cluster": cluster_id,
            "label": label,
            "count": len(subset),
            "avg_popularity": subset["popularity"].mean(),
            "avg_runtime": subset["runtime"].mean(),
            "avg_rating": subset["vote_average"].mean(),
            "avg_vote_count": subset["vote_count"].mean(),
        })

    cluster_summary = pd.DataFrame(summary_rows).sort_values("cluster").reset_index(drop=True)

    label_map = dict(zip(cluster_summary["cluster"], cluster_summary["label"]))
    df["cluster_label"] = df["cluster"].map(label_map)

    return df, cluster_summary, model


def suggest_optimal_k(df: pd.DataFrame, k_range=range(2, 9)) -> pd.DataFrame:
    """
    Computes inertia (within-cluster sum of squares) for a range of k values
    so the UI can render an elbow chart to help justify the chosen k.
    """
    feature_data = df[CLUSTER_FEATURES].fillna(0).astype(float)
    scaler = StandardScaler()
    scaled = scaler.fit_transform(feature_data)

    results = []
    max_k = min(max(k_range), len(df) - 1)
    for k in k_range:
        if k > max_k or k < 2:
            continue
        model = KMeans(n_clusters=k, random_state=42, n_init=10)
        model.fit(scaled)
        results.append({"k": k, "inertia": model.inertia_})

    return pd.DataFrame(results)
