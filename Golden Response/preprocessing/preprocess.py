"""
preprocess.py
-------------
Data loading, cleaning, and feature-engineering pipeline for the Movie
Recommendation System.

The pipeline is intentionally defensive: the TMDB 5000 dataset (and most
public movie datasets) has inconsistent column names, missing values, and
stringified JSON columns, so every step here validates and falls back
gracefully rather than raising.
"""

import os
import sys

import numpy as np
import pandas as pd

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.helpers import extract_names, extract_year, get_decade
from utils.logger import get_logger

logger = get_logger(__name__)

# Candidate column names -> canonical name, to support slightly different
# public dataset exports (e.g. TMDB's original 'tmdb_5000_movies.csv' vs
# Kaggle re-exports use different casings/names for the same field).
COLUMN_ALIASES = {
    "title": ["title", "original_title", "movie_title", "name"],
    "overview": ["overview", "description", "plot"],
    "genres": ["genres", "genre"],
    "keywords": ["keywords", "plot_keywords", "tags"],
    "cast": ["cast", "actors"],
    "director": ["director"],
    "release_date": ["release_date", "release_year", "year"],
    "runtime": ["runtime", "duration"],
    "vote_average": ["vote_average", "rating", "imdb_score"],
    "vote_count": ["vote_count", "num_votes"],
    "popularity": ["popularity"],
    "original_language": ["original_language", "language"],
    "budget": ["budget"],
    "revenue": ["revenue", "gross"],
    "poster_path": ["poster_path", "poster_url", "poster"],
}

REQUIRED_COLUMNS = ["title", "overview", "genres"]


class DatasetNotFoundError(Exception):
    pass


def resolve_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Renames whatever columns are present to the canonical schema."""
    rename_map = {}
    lower_cols = {c.lower(): c for c in df.columns}
    for canonical, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in lower_cols:
                rename_map[lower_cols[alias]] = canonical
                break
    df = df.rename(columns=rename_map)
    return df


def load_dataset(path: str) -> pd.DataFrame:
    """
    Loads the movie dataset from `path`. Raises DatasetNotFoundError with a
    clear, user-facing message if the file is missing or unreadable, so the
    calling UI layer can render helpful instructions instead of crashing.
    """
    if not os.path.exists(path):
        raise DatasetNotFoundError(
            f"Dataset not found at '{path}'. Please download the TMDB 5000 "
            "Movies dataset (or run data/generate_sample_dataset.py for a "
            "demo dataset) and place it at this location."
        )

    try:
        df = pd.read_csv(path, low_memory=False)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Failed to read dataset at %s", path)
        raise DatasetNotFoundError(
            f"Could not read the dataset file at '{path}'. It may be "
            f"corrupted or in an unsupported format. Details: {exc}"
        ) from exc

    df = resolve_columns(df)

    missing_required = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_required:
        raise DatasetNotFoundError(
            "The dataset is missing required columns: "
            f"{', '.join(missing_required)}. Please use a dataset compatible "
            "with the TMDB 5000 Movies schema."
        )

    logger.info("Loaded raw dataset with shape %s from %s", df.shape, path)
    return df


def clean_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """
    Cleans the raw dataframe: handles missing values, coerces types, and
    drops unusable rows.
    """
    df = df.copy()

    # Ensure all expected columns exist, even if absent from source file.
    for canonical in COLUMN_ALIASES:
        if canonical not in df.columns:
            df[canonical] = np.nan

    # Drop rows without a title or overview -- unusable for recommendations.
    df["title"] = df["title"].astype(str).str.strip()
    df = df[(df["title"] != "") & (df["title"].str.lower() != "nan")]
    df["overview"] = df["overview"].fillna("").astype(str)

    # Numeric columns: coerce, then fill with sensible defaults.
    numeric_defaults = {
        "runtime": df["runtime"] if "runtime" in df else np.nan,
        "vote_average": 0.0,
        "vote_count": 0,
        "popularity": 0.0,
        "budget": 0,
        "revenue": 0,
    }
    for col in ["runtime", "vote_average", "vote_count", "popularity", "budget", "revenue"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df["runtime"] = df["runtime"].fillna(df["runtime"].median() if df["runtime"].notna().any() else 100)
    df["vote_average"] = df["vote_average"].fillna(0.0)
    df["vote_count"] = df["vote_count"].fillna(0).astype(int)
    df["popularity"] = df["popularity"].fillna(0.0)
    df["budget"] = df["budget"].fillna(0).astype(float)
    df["revenue"] = df["revenue"].fillna(0).astype(float)

    # Categorical / text columns.
    df["original_language"] = df["original_language"].fillna("unknown").astype(str)
    df["director"] = df["director"].fillna("Unknown").astype(str).str.strip()
    df["director"] = df["director"].replace("", "Unknown")
    df["poster_path"] = df["poster_path"].fillna("")

    # genres / keywords / cast may be stringified JSON or already lists.
    df["genres_list"] = df["genres"].apply(lambda v: extract_names(v))
    df["keywords_list"] = df["keywords"].apply(lambda v: extract_names(v))
    df["cast_list"] = df["cast"].apply(lambda v: extract_names(v, limit=6))

    df["genres_list"] = df["genres_list"].apply(lambda g: g if g else ["Unknown"])

    # Release date / year / decade.
    df["release_date"] = df["release_date"].astype(str)
    df["release_year"] = df["release_date"].apply(extract_year)
    median_year = df["release_year"].dropna()
    median_year = int(median_year.median()) if not median_year.empty else 2000
    df["release_year"] = df["release_year"].fillna(median_year).astype(int)
    df["decade"] = df["release_year"].apply(get_decade)

    # Drop exact duplicate titles+year to avoid skewing recommendations/analytics.
    df = df.drop_duplicates(subset=["title", "release_year"], keep="first")

    df = df.reset_index(drop=True)
    logger.info("Cleaned dataset shape: %s", df.shape)
    return df


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Adds engineered features used by the recommender, clustering model, and
    analytics/insights layers.
    """
    df = df.copy()

    df["genres_str"] = df["genres_list"].apply(lambda lst: " ".join(str(x).replace(" ", "") for x in lst))
    df["keywords_str"] = df["keywords_list"].apply(lambda lst: " ".join(str(x).replace(" ", "") for x in lst))
    df["cast_str"] = df["cast_list"].apply(lambda lst: " ".join(str(x).replace(" ", "") for x in lst))
    df["director_str"] = df["director"].apply(lambda d: str(d).replace(" ", ""))

    # Combined "soup" of text features for TF-IDF, each feature repeated for
    # relative weighting (overview counts once, tags/cast/director/genres
    # get extra emphasis since they carry more signal for similarity).
    df["content_soup"] = (
        df["overview"] + " " +
        (df["genres_str"] + " ") * 3 +
        (df["keywords_str"] + " ") * 2 +
        (df["cast_str"] + " ") * 2 +
        (df["director_str"] + " ") * 3
    ).str.lower()

    # Simple engineered numeric features for clustering / analytics.
    df["profit"] = df["revenue"] - df["budget"]
    df["vote_average"] = df["vote_average"].clip(0, 10)

    return df


def load_and_prepare(path: str) -> pd.DataFrame:
    """Full pipeline: load -> clean -> engineer features."""
    raw = load_dataset(path)
    cleaned = clean_dataset(raw)
    prepared = engineer_features(cleaned)
    return prepared
