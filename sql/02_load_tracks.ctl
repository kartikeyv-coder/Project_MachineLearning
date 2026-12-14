-- =============================================================================
-- Project 23: Music Streaming Trends Analysis
-- File: 02_load_tracks.ctl
-- Description: Oracle SQL*Loader control file for loading raw spotify_songs.csv
-- Usage:
--   sqlldr userid=user/pass@orclpdb1 control=sql/02_load_tracks.ctl log=load_tracks.log
-- =============================================================================

OPTIONS (SKIP=1, DIRECT=FALSE, ERRORS=100)
LOAD DATA
CHARACTERSET UTF8
INFILE 'data/raw/spotify_songs.csv'
BADFILE 'stg_spotify_raw.bad'
DISCARDFILE 'stg_spotify_raw.dsc'
TRUNCATE
INTO TABLE stg_spotify_raw
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    track_id                  CHAR(64),
    track_name                CHAR(500),
    track_artist              CHAR(500),
    track_popularity          INTEGER EXTERNAL,
    track_album_id            CHAR(64),
    track_album_name          CHAR(500),
    track_album_release_date  CHAR(20),
    playlist_name             CHAR(500),
    playlist_id               CHAR(64),
    playlist_genre            CHAR(64),
    playlist_subgenre         CHAR(100),
    danceability              DECIMAL EXTERNAL,
    energy                    DECIMAL EXTERNAL,
    audio_key                 INTEGER EXTERNAL,
    loudness                  DECIMAL EXTERNAL,
    audio_mode                INTEGER EXTERNAL,
    speechiness               DECIMAL EXTERNAL,
    acousticness              DECIMAL EXTERNAL,
    instrumentalness          DECIMAL EXTERNAL,
    liveness                  DECIMAL EXTERNAL,
    valence                   DECIMAL EXTERNAL,
    tempo                     DECIMAL EXTERNAL,
    duration_ms               INTEGER EXTERNAL
)
