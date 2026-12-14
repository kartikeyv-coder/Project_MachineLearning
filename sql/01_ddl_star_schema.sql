-- =============================================================================
-- Project 23: Music Streaming Trends Analysis
-- File: 01_ddl_star_schema.sql
-- Target: Oracle Database (19c / 21c / 23ai)
-- Description: Star Schema DDL (Dimensions, Facts, Staging Table, Indexes)
-- =============================================================================

-- Clean up existing objects if re-running
BEGIN
    FOR obj IN (
        SELECT object_name, object_type
        FROM user_objects
        WHERE object_name IN (
            'FACT_PLAYLIST_ENTRY', 'FACT_TRACK',
            'DIM_ARTIST', 'DIM_ALBUM', 'DIM_GENRE', 'DIM_DATE',
            'STG_SPOTIFY_RAW'
        )
    ) LOOP
        IF obj.object_type = 'TABLE' THEN
            EXECUTE IMMEDIATE 'DROP TABLE ' || obj.object_name || ' CASCADE CONSTRAINTS PURGE';
        END IF;
    END LOOP;
END;
/

-- -----------------------------------------------------------------------------
-- 1. Staging Table (mirrors raw spotify_songs.csv)
-- -----------------------------------------------------------------------------
CREATE TABLE stg_spotify_raw (
    track_id                  VARCHAR2(64)    NOT NULL,
    track_name                VARCHAR2(500),
    track_artist              VARCHAR2(500),
    track_popularity          NUMBER(3),
    track_album_id            VARCHAR2(64),
    track_album_name          VARCHAR2(500),
    track_album_release_date  VARCHAR2(20),
    playlist_name             VARCHAR2(500),
    playlist_id               VARCHAR2(64),
    playlist_genre            VARCHAR2(64),
    playlist_subgenre         VARCHAR2(100),
    danceability              NUMBER(8,6),
    energy                    NUMBER(8,6),
    audio_key                 NUMBER(2),
    loudness                  NUMBER(8,4),
    audio_mode                NUMBER(1),
    speechiness               NUMBER(8,6),
    acousticness              NUMBER(8,6),
    instrumentalness          NUMBER(10,8),
    liveness                  NUMBER(8,6),
    valence                   NUMBER(8,6),
    tempo                     NUMBER(8,3),
    duration_ms               NUMBER(10)
);

-- -----------------------------------------------------------------------------
-- 2. Dimension Tables
-- -----------------------------------------------------------------------------
CREATE TABLE dim_artist (
    artist_id          NUMBER(10)     NOT NULL,
    artist_name        VARCHAR2(500)  NOT NULL,
    is_unknown_artist  NUMBER(1)      DEFAULT 0 NOT NULL,
    CONSTRAINT pk_dim_artist PRIMARY KEY (artist_id),
    CONSTRAINT chk_artist_unknown CHECK (is_unknown_artist IN (0, 1))
);

CREATE TABLE dim_album (
    album_id          VARCHAR2(64)   NOT NULL,
    album_name        VARCHAR2(500)  NOT NULL,
    release_date_raw  VARCHAR2(20),
    release_date_iso  DATE,
    release_year      NUMBER(4),
    release_month     NUMBER(2),
    release_decade    NUMBER(4),
    date_precision    VARCHAR2(16)   NOT NULL,
    is_date_imputed   NUMBER(1)      DEFAULT 0 NOT NULL,
    CONSTRAINT pk_dim_album PRIMARY KEY (album_id),
    CONSTRAINT chk_album_imputed CHECK (is_date_imputed IN (0, 1))
);

CREATE TABLE dim_genre (
    genre_id           NUMBER(10)     NOT NULL,
    playlist_genre     VARCHAR2(64)   NOT NULL,
    playlist_subgenre  VARCHAR2(100)  NOT NULL,
    CONSTRAINT pk_dim_genre PRIMARY KEY (genre_id),
    CONSTRAINT uq_dim_genre_pair UNIQUE (playlist_genre, playlist_subgenre)
);

CREATE TABLE dim_date (
    date_key    NUMBER(8)   NOT NULL,
    full_date   DATE,
    cal_year    NUMBER(4),
    cal_month   NUMBER(2),
    cal_decade  NUMBER(4),
    cal_quarter NUMBER(1),
    CONSTRAINT pk_dim_date PRIMARY KEY (date_key)
);

-- -----------------------------------------------------------------------------
-- 3. Fact Tables
-- -----------------------------------------------------------------------------
-- Grain: One row per unique Spotify track_id
CREATE TABLE fact_track (
    track_id              VARCHAR2(64)   NOT NULL,
    track_name            VARCHAR2(500)  NOT NULL,
    artist_id             NUMBER(10)     NOT NULL,
    album_id              VARCHAR2(64)   NOT NULL,
    date_key              NUMBER(8)      NOT NULL,
    primary_genre_id      NUMBER(10)     NOT NULL,
    track_popularity      NUMBER(3)      NOT NULL,
    popularity_tier       VARCHAR2(30)   NOT NULL,
    playlist_appearances  NUMBER(6)      NOT NULL,
    distinct_genres       NUMBER(3)      NOT NULL,
    weighted_reach_score  NUMBER(12)     NOT NULL,
    danceability          NUMBER(8,6)    NOT NULL,
    energy                NUMBER(8,6)    NOT NULL,
    audio_key             NUMBER(2)      NOT NULL,
    loudness              NUMBER(8,4)    NOT NULL,
    audio_mode            NUMBER(1)      NOT NULL,
    speechiness           NUMBER(8,6)    NOT NULL,
    acousticness          NUMBER(8,6)    NOT NULL,
    instrumentalness      NUMBER(10,8)   NOT NULL,
    liveness              NUMBER(8,6)    NOT NULL,
    valence               NUMBER(8,6)    NOT NULL,
    tempo                 NUMBER(8,3)    NOT NULL,
    duration_ms           NUMBER(10)     NOT NULL,
    duration_min          NUMBER(8,3)    NOT NULL,
    is_zero_popularity    NUMBER(1)      DEFAULT 0 NOT NULL,
    is_missing_metadata   NUMBER(1)      DEFAULT 0 NOT NULL,
    is_outlier_duration   NUMBER(1)      DEFAULT 0 NOT NULL,
    is_outlier_tempo      NUMBER(1)      DEFAULT 0 NOT NULL,
    is_outlier_loudness   NUMBER(1)      DEFAULT 0 NOT NULL,
    CONSTRAINT pk_fact_track PRIMARY KEY (track_id),
    CONSTRAINT fk_ft_artist FOREIGN KEY (artist_id) REFERENCES dim_artist (artist_id),
    CONSTRAINT fk_ft_album  FOREIGN KEY (album_id)  REFERENCES dim_album  (album_id),
    CONSTRAINT fk_ft_date   FOREIGN KEY (date_key)  REFERENCES dim_date   (date_key),
    CONSTRAINT fk_ft_genre  FOREIGN KEY (primary_genre_id) REFERENCES dim_genre (genre_id),
    CONSTRAINT chk_ft_pop   CHECK (track_popularity BETWEEN 0 AND 100)
);

-- Grain: One row per (track_id, playlist_id) membership
CREATE TABLE fact_playlist_entry (
    entry_id                       NUMBER(10)     NOT NULL,
    track_id                       VARCHAR2(64)   NOT NULL,
    playlist_id                    VARCHAR2(64)   NOT NULL,
    playlist_name                  VARCHAR2(500)  NOT NULL,
    genre_id                       NUMBER(10)     NOT NULL,
    is_duplicate_track_occurrence  NUMBER(1)      DEFAULT 0 NOT NULL,
    CONSTRAINT pk_fact_playlist_entry PRIMARY KEY (entry_id),
    CONSTRAINT fk_fpe_track FOREIGN KEY (track_id) REFERENCES fact_track (track_id),
    CONSTRAINT fk_fpe_genre FOREIGN KEY (genre_id) REFERENCES dim_genre  (genre_id)
);

-- -----------------------------------------------------------------------------
-- 4. Analytical Indexes
-- -----------------------------------------------------------------------------
CREATE INDEX idx_ft_artist_id    ON fact_track (artist_id);
CREATE INDEX idx_ft_date_key     ON fact_track (date_key);
CREATE INDEX idx_ft_genre_id     ON fact_track (primary_genre_id);
CREATE INDEX idx_ft_popularity   ON fact_track (track_popularity);
CREATE INDEX idx_fpe_track_id    ON fact_playlist_entry (track_id);
CREATE INDEX idx_fpe_genre_id    ON fact_playlist_entry (genre_id);
CREATE INDEX idx_dim_date_year   ON dim_date (cal_year);
CREATE INDEX idx_dim_artist_name ON dim_artist (artist_name);
