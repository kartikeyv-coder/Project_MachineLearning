-- =============================================================================
-- Project 23: Music Streaming Trends Analysis
-- File: 02_load_data.sql
-- Target: Oracle Database (19c / 21c / 23ai)
-- Description: Transform STG_SPOTIFY_RAW into Star Schema dimensions & facts
-- =============================================================================

-- 1. Load Unknown Date sentinel row
MERGE INTO dim_date d
USING (SELECT -1 AS date_key FROM dual) src
ON (d.date_key = src.date_key)
WHEN NOT MATCHED THEN
    INSERT (date_key, full_date, cal_year, cal_month, cal_decade, cal_quarter)
    VALUES (-1, NULL, NULL, NULL, NULL, NULL);

-- 2. Populate DIM_DATE from normalized release dates
MERGE INTO dim_date d
USING (
    SELECT DISTINCT
        TO_NUMBER(TO_CHAR(norm_date, 'YYYYMMDD')) AS date_key,
        norm_date                                 AS full_date,
        EXTRACT(YEAR  FROM norm_date)             AS cal_year,
        EXTRACT(MONTH FROM norm_date)             AS cal_month,
        FLOOR(EXTRACT(YEAR FROM norm_date) / 10) * 10 AS cal_decade,
        TO_NUMBER(TO_CHAR(norm_date, 'Q'))        AS cal_quarter
    FROM (
        SELECT
            CASE
                WHEN REGEXP_LIKE(TRIM(track_album_release_date), '^\d{4}-\d{2}-\d{2}$')
                    THEN TO_DATE(TRIM(track_album_release_date), 'YYYY-MM-DD')
                WHEN REGEXP_LIKE(TRIM(track_album_release_date), '^\d{4}-\d{2}$')
                    THEN TO_DATE(TRIM(track_album_release_date) || '-01', 'YYYY-MM-DD')
                WHEN REGEXP_LIKE(TRIM(track_album_release_date), '^\d{4}$')
                    THEN TO_DATE(TRIM(track_album_release_date) || '-01-01', 'YYYY-MM-DD')
                ELSE NULL
            END AS norm_date
        FROM stg_spotify_raw
    )
    WHERE norm_date IS NOT NULL
) src
ON (d.date_key = src.date_key)
WHEN NOT MATCHED THEN
    INSERT (date_key, full_date, cal_year, cal_month, cal_decade, cal_quarter)
    VALUES (src.date_key, src.full_date, src.cal_year, src.cal_month, src.cal_decade, src.cal_quarter);

-- 3. Populate DIM_GENRE
MERGE INTO dim_genre g
USING (
    SELECT
        ROW_NUMBER() OVER (ORDER BY playlist_genre, playlist_subgenre) AS genre_id,
        playlist_genre,
        playlist_subgenre
    FROM (
        SELECT DISTINCT
            LOWER(TRIM(NVL(playlist_genre, 'unknown')))    AS playlist_genre,
            LOWER(TRIM(NVL(playlist_subgenre, 'unknown'))) AS playlist_subgenre
        FROM stg_spotify_raw
    )
) src
ON (g.playlist_genre = src.playlist_genre AND g.playlist_subgenre = src.playlist_subgenre)
WHEN NOT MATCHED THEN
    INSERT (genre_id, playlist_genre, playlist_subgenre)
    VALUES (src.genre_id, src.playlist_genre, src.playlist_subgenre);

-- 4. Populate DIM_ARTIST
MERGE INTO dim_artist a
USING (
    SELECT
        ROW_NUMBER() OVER (ORDER BY artist_name) AS artist_id,
        artist_name,
        CASE WHEN artist_name = 'Unknown Artist' THEN 1 ELSE 0 END AS is_unknown_artist
    FROM (
        SELECT DISTINCT TRIM(NVL(track_artist, 'Unknown Artist')) AS artist_name
        FROM stg_spotify_raw
    )
) src
ON (a.artist_name = src.artist_name)
WHEN NOT MATCHED THEN
    INSERT (artist_id, artist_name, is_unknown_artist)
    VALUES (src.artist_id, src.artist_name, src.is_unknown_artist);

-- 5. Populate DIM_ALBUM
MERGE INTO dim_album al
USING (
    SELECT
        album_id,
        album_name,
        release_date_raw,
        norm_date AS release_date_iso,
        EXTRACT(YEAR  FROM norm_date) AS release_year,
        EXTRACT(MONTH FROM norm_date) AS release_month,
        FLOOR(EXTRACT(YEAR FROM norm_date) / 10) * 10 AS release_decade,
        date_precision,
        is_date_imputed
    FROM (
        SELECT
            TRIM(NVL(track_album_id, 'UNKNOWN'))       AS album_id,
            TRIM(NVL(track_album_name, 'Unknown Album')) AS album_name,
            TRIM(track_album_release_date)             AS release_date_raw,
            CASE
                WHEN REGEXP_LIKE(TRIM(track_album_release_date), '^\d{4}-\d{2}-\d{2}$')
                    THEN TO_DATE(TRIM(track_album_release_date), 'YYYY-MM-DD')
                WHEN REGEXP_LIKE(TRIM(track_album_release_date), '^\d{4}-\d{2}$')
                    THEN TO_DATE(TRIM(track_album_release_date) || '-01', 'YYYY-MM-DD')
                WHEN REGEXP_LIKE(TRIM(track_album_release_date), '^\d{4}$')
                    THEN TO_DATE(TRIM(track_album_release_date) || '-01-01', 'YYYY-MM-DD')
                ELSE NULL
            END AS norm_date,
            CASE
                WHEN REGEXP_LIKE(TRIM(track_album_release_date), '^\d{4}-\d{2}-\d{2}$') THEN 'DAY'
                WHEN REGEXP_LIKE(TRIM(track_album_release_date), '^\d{4}-\d{2}$')       THEN 'MONTH'
                WHEN REGEXP_LIKE(TRIM(track_album_release_date), '^\d{4}$')             THEN 'YEAR'
                ELSE 'MISSING'
            END AS date_precision,
            CASE
                WHEN REGEXP_LIKE(TRIM(track_album_release_date), '^\d{4}-\d{2}-\d{2}$') THEN 0
                ELSE 1
            END AS is_date_imputed,
            ROW_NUMBER() OVER (
                PARTITION BY TRIM(NVL(track_album_id, 'UNKNOWN'))
                ORDER BY
                    CASE WHEN REGEXP_LIKE(TRIM(track_album_release_date), '^\d{4}-\d{2}-\d{2}$') THEN 0 ELSE 1 END,
                    track_popularity DESC
            ) AS rn
        FROM stg_spotify_raw
    )
    WHERE rn = 1
) src
ON (al.album_id = src.album_id)
WHEN NOT MATCHED THEN
    INSERT (
        album_id, album_name, release_date_raw, release_date_iso,
        release_year, release_month, release_decade, date_precision, is_date_imputed
    )
    VALUES (
        src.album_id, src.album_name, src.release_date_raw, src.release_date_iso,
        src.release_year, src.release_month, src.release_decade, src.date_precision, src.is_date_imputed
    );

-- 6. Populate FACT_TRACK (deduplicated at track_id grain)
INSERT INTO fact_track (
    track_id, track_name, artist_id, album_id, date_key, primary_genre_id,
    track_popularity, popularity_tier, playlist_appearances, distinct_genres, weighted_reach_score,
    danceability, energy, audio_key, loudness, audio_mode, speechiness,
    acousticness, instrumentalness, liveness, valence, tempo, duration_ms, duration_min,
    is_zero_popularity, is_missing_metadata, is_outlier_duration, is_outlier_tempo, is_outlier_loudness
)
WITH track_agg AS (
    SELECT
        TRIM(track_id) AS track_id,
        COUNT(*)       AS playlist_appearances,
        COUNT(DISTINCT LOWER(TRIM(NVL(playlist_genre, 'unknown')))) AS distinct_genres
    FROM stg_spotify_raw
    GROUP BY TRIM(track_id)
),
primary_genre_cte AS (
    SELECT track_id, genre_id AS primary_genre_id
    FROM (
        SELECT
            TRIM(s.track_id) AS track_id,
            g.genre_id,
            COUNT(*) AS cnt,
            ROW_NUMBER() OVER (
                PARTITION BY TRIM(s.track_id)
                ORDER BY COUNT(*) DESC, g.genre_id ASC
            ) AS rn
        FROM stg_spotify_raw s
        JOIN dim_genre g
          ON g.playlist_genre = LOWER(TRIM(NVL(s.playlist_genre, 'unknown')))
         AND g.playlist_subgenre = LOWER(TRIM(NVL(s.playlist_subgenre, 'unknown')))
        GROUP BY TRIM(s.track_id), g.genre_id
    )
    WHERE rn = 1
),
dedup_track AS (
    SELECT
        TRIM(s.track_id) AS track_id,
        TRIM(NVL(s.track_name, 'Unknown Track'))   AS track_name,
        TRIM(NVL(s.track_artist, 'Unknown Artist')) AS artist_name,
        TRIM(NVL(s.track_album_id, 'UNKNOWN'))     AS album_id,
        LEAST(GREATEST(NVL(s.track_popularity, 0), 0), 100) AS track_popularity,
        s.danceability, s.energy, s.audio_key, s.loudness, s.audio_mode,
        s.speechiness, s.acousticness, s.instrumentalness, s.liveness,
        s.valence, s.tempo, s.duration_ms,
        CASE WHEN s.track_name IS NULL OR s.track_artist IS NULL OR s.track_album_name IS NULL THEN 1 ELSE 0 END AS is_missing_metadata,
        ROW_NUMBER() OVER (
            PARTITION BY TRIM(s.track_id)
            ORDER BY s.track_popularity DESC NULLS LAST
        ) AS rn
    FROM stg_spotify_raw s
)
SELECT
    dt.track_id,
    dt.track_name,
    da.artist_id,
    dt.album_id,
    NVL(TO_NUMBER(TO_CHAR(al.release_date_iso, 'YYYYMMDD')), -1) AS date_key,
    pg.primary_genre_id,
    dt.track_popularity,
    CASE
        WHEN dt.track_popularity = 0   THEN 'Zero (0)'
        WHEN dt.track_popularity < 40  THEN 'Low (1-39)'
        WHEN dt.track_popularity < 70  THEN 'Mid (40-69)'
        WHEN dt.track_popularity < 90  THEN 'High (70-89)'
        ELSE 'Mega-Hit (90-100)'
    END AS popularity_tier,
    ta.playlist_appearances,
    ta.distinct_genres,
    dt.track_popularity * ta.playlist_appearances AS weighted_reach_score,
    dt.danceability, dt.energy, dt.audio_key, dt.loudness, dt.audio_mode,
    dt.speechiness, dt.acousticness, dt.instrumentalness, dt.liveness,
    dt.valence, dt.tempo, dt.duration_ms,
    ROUND(dt.duration_ms / 60000, 3) AS duration_min,
    CASE WHEN dt.track_popularity = 0 THEN 1 ELSE 0 END AS is_zero_popularity,
    dt.is_missing_metadata,
    CASE WHEN dt.duration_ms < 30000 OR dt.duration_ms > 600000 THEN 1 ELSE 0 END AS is_outlier_duration,
    CASE WHEN dt.tempo <= 0 OR dt.tempo > 220 THEN 1 ELSE 0 END AS is_outlier_tempo,
    CASE WHEN dt.loudness > 0 OR dt.loudness < -40 THEN 1 ELSE 0 END AS is_outlier_loudness
FROM dedup_track dt
JOIN track_agg ta         ON ta.track_id = dt.track_id
JOIN primary_genre_cte pg ON pg.track_id = dt.track_id
JOIN dim_artist da        ON da.artist_name = dt.artist_name
JOIN dim_album al         ON al.album_id = dt.album_id
WHERE dt.rn = 1;

-- 7. Populate FACT_PLAYLIST_ENTRY (all 32,833 playlist memberships)
INSERT INTO fact_playlist_entry (
    entry_id, track_id, playlist_id, playlist_name, genre_id, is_duplicate_track_occurrence
)
SELECT
    ROW_NUMBER() OVER (ORDER BY TRIM(s.track_id), TRIM(s.playlist_id)) AS entry_id,
    TRIM(s.track_id),
    TRIM(NVL(s.playlist_id, 'UNKNOWN')),
    TRIM(NVL(s.playlist_name, 'Unknown Playlist')),
    g.genre_id,
    CASE
        WHEN ROW_NUMBER() OVER (PARTITION BY TRIM(s.track_id) ORDER BY TRIM(s.playlist_id)) > 1
        THEN 1 ELSE 0
    END AS is_duplicate_track_occurrence
FROM stg_spotify_raw s
JOIN dim_genre g
  ON g.playlist_genre = LOWER(TRIM(NVL(s.playlist_genre, 'unknown')))
 AND g.playlist_subgenre = LOWER(TRIM(NVL(s.playlist_subgenre, 'unknown')));

COMMIT;
