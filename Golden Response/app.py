"""
app.py
------
CineIQ — AI Movie Recommendation & Analytics Platform.

Main Streamlit entry point: handles page config, theming (dark/light),
sidebar navigation, dataset loading (with caching), and dispatches to the
individual page modules.

Run with:
    streamlit run app.py
"""

import os
import sys

import streamlit as st
import pandas as pd

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from preprocessing.preprocess import load_and_prepare, DatasetNotFoundError
from models.recommender import build_recommender
from utils.logger import get_logger
from pages import dashboard, movie_explorer, recommendations, analytics

logger = get_logger("app")

DATA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "movies.csv")
CSS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "styles.css")

st.set_page_config(
    page_title="CineIQ | AI Movie Recommendation System",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ------------------------------------------------------------------
# Theming
# ------------------------------------------------------------------
def inject_css(dark_mode: bool):
    try:
        with open(CSS_PATH, "r", encoding="utf-8") as f:
            css = f.read()
    except FileNotFoundError:
        css = ""

    if dark_mode:
        theme_vars = """
        <style>
        .stApp { background-color: #0E1117; color: #F5F5F5; }
        </style>
        """
    else:
        theme_vars = """
        <style>
        .stApp { background-color: #FAFAFC; color: #1A1A1A; }
        .kpi-card, .movie-card, .insight-card {
            background: linear-gradient(145deg, rgba(0,0,0,0.03), rgba(0,0,0,0.01)) !important;
            border-color: rgba(0,0,0,0.08) !important;
        }
        .genre-pill { background: rgba(0,0,0,0.06) !important; border-color: rgba(0,0,0,0.1) !important; }
        </style>
        """
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
    st.markdown(theme_vars, unsafe_allow_html=True)


# ------------------------------------------------------------------
# Data loading (cached)
# ------------------------------------------------------------------
@st.cache_data(show_spinner="Loading and preparing dataset...")
def get_data(path: str, mtime: float) -> pd.DataFrame:
    # `mtime` is included purely so Streamlit's cache invalidates if the
    # underlying CSV file changes on disk.
    return load_and_prepare(path)


@st.cache_resource(show_spinner="Training recommendation engine (TF-IDF + Cosine Similarity)...")
def get_recommender(df_hash: int, _df: pd.DataFrame):
    return build_recommender(_df)


def render_dataset_error(exc: Exception):
    st.markdown(
        f"""
        <div class="empty-state">
            <div class="empty-state-icon">📂</div>
            <h2>Dataset Not Found</h2>
            <p style="max-width:640px;margin:0 auto;">{exc}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    with st.expander("📥 How to get the dataset", expanded=True):
        st.markdown(
            """
            **Option A — Use the real TMDB 5000 dataset (recommended for production use):**
            1. Download `tmdb_5000_movies.csv` from Kaggle:
               `https://www.kaggle.com/datasets/tmdb/tmdb-movie-metadata`
            2. Rename it to `movies.csv`.
            3. Place it inside the `data/` folder of this project.
            4. Refresh this page.

            **Option B — Use a generated sample dataset (quick demo, no download needed):**
            ```bash
            cd data
            python generate_sample_dataset.py
            ```
            This creates a realistic `movies.csv` with the same schema so you can
            explore the app immediately.
            """
        )


# ------------------------------------------------------------------
# Sidebar
# ------------------------------------------------------------------
def render_sidebar():
    with st.sidebar:
        st.markdown(
            """
            <div style="text-align:center; padding: 6px 0 16px 0;">
                <div style="font-size:2rem;">🎬</div>
                <div style="font-size:1.35rem; font-weight:800; letter-spacing:0.03em;">CineIQ</div>
                <div style="font-size:0.78rem; opacity:0.6;">AI Movie Recommendation Platform</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        page = st.radio(
            "Navigate",
            ["🏠 Dashboard", "🔍 Movie Explorer", "🎯 Recommendations", "📈 Analytics"],
            label_visibility="collapsed",
        )

        st.markdown("---")
        dark_mode = st.toggle("🌙 Dark Mode", value=True)
        st.markdown("---")
        st.caption("Built with Streamlit, scikit-learn & Plotly")
        st.caption("Content-based recommendations · K-Means clustering")

        return page, dark_mode


def main():
    page, dark_mode = render_sidebar()
    inject_css(dark_mode)

    st.markdown(
        """
        <div style="display:flex; align-items:baseline; gap:14px; margin-bottom: 4px;">
            <h1 style="margin-bottom:0;">🎬 CineIQ</h1>
            <span style="opacity:0.6; font-size:1.0rem;">AI-Powered Movie Recommendation &amp; Analytics</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    try:
        mtime = os.path.getmtime(DATA_PATH) if os.path.exists(DATA_PATH) else 0
        df = get_data(DATA_PATH, mtime)
    except DatasetNotFoundError as exc:
        logger.error("Dataset error: %s", exc)
        render_dataset_error(exc)
        return
    except Exception as exc:  # noqa: BLE001
        logger.exception("Unexpected error while loading dataset")
        st.error(f"An unexpected error occurred while loading the dataset: {exc}")
        return

    recommender = None
    try:
        recommender = get_recommender(hash(tuple(df["title"])), df)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Failed to build recommender")
        st.warning(f"Recommendation engine could not be trained: {exc}")

    if page == "🏠 Dashboard":
        dashboard.render(df)
    elif page == "🔍 Movie Explorer":
        movie_explorer.render(df)
    elif page == "🎯 Recommendations":
        recommendations.render(df, recommender)
    elif page == "📈 Analytics":
        analytics.render(df)


if __name__ == "__main__":
    main()
