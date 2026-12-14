-- =============================================================================
-- Project 23: Music Streaming Trends Analysis
-- File: 04_views.sql
-- Target: Oracle Database (19c / 21c / 23ai)
-- Description: Reporting views consumed by Power BI & downstream analytics
-- =============================================================================

CREATE OR REPLACE VIEW vw_track_analytics AS
SELECT
    ft.track_id,
    ft.track_name,
    da.artist_id,
    da.artist_name,
    al.album_id,
    al.album_name,
    al.date_precision,
    al.is_date_imputed,
    dd.date_key,
    dd.full_date           AS release_date,
    dd.cal_year            AS release_year,
    dd.cal_month           AS release_month,
    dd.cal_decade          AS release_decade,
    dg.playlist_genre      AS primary_genre,
    dg.playlist_subgenre   AS primary_subgenre,
    ft.track_popularity,
    ft.popularity_tier,
    ft.playlist_appearances,
    ft.distinct_genres,
    ft.weighted_reach_score,
    ft.danceability,
    ft.energy,
    ft.loudness,
    ft.speechiness,
    ft.acousticness,
    ft.instrumentalness,
    ft.liveness,
    ft.valence,
    ft.tempo,
    ft.duration_ms,
    ft.duration_min,
    ft.is_zero_popularity,
    ft.is_missing_metadata,
    ft.is_outlier_duration,
    ft.is_outlier_tempo,
    ft.is_outlier_loudness
FROM fact_track ft
JOIN dim_artist da ON ft.artist_id        = da.artist_id
JOIN dim_album  al ON ft.album_id         = al.album_id
JOIN dim_date   dd ON ft.date_key         = dd.date_key
JOIN dim_genre  dg ON ft.primary_genre_id = dg.genre_id;

CREATE OR REPLACE VIEW vw_artist_leaderboard AS
SELECT
    da.artist_id,
    da.artist_name,
    COUNT(ft.track_id)                 AS unique_tracks,
    SUM(ft.playlist_appearances)       AS total_playlist_appearances,
    SUM(ft.weighted_reach_score)       AS weighted_reach_score,
    ROUND(AVG(ft.track_popularity), 2) AS avg_popularity,
    MAX(ft.track_popularity)           AS peak_popularity,
    ROUND(AVG(ft.danceability), 3)     AS avg_danceability,
    ROUND(AVG(ft.energy), 3)           AS avg_energy,
    ROUND(AVG(ft.valence), 3)          AS avg_valence,
    RANK() OVER (ORDER BY SUM(ft.weighted_reach_score) DESC) AS reach_rank
FROM fact_track ft
JOIN dim_artist da ON ft.artist_id = da.artist_id
WHERE da.is_unknown_artist = 0
GROUP BY da.artist_id, da.artist_name;

CREATE OR REPLACE VIEW vw_genre_yearly_trends AS
SELECT
    dd.cal_year                        AS release_year,
    dd.cal_decade                      AS release_decade,
    dg.playlist_genre,
    COUNT(DISTINCT fpe.track_id)       AS unique_tracks,
    COUNT(fpe.entry_id)                AS playlist_entries,
    ROUND(AVG(ft.track_popularity), 2) AS avg_popularity,
    ROUND(AVG(ft.danceability), 3)     AS avg_danceability,
    ROUND(AVG(ft.energy), 3)           AS avg_energy,
    ROUND(AVG(ft.loudness), 3)         AS avg_loudness,
    ROUND(AVG(ft.acousticness), 3)     AS avg_acousticness,
    ROUND(AVG(ft.valence), 3)          AS avg_valence,
    ROUND(AVG(ft.duration_min), 3)     AS avg_duration_min
FROM fact_playlist_entry fpe
JOIN fact_track ft ON fpe.track_id = ft.track_id
JOIN dim_genre  dg ON fpe.genre_id = dg.genre_id
JOIN dim_date   dd ON ft.date_key  = dd.date_key
WHERE dd.cal_year IS NOT NULL
GROUP BY dd.cal_year, dd.cal_decade, dg.playlist_genre;
