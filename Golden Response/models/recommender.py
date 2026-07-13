"""
recommender.py
---------------
Content-Based Movie Recommendation Engine.

Algorithm: TF-IDF Vectorization + Cosine Similarity
-----------------------------------------------------
Why this approach was chosen:

1. Content-based filtering needs no user-interaction history (no ratings
   matrix, no other users) -- it works from day one on a fresh dataset,
   which fits a dataset-driven app like this one.
2. TF-IDF (Term Frequency - Inverse Document Frequency) converts each
   movie's combined text profile (overview + genres + keywords + cast +
   director) into a numeric vector, down-weighting common/uninformative
   words (e.g. "the", "man") and up-weighting distinctive terms that
   actually characterize a movie (e.g. "heist", "ChristopherNolan").
3. Cosine similarity measures the angle between two TF-IDF vectors,
   which captures similarity of *content* regardless of document length --
   ideal since overviews vary a lot in length. A score near 1 means the
   two movies talk about very similar things; a score near 0 means they
   share almost no thematic overlap.
4. It's fully interpretable: we can point to shared genres/cast/keywords
   as the "reason" for a recommendation, which a black-box model (e.g.
   deep embeddings) would not give us as easily for a portfolio project.
"""

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.logger import get_logger

logger = get_logger(__name__)


class ContentBasedRecommender:
    """
    Wraps a fitted TF-IDF vectorizer + cosine-similarity matrix over the
    dataset's `content_soup` column, exposing a simple `.recommend()` API.
    """

    def __init__(self, df: pd.DataFrame):
        self.df = df.reset_index(drop=True)
        self.vectorizer = None
        self.tfidf_matrix = None
        self.similarity_matrix = None
        self.title_to_index = {}
        self._fit()

    def _fit(self):
        logger.info("Fitting TF-IDF vectorizer on %d movies", len(self.df))
        self.vectorizer = TfidfVectorizer(
            stop_words="english",
            max_features=20000,
            ngram_range=(1, 2),
            min_df=1,
        )
        corpus = self.df["content_soup"].fillna("")
        self.tfidf_matrix = self.vectorizer.fit_transform(corpus)
        self.similarity_matrix = cosine_similarity(self.tfidf_matrix, self.tfidf_matrix)
        self.title_to_index = {
            title: idx for idx, title in enumerate(self.df["title"])
        }
        logger.info(
            "TF-IDF matrix shape: %s | vocabulary size: %d",
            self.tfidf_matrix.shape, len(self.vectorizer.vocabulary_),
        )

    def get_index(self, title: str):
        return self.title_to_index.get(title)

    def recommend(self, title: str, top_n: int = 10, filters: dict | None = None) -> pd.DataFrame:
        """
        Returns the top_n most similar movies to `title`, optionally
        restricted by a `filters` dict supporting keys:
            - min_rating (float)
            - decades (list[int])
            - genres (list[str])
            - max_runtime (int)
            - min_runtime (int)
        """
        idx = self.get_index(title)
        if idx is None:
            logger.warning("Title '%s' not found in dataset for recommendation", title)
            return pd.DataFrame()

        sim_scores = list(enumerate(self.similarity_matrix[idx]))
        sim_scores.sort(key=lambda x: x[1], reverse=True)
        # Skip index 0 result since it is the movie itself.
        sim_scores = [s for s in sim_scores if s[0] != idx]

        candidates = self.df.iloc[[s[0] for s in sim_scores]].copy()
        candidates["similarity_score"] = [s[1] for s in sim_scores]

        candidates = self._apply_filters(candidates, filters)

        candidates = candidates[candidates["similarity_score"] > 0]
        top = candidates.head(top_n).copy()
        top["reason"] = top.apply(lambda row: self._explain(idx, row), axis=1)
        return top

    def _apply_filters(self, candidates: pd.DataFrame, filters: dict | None) -> pd.DataFrame:
        if not filters:
            return candidates

        if filters.get("min_rating") is not None:
            candidates = candidates[candidates["vote_average"] >= filters["min_rating"]]

        if filters.get("decades"):
            candidates = candidates[candidates["decade"].isin(filters["decades"])]

        if filters.get("genres"):
            wanted = set(filters["genres"])
            candidates = candidates[
                candidates["genres_list"].apply(lambda lst: bool(wanted.intersection(lst)))
            ]

        if filters.get("min_runtime") is not None:
            candidates = candidates[candidates["runtime"] >= filters["min_runtime"]]

        if filters.get("max_runtime") is not None:
            candidates = candidates[candidates["runtime"] <= filters["max_runtime"]]

        return candidates

    def _explain(self, source_idx: int, candidate_row: pd.Series) -> str:
        """Builds a short human-readable explanation for why a movie was recommended."""
        source = self.df.iloc[source_idx]
        reasons = []

        shared_genres = set(source["genres_list"]) & set(candidate_row["genres_list"])
        if shared_genres:
            reasons.append(f"shares genre(s): {', '.join(sorted(shared_genres))}")

        shared_keywords = set(source["keywords_list"]) & set(candidate_row["keywords_list"])
        if shared_keywords:
            reasons.append(f"similar themes: {', '.join(sorted(list(shared_keywords)[:3]))}")

        shared_cast = set(source["cast_list"]) & set(candidate_row["cast_list"])
        if shared_cast:
            reasons.append(f"shared cast: {', '.join(sorted(list(shared_cast)[:2]))}")

        if source["director"] == candidate_row["director"] and source["director"] != "Unknown":
            reasons.append(f"same director: {source['director']}")

        if not reasons:
            reasons.append("similar overall plot/theme (based on overview text)")

        return "; ".join(reasons)


def build_recommender(df: pd.DataFrame) -> ContentBasedRecommender:
    return ContentBasedRecommender(df)
