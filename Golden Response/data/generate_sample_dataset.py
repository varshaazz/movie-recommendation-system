"""
generate_sample_dataset.py
---------------------------
Generates a realistic SAMPLE movie dataset (movies.csv) that matches the
schema of the TMDB 5000 Movies Dataset, so the application can run
out-of-the-box for demo/testing purposes.

For a real deployment, replace data/movies.csv with the actual TMDB 5000
dataset (see README.md for download instructions). The app will work with
either file as long as the columns line up.

Run:
    python generate_sample_dataset.py
"""

import random
import json
import numpy as np
import pandas as pd

random.seed(42)
np.random.seed(42)

GENRES_POOL = [
    "Action", "Adventure", "Animation", "Comedy", "Crime", "Documentary",
    "Drama", "Family", "Fantasy", "History", "Horror", "Music", "Mystery",
    "Romance", "Science Fiction", "Thriller", "War", "Western"
]

LANGUAGES_POOL = ["en", "fr", "es", "hi", "ja", "ko", "de", "it", "zh", "ru"]

FIRST_WORDS = [
    "Shadow", "Eternal", "Silent", "Rising", "Broken", "Golden", "Last",
    "Hidden", "Dark", "Lost", "Crimson", "Iron", "Sacred", "Forgotten",
    "Distant", "Wild", "Frozen", "Burning", "Endless", "Secret"
]
SECOND_WORDS = [
    "Horizon", "Kingdom", "Legacy", "Journey", "Empire", "Storm", "Dream",
    "Echo", "Path", "Rebellion", "Frontier", "Symphony", "Voyage",
    "Prophecy", "Warriors", "City", "Garden", "Signal", "Harbor", "Code"
]

DIRECTOR_FIRST = ["James", "Christopher", "Sofia", "Denis", "Greta", "Bong",
                  "Ava", "Rian", "Chloe", "Jordan", "Patty", "Taika",
                  "Wes", "Ridley", "Kathryn", "David", "Ang", "Alejandro"]
DIRECTOR_LAST = ["Nolan", "Lee", "Chen", "Villeneuve", "Gerwig", "Johnson",
                 "DuVernay", "Peele", "Zhao", "Anderson", "Scott", "Bigelow",
                 "Waititi", "Fincher", "Park", "Inarritu", "Wan", "Reed"]

ACTOR_FIRST = ["Emma", "Michael", "Olivia", "Chris", "Zendaya", "Tom",
               "Saoirse", "Idris", "Margot", "Daniel", "Florence", "John",
               "Anya", "Timothee", "Lupita", "Ryan", "Amandla", "Adam"]
ACTOR_LAST = ["Stone", "Fassbender", "Colman", "Evans", "Coleman", "Hardy",
              "Ronan", "Elba", "Robbie", "Kaluuya", "Pugh", "Boyega",
              "Taylor", "Chalamet", "Nyongo", "Gosling", "Stenberg", "Driver"]

OVERVIEW_TEMPLATES = [
    "A {adj1} {role} must confront a {adj2} threat that endangers everything they love, "
    "leading to a journey of {theme} across {setting}.",
    "When a {adj1} secret resurfaces, a {role} is forced to navigate {theme} while a "
    "{adj2} enemy closes in on {setting}.",
    "In {setting}, a {adj1} {role} discovers a {adj2} conspiracy that will test the limits "
    "of {theme}.",
    "Years after a {adj1} tragedy, a {role} returns to {setting} to face a {adj2} reckoning "
    "rooted in {theme}.",
    "A group of {adj1} strangers is thrown together in {setting}, where {theme} becomes "
    "their only chance against a {adj2} force.",
]
ADJ = ["reluctant", "brilliant", "haunted", "fearless", "disgraced", "gifted",
       "rebellious", "weary", "ambitious", "mysterious"]
ROLE = ["detective", "scientist", "soldier", "artist", "pilot", "thief",
        "doctor", "engineer", "diplomat", "outlaw"]
THEME = ["survival", "redemption", "betrayal", "sacrifice", "love", "revenge",
         "identity", "trust", "freedom", "destiny"]
SETTING = ["a dying city", "the edge of space", "a remote island", "a war-torn nation",
           "an underground network", "a futuristic metropolis", "a small coastal town",
           "an ancient kingdom", "a corporate empire", "a post-apocalyptic wasteland"]

KEYWORDS_POOL = [
    "time travel", "heist", "revenge", "coming of age", "artificial intelligence",
    "dystopia", "family", "friendship", "betrayal", "survival", "espionage",
    "superhero", "musician", "small town", "road trip", "based on novel",
    "chosen one", "corporate corruption", "supernatural", "courtroom drama",
    "world war", "space exploration", "underdog", "conspiracy", "haunted house"
]


def make_title():
    return f"{random.choice(FIRST_WORDS)} {random.choice(SECOND_WORDS)}"


def make_person():
    return f"{random.choice(ACTOR_FIRST)} {random.choice(ACTOR_LAST)}"


def make_director():
    return f"{random.choice(DIRECTOR_FIRST)} {random.choice(DIRECTOR_LAST)}"


def make_overview():
    t = random.choice(OVERVIEW_TEMPLATES)
    return t.format(
        adj1=random.choice(ADJ), adj2=random.choice(ADJ),
        role=random.choice(ROLE), theme=random.choice(THEME),
        setting=random.choice(SETTING)
    )


def generate_dataset(n=600):
    rows = []
    used_titles = set()
    for i in range(n):
        title = make_title()
        attempts = 0
        while title in used_titles and attempts < 50:
            title = make_title()
            attempts += 1
        if title in used_titles:
            title = f"{title} {random.choice(['II', 'III', 'Reborn', 'Origins', 'Rising'])}"
        used_titles.add(title)

        n_genres = random.randint(1, 3)
        genres = random.sample(GENRES_POOL, n_genres)

        n_keywords = random.randint(2, 5)
        keywords = random.sample(KEYWORDS_POOL, n_keywords)

        n_cast = random.randint(3, 5)
        cast = [make_person() for _ in range(n_cast)]

        director = make_director()

        year = random.randint(1980, 2024)
        month = random.randint(1, 12)
        day = random.randint(1, 28)
        release_date = f"{year}-{month:02d}-{day:02d}"

        runtime = int(np.clip(np.random.normal(110, 20), 70, 190))
        vote_average = float(np.clip(np.random.normal(6.3, 1.2), 1.0, 9.5))
        vote_count = int(np.clip(np.random.exponential(800), 10, 25000))
        popularity = float(np.clip(np.random.exponential(25), 0.5, 500))
        language = random.choices(LANGUAGES_POOL, weights=[55, 8, 8, 8, 6, 5, 4, 3, 2, 1])[0]
        budget = int(np.clip(np.random.exponential(40_000_000), 100_000, 300_000_000))
        revenue = int(budget * np.clip(np.random.normal(2.2, 1.5), 0, 8))

        poster_url = f"https://picsum.photos/seed/{i}movie/300/450"

        rows.append({
            "id": i + 1,
            "title": title,
            "overview": make_overview(),
            "genres": json.dumps([{"id": idx, "name": g} for idx, g in enumerate(genres)]),
            "keywords": json.dumps([{"id": idx, "name": k} for idx, k in enumerate(keywords)]),
            "cast": json.dumps([{"name": c} for c in cast]),
            "director": director,
            "release_date": release_date,
            "runtime": runtime,
            "vote_average": round(vote_average, 1),
            "vote_count": vote_count,
            "popularity": round(popularity, 2),
            "original_language": language,
            "budget": budget,
            "revenue": revenue,
            "poster_path": poster_url,
        })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    df = generate_dataset(600)
    df.to_csv("movies.csv", index=False)
    print(f"Generated sample dataset with {len(df)} movies -> movies.csv")
