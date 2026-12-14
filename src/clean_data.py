"""Data cleaning, normalization, deduplication, and Star Schema export for Project 23."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


AUDIO_FEATURES = [
    "danceability",
    "energy",
    "key",
    "loudness",
    "mode",
    "speechiness",
    "acousticness",
    "instrumentalness",
    "liveness",
    "valence",
    "tempo",
    "duration_ms",
]


def parse_release_date(raw_value: Any) -> tuple[str | None, int | None, int | None, int | None, str, bool]:
    """Normalize Spotify release dates (YYYY-MM-DD, YYYY-MM, YYYY, or missing).

    Returns (iso_date, year, month, decade, precision, is_imputed).
    """
    if pd.isna(raw_value):
        return None, None, None, None, "MISSING", True

    text = str(raw_value).strip()
    if not text or text.lower() in {"nan", "none", "null", "na"}:
        return None, None, None, None, "MISSING", True

    # Full ISO date: YYYY-MM-DD
    if len(text) == 10 and text[4] == "-" and text[7] == "-":
        parsed = pd.to_datetime(text, format="%Y-%m-%d", errors="coerce")
        if pd.notna(parsed):
            return (
                parsed.strftime("%Y-%m-%d"),
                int(parsed.year),
                int(parsed.month),
                int((parsed.year // 10) * 10),
                "DAY",
                False,
            )

    # Partial month: YYYY-MM
    if len(text) == 7 and text[4] == "-":
        parsed = pd.to_datetime(f"{text}-01", format="%Y-%m-%d", errors="coerce")
        if pd.notna(parsed):
            return (
                parsed.strftime("%Y-%m-%d"),
                int(parsed.year),
                int(parsed.month),
                int((parsed.year // 10) * 10),
                "MONTH",
                True,
            )

    # Year only: YYYY
    if len(text) == 4 and text.isdigit():
        year_val = int(text)
        if 1900 <= year_val <= 2030:
            return (
                f"{year_val:04d}-01-01",
                year_val,
                1,
                int((year_val // 10) * 10),
                "YEAR",
                True,
            )

    # Fallback flexible parse
    parsed = pd.to_datetime(text, errors="coerce")
    if pd.notna(parsed):
        return (
            parsed.strftime("%Y-%m-%d"),
            int(parsed.year),
            int(parsed.month),
            int((parsed.year // 10) * 10),
            "PARSED",
            True,
        )

    return None, None, None, None, "INVALID", True


def assign_popularity_tier(popularity: float) -> str:
    """Bucket track popularity (0-100) into business tiers."""
    if pd.isna(popularity) or popularity <= 0:
        return "Zero (0)"
    if popularity < 40:
        return "Low (1-39)"
    if popularity < 70:
        return "Mid (40-69)"
    if popularity < 90:
        return "High (70-89)"
    return "Mega-Hit (90-100)"


def compute_iqr_bounds(series: pd.Series) -> tuple[float, float]:
    """Return lower and upper 1.5*IQR Tukey fences."""
    q1 = float(series.quantile(0.25))
    q3 = float(series.quantile(0.75))
    iqr = q3 - q1
    return q1 - 1.5 * iqr, q3 + 1.5 * iqr


def clean_spotify_dataset(
    raw_csv_path: Path,
    processed_dir: Path,
) -> dict[str, Any]:
    """Clean raw Spotify dataset, deduplicate tracks, and export Star Schema tables."""
    processed_dir.mkdir(parents=True, exist_ok=True)
    star_dir = processed_dir / "star_schema"
    star_dir.mkdir(parents=True, exist_ok=True)

    raw_df = pd.read_csv(raw_csv_path)
    raw_row_count = int(len(raw_df))
    exact_row_duplicates = int(raw_df.duplicated().sum())

    # Capture raw null metrics before imputation
    raw_nulls = {col: int(raw_df[col].isna().sum()) for col in raw_df.columns}

    df = raw_df.copy()

    # Standardize text fields and track missing metadata
    df["track_id"] = df["track_id"].astype(str).str.strip()
    df["is_missing_metadata"] = (
        df["track_name"].isna() | df["track_artist"].isna() | df["track_album_name"].isna()
    )
    df["track_name"] = df["track_name"].fillna("Unknown Track").astype(str).str.strip()
    df["track_artist"] = df["track_artist"].fillna("Unknown Artist").astype(str).str.strip()
    df["track_album_name"] = df["track_album_name"].fillna("Unknown Album").astype(str).str.strip()
    df["playlist_genre"] = df["playlist_genre"].fillna("unknown").astype(str).str.strip().str.lower()
    df["playlist_subgenre"] = (
        df["playlist_subgenre"].fillna("unknown").astype(str).str.strip().str.lower()
    )
    df["playlist_name"] = df["playlist_name"].fillna("Unknown Playlist").astype(str).str.strip()
    df["playlist_id"] = df["playlist_id"].fillna("UNKNOWN").astype(str).str.strip()
    df["track_album_id"] = df["track_album_id"].fillna("UNKNOWN").astype(str).str.strip()

    # Parse and normalize release dates
    date_parsed = df["track_album_release_date"].apply(parse_release_date)
    date_cols = pd.DataFrame(
        date_parsed.tolist(),
        columns=[
            "release_date_iso",
            "release_year",
            "release_month",
            "release_decade",
            "date_precision",
            "is_date_imputed",
        ],
        index=df.index,
    )
    df = pd.concat([df, date_cols], axis=1)
    df["date_key"] = (
        df["release_date_iso"]
        .dropna()
        .str.replace("-", "", regex=False)
        .astype(int)
    )
    df["date_key"] = df["date_key"].fillna(-1).astype(int)

    # Numeric clamping / validation flags
    df["track_popularity"] = pd.to_numeric(df["track_popularity"], errors="coerce")
    df["is_outlier_popularity_range"] = (df["track_popularity"] < 0) | (df["track_popularity"] > 100) | df["track_popularity"].isna()
    df["track_popularity"] = df["track_popularity"].fillna(0).clip(0, 100).astype(int)
    df["is_zero_popularity"] = df["track_popularity"] == 0
    df["popularity_tier"] = df["track_popularity"].apply(assign_popularity_tier)

    df["duration_ms"] = pd.to_numeric(df["duration_ms"], errors="coerce").fillna(0).astype(int)
    df["duration_min"] = (df["duration_ms"] / 60000.0).round(3)
    df["is_outlier_duration"] = (df["duration_ms"] < 30000) | (df["duration_ms"] > 600000)

    df["tempo"] = pd.to_numeric(df["tempo"], errors="coerce").fillna(0.0)
    df["is_outlier_tempo"] = (df["tempo"] <= 0.0) | (df["tempo"] > 220.0)

    df["loudness"] = pd.to_numeric(df["loudness"], errors="coerce").fillna(0.0)
    df["is_outlier_loudness"] = (df["loudness"] > 0.0) | (df["loudness"] < -40.0)

    # Deduplicate exact playlist rows if any exist in test/future inputs
    df["is_duplicate_track_occurrence"] = df.duplicated(subset=["track_id"], keep="first")

    # Build genre dimension
    genre_pairs = (
        df[["playlist_genre", "playlist_subgenre"]]
        .drop_duplicates()
        .sort_values(["playlist_genre", "playlist_subgenre"])
        .reset_index(drop=True)
    )
    genre_pairs["genre_id"] = np.arange(1, len(genre_pairs) + 1)
    dim_genre = genre_pairs[["genre_id", "playlist_genre", "playlist_subgenre"]]
    df = df.merge(dim_genre, on=["playlist_genre", "playlist_subgenre"], how="left")

    # Build artist dimension
    artist_names = (
        df[["track_artist"]]
        .drop_duplicates()
        .sort_values("track_artist")
        .reset_index(drop=True)
    )
    artist_names["artist_id"] = np.arange(1, len(artist_names) + 1)
    artist_names["is_unknown_artist"] = artist_names["track_artist"] == "Unknown Artist"
    dim_artist = artist_names.rename(columns={"track_artist": "artist_name"})[
        ["artist_id", "artist_name", "is_unknown_artist"]
    ]
    df = df.merge(dim_artist, left_on="track_artist", right_on="artist_name", how="left")

    # Build album dimension
    dim_album = (
        df.sort_values(["track_album_id", "is_date_imputed", "track_popularity"], ascending=[True, True, False])
        .drop_duplicates(subset=["track_album_id"], keep="first")[
            [
                "track_album_id",
                "track_album_name",
                "track_album_release_date",
                "release_date_iso",
                "release_year",
                "release_month",
                "release_decade",
                "date_precision",
                "is_date_imputed",
            ]
        ]
        .rename(
            columns={
                "track_album_id": "album_id",
                "track_album_name": "album_name",
                "track_album_release_date": "release_date_raw",
            }
        )
        .sort_values("album_id")
        .reset_index(drop=True)
    )

    # Build date dimension
    valid_dates = (
        df[df["date_key"] != -1][
            ["date_key", "release_date_iso", "release_year", "release_month", "release_decade"]
        ]
        .drop_duplicates(subset=["date_key"])
        .copy()
    )
    valid_dates["release_year"] = valid_dates["release_year"].astype(int)
    valid_dates["release_month"] = valid_dates["release_month"].astype(int)
    valid_dates["release_decade"] = valid_dates["release_decade"].astype(int)
    valid_dates["release_quarter"] = ((valid_dates["release_month"] - 1) // 3) + 1
    valid_dates = valid_dates.rename(
        columns={
            "release_date_iso": "full_date",
            "release_year": "year",
            "release_month": "month",
            "release_decade": "decade",
            "release_quarter": "quarter",
        }
    )
    unknown_date = pd.DataFrame(
        [
            {
                "date_key": -1,
                "full_date": None,
                "year": None,
                "month": None,
                "decade": None,
                "quarter": None,
            }
        ]
    )
    dim_date = pd.concat([unknown_date, valid_dates.sort_values("date_key")], ignore_index=True)

    # Compute playlist appearances & primary genre per unique track_id
    track_counts = (
        df.groupby("track_id", as_index=False)
        .agg(
            playlist_appearances=("playlist_id", "count"),
            distinct_genres=("playlist_genre", "nunique"),
        )
    )
    # Deterministic primary genre: highest frequency for track_id, tie-break smallest genre_id
    primary_genre = (
        df.groupby(["track_id", "genre_id"], as_index=False)
        .size()
        .sort_values(["track_id", "size", "genre_id"], ascending=[True, False, True])
        .drop_duplicates(subset=["track_id"], keep="first")[["track_id", "genre_id"]]
        .rename(columns={"genre_id": "primary_genre_id"})
    )

    # Deduplicated unique tracks table (sort highest popularity, then non-imputed date)
    dedup_df = (
        df.sort_values(
            ["track_id", "track_popularity", "is_date_imputed"],
            ascending=[True, False, True],
        )
        .drop_duplicates(subset=["track_id"], keep="first")
        .merge(track_counts, on="track_id", how="left")
        .merge(primary_genre, on="track_id", how="left")
    )
    dedup_df["weighted_reach_score"] = (
        dedup_df["track_popularity"] * dedup_df["playlist_appearances"]
    )

    # Compute Tukey IQR outliers on deduplicated tracks
    dur_low, dur_high = compute_iqr_bounds(dedup_df["duration_ms"])
    tempo_low, tempo_high = compute_iqr_bounds(dedup_df["tempo"])
    dedup_df["is_iqr_outlier_duration"] = (dedup_df["duration_ms"] < dur_low) | (
        dedup_df["duration_ms"] > dur_high
    )
    dedup_df["is_iqr_outlier_tempo"] = (dedup_df["tempo"] < tempo_low) | (
        dedup_df["tempo"] > tempo_high
    )

    # Flat cleaned exports
    tracks_clean_cols = [
        "track_id",
        "track_name",
        "artist_id",
        "track_artist",
        "track_album_id",
        "track_album_name",
        "track_album_release_date",
        "release_date_iso",
        "release_year",
        "release_month",
        "release_decade",
        "date_precision",
        "is_date_imputed",
        "date_key",
        "primary_genre_id",
        "playlist_genre",
        "playlist_subgenre",
        "track_popularity",
        "popularity_tier",
        "playlist_appearances",
        "distinct_genres",
        "weighted_reach_score",
        *AUDIO_FEATURES,
        "duration_min",
        "is_zero_popularity",
        "is_missing_metadata",
        "is_outlier_duration",
        "is_outlier_tempo",
        "is_outlier_loudness",
        "is_iqr_outlier_duration",
        "is_iqr_outlier_tempo",
    ]
    tracks_clean = dedup_df[tracks_clean_cols].sort_values("track_id").reset_index(drop=True)
    tracks_clean.to_csv(processed_dir / "tracks_clean.csv", index=False)

    # Fact: unique track table for Star Schema
    fact_track_cols = [
        "track_id",
        "track_name",
        "artist_id",
        "track_album_id",
        "date_key",
        "primary_genre_id",
        "track_popularity",
        "popularity_tier",
        "playlist_appearances",
        "distinct_genres",
        "weighted_reach_score",
        *AUDIO_FEATURES,
        "duration_min",
        "is_zero_popularity",
        "is_missing_metadata",
        "is_outlier_duration",
        "is_outlier_tempo",
        "is_outlier_loudness",
    ]
    fact_track = dedup_df[fact_track_cols].rename(columns={"track_album_id": "album_id"})
    fact_track = fact_track.sort_values("track_id").reset_index(drop=True)

    # Fact: playlist entry bridge (preserves all 32,833 track x playlist x genre associations)
    playlist_appearances = df[
        [
            "track_id",
            "playlist_id",
            "playlist_name",
            "genre_id",
            "playlist_genre",
            "playlist_subgenre",
            "is_duplicate_track_occurrence",
        ]
    ].copy()
    playlist_appearances.insert(0, "entry_id", np.arange(1, len(playlist_appearances) + 1))
    playlist_appearances.to_csv(processed_dir / "playlist_appearances.csv", index=False)

    fact_playlist_entry = playlist_appearances[
        [
            "entry_id",
            "track_id",
            "playlist_id",
            "playlist_name",
            "genre_id",
            "is_duplicate_track_occurrence",
        ]
    ]

    # Save Star Schema CSVs
    dim_artist.to_csv(star_dir / "dim_artist.csv", index=False)
    dim_album.to_csv(star_dir / "dim_album.csv", index=False)
    dim_genre.to_csv(star_dir / "dim_genre.csv", index=False)
    dim_date.to_csv(star_dir / "dim_date.csv", index=False)
    fact_track.to_csv(star_dir / "fact_track.csv", index=False)
    fact_playlist_entry.to_csv(star_dir / "fact_playlist_entry.csv", index=False)

    # Data quality summary JSON
    date_precision_counts = df["date_precision"].value_counts().to_dict()
    unique_date_precision_counts = tracks_clean["date_precision"].value_counts().to_dict()

    quality_summary = {
        "raw_row_count": raw_row_count,
        "exact_row_duplicates": exact_row_duplicates,
        "unique_track_count": int(len(tracks_clean)),
        "duplicate_track_occurrences": int(raw_row_count - len(tracks_clean)),
        "multi_genre_tracks": int((tracks_clean["distinct_genres"] > 1).sum()),
        "raw_null_counts": raw_nulls,
        "missing_metadata_rows_raw": int(df["is_missing_metadata"].sum()),
        "missing_metadata_tracks_unique": int(tracks_clean["is_missing_metadata"].sum()),
        "date_precision_counts_raw": {str(k): int(v) for k, v in date_precision_counts.items()},
        "date_precision_counts_unique": {str(k): int(v) for k, v in unique_date_precision_counts.items()},
        "zero_popularity_rows_raw": int(df["is_zero_popularity"].sum()),
        "zero_popularity_tracks_unique": int(tracks_clean["is_zero_popularity"].sum()),
        "mega_hit_tracks_unique_gte_90": int((tracks_clean["track_popularity"] >= 90).sum()),
        "outlier_duration_tracks_unique": int(tracks_clean["is_outlier_duration"].sum()),
        "outlier_tempo_tracks_unique": int(tracks_clean["is_outlier_tempo"].sum()),
        "outlier_loudness_tracks_unique": int(tracks_clean["is_outlier_loudness"].sum()),
        "iqr_duration_bounds_ms": [round(dur_low, 2), round(dur_high, 2)],
        "iqr_tempo_bounds_bpm": [round(tempo_low, 2), round(tempo_high, 2)],
        "star_schema_row_counts": {
            "dim_artist": int(len(dim_artist)),
            "dim_album": int(len(dim_album)),
            "dim_genre": int(len(dim_genre)),
            "dim_date": int(len(dim_date)),
            "fact_track": int(len(fact_track)),
            "fact_playlist_entry": int(len(fact_playlist_entry)),
        },
    }

    with open(processed_dir / "data_quality_summary.json", "w", encoding="utf-8") as f:
        json.dump(quality_summary, f, indent=2)

    return quality_summary


def clean_user_liked_dataset(raw_liked_path: Path, processed_dir: Path) -> dict[str, Any]:
    """Clean and validate the user's 195-row Kaggle liked-songs dataset."""
    if not raw_liked_path.exists():
        return {}

    liked_df = pd.read_csv(raw_liked_path)
    exact_dupes = int(liked_df.duplicated().sum())
    cleaned = liked_df.drop_duplicates().copy()
    cleaned["duration_min"] = (cleaned["duration_ms"] / 60000.0).round(3)
    cleaned.to_csv(processed_dir / "user_liked_songs_clean.csv", index=False)

    return {
        "raw_rows": int(len(liked_df)),
        "exact_duplicates_removed": exact_dupes,
        "clean_rows": int(len(cleaned)),
        "liked_count": int((cleaned["liked"] == 1).sum()),
        "disliked_count": int((cleaned["liked"] == 0).sum()),
    }


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    raw_spotify = project_root / "data" / "raw" / "spotify_songs.csv"
    raw_liked = project_root / "data" / "raw" / "user_liked_songs.csv"
    processed_dir = project_root / "data" / "processed"

    summary = clean_spotify_dataset(raw_spotify, processed_dir)
    liked_summary = clean_user_liked_dataset(raw_liked, processed_dir)
    if liked_summary:
        summary["user_liked_dataset"] = liked_summary
        with open(processed_dir / "data_quality_summary.json", "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
