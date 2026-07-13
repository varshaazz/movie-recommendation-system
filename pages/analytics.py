"""
analytics.py
------------
Full analytics suite: distribution charts, comparisons, correlations, and
an interactive K-Means clustering explorer.
"""

import streamlit as st
import pandas as pd

import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from analytics import visualizations as viz
from models.clustering import run_clustering, suggest_optimal_k


def render(df: pd.DataFrame):
    st.markdown('<div class="section-header">📈 Analytics &amp; Trends</div>', unsafe_allow_html=True)

    if df.empty:
        st.info("No data available for analytics.")
        return

    tabs = st.tabs(["Overview Charts", "Comparisons & Correlations", "Movie Clustering (K-Means)"])

    # ---------------- Overview Charts ----------------
    with tabs[0]:
        c1, c2 = st.columns(2)
        with c1:
            st.plotly_chart(viz.movies_per_year(df), use_container_width=True)
        with c2:
            st.plotly_chart(viz.genre_distribution(df), use_container_width=True)

        c3, c4 = st.columns(2)
        with c3:
            st.plotly_chart(viz.rating_distribution(df), use_container_width=True)
        with c4:
            st.plotly_chart(viz.runtime_distribution(df), use_container_width=True)

        c5, c6 = st.columns(2)
        with c5:
            st.plotly_chart(viz.popularity_distribution(df), use_container_width=True)
        with c6:
            st.plotly_chart(viz.language_distribution(df), use_container_width=True)

        c7, c8 = st.columns(2)
        with c7:
            st.plotly_chart(viz.movies_by_decade(df), use_container_width=True)
        with c8:
            st.plotly_chart(viz.avg_rating_by_genre(df), use_container_width=True)

        st.plotly_chart(viz.genre_heatmap(df), use_container_width=True)

        c9, c10 = st.columns(2)
        with c9:
            n_top = st.slider("Top N highest-rated movies", 5, 30, 20, key="top_rated_n")
            st.plotly_chart(viz.top_n_bar(df, "vote_average", n_top, "Top Highest-Rated Movies"), use_container_width=True)
        with c10:
            n_top_pop = st.slider("Top N most popular movies", 5, 30, 20, key="top_pop_n")
            st.plotly_chart(viz.top_n_bar(df, "popularity", n_top_pop, "Top Most Popular Movies"), use_container_width=True)

    # ---------------- Comparisons & Correlations ----------------
    with tabs[1]:
        c1, c2 = st.columns(2)
        with c1:
            st.plotly_chart(viz.popularity_vs_rating(df), use_container_width=True)
        with c2:
            st.plotly_chart(viz.runtime_vs_rating(df), use_container_width=True)

        st.plotly_chart(viz.rating_boxplot_by_genre(df), use_container_width=True)

    # ---------------- Clustering ----------------
    with tabs[2]:
        st.markdown(
            "**K-Means Clustering** groups movies by *popularity*, *runtime*, "
            "*rating*, and *vote count* — revealing patterns like blockbusters "
            "vs. niche titles, independent of what the movie is actually about."
        )

        k = st.slider("Number of clusters (k)", 2, 8, 5)
        clustered_df, cluster_summary, _ = run_clustering(df, n_clusters=k)

        st.plotly_chart(viz.cluster_scatter(clustered_df), use_container_width=True)

        st.markdown("##### Cluster Profiles")
        st.dataframe(
            cluster_summary.rename(columns={
                "cluster": "Cluster", "label": "Profile", "count": "Movies",
                "avg_popularity": "Avg Popularity", "avg_runtime": "Avg Runtime",
                "avg_rating": "Avg Rating", "avg_vote_count": "Avg Vote Count",
            }).round(2),
            use_container_width=True, hide_index=True,
        )

        with st.expander("Why k? — Elbow Method"):
            elbow_df = suggest_optimal_k(df)
            if not elbow_df.empty:
                st.plotly_chart(viz.cluster_elbow(elbow_df), use_container_width=True)
                st.caption(
                    "The 'elbow' point — where inertia stops dropping sharply — "
                    "suggests a reasonable number of clusters to use."
                )

        st.markdown("##### Explore a Cluster")
        chosen_cluster = st.selectbox(
            "Select a cluster to inspect",
            sorted(clustered_df["cluster"].unique()),
            format_func=lambda c: f"Cluster {c} — {cluster_summary.loc[cluster_summary['cluster'] == c, 'label'].values[0]}",
        )
        cluster_movies = clustered_df[clustered_df["cluster"] == chosen_cluster].sort_values(
            "popularity", ascending=False
        )
        st.dataframe(
            cluster_movies[["title", "vote_average", "popularity", "runtime", "release_year"]].rename(
                columns={
                    "title": "Title", "vote_average": "Rating", "popularity": "Popularity",
                    "runtime": "Runtime (min)", "release_year": "Year",
                }
            ).head(25),
            use_container_width=True, hide_index=True,
        )
