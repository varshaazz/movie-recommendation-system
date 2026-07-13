"""
visualizations.py
------------------
Builds professional, interactive Plotly charts for the analytics pages.
Every function takes the prepared dataframe and returns a plotly Figure,
so pages can simply call `st.plotly_chart(fig, use_container_width=True)`.
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

TEMPLATE = "plotly_dark"

PALETTE = px.colors.sequential.Plasma
CATEGORICAL_PALETTE = px.colors.qualitative.Bold


def _style(fig: go.Figure, title: str) -> go.Figure:
    fig.update_layout(
        template=TEMPLATE,
        title=dict(text=title, x=0.02, font=dict(size=18)),
        margin=dict(l=30, r=30, t=60, b=30),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(bgcolor="rgba(0,0,0,0)"),
        font=dict(family="Inter, sans-serif"),
    )
    return fig


def movies_per_year(df: pd.DataFrame) -> go.Figure:
    counts = df["release_year"].value_counts().sort_index()
    fig = px.line(
        x=counts.index, y=counts.values, markers=True,
        labels={"x": "Year", "y": "Number of Movies"},
        color_discrete_sequence=[PALETTE[3]],
    )
    return _style(fig, "Movies Released Each Year")


def genre_distribution(df: pd.DataFrame) -> go.Figure:
    exploded = df.explode("genres_list")
    counts = exploded["genres_list"].value_counts().reset_index()
    counts.columns = ["genre", "count"]
    fig = px.bar(
        counts, x="count", y="genre", orientation="h",
        color="count", color_continuous_scale="Plasma",
        labels={"count": "Number of Movies", "genre": "Genre"},
    )
    fig.update_layout(yaxis=dict(categoryorder="total ascending"))
    return _style(fig, "Genre Distribution")


def rating_distribution(df: pd.DataFrame) -> go.Figure:
    fig = px.histogram(
        df, x="vote_average", nbins=30,
        color_discrete_sequence=[PALETTE[4]],
        labels={"vote_average": "Rating"},
    )
    return _style(fig, "Rating Distribution")


def runtime_distribution(df: pd.DataFrame) -> go.Figure:
    fig = px.histogram(
        df, x="runtime", nbins=30,
        color_discrete_sequence=[PALETTE[5]],
        labels={"runtime": "Runtime (minutes)"},
    )
    return _style(fig, "Runtime Distribution")


def popularity_distribution(df: pd.DataFrame) -> go.Figure:
    fig = px.histogram(
        df, x="popularity", nbins=30,
        color_discrete_sequence=[PALETTE[6]],
        labels={"popularity": "Popularity Score"},
    )
    return _style(fig, "Popularity Distribution")


def avg_rating_by_genre(df: pd.DataFrame) -> go.Figure:
    exploded = df.explode("genres_list")
    avg = exploded.groupby("genres_list")["vote_average"].mean().sort_values(ascending=False).reset_index()
    avg.columns = ["genre", "avg_rating"]
    fig = px.bar(
        avg, x="genre", y="avg_rating", color="avg_rating",
        color_continuous_scale="Viridis",
        labels={"avg_rating": "Average Rating", "genre": "Genre"},
    )
    return _style(fig, "Average Rating by Genre")


def top_n_bar(df: pd.DataFrame, column: str, n: int, title: str) -> go.Figure:
    top = df.nlargest(n, column)[["title", column]].sort_values(column)
    fig = px.bar(
        top, x=column, y="title", orientation="h",
        color=column, color_continuous_scale="Plasma",
        labels={"title": "Movie", column: title},
    )
    return _style(fig, title)


def movies_by_decade(df: pd.DataFrame) -> go.Figure:
    counts = df["decade"].value_counts().sort_index()
    fig = px.bar(
        x=[f"{int(d)}s" for d in counts.index], y=counts.values,
        color=counts.values, color_continuous_scale="Magma",
        labels={"x": "Decade", "y": "Number of Movies"},
    )
    return _style(fig, "Movies Released by Decade")


def language_distribution(df: pd.DataFrame, top_n: int = 10) -> go.Figure:
    counts = df["original_language"].value_counts().head(top_n).reset_index()
    counts.columns = ["language", "count"]
    fig = px.pie(
        counts, names="language", values="count", hole=0.45,
        color_discrete_sequence=CATEGORICAL_PALETTE,
    )
    return _style(fig, f"Language Distribution (Top {top_n})")


def popularity_vs_rating(df: pd.DataFrame) -> go.Figure:
    fig = px.scatter(
        df, x="popularity", y="vote_average", color="vote_average",
        size="vote_count", hover_name="title",
        color_continuous_scale="Turbo", opacity=0.75,
        labels={"popularity": "Popularity", "vote_average": "Rating"},
    )
    return _style(fig, "Popularity vs. Rating")


def runtime_vs_rating(df: pd.DataFrame) -> go.Figure:
    fig = px.scatter(
        df, x="runtime", y="vote_average", color="vote_average",
        hover_name="title", color_continuous_scale="Turbo", opacity=0.75,
        labels={"runtime": "Runtime (minutes)", "vote_average": "Rating"},
    )
    return _style(fig, "Runtime vs. Rating")


def rating_boxplot_by_genre(df: pd.DataFrame, top_n_genres: int = 8) -> go.Figure:
    exploded = df.explode("genres_list")
    top_genres = exploded["genres_list"].value_counts().head(top_n_genres).index
    subset = exploded[exploded["genres_list"].isin(top_genres)]
    fig = px.box(
        subset, x="genres_list", y="vote_average", color="genres_list",
        color_discrete_sequence=CATEGORICAL_PALETTE,
        labels={"genres_list": "Genre", "vote_average": "Rating"},
    )
    fig.update_layout(showlegend=False)
    return _style(fig, "Rating Spread by Genre (Top Genres)")


def cluster_scatter(df: pd.DataFrame) -> go.Figure:
    fig = px.scatter(
        df, x="popularity", y="vote_average", color="cluster_label",
        size="runtime", hover_name="title",
        color_discrete_sequence=CATEGORICAL_PALETTE, opacity=0.8,
        labels={"popularity": "Popularity", "vote_average": "Rating"},
    )
    return _style(fig, "Movie Clusters (Popularity vs. Rating)")


def cluster_elbow(elbow_df: pd.DataFrame) -> go.Figure:
    fig = px.line(
        elbow_df, x="k", y="inertia", markers=True,
        color_discrete_sequence=[PALETTE[2]],
        labels={"k": "Number of Clusters (k)", "inertia": "Inertia"},
    )
    return _style(fig, "Elbow Method for Optimal k")


def genre_heatmap(df: pd.DataFrame, top_n_genres: int = 10) -> go.Figure:
    exploded = df.explode("genres_list")
    top_genres = exploded["genres_list"].value_counts().head(top_n_genres).index
    subset = exploded[exploded["genres_list"].isin(top_genres)]
    pivot = subset.pivot_table(
        index="genres_list", columns="decade", values="title", aggfunc="count", fill_value=0
    )
    fig = px.imshow(
        pivot, color_continuous_scale="Plasma", aspect="auto",
        labels=dict(x="Decade", y="Genre", color="Count"),
    )
    return _style(fig, "Genre Activity by Decade (Heatmap)")
