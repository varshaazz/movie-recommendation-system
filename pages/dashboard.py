"""
dashboard.py
------------
Landing dashboard: high-level KPIs + dynamically generated AI insights.
"""

import streamlit as st
import pandas as pd

import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.helpers import format_runtime, format_number
from analytics.insights import generate_insights


def _kpi_card(icon, label, value):
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-icon">{icon}</div>
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render(df: pd.DataFrame):
    st.markdown('<div class="section-header">📊 Platform Overview</div>', unsafe_allow_html=True)

    if df.empty:
        st.markdown(
            """
            <div class="empty-state">
                <div class="empty-state-icon">🎬</div>
                <h3>No data available</h3>
                <p>Please check that your dataset is correctly loaded.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    exploded_genres = df.explode("genres_list")
    top_genre = exploded_genres["genres_list"].value_counts().idxmax()
    highest_rated = df.loc[df["vote_average"].idxmax()]
    most_popular = df.loc[df["popularity"].idxmax()]

    row1 = st.columns(4)
    with row1[0]:
        _kpi_card("🎞️", "Total Movies", f"{len(df):,}")
    with row1[1]:
        _kpi_card("⭐", "Average Rating", f"{df['vote_average'].mean():.2f} / 10")
    with row1[2]:
        _kpi_card("⏱️", "Average Runtime", format_runtime(df["runtime"].mean()))
    with row1[3]:
        _kpi_card("🎭", "Most Popular Genre", top_genre)

    row2 = st.columns(4)
    with row2[0]:
        _kpi_card("🏆", "Highest Rated Movie", highest_rated["title"][:22])
    with row2[1]:
        _kpi_card("🔥", "Most Popular Movie", most_popular["title"][:22])
    with row2[2]:
        _kpi_card("🗂️", "Total Genres", f"{exploded_genres['genres_list'].nunique()}")
    with row2[3]:
        _kpi_card("🌐", "Total Languages", f"{df['original_language'].nunique()}")

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<div class="section-header">🧠 AI-Generated Insights</div>', unsafe_allow_html=True)

    insights = generate_insights(df)
    if not insights:
        st.info("Not enough data to generate insights yet.")
    else:
        cols = st.columns(2)
        for i, insight in enumerate(insights):
            with cols[i % 2]:
                st.markdown(
                    f"""
                    <div class="insight-card">
                        <div class="insight-title">{insight['icon']} {insight['title']}</div>
                        <div class="insight-text">{insight['text']}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown('<div class="section-header">🎲 Quick Sample</div>', unsafe_allow_html=True)
    sample_cols = ["title", "vote_average", "popularity", "runtime", "release_year"]
    st.dataframe(
        df[sample_cols].sample(min(10, len(df)), random_state=1).rename(columns={
            "title": "Title", "vote_average": "Rating", "popularity": "Popularity",
            "runtime": "Runtime (min)", "release_year": "Year",
        }),
        use_container_width=True, hide_index=True,
    )
