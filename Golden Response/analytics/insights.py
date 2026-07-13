"""
insights.py
-----------
Dynamically generates human-readable insights/statistics from the movie
dataset. Nothing here is hardcoded -- every insight is computed live from
whatever dataset is currently loaded, so the text updates automatically if
the dataset changes.
"""

import pandas as pd
import numpy as np

import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.helpers import format_runtime


def _genre_counts(df: pd.DataFrame) -> pd.Series:
    exploded = df.explode("genres_list")
    return exploded["genres_list"].value_counts()


def generate_insights(df: pd.DataFrame) -> list[dict]:
    """
    Returns a list of insight dicts: {"icon": str, "title": str, "text": str}
    ready to be rendered as cards in the UI.
    """
    insights = []
    if df.empty:
        return insights

    genre_counts = _genre_counts(df)

    # 1. Most popular genre by frequency
    if not genre_counts.empty:
        top_genre = genre_counts.idxmax()
        insights.append({
            "icon": "🎭",
            "title": "Most Common Genre",
            "text": f"**{top_genre}** appears in {genre_counts.max()} movies "
                    f"({genre_counts.max() / len(df) * 100:.1f}% of the dataset), "
                    f"making it the most frequently produced genre.",
        })

    # 2. Highest-rated genre (min 5 movies to avoid noise)
    exploded = df.explode("genres_list")
    genre_ratings = exploded.groupby("genres_list")["vote_average"].agg(["mean", "count"])
    genre_ratings = genre_ratings[genre_ratings["count"] >= max(5, int(len(df) * 0.01))]
    if not genre_ratings.empty:
        best_genre = genre_ratings["mean"].idxmax()
        insights.append({
            "icon": "⭐",
            "title": "Highest-Rated Genre",
            "text": f"**{best_genre}** movies have the highest average rating at "
                    f"{genre_ratings.loc[best_genre, 'mean']:.2f}/10 across "
                    f"{int(genre_ratings.loc[best_genre, 'count'])} titles.",
        })

    # 3. Average runtime
    avg_runtime = df["runtime"].mean()
    insights.append({
        "icon": "⏱️",
        "title": "Average Runtime",
        "text": f"The average movie runs for **{format_runtime(avg_runtime)}**. "
                f"The longest is {format_runtime(df['runtime'].max())} and the "
                f"shortest is {format_runtime(df['runtime'].min())}.",
    })

    # 4. Most common release year / era
    year_counts = df["release_year"].value_counts()
    if not year_counts.empty:
        top_year = int(year_counts.idxmax())
        insights.append({
            "icon": "📅",
            "title": "Peak Release Year",
            "text": f"**{top_year}** saw the most releases in this dataset, with "
                    f"{int(year_counts.max())} movies launched that year.",
        })

    # 5. Movie trend over time (recent 10y vs prior)
    if df["release_year"].nunique() > 1:
        max_year = df["release_year"].max()
        recent = df[df["release_year"] >= max_year - 9]
        older = df[df["release_year"] < max_year - 9]
        if len(older) > 0:
            recent_rate = len(recent) / 10
            older_span = max(1, (max_year - 9) - df["release_year"].min())
            older_rate = len(older) / older_span
            trend = "increasing 📈" if recent_rate > older_rate else "slowing down 📉"
            insights.append({
                "icon": "📊",
                "title": "Release Trend",
                "text": f"Movie output appears to be **{trend}** in the most recent "
                        f"decade compared to earlier years in the dataset.",
            })

    # 6. Best-rated decade
    if "decade" in df.columns:
        decade_ratings = df.groupby("decade")["vote_average"].mean().dropna()
        if not decade_ratings.empty:
            best_decade = int(decade_ratings.idxmax())
            insights.append({
                "icon": "🏆",
                "title": "Best-Rated Decade",
                "text": f"Movies from the **{best_decade}s** have the highest average "
                        f"rating ({decade_ratings.max():.2f}/10) among all decades "
                        f"represented in the dataset.",
            })

    # 7. Language diversity
    lang_counts = df["original_language"].value_counts()
    if not lang_counts.empty:
        top_lang = lang_counts.idxmax()
        insights.append({
            "icon": "🌐",
            "title": "Dominant Language",
            "text": f"**{top_lang.upper()}** is the most common original language, "
                    f"covering {lang_counts.max() / len(df) * 100:.1f}% of movies, "
                    f"across {df['original_language'].nunique()} languages total.",
        })

    # 8. Popularity vs rating relationship
    if df["popularity"].std() > 0 and df["vote_average"].std() > 0:
        corr = df["popularity"].corr(df["vote_average"])
        strength = "weak" if abs(corr) < 0.2 else ("moderate" if abs(corr) < 0.5 else "strong")
        direction = "positive" if corr > 0 else "negative"
        insights.append({
            "icon": "🔗",
            "title": "Popularity vs. Rating",
            "text": f"There is a **{strength} {direction} correlation** "
                    f"(r = {corr:.2f}) between a movie's popularity and its "
                    f"average rating in this dataset.",
        })

    # 9. Highest and most popular movie
    if not df.empty:
        highest_rated = df.loc[df["vote_average"].idxmax()]
        most_popular = df.loc[df["popularity"].idxmax()]
        insights.append({
            "icon": "🥇",
            "title": "Standout Titles",
            "text": f"**{highest_rated['title']}** holds the highest rating "
                    f"({highest_rated['vote_average']:.1f}/10), while "
                    f"**{most_popular['title']}** is the most popular title "
                    f"(popularity score {most_popular['popularity']:.1f}).",
        })

    # 10. Runtime vs rating relationship
    if df["runtime"].std() > 0:
        corr_rt = df["runtime"].corr(df["vote_average"])
        if not np.isnan(corr_rt):
            direction = "tend to be rated higher" if corr_rt > 0.1 else (
                "tend to be rated lower" if corr_rt < -0.1 else "show no strong rating difference"
            )
            insights.append({
                "icon": "🎬",
                "title": "Runtime & Ratings",
                "text": f"Longer movies {direction} in this dataset "
                        f"(correlation r = {corr_rt:.2f} between runtime and rating).",
            })

    return insights
