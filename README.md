# 🎬 CineIQ — AI Movie Recommendation & Analytics Platform

A professional, portfolio-ready **Movie Recommendation System** built with
Streamlit, scikit-learn, and Plotly. CineIQ combines content-based machine
learning recommendations, K-Means clustering, dynamic AI-generated
insights, and rich interactive analytics into a polished streaming-platform
style interface.

---

## ✨ Features

- **Dashboard** — KPI cards (total movies, average rating/runtime, most
  popular genre, top titles, genre/language counts) + dynamically generated
  AI insights.
- **Movie Explorer** — search, multi-filter (genre, year, language, rating,
  runtime), multiple sort orders, and paginated movie cards with posters.
- **Recommendations** — a **Content-Based Recommendation Engine** (TF-IDF +
  Cosine Similarity) that returns the Top 10 most similar movies to any
  selected title, with a human-readable "why recommended" explanation, plus
  a **What-If Analysis** panel (filter by rating/genre/decade/runtime and
  compare before/after).
- **Analytics** — 12+ interactive Plotly charts (distributions, top-N bars,
  scatter plots, box plots, heatmaps) plus an interactive **K-Means
  Clustering** explorer with an elbow-method chart to justify the choice
  of *k*.
- **Dark / Light mode**, responsive layout, loading indicators, graceful
  error states, and empty-state screens.

---

## 🗂️ Project Structure

```
Movie_Recommendation_System/
│── app.py                     # Main Streamlit entry point (nav, theming, data loading)
│── requirements.txt
│── README.md
│
├── data/
│      movies.csv                     # Your dataset goes here
│      generate_sample_dataset.py     # Generates a demo dataset if you don't have TMDB yet
│
├── assets/
│      styles.css              # Custom CSS for the streaming-platform look
│
├── preprocessing/
│      preprocess.py           # Loading, cleaning, missing-value handling, feature engineering
│
├── models/
│      recommender.py          # TF-IDF + Cosine Similarity content-based recommender
│      clustering.py           # K-Means movie clustering
│
├── analytics/
│      visualizations.py       # All Plotly chart builders
│      insights.py             # Dynamic AI insight generation
│
├── utils/
│      helpers.py              # Formatting / parsing helper functions
│      logger.py               # Centralized logging
│
└── pages/
       dashboard.py
       movie_explorer.py
       recommendations.py
       analytics.py
```

---

## 📦 Getting the Dataset

CineIQ expects a CSV at `data/movies.csv` with (at minimum) these columns —
extra columns are ignored, and several common alias names are auto-detected:

| Field | Example alias names |
|---|---|
| title | `title`, `original_title` |
| overview | `overview`, `description` |
| genres | `genres` (JSON-like list of `{"name": ...}`) |
| keywords | `keywords` (same format) |
| cast | `cast` (same format) |
| director | `director` |
| release_date | `release_date` |
| runtime | `runtime` |
| vote_average | `vote_average` |
| vote_count | `vote_count` |
| popularity | `popularity` |
| original_language | `original_language` |
| poster_path | `poster_path` (URL) |

### Option A — Real TMDB 5000 dataset (recommended)

1. Download `tmdb_5000_movies.csv` from Kaggle:
   `https://www.kaggle.com/datasets/tmdb/tmdb-movie-metadata`
2. Rename it to `movies.csv`.
3. Place it in the `data/` folder.
4. (Optional) The TMDB dataset's `poster_path` field is a relative path
   (e.g. `/abc123.jpg`) — prefix it with
   `https://image.tmdb.org/t/p/w500` to get working poster URLs, or leave
   as-is and posters will simply be skipped.

### Option B — Generate a sample dataset (instant demo, no download)

```bash
cd data
python generate_sample_dataset.py
```

This creates a realistic **600-movie** synthetic dataset matching the same
schema (titles, overviews, genres, cast, ratings, popularity, etc.) so you
can explore every feature of the app immediately without needing internet
access or a Kaggle account.

If `movies.csv` is missing entirely, the app will detect this and show
clear on-screen instructions (both options above) instead of crashing.

---

## 🚀 Running the Application

```bash
# 1. Create a virtual environment (recommended)
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Make sure data/movies.csv exists (see "Getting the Dataset" above)
cd data && python generate_sample_dataset.py && cd ..

# 4. Run the app
streamlit run app.py
```

The app will open at `http://localhost:8501`.

---

## 🧠 Algorithms Explained

### Recommendation Engine — Content-Based (TF-IDF + Cosine Similarity)

**Why this algorithm was chosen:**

1. **No cold-start problem.** Content-based filtering only needs the
   movies' own metadata (overview, genres, keywords, cast, director) — it
   works immediately on a fresh dataset with zero user ratings history,
   unlike collaborative filtering.
2. **TF-IDF** converts each movie's combined text profile into a numeric
   vector, automatically down-weighting generic words ("the", "a story of")
   and up-weighting distinctive, characterizing terms (e.g. "heist",
   "ChristopherNolan", "spaceexploration").
3. **Cosine similarity** measures the angle between two TF-IDF vectors,
   which is robust to differences in overview length — a short, punchy
   synopsis can still be judged "similar" to a longer one if they talk
   about the same things.
4. **Interpretability.** Because the model works directly on named
   features, CineIQ can tell you *why* a movie was recommended (shared
   genres, keywords, cast, or director) — something a black-box embedding
   model would make much harder to explain to an end user.

**Pipeline:** clean text → build a weighted "content soup" (overview once,
genres/director weighted ×3, keywords/cast weighted ×2) → `TfidfVectorizer`
(with English stop-words removed, uni+bigrams, up to 20k features) →
pairwise `cosine_similarity` matrix → rank & filter for a given title.

### Clustering — K-Means

**Why K-Means:**

- Fast, scalable, and simple to explain — ideal for grouping movies by
  *how they perform* (popularity, runtime, rating, vote count) rather than
  *what they're about* (which the recommender already covers).
- Produces clusters that are easy to label from their feature averages,
  e.g. "Blockbuster / High-Buzz · Critically Acclaimed" vs.
  "Niche / Low-Buzz · Short Runtime".
- The **Elbow Method** chart (inertia vs. k) in the Analytics page gives a
  data-driven justification for the chosen number of clusters, rather than
  picking k arbitrarily.

**Pipeline:** standardize `[popularity, runtime, vote_average, vote_count]`
with `StandardScaler` → fit `KMeans` → label each cluster using percentile
ranks of its average feature values relative to the whole dataset.

---

## 🛠️ Technical Notes

- **Caching:** the dataset load/clean/feature-engineering pipeline is
  wrapped in `st.cache_data`, and the trained TF-IDF recommender in
  `st.cache_resource`, so re-renders (filter changes, page switches) don't
  re-run expensive computation.
- **Error handling:** missing/corrupt dataset files raise a
  `DatasetNotFoundError` that the UI catches and turns into a friendly,
  actionable message instead of a stack trace.
- **Logging:** all modules log to `logs/app.log` (and stdout) via
  `utils/logger.py`.
- **Extensibility:** swapping in a different dataset only requires that
  your CSV's columns map to the alias table above — no code changes
  needed for common TMDB-style exports.

---

## 📋 Requirements

See `requirements.txt`:

```
streamlit>=1.35.0
pandas>=2.0.0
numpy>=1.24.0
scikit-learn>=1.3.0
plotly>=5.18.0
matplotlib>=3.7.0
```

---

## 📄 License

This project is provided for educational and portfolio purposes. The
TMDB dataset (if used) is subject to Kaggle/TMDB's own licensing terms.
