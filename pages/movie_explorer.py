"""
movie_explorer.py
------------------
Lets users search, filter, sort, and browse the movie catalog as
attractive cards.
"""

import streamlit as st
import pandas as pd

import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.helpers import format_runtime, truncate_text


def _movie_card(row):
    genres_html = "".join(f'<span class="genre-pill">{g}</span>' for g in row["genres_list"][:3])
    poster = row.get("poster_path") or ""
    with st.container():
        if poster:
            st.image(poster, use_container_width=True)
        st.markdown(
            f"""
            <div class="movie-card">
                <span class="rating-badge">⭐ {row['vote_average']:.1f}</span>
                <div class="movie-title">{row['title']}</div>
                <div class="movie-meta">{row['release_year']} • {format_runtime(row['runtime'])} • Popularity {row['popularity']:.0f}</div>
                <div>{genres_html}</div>
                <div class="movie-overview">{truncate_text(row['overview'], 140)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render(df: pd.DataFrame):
    st.markdown('<div class="section-header">🔍 Movie Explorer</div>', unsafe_allow_html=True)

    if df.empty:
        st.info("No movies available to explore.")
        return

    all_genres = sorted(set(g for lst in df["genres_list"] for g in lst))
    all_languages = sorted(df["original_language"].unique())
    min_year, max_year = int(df["release_year"].min()), int(df["release_year"].max())
    min_runtime, max_runtime = int(df["runtime"].min()), int(df["runtime"].max())

    with st.container():
        search_col, sort_col = st.columns([3, 1])
        with search_col:
            query = st.text_input("Search by title", placeholder="e.g. Shadow Kingdom")
        with sort_col:
            sort_by = st.selectbox(
                "Sort by",
                ["Popularity", "Rating", "Title (A-Z)", "Newest", "Oldest"],
            )

        with st.expander("Filters", expanded=False):
            f1, f2, f3 = st.columns(3)
            with f1:
                genre_filter = st.multiselect("Genre", all_genres)
            with f2:
                lang_filter = st.multiselect("Language", all_languages)
            with f3:
                year_range = st.slider("Release Year", min_year, max_year, (min_year, max_year))

            f4, f5 = st.columns(2)
            with f4:
                min_rating = st.slider("Minimum Rating", 0.0, 10.0, 0.0, 0.5)
            with f5:
                runtime_range = st.slider(
                    "Runtime (minutes)", min_runtime, max_runtime, (min_runtime, max_runtime)
                )

    filtered = df.copy()
    if query:
        filtered = filtered[filtered["title"].str.contains(query, case=False, na=False)]
    if genre_filter:
        wanted = set(genre_filter)
        filtered = filtered[filtered["genres_list"].apply(lambda lst: bool(wanted.intersection(lst)))]
    if lang_filter:
        filtered = filtered[filtered["original_language"].isin(lang_filter)]
    filtered = filtered[
        (filtered["release_year"] >= year_range[0]) & (filtered["release_year"] <= year_range[1])
    ]
    filtered = filtered[filtered["vote_average"] >= min_rating]
    filtered = filtered[
        (filtered["runtime"] >= runtime_range[0]) & (filtered["runtime"] <= runtime_range[1])
    ]

    sort_map = {
        "Popularity": ("popularity", False),
        "Rating": ("vote_average", False),
        "Title (A-Z)": ("title", True),
        "Newest": ("release_year", False),
        "Oldest": ("release_year", True),
    }
    sort_col_name, ascending = sort_map[sort_by]
    filtered = filtered.sort_values(sort_col_name, ascending=ascending)

    st.caption(f"Showing {len(filtered)} of {len(df)} movies")

    if filtered.empty:
        st.markdown(
            """
            <div class="empty-state">
                <div class="empty-state-icon">🕵️</div>
                <h3>No movies match your filters</h3>
                <p>Try widening your search criteria.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    page_size = 12
    total_pages = max(1, (len(filtered) - 1) // page_size + 1)
    page = st.number_input("Page", min_value=1, max_value=total_pages, value=1, step=1)
    start, end = (page - 1) * page_size, (page - 1) * page_size + page_size
    page_df = filtered.iloc[start:end]

    n_cols = 4
    rows = [page_df.iloc[i:i + n_cols] for i in range(0, len(page_df), n_cols)]
    for row_chunk in rows:
        cols = st.columns(n_cols)
        for col, (_, movie_row) in zip(cols, row_chunk.iterrows()):
            with col:
                _movie_card(movie_row)

    st.caption(f"Page {page} of {total_pages}")
