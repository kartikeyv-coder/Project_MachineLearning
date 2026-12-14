# Data Quality Report — Music Streaming Trends Analysis (Project 23)

## 1. Dataset Reconciliation Summary
| Metric | Value | Notes |
|---|---:|---|
| Raw CSV Rows (`spotify_songs.csv`) | 32,833 | Grain: `(track_id, playlist_id)` |
| Exact Full-Row Duplicates | 0 | None in raw source |
| Duplicate `track_id` Occurrences | 4,477 | Same track appearing across multiple playlists |
| Deduplicated Unique Tracks (`fact_track`) | 28,356 | Grain: `track_id` |
| Multi-Genre Tracks | 1,687 | Tracks tagged under >1 `playlist_genre` across playlists |
| Missing Metadata Rows (Raw / Unique) | 5 / 4 | Null `track_name`, `track_artist`, `track_album_name` imputed as `Unknown ...` |

## 2. Key Test Case Audits
### A. Duplicate Tracks (`track_id` across playlists)
- **Finding**: `4,477` rows share an existing `track_id` across different playlists (`1,687` tracks span multiple genres).
- **Resolution**: Preserved full playlist memberships in `fact_playlist_entry` (`32,833` rows) while deduplicating `fact_track` (`28,356` unique tracks) and computing `playlist_appearances` + `weighted_reach_score`.

### B. Mixed & Missing Release Dates
| Date Precision | Raw Rows | Unique Tracks | Handling Rule |
|---|---:|---:|---|
| `DAY` | 30,947 | 26,675 | Parsed directly as `YYYY-MM-DD` (`is_date_imputed = False`) |
| `YEAR` | 1,855 | 1,656 | Normalized `YYYY` to `YYYY-01-01` (`is_date_imputed = True`) |
| `MONTH` | 31 | 25 | Normalized `YYYY-MM` to `YYYY-MM-01` (`is_date_imputed = True`) |

### C. Popularity & Audio-Feature Outliers
- **Zero Popularity (`track_popularity = 0`)**: `2,703` raw rows / `2,620` unique tracks. Retained and flagged via `is_zero_popularity` so analysts can evaluate both total catalog and active-streamed catalog.
- **Mega-Hits (`track_popularity >= 90`)**: `56` unique tracks.
- **Duration Outliers (`< 30s` or `> 10m`)**: `2` unique tracks flagged (`is_outlier_duration`). Tukey 1.5×IQR bounds: `86,892` ms to `355,825` ms.
- **Tempo Outliers (`<= 0` or `> 220` BPM)**: `3` unique tracks flagged (`is_outlier_tempo`). Tukey 1.5×IQR bounds: `48.93` to `185.04` BPM.
- **Loudness Outliers (`> 0` dBFS or `< -40` dBFS)**: `7` unique tracks flagged (`is_outlier_loudness`).

## 3. Star Schema Row Counts
| Table | Row Count |
|---|---:|
| `dim_artist` | 10,692 |
| `dim_album` | 22,545 |
| `dim_genre` | 24 |
| `dim_date` | 4,475 |
| `fact_track` | 28,356 |
| `fact_playlist_entry` | 32,833 |

## 4. User Kaggle Dataset (`user_liked_songs.csv`)
- Raw rows: `195`, exact duplicates removed: `0`, clean rows: `195` (`liked = 1`: `100`, `liked = 0`: `95`).
