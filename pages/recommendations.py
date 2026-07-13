"""
recommendations.py
-------------------
Movie recommendation UI: pick a movie, get top-10 similar movies, and run
what-if scenarios by adjusting filters live.
"""

import streamlit as st
import pandas as pd

import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.helpers import format_runtime, truncate_text


def _recommendation_card(rank, row):
    genres_html = "".join(f'<span class="genre-pill">{g}</span>' for g in row["genres_list"][:3])
    poster = row.get("poster_path") or ""
    col_img, col_info = st.columns([1, 4])
    with col_img:
        if poster:
            st.image(poster, use_container_width=True)
    with col_info:
        st.markdown(
            f"""
            <div class="movie-card">
                <span class="rating-badge">#{rank} · Similarity {row['similarity_score']*100:.0f}%</span>
                <div class="movie-title">{row['title']}</div>
                <div class="movie-meta">⭐ {row['vote_average']:.1f} • {row['release_year']}
                    • {format_runtime(row['runtime'])} • Popularity {row['popularity']:.0f}</div>
                <div>{genres_html}</div>
                <div class="movie-overview">{truncate_text(row['overview'], 160)}</div>
                <div class="reason-tag">Why recommended: {row['reason']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    st.markdown("<br>", unsafe_allow_html=True)


def render(df: pd.DataFrame, recommender):
    st.markdown('<div class="section-header">🎯 Movie Recommendations</div>', unsafe_allow_html=True)

    if df.empty or recommender is None:
        st.info("Recommendations are unavailable until data is loaded.")
        return

    st.markdown(
        "Pick a movie you like and the **Content-Based Recommendation Engine** "
        "(TF-IDF + Cosine Similarity over overview, genres, keywords, cast, and "
        "director) will surface the 10 most similar titles."
    )

    titles = sorted(df["title"].unique())
    selected_title = st.selectbox("Choose a movie you enjoyed", titles)

    with st.expander("🧪 What-If Analysis — refine the recommendations", expanded=False):
        st.caption(
            "Adjust these filters to see how recommendations change dynamically, "
            "without needing to re-select a movie."
        )
        all_genres = sorted(set(g for lst in df["genres_list"] for g in lst))
        min_year, max_year = int(df["release_year"].min()), int(df["release_year"].max())
        min_runtime, max_runtime = int(df["runtime"].min()), int(df["runtime"].max())

        wc1, wc2 = st.columns(2)
        with wc1:
            min_rating = st.slider("Only recommend movies rated above", 0.0, 10.0, 0.0, 0.5)
            genre_filter = st.multiselect("Restrict to genres", all_genres)
        with wc2:
            decade_filter = st.multiselect(
                "Restrict to decades",
                sorted({(y // 10) * 10 for y in range(min_year, max_year + 1)}),
                format_func=lambda d: f"{d}s",
            )
            runtime_filter = st.slider(
                "Runtime range (minutes)", min_runtime, max_runtime, (min_runtime, max_runtime)
            )

        compare_mode = st.checkbox("Show before/after comparison", value=False)

    filters = {
        "min_rating": min_rating if min_rating > 0 else None,
        "genres": genre_filter or None,
        "decades": decade_filter or None,
        "min_runtime": runtime_filter[0],
        "max_runtime": runtime_filter[1],
    }

    if not selected_title:
        return

    source_row = df[df["title"] == selected_title].iloc[0]
    st.markdown("#### You selected:")
    _source_col_img, _source_col_info = st.columns([1, 4])
    with _source_col_img:
        if source_row.get("poster_path"):
            st.image(source_row["poster_path"], use_container_width=True)
    with _source_col_info:
        genres_html = "".join(f'<span class="genre-pill">{g}</span>' for g in source_row["genres_list"][:4])
        st.markdown(
            f"""
            <div class="movie-card">
                <div class="movie-title">{source_row['title']}</div>
                <div class="movie-meta">⭐ {source_row['vote_average']:.1f} • {source_row['release_year']}
                    • {format_runtime(source_row['runtime'])} • Director: {source_row['director']}</div>
                <div>{genres_html}</div>
                <div class="movie-overview">{truncate_text(source_row['overview'], 200)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)

    if compare_mode:
        col_before, col_after = st.columns(2)
        with col_before:
            st.markdown("##### Before filters (Top 5)")
            baseline = recommender.recommend(selected_title, top_n=5, filters=None)
            if baseline.empty:
                st.warning("No recommendations found.")
            for i, (_, row) in enumerate(baseline.iterrows(), start=1):
                _recommendation_card(i, row)
        with col_after:
            st.markdown("##### After what-if filters (Top 5)")
            adjusted = recommender.recommend(selected_title, top_n=5, filters=filters)
            if adjusted.empty:
                st.warning("No movies match these filters. Try loosening them.")
            for i, (_, row) in enumerate(adjusted.iterrows(), start=1):
                _recommendation_card(i, row)
    else:
        st.markdown("##### Top 10 Recommended Movies")
        recs = recommender.recommend(selected_title, top_n=10, filters=filters)
        if recs.empty:
            st.markdown(
                """
                <div class="empty-state">
                    <div class="empty-state-icon">🙁</div>
                    <h3>No matching recommendations</h3>
                    <p>Try relaxing your what-if filters above.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            for i, (_, row) in enumerate(recs.iterrows(), start=1):
                _recommendation_card(i, row)
