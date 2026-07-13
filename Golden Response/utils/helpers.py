"""
helpers.py
----------
Reusable helper / formatting functions used throughout the application.
"""

import json
import ast
import numpy as np
import pandas as pd


def safe_parse_list_field(value):
    """
    Safely parses a field that may contain a JSON string, a Python-literal
    string, an actual list, or NaN, and returns a plain python list of
    dicts/strings.
    """
    if isinstance(value, list):
        return value
    if pd.isna(value):
        return []
    if isinstance(value, str):
        for parser in (json.loads, ast.literal_eval):
            try:
                parsed = parser(value)
                if isinstance(parsed, list):
                    return parsed
            except (ValueError, SyntaxError, json.JSONDecodeError):
                continue
    return []


def extract_names(value, key="name", limit=None):
    """
    Extracts a list of 'name' values from a list-of-dicts field
    (e.g. genres, keywords, cast). Falls back gracefully for plain strings.
    """
    parsed = safe_parse_list_field(value)
    names = []
    for item in parsed:
        if isinstance(item, dict) and key in item:
            names.append(str(item[key]))
        elif isinstance(item, str):
            names.append(item)
    if limit:
        names = names[:limit]
    return names


def format_runtime(minutes):
    """Formats runtime in minutes as '2h 15m'."""
    try:
        minutes = int(minutes)
    except (ValueError, TypeError):
        return "N/A"
    if minutes <= 0:
        return "N/A"
    hours, mins = divmod(minutes, 60)
    if hours > 0:
        return f"{hours}h {mins}m"
    return f"{mins}m"


def format_number(n):
    """Formats large numbers with K/M suffixes."""
    try:
        n = float(n)
    except (ValueError, TypeError):
        return "N/A"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return f"{n:.0f}"


def format_currency(n):
    """Formats a number as a currency string (USD)."""
    try:
        n = float(n)
    except (ValueError, TypeError):
        return "N/A"
    if n <= 0:
        return "N/A"
    return f"${format_number(n)}"


def extract_year(date_value):
    """Extracts a 4-digit year from a date string/value; returns None on failure."""
    try:
        return int(str(date_value)[:4])
    except (ValueError, TypeError):
        return None


def get_decade(year):
    """Rounds a year down to its decade, e.g. 1994 -> 1990."""
    if year is None or (isinstance(year, float) and np.isnan(year)):
        return None
    return int(year) - (int(year) % 10)


def truncate_text(text, max_len=160):
    """Truncates text to max_len characters, adding an ellipsis if needed."""
    if not isinstance(text, str):
        return ""
    text = text.strip()
    if len(text) <= max_len:
        return text
    return text[:max_len].rsplit(" ", 1)[0] + "..."


def clamp(value, low, high):
    return max(low, min(high, value))
