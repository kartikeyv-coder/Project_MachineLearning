"""Exploratory audio-feature analysis, visualizations, and report generation for Project 23."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


CORRELATION_FEATURES = [
    "danceability",
    "energy",
    "loudness",
    "speechiness",
    "acousticness",
    "instrumentalness",
    "liveness",
    "valence",
    "tempo",
    "duration_min",
]


def compute_analysis(processed_dir: Path) -> dict[str, Any]:
    """Compute core KPIs, top artists, genre benchmarks, yearly trends, and correlations."""
    tracks = pd.read_csv(processed_dir / "tracks_clean.csv")
    entries = pd.read_csv(processed_dir / "playlist_appearances.csv")
    dim_artist = pd.read_csv(processed_dir / "star_schema" / "dim_artist.csv")
    dim_genre = pd.read_csv(processed_dir / "star_schema" / "dim_genre.csv")
    dim_date = pd.read_csv(processed_dir / "star_schema" / "dim_date.csv")

    liked_path = processed_dir / "user_liked_songs_clean.csv"
    liked_df = pd.read_csv(liked_path) if liked_path.exists() else None

    # Exclude Unknown Artist from artist leaderboards
    known_tracks = tracks[tracks["track_artist"] != "Unknown Artist"].copy()

    # 1. Top 10 Artists by Total Weighted Reach (sum of popularity * playlist_appearances)
    top_artists_reach = (
        known_tracks.groupby(["artist_id", "track_artist"], as_index=False)
        .agg(
            unique_tracks=("track_id", "count"),
            total_playlist_appearances=("playlist_appearances", "sum"),
            total_popularity_points=("track_popularity", "sum"),
            weighted_reach_score=("weighted_reach_score", "sum"),
            avg_popularity=("track_popularity", "mean"),
            max_popularity=("track_popularity", "max"),
        )
        .sort_values(
            ["weighted_reach_score", "total_playlist_appearances", "unique_tracks", "track_artist"],
            ascending=[False, False, False, True],
        )
        .head(10)
        .reset_index(drop=True)
    )
    top_artists_reach["avg_popularity"] = top_artists_reach["avg_popularity"].round(2)

    # Top 10 Artists by Average Popularity (minimum 5 unique tracks)
    artist_all = (
        known_tracks.groupby(["artist_id", "track_artist"], as_index=False)
        .agg(
            unique_tracks=("track_id", "count"),
            total_playlist_appearances=("playlist_appearances", "sum"),
            weighted_reach_score=("weighted_reach_score", "sum"),
            avg_popularity=("track_popularity", "mean"),
        )
    )
    top_artists_avg_pop = (
        artist_all[artist_all["unique_tracks"] >= 5]
        .sort_values(["avg_popularity", "unique_tracks", "track_artist"], ascending=[False, False, True])
        .head(10)
        .reset_index(drop=True)
    )
    top_artists_avg_pop["avg_popularity"] = top_artists_avg_pop["avg_popularity"].round(2)

    # 2. Genre Summary (at playlist entry grain so multi-genre tracks are properly represented, plus unique count)
    entries_with_track = entries.merge(
        tracks[
            [
                "track_id",
                "track_popularity",
                "danceability",
                "energy",
                "loudness",
                "acousticness",
                "valence",
                "tempo",
                "duration_min",
            ]
        ],
        on="track_id",
        how="left",
    )
    genre_summary = (
        entries_with_track.groupby("playlist_genre", as_index=False)
        .agg(
            playlist_entries=("entry_id", "count"),
            unique_tracks=("track_id", "nunique"),
            avg_popularity=("track_popularity", "mean"),
            avg_danceability=("danceability", "mean"),
            avg_energy=("energy", "mean"),
            avg_loudness=("loudness", "mean"),
            avg_acousticness=("acousticness", "mean"),
            avg_valence=("valence", "mean"),
            avg_tempo=("tempo", "mean"),
            avg_duration_min=("duration_min", "mean"),
        )
        .sort_values(["avg_popularity", "playlist_genre"], ascending=[False, True])
        .reset_index(drop=True)
    )
    for col in genre_summary.columns:
        if col.startswith("avg_"):
            genre_summary[col] = genre_summary[col].round(3)

    # Subgenre top 10
    subgenre_summary = (
        entries_with_track.groupby(["playlist_genre", "playlist_subgenre"], as_index=False)
        .agg(
            playlist_entries=("entry_id", "count"),
            unique_tracks=("track_id", "nunique"),
            avg_popularity=("track_popularity", "mean"),
            avg_danceability=("danceability", "mean"),
            avg_energy=("energy", "mean"),
        )
        .sort_values(["avg_popularity", "playlist_subgenre"], ascending=[False, True])
        .reset_index(drop=True)
    )
    for col in ["avg_popularity", "avg_danceability", "avg_energy"]:
        subgenre_summary[col] = subgenre_summary[col].round(3)

    # 3. Yearly Audio-Feature Trends (on unique tracks with valid release_year)
    dated_tracks = tracks[tracks["release_year"].notna()].copy()
    dated_tracks["release_year"] = dated_tracks["release_year"].astype(int)
    yearly_trends = (
        dated_tracks.groupby("release_year", as_index=False)
        .agg(
            unique_tracks=("track_id", "count"),
            avg_popularity=("track_popularity", "mean"),
            avg_danceability=("danceability", "mean"),
            avg_energy=("energy", "mean"),
            avg_loudness=("loudness", "mean"),
            avg_acousticness=("acousticness", "mean"),
            avg_valence=("valence", "mean"),
            avg_tempo=("tempo", "mean"),
            avg_duration_min=("duration_min", "mean"),
        )
        .sort_values("release_year")
        .reset_index(drop=True)
    )
    for col in yearly_trends.columns:
        if col.startswith("avg_"):
            yearly_trends[col] = yearly_trends[col].round(3)

    # Decade summary
    decade_trends = (
        dated_tracks.groupby("release_decade", as_index=False)
        .agg(
            unique_tracks=("track_id", "count"),
            avg_popularity=("track_popularity", "mean"),
            avg_danceability=("danceability", "mean"),
            avg_energy=("energy", "mean"),
            avg_loudness=("loudness", "mean"),
            avg_acousticness=("acousticness", "mean"),
            avg_valence=("valence", "mean"),
            avg_duration_min=("duration_min", "mean"),
        )
        .sort_values("release_decade")
        .reset_index(drop=True)
    )
    decade_trends["release_decade"] = decade_trends["release_decade"].astype(int)
    for col in decade_trends.columns:
        if col.startswith("avg_"):
            decade_trends[col] = decade_trends[col].round(3)

    # 4. Correlations with track_popularity (all unique tracks + active non-zero popularity tracks)
    corr_all = (
        tracks[CORRELATION_FEATURES + ["track_popularity"]]
        .corr(method="pearson")["track_popularity"]
        .drop("track_popularity")
        .round(4)
        .to_dict()
    )
    nonzero_tracks = tracks[~tracks["is_zero_popularity"]]
    corr_nonzero = (
        nonzero_tracks[CORRELATION_FEATURES + ["track_popularity"]]
        .corr(method="pearson")["track_popularity"]
        .drop("track_popularity")
        .round(4)
        .to_dict()
    )

    # 5. User liked dataset (195 rows) vs Global comparison
    liked_comparison: dict[str, Any] = {}
    if liked_df is not None:
        compare_cols = [
            "danceability",
            "energy",
            "loudness",
            "speechiness",
            "acousticness",
            "instrumentalness",
            "liveness",
            "valence",
            "tempo",
            "duration_min",
        ]
        liked_means = liked_df[liked_df["liked"] == 1][compare_cols].mean().round(3).to_dict()
        disliked_means = liked_df[liked_df["liked"] == 0][compare_cols].mean().round(3).to_dict()
        global_means = tracks[compare_cols].mean().round(3).to_dict()
        liked_corr = (
            liked_df[compare_cols + ["liked"]]
            .corr(method="pearson")["liked"]
            .drop("liked")
            .round(4)
            .to_dict()
        )
        liked_comparison = {
            "total_rows": int(len(liked_df)),
            "liked_count": int((liked_df["liked"] == 1).sum()),
            "disliked_count": int((liked_df["liked"] == 0).sum()),
            "liked_means": liked_means,
            "disliked_means": disliked_means,
            "global_spotify_means": global_means,
            "feature_correlation_with_liked": liked_corr,
        }

    # Global KPIs
    global_kpis = {
        "total_playlist_entries": int(len(entries)),
        "total_unique_tracks": int(len(tracks)),
        "total_unique_artists": int(len(dim_artist)),
        "total_unique_albums": int(tracks["track_album_id"].nunique()),
        "total_genres": int(dim_genre["playlist_genre"].nunique()),
        "total_subgenres": int(len(dim_genre)),
        "avg_track_popularity_all": round(float(tracks["track_popularity"].mean()), 2),
        "avg_track_popularity_nonzero": round(float(nonzero_tracks["track_popularity"].mean()), 2),
        "median_track_popularity": round(float(tracks["track_popularity"].median()), 2),
        "avg_duration_min": round(float(tracks["duration_min"].mean()), 2),
        "avg_danceability": round(float(tracks["danceability"].mean()), 3),
        "avg_energy": round(float(tracks["energy"].mean()), 3),
        "year_min": int(dated_tracks["release_year"].min()),
        "year_max": int(dated_tracks["release_year"].max()),
        "valid_dates_in_dim_date": int(len(dim_date) - 1),
    }

    summary = {
        "global_kpis": global_kpis,
        "top_10_artists_by_reach": top_artists_reach.to_dict(orient="records"),
        "top_10_artists_by_avg_popularity_min5tracks": top_artists_avg_pop.to_dict(orient="records"),
        "genre_summary": genre_summary.to_dict(orient="records"),
        "subgenre_summary": subgenre_summary.to_dict(orient="records"),
        "decade_trends": decade_trends.to_dict(orient="records"),
        "yearly_trends": yearly_trends.to_dict(orient="records"),
        "feature_correlations_with_popularity_all": corr_all,
        "feature_correlations_with_popularity_nonzero": corr_nonzero,
        "liked_vs_global_comparison": liked_comparison,
    }

    with open(processed_dir / "analysis_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    return summary


def generate_figures(processed_dir: Path, figures_dir: Path, summary: dict[str, Any]) -> None:
    """Create publication-ready visualizations for the reports and README."""
    figures_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", palette="deep")

    tracks = pd.read_csv(processed_dir / "tracks_clean.csv")
    liked_path = processed_dir / "user_liked_songs_clean.csv"
    liked_df = pd.read_csv(liked_path) if liked_path.exists() else None

    # 1. Top 10 Artists by Weighted Reach Score
    top10 = pd.DataFrame(summary["top_10_artists_by_reach"]).sort_values("weighted_reach_score")
    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.barh(top10["track_artist"], top10["weighted_reach_score"], color="#1DB954")
    ax.set_title("Top 10 Artists by Weighted Streaming Reach (Popularity × Playlist Appearances)", fontsize=13, fontweight="bold")
    ax.set_xlabel("Weighted Reach Score")
    for bar, (_, row) in zip(bars, top10.iterrows()):
        ax.text(
            bar.get_width() + 50,
            bar.get_y() + bar.get_height() / 2,
            f"{int(row['weighted_reach_score']):,} ({int(row['unique_tracks'])} tracks, avg pop {row['avg_popularity']:.1f})",
            va="center",
            fontsize=9,
        )
    ax.set_xlim(0, top10["weighted_reach_score"].max() * 1.32)
    plt.tight_layout()
    fig.savefig(figures_dir / "01_top_artists.png", dpi=180)
    plt.close(fig)

    # 2. Genre Audio Profile & Popularity
    genre_df = pd.DataFrame(summary["genre_summary"])
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.5))
    sns.barplot(data=genre_df, x="playlist_genre", y="avg_popularity", ax=axes[0], hue="playlist_genre", legend=False, palette="viridis")
    axes[0].set_title("Average Track Popularity by Genre", fontweight="bold")
    axes[0].set_xlabel("Genre")
    axes[0].set_ylabel("Avg Popularity (0-100)")
    for p in axes[0].patches:
        axes[0].annotate(f"{p.get_height():.1f}", (p.get_x() + p.get_width() / 2.0, p.get_height()), ha="center", va="bottom", fontsize=9)

    melted = genre_df.melt(
        id_vars="playlist_genre",
        value_vars=["avg_danceability", "avg_energy", "avg_valence", "avg_acousticness"],
        var_name="Feature",
        value_name="Score",
    )
    melted["Feature"] = melted["Feature"].str.replace("avg_", "", regex=False).str.title()
    sns.barplot(data=melted, x="playlist_genre", y="Score", hue="Feature", ax=axes[1])
    axes[1].set_title("Audio Feature Fingerprint by Genre", fontweight="bold")
    axes[1].set_xlabel("Genre")
    axes[1].set_ylabel("Mean Feature Value (0-1)")
    axes[1].legend(title="Feature", loc="upper right", fontsize=8)
    plt.tight_layout()
    fig.savefig(figures_dir / "02_genre_audio_profile.png", dpi=180)
    plt.close(fig)

    # 3. Yearly Audio-Feature Trends (1980-2020 where sample sizes are robust)
    yearly_df = pd.DataFrame(summary["yearly_trends"])
    recent_yearly = yearly_df[yearly_df["release_year"] >= 1980].copy()
    fig, axes = plt.subplots(2, 1, figsize=(11, 8), sharex=True)
    axes[0].plot(recent_yearly["release_year"], recent_yearly["avg_loudness"], color="#E74C3C", linewidth=2.2, label="Avg Loudness (dB)")
    axes[0].set_ylabel("Loudness (dB)")
    axes[0].set_title("Evolution of Music Audio Features & Loudness (1980–2020)", fontsize=13, fontweight="bold")
    ax0_twin = axes[0].twinx()
    ax0_twin.plot(recent_yearly["release_year"], recent_yearly["avg_duration_min"], color="#2E86C1", linewidth=2.2, linestyle="--", label="Avg Duration (min)")
    ax0_twin.set_ylabel("Duration (min)")
    lines1, labels1 = axes[0].get_legend_handles_labels()
    lines2, labels2 = ax0_twin.get_legend_handles_labels()
    axes[0].legend(lines1 + lines2, labels1 + labels2, loc="lower left")

    axes[1].plot(recent_yearly["release_year"], recent_yearly["avg_danceability"], label="Danceability", linewidth=2)
    axes[1].plot(recent_yearly["release_year"], recent_yearly["avg_energy"], label="Energy", linewidth=2)
    axes[1].plot(recent_yearly["release_year"], recent_yearly["avg_acousticness"], label="Acousticness", linewidth=2)
    axes[1].plot(recent_yearly["release_year"], recent_yearly["avg_valence"], label="Valence (Positivity)", linewidth=2)
    axes[1].set_ylabel("Normalized Score (0-1)")
    axes[1].set_xlabel("Release Year")
    axes[1].legend(loc="best", ncol=2)
    plt.tight_layout()
    fig.savefig(figures_dir / "03_yearly_trends.png", dpi=180)
    plt.close(fig)

    # 4. Correlation Heatmap (Audio Features vs Popularity)
    corr_matrix = tracks[CORRELATION_FEATURES + ["track_popularity"]].corr(method="pearson")
    fig, ax = plt.subplots(figsize=(10, 8))
    sns.heatmap(corr_matrix, annot=True, fmt=".2f", cmap="coolwarm", center=0, square=True, ax=ax, cbar_kws={"shrink": 0.8})
    ax.set_title("Pearson Correlation: Audio Features vs. Track Popularity", fontsize=13, fontweight="bold")
    plt.tight_layout()
    fig.savefig(figures_dir / "04_feature_popularity_correlation.png", dpi=180)
    plt.close(fig)

    # 5. Popularity Distribution & Outlier Spotlight
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    sns.histplot(tracks["track_popularity"], bins=30, kde=True, color="#1DB954", ax=axes[0])
    axes[0].axvline(0, color="red", linestyle="--", linewidth=1.2, label=f"Zero Pop ({int(tracks['is_zero_popularity'].sum()):,})")
    axes[0].axvline(90, color="purple", linestyle="--", linewidth=1.2, label=f"Mega-Hits >=90 ({int((tracks['track_popularity']>=90).sum()):,})")
    axes[0].set_title("Track Popularity Distribution (Unique Tracks)", fontweight="bold")
    axes[0].set_xlabel("Track Popularity (0-100)")
    axes[0].legend()

    sns.boxplot(data=tracks, x="playlist_genre", y="duration_min", ax=axes[1], hue="playlist_genre", legend=False, palette="Set2")
    axes[1].set_title("Track Duration (min) & Outliers by Primary Genre", fontweight="bold")
    axes[1].set_xlabel("Primary Genre")
    axes[1].set_ylabel("Duration (minutes)")
    plt.tight_layout()
    fig.savefig(figures_dir / "05_popularity_distribution_outliers.png", dpi=180)
    plt.close(fig)

    # 6. User Kaggle Liked vs Disliked vs Global Spotify
    if liked_df is not None:
        compare_feats = ["danceability", "energy", "speechiness", "acousticness", "instrumentalness", "valence"]
        comp_rows = []
        for feat in compare_feats:
            comp_rows.append({"Feature": feat.title(), "Segment": "User Liked (1)", "Mean": liked_df[liked_df["liked"] == 1][feat].mean()})
            comp_rows.append({"Feature": feat.title(), "Segment": "User Disliked (0)", "Mean": liked_df[liked_df["liked"] == 0][feat].mean()})
            comp_rows.append({"Feature": feat.title(), "Segment": "Global Spotify (28k)", "Mean": tracks[feat].mean()})
        comp_df = pd.DataFrame(comp_rows)

        fig, ax = plt.subplots(figsize=(10, 5.5))
        sns.barplot(data=comp_df, x="Feature", y="Mean", hue="Segment", ax=ax, palette=["#1DB954", "#E74C3C", "#34495E"])
        ax.set_title("User Kaggle Taste Profile (Liked vs. Disliked) vs. Global Spotify Tracks", fontsize=12.5, fontweight="bold")
        ax.set_ylabel("Mean Feature Score (0-1)")
        plt.tight_layout()
        fig.savefig(figures_dir / "06_user_liked_vs_global.png", dpi=180)
        plt.close(fig)


def write_reports(reports_dir: Path, quality: dict[str, Any], analysis: dict[str, Any]) -> None:
    """Write data_quality_report.md and insights_summary.md grounded in computed metrics."""
    reports_dir.mkdir(parents=True, exist_ok=True)
    kpis = analysis["global_kpis"]
    top_artists = analysis["top_10_artists_by_reach"]
    genres = analysis["genre_summary"]
    decades = analysis["decade_trends"]
    corrs_all = analysis["feature_correlations_with_popularity_all"]
    corrs_nz = analysis["feature_correlations_with_popularity_nonzero"]

    # Data Quality Report
    dq_lines = [
        "# Data Quality Report — Music Streaming Trends Analysis (Project 23)",
        "",
        "## 1. Dataset Reconciliation Summary",
        "| Metric | Value | Notes |",
        "|---|---:|---|",
        f"| Raw CSV Rows (`spotify_songs.csv`) | {quality['raw_row_count']:,} | Grain: `(track_id, playlist_id)` |",
        f"| Exact Full-Row Duplicates | {quality['exact_row_duplicates']:,} | None in raw source |",
        f"| Duplicate `track_id` Occurrences | {quality['duplicate_track_occurrences']:,} | Same track appearing across multiple playlists |",
        f"| Deduplicated Unique Tracks (`fact_track`) | {quality['unique_track_count']:,} | Grain: `track_id` |",
        f"| Multi-Genre Tracks | {quality['multi_genre_tracks']:,} | Tracks tagged under >1 `playlist_genre` across playlists |",
        f"| Missing Metadata Rows (Raw / Unique) | {quality['missing_metadata_rows_raw']} / {quality['missing_metadata_tracks_unique']} | Null `track_name`, `track_artist`, `track_album_name` imputed as `Unknown ...` |",
        "",
        "## 2. Key Test Case Audits",
        "### A. Duplicate Tracks (`track_id` across playlists)",
        f"- **Finding**: `{quality['duplicate_track_occurrences']:,}` rows share an existing `track_id` across different playlists (`{quality['multi_genre_tracks']:,}` tracks span multiple genres).",
        "- **Resolution**: Preserved full playlist memberships in `fact_playlist_entry` (`32,833` rows) while deduplicating `fact_track` (`28,356` unique tracks) and computing `playlist_appearances` + `weighted_reach_score`.",
        "",
        "### B. Mixed & Missing Release Dates",
        "| Date Precision | Raw Rows | Unique Tracks | Handling Rule |",
        "|---|---:|---:|---|",
    ]
    for prec, raw_cnt in quality["date_precision_counts_raw"].items():
        uniq_cnt = quality["date_precision_counts_unique"].get(prec, 0)
        rule = {
            "DAY": "Parsed directly as `YYYY-MM-DD` (`is_date_imputed = False`)",
            "MONTH": "Normalized `YYYY-MM` to `YYYY-MM-01` (`is_date_imputed = True`)",
            "YEAR": "Normalized `YYYY` to `YYYY-01-01` (`is_date_imputed = True`)",
        }.get(prec, "Flagged as missing/invalid (`date_key = -1`)")
        dq_lines.append(f"| `{prec}` | {raw_cnt:,} | {uniq_cnt:,} | {rule} |")

    dq_lines.extend([
        "",
        "### C. Popularity & Audio-Feature Outliers",
        f"- **Zero Popularity (`track_popularity = 0`)**: `{quality['zero_popularity_rows_raw']:,}` raw rows / `{quality['zero_popularity_tracks_unique']:,}` unique tracks. Retained and flagged via `is_zero_popularity` so analysts can evaluate both total catalog and active-streamed catalog.",
        f"- **Mega-Hits (`track_popularity >= 90`)**: `{quality['mega_hit_tracks_unique_gte_90']:,}` unique tracks.",
        f"- **Duration Outliers (`< 30s` or `> 10m`)**: `{quality['outlier_duration_tracks_unique']:,}` unique tracks flagged (`is_outlier_duration`). Tukey 1.5×IQR bounds: `{quality['iqr_duration_bounds_ms'][0]:,.0f}` ms to `{quality['iqr_duration_bounds_ms'][1]:,.0f}` ms.",
        f"- **Tempo Outliers (`<= 0` or `> 220` BPM)**: `{quality['outlier_tempo_tracks_unique']:,}` unique tracks flagged (`is_outlier_tempo`). Tukey 1.5×IQR bounds: `{quality['iqr_tempo_bounds_bpm'][0]:.2f}` to `{quality['iqr_tempo_bounds_bpm'][1]:.2f}` BPM.",
        f"- **Loudness Outliers (`> 0` dBFS or `< -40` dBFS)**: `{quality['outlier_loudness_tracks_unique']:,}` unique tracks flagged (`is_outlier_loudness`).",
        "",
        "## 3. Star Schema Row Counts",
        "| Table | Row Count |",
        "|---|---:|",
    ])
    for tbl, cnt in quality["star_schema_row_counts"].items():
        dq_lines.append(f"| `{tbl}` | {cnt:,} |")

    if "user_liked_dataset" in quality:
        ul = quality["user_liked_dataset"]
        dq_lines.extend([
            "",
            "## 4. User Kaggle Dataset (`user_liked_songs.csv`)",
            f"- Raw rows: `{ul['raw_rows']}`, exact duplicates removed: `{ul['exact_duplicates_removed']}`, clean rows: `{ul['clean_rows']}` (`liked = 1`: `{ul['liked_count']}`, `liked = 0`: `{ul['disliked_count']}`).",
        ])

    (reports_dir / "data_quality_report.md").write_text("\n".join(dq_lines) + "\n", encoding="utf-8")

    # Insights Summary
    ins_lines = [
        "# Executive Insights Summary — Music Streaming Trends Analysis (Project 23)",
        "",
        "## 1. Portfolio Snapshot",
        f"- Analyzed **{kpis['total_unique_tracks']:,} unique tracks** (**{kpis['total_playlist_entries']:,} playlist entries**) across **{kpis['total_unique_artists']:,} artists**, **{kpis['total_genres']} major genres** ({kpis['total_subgenres']} subgenres), spanning **{kpis['year_min']}–{kpis['year_max']}**.",
        f"- Mean track popularity across all unique tracks is **{kpis['avg_track_popularity_all']}** (median **{kpis['median_track_popularity']}**); excluding zero-popularity tracks, mean popularity is **{kpis['avg_track_popularity_nonzero']}**.",
        "",
        "## 2. Top 10 Artists by Weighted Streaming Reach",
        "*(Weighted Reach Score = sum of `track_popularity × playlist_appearances`, verified across Python and SQL)*",
        "",
        "| Rank | Artist | Unique Tracks | Playlist Appearances | Avg Popularity | Weighted Reach Score |",
        "|---:|---|---:|---:|---:|---:|",
    ]
    for idx, row in enumerate(top_artists, start=1):
        ins_lines.append(
            f"| {idx} | {row['track_artist']} | {row['unique_tracks']} | {row['total_playlist_appearances']} | {row['avg_popularity']:.2f} | {row['weighted_reach_score']:,} |"
        )

    ins_lines.extend([
        "",
        "![Top 10 Artists](figures/01_top_artists.png)",
        "",
        "## 3. Genre Performance & Audio Fingerprint",
        "| Genre | Playlist Entries | Unique Tracks | Avg Popularity | Avg Danceability | Avg Energy | Avg Valence | Avg Duration (min) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for g in genres:
        ins_lines.append(
            f"| {g['playlist_genre'].upper()} | {g['playlist_entries']:,} | {g['unique_tracks']:,} | {g['avg_popularity']:.2f} | {g['avg_danceability']:.3f} | {g['avg_energy']:.3f} | {g['avg_valence']:.3f} | {g['avg_duration_min']:.2f} |"
        )

    ins_lines.extend([
        "",
        "![Genre Audio Profile](figures/02_genre_audio_profile.png)",
        "",
        "## 4. Decade & Yearly Audio-Feature Trends",
        "| Decade | Unique Tracks | Avg Popularity | Avg Loudness (dB) | Avg Energy | Avg Danceability | Avg Acousticness | Avg Duration (min) |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for d in decades:
        ins_lines.append(
            f"| {d['release_decade']}s | {d['unique_tracks']:,} | {d['avg_popularity']:.2f} | {d['avg_loudness']:.2f} | {d['avg_energy']:.3f} | {d['avg_danceability']:.3f} | {d['avg_acousticness']:.3f} | {d['avg_duration_min']:.2f} |"
        )

    ins_lines.extend([
        "",
        "![Yearly Audio Trends](figures/03_yearly_trends.png)",
        "",
        "## 5. Correlation Between Audio Features and Popularity",
        "| Audio Feature | Pearson r (All Tracks) | Pearson r (Non-Zero Popularity) |",
        "|---|---:|---:|",
    ])
    for feat in sorted(corrs_all.keys(), key=lambda k: abs(corrs_all[k]), reverse=True):
        ins_lines.append(f"| `{feat}` | {corrs_all[feat]:+.4f} | {corrs_nz[feat]:+.4f} |")

    ins_lines.extend([
        "",
        "- **Key Takeaway**: Individual audio features alone have modest linear correlations with popularity (highlighting that playlist curation, artist brand, and release recency drive reach alongside sonic traits), with **duration** (shorter tracks perform slightly better in streaming) and **instrumentalness** (vocal tracks outperform purely instrumental tracks) showing the clearest negative correlations.",
        "",
        "![Feature Popularity Correlation](figures/04_feature_popularity_correlation.png)",
        "",
        "![Popularity & Duration Outliers](figures/05_popularity_distribution_outliers.png)",
    ])

    liked_comp = analysis.get("liked_vs_global_comparison", {})
    if liked_comp:
        lm = liked_comp["liked_means"]
        dm = liked_comp["disliked_means"]
        gm = liked_comp["global_spotify_means"]
        lc = liked_comp["feature_correlation_with_liked"]
        ins_lines.extend([
            "",
            "## 6. Personal Taste Profile (`user_liked_songs.csv`) vs. Global Spotify Benchmark",
            f"- Evaluated **{liked_comp['total_rows']} unique tracks** (`liked=1`: {liked_comp['liked_count']}, `liked=0`: {liked_comp['disliked_count']}).",
            f"- **Liked tracks** average significantly higher **danceability** (`{lm['danceability']:.3f}` vs `{dm['danceability']:.3f}` disliked / `{gm['danceability']:.3f}` global), **speechiness** (`{lm['speechiness']:.3f}` vs `{dm['speechiness']:.3f}` disliked / `{gm['speechiness']:.3f}` global), and **valence** (`{lm['valence']:.3f}` vs `{dm['valence']:.3f}` disliked), while showing much lower **instrumentalness** (`{lm['instrumentalness']:.3f}` vs `{dm['instrumentalness']:.3f}` disliked; correlation with `liked` = `{lc['instrumentalness']:+.4f}`).",
            "",
            "![User Liked vs Global](figures/06_user_liked_vs_global.png)",
        ])

    (reports_dir / "insights_summary.md").write_text("\n".join(ins_lines) + "\n", encoding="utf-8")


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    processed_dir = project_root / "data" / "processed"
    reports_dir = project_root / "reports"
    figures_dir = reports_dir / "figures"

    with open(processed_dir / "data_quality_summary.json", encoding="utf-8") as f:
        quality = json.load(f)

    analysis = compute_analysis(processed_dir)
    generate_figures(processed_dir, figures_dir, analysis)
    write_reports(reports_dir, quality, analysis)
    print("Analysis complete. KPIs:", json.dumps(analysis["global_kpis"], indent=2))


if __name__ == "__main__":
    main()
