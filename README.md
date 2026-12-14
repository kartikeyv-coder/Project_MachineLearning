# Project 23: Music Streaming Trends Analysis

**Domain**: Sports and Entertainment | **Tech Stack**: Python (`pandas`, `numpy`, `matplotlib`, `seaborn`, `pytest`) · Oracle SQL (DDL, SQL*Loader, `MERGE`, Window Functions, Views) · Power BI (Star Schema, DAX, Power Query M) + Interactive HTML Dashboard Preview

---

## Overview
This project analyzes **32,833 Spotify playlist track records** (`28,356` unique tracks across `10,692` artists, `6` genres, `24` subgenres, `1957–2020`) alongside a **195-track personal Kaggle preference dataset** (`user_liked_songs.csv`) to answer:
1. Which artists and genres generate the highest streaming reach and popularity?
2. How have audio features (loudness, duration, danceability, energy, valence, acousticness) evolved year-over-year?
3. How strongly do audio features correlate with track popularity—and with personal user likes?

---

## Project Structure
```text
├── data/
│   ├── raw/                     # spotify_songs.csv (32,833 rows) & user_liked_songs.csv (195 rows)
│   └── processed/               # Cleaned CSVs, JSON summaries & 6 Star Schema CSVs
├── src/
│   ├── clean_data.py            # Cleaning, date normalization, outlier flags, Star Schema export
│   ├── analyze_trends.py        # EDA, correlations, visualizations & markdown report generator
│   └── build_dashboard.py       # Generates self-contained interactive dashboard/index.html
├── sql/
│   ├── 01_ddl_star_schema.sql   # Oracle DDL (staging, 4 dimensions, 2 facts, indexes)
│   ├── 02_load_tracks.ctl       # Oracle SQL*Loader control file
│   ├── 02_load_data.sql         # Oracle MERGE/INSERT ETL from staging to Star Schema
│   ├── 03_analytical_queries.sql# Top artists, genre benchmarks, YoY trends, CORR(), QC queries
│   └── 04_views.sql             # Oracle reporting views for Power BI
├── powerbi/
│   ├── DAX_Measures.dax         # 18+ KPI, YoY, ranking & dynamic subtitle DAX measures
│   ├── PowerQuery_M_Scripts.pq  # Power Query M import scripts
│   └── PowerBI_Dashboard_Build_Guide.md # Step-by-step .pbix build & verification checklist
├── dashboard/
│   └── index.html               # Offline-ready interactive HTML dashboard preview with slicers
├── notebooks/
│   └── music_streaming_eda.ipynb# Reproducible EDA & validation notebook
├── reports/
│   ├── data_quality_report.md   # Full audit of duplicates, dates, nulls & outliers
│   ├── insights_summary.md      # Executive insights & embedded figures
│   └── figures/                 # 6 high-resolution analytical charts
├── docs/
│   ├── problem_statement_and_kpis.md
│   ├── star_schema_diagram.md
│   └── demo_video_script.md
└── tests/
    └── test_pipeline_and_sql.py # Unit tests + Python-vs-SQL reconciliation suite
```

---

## Quick Start

### 1. Run the Python ETL, Analysis, and Dashboard Pipeline
```powershell
pip install -r requirements.txt
python src/clean_data.py
python src/analyze_trends.py
python src/build_dashboard.py
```

### 2. Verify All Test Cases & Python-vs-SQL Reconciliation
```powershell
python -m unittest discover -s tests -v
```
Tests verify:
- **Duplicate track handling** (`4,477` duplicate `track_id` occurrences deduplicated to `28,356` unique tracks while preserving `32,833` playlist entries)
- **Mixed & missing release date normalization** (`YYYY-MM-DD`, `YYYY-MM`, `YYYY`, and missing dates)
- **Outlier popularity & audio feature flags** (`popularity = 0`, `<30s` / `>10m` duration, `tempo = 0`, `loudness > 0`)
- **Cross-tool reconciliation**: exact agreement between Python analytics and SQL queries over the exported Star Schema tables for Top 10 Artists, Genres, Yearly Trends, and Catalog Totals.

### 3. Oracle Database Execution
Run the scripts in `sql/` in order against Oracle 19c/21c/23ai:
1. `sql/01_ddl_star_schema.sql`
2. `sqlldr ... control=sql/02_load_tracks.ctl`
3. `sql/02_load_data.sql`
4. `sql/04_views.sql` and `sql/03_analytical_queries.sql`

### 4. View the Dashboards
- **Instant Interactive Preview**: Open [`dashboard/index.html`](dashboard/index.html) in any browser (works offline with Genre, Decade, Popularity Tier, and Active Popularity slicers).
- **Power BI Desktop (`.pbix`)**: Follow [`powerbi/PowerBI_Dashboard_Build_Guide.md`](powerbi/PowerBI_Dashboard_Build_Guide.md) using the Star Schema CSVs or Oracle views + `powerbi/DAX_Measures.dax`.

---

## Key Verified Results
- **Top 3 Artists by Weighted Streaming Reach**: Martin Garrix (`7,600`), The Chainsmokers (`7,097`), David Guetta (`5,878`).
- **Top Genre by Average Popularity**: Pop (`47.74`), followed by Latin (`47.03`).
- **Multi-Decade Trend**: Average track duration decreased from `4.47 min` (1980s) to `3.60 min` (2010s) and `3.24 min` (2020s), while average loudness rose from `-9.49 dB` (1980s) to `-6.39 dB` (2010s).
- **Personal Taste (`user_liked_songs.csv`)**: Liked tracks have substantially higher danceability (`0.757` vs `0.510`) and speechiness (`0.218` vs `0.076`), and near-zero instrumentalness (`0.001` vs `0.394`, $r = -0.5694$).
