-- =============================================================================
-- Project 23: Music Streaming Trends Analysis
-- File: 03_analytical_queries.sql
-- Target: Oracle Database (19c / 21c / 23ai)
-- Description: Core analytical queries (Top Artists, Genres, Yearly Trends,
--              Feature Correlations, Window Functions, Data Quality Checks)
-- =============================================================================

-- -----------------------------------------------------------------------------
-- Query 1: Top 10 Artists by Weighted Streaming Reach (Popularity x Appearances)
-- -----------------------------------------------------------------------------
SELECT
    RANK() OVER (ORDER BY SUM(ft.weighted_reach_score) DESC, SUM(ft.playlist_appearances) DESC) AS reach_rank,
    da.artist_name,
    COUNT(ft.track_id)            AS unique_tracks,
    SUM(ft.playlist_appearances)  AS total_playlist_appearances,
    ROUND(AVG(ft.track_popularity), 2) AS avg_popularity,
    MAX(ft.track_popularity)      AS max_popularity,
    SUM(ft.weighted_reach_score)  AS weighted_reach_score
FROM fact_track ft
JOIN dim_artist da ON ft.artist_id = da.artist_id
WHERE da.is_unknown_artist = 0
GROUP BY da.artist_id, da.artist_name
ORDER BY weighted_reach_score DESC, total_playlist_appearances DESC, da.artist_name ASC
FETCH FIRST 10 ROWS ONLY;

-- -----------------------------------------------------------------------------
-- Query 2: Top 10 Artists by Average Popularity (Minimum 5 Unique Tracks)
-- -----------------------------------------------------------------------------
SELECT
    DENSE_RANK() OVER (ORDER BY AVG(ft.track_popularity) DESC) AS pop_rank,
    da.artist_name,
    COUNT(ft.track_id)                 AS unique_tracks,
    SUM(ft.playlist_appearances)       AS total_playlist_appearances,
    ROUND(AVG(ft.track_popularity), 2) AS avg_popularity,
    SUM(ft.weighted_reach_score)       AS weighted_reach_score
FROM fact_track ft
JOIN dim_artist da ON ft.artist_id = da.artist_id
WHERE da.is_unknown_artist = 0
GROUP BY da.artist_id, da.artist_name
HAVING COUNT(ft.track_id) >= 5
ORDER BY avg_popularity DESC, unique_tracks DESC, da.artist_name ASC
FETCH FIRST 10 ROWS ONLY;

-- -----------------------------------------------------------------------------
-- Query 3: Genre & Audio Feature Benchmarks (Playlist Entry Grain)
-- -----------------------------------------------------------------------------
SELECT
    dg.playlist_genre,
    COUNT(fpe.entry_id)               AS playlist_entries,
    COUNT(DISTINCT fpe.track_id)      AS unique_tracks,
    ROUND(AVG(ft.track_popularity), 3) AS avg_popularity,
    ROUND(AVG(ft.danceability), 3)     AS avg_danceability,
    ROUND(AVG(ft.energy), 3)           AS avg_energy,
    ROUND(AVG(ft.loudness), 3)         AS avg_loudness,
    ROUND(AVG(ft.acousticness), 3)     AS avg_acousticness,
    ROUND(AVG(ft.valence), 3)          AS avg_valence,
    ROUND(AVG(ft.tempo), 3)            AS avg_tempo,
    ROUND(AVG(ft.duration_min), 3)     AS avg_duration_min
FROM fact_playlist_entry fpe
JOIN fact_track ft ON fpe.track_id = ft.track_id
JOIN dim_genre  dg ON fpe.genre_id = dg.genre_id
GROUP BY dg.playlist_genre
ORDER BY avg_popularity DESC, dg.playlist_genre ASC;

-- -----------------------------------------------------------------------------
-- Query 4: Yearly Audio-Feature Trends & YoY Loudness/Duration Shift (1980-2020)
-- -----------------------------------------------------------------------------
WITH yearly_stats AS (
    SELECT
        dd.cal_year                    AS release_year,
        COUNT(ft.track_id)             AS unique_tracks,
        ROUND(AVG(ft.track_popularity), 3) AS avg_popularity,
        ROUND(AVG(ft.danceability), 3)     AS avg_danceability,
        ROUND(AVG(ft.energy), 3)           AS avg_energy,
        ROUND(AVG(ft.loudness), 3)         AS avg_loudness,
        ROUND(AVG(ft.acousticness), 3)     AS avg_acousticness,
        ROUND(AVG(ft.valence), 3)          AS avg_valence,
        ROUND(AVG(ft.duration_min), 3)     AS avg_duration_min
    FROM fact_track ft
    JOIN dim_date dd ON ft.date_key = dd.date_key
    WHERE dd.cal_year BETWEEN 1980 AND 2020
    GROUP BY dd.cal_year
)
SELECT
    release_year,
    unique_tracks,
    avg_popularity,
    avg_danceability,
    avg_energy,
    avg_loudness,
    ROUND(avg_loudness - LAG(avg_loudness) OVER (ORDER BY release_year), 3) AS yoy_loudness_delta,
    avg_duration_min,
    ROUND(avg_duration_min - LAG(avg_duration_min) OVER (ORDER BY release_year), 3) AS yoy_duration_delta
FROM yearly_stats
ORDER BY release_year ASC;

-- -----------------------------------------------------------------------------
-- Query 5: Correlation Between Audio Features and Track Popularity (Oracle CORR)
-- -----------------------------------------------------------------------------
SELECT
    ROUND(CORR(danceability,     track_popularity), 4) AS corr_danceability,
    ROUND(CORR(energy,           track_popularity), 4) AS corr_energy,
    ROUND(CORR(loudness,         track_popularity), 4) AS corr_loudness,
    ROUND(CORR(speechiness,      track_popularity), 4) AS corr_speechiness,
    ROUND(CORR(acousticness,     track_popularity), 4) AS corr_acousticness,
    ROUND(CORR(instrumentalness, track_popularity), 4) AS corr_instrumentalness,
    ROUND(CORR(liveness,         track_popularity), 4) AS corr_liveness,
    ROUND(CORR(valence,          track_popularity), 4) AS corr_valence,
    ROUND(CORR(tempo,            track_popularity), 4) AS corr_tempo,
    ROUND(CORR(duration_min,     track_popularity), 4) AS corr_duration_min
FROM fact_track;

-- -----------------------------------------------------------------------------
-- Query 6: Top Track per Genre using Window Function (ROW_NUMBER / DENSE_RANK)
-- -----------------------------------------------------------------------------
SELECT
    playlist_genre,
    track_name,
    artist_name,
    track_popularity,
    playlist_appearances,
    genre_rank
FROM (
    SELECT
        dg.playlist_genre,
        ft.track_name,
        da.artist_name,
        ft.track_popularity,
        ft.playlist_appearances,
        ROW_NUMBER() OVER (
            PARTITION BY dg.playlist_genre
            ORDER BY ft.track_popularity DESC, ft.playlist_appearances DESC, ft.track_name ASC
        ) AS genre_rank
    FROM fact_playlist_entry fpe
    JOIN fact_track ft ON fpe.track_id = ft.track_id
    JOIN dim_artist da ON ft.artist_id = da.artist_id
    JOIN dim_genre  dg ON fpe.genre_id = dg.genre_id
)
WHERE genre_rank <= 3
ORDER BY playlist_genre ASC, genre_rank ASC;

-- -----------------------------------------------------------------------------
-- Query 7: Data Quality & Outlier Reconciliation Summary
-- -----------------------------------------------------------------------------
SELECT
    COUNT(*)                              AS unique_tracks,
    SUM(playlist_appearances)             AS total_playlist_entries,
    SUM(is_zero_popularity)               AS zero_popularity_tracks,
    SUM(CASE WHEN track_popularity >= 90 THEN 1 ELSE 0 END) AS mega_hit_tracks,
    SUM(is_missing_metadata)              AS missing_metadata_tracks,
    SUM(is_outlier_duration)              AS duration_outlier_tracks,
    SUM(is_outlier_tempo)                 AS tempo_outlier_tracks,
    SUM(is_outlier_loudness)              AS loudness_outlier_tracks
FROM fact_track;
