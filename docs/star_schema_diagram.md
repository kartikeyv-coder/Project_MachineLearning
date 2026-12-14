# Star Schema & ER Architecture — Project 23

## 1. Design Rationale
In the raw dataset (`spotify_songs.csv`), the grain is `(track_id, playlist_id)` (`32,833` rows), where `1,687` unique tracks appear across multiple genres and `4,477` rows are cross-playlist track occurrences.

To prevent double-counting track popularity and audio features while still preserving multi-genre playlist memberships, the warehouse uses a **dual-fact Star Schema**:
- **`fact_track`** (grain: unique `track_id` — `28,356` rows): holds deduplicated track popularity, audio features, `playlist_appearances`, `weighted_reach_score`, and data-quality flags.
- **`fact_playlist_entry`** (grain: `(track_id, playlist_id)` — `32,833` rows): bridge/fact table preserving every playlist and genre membership.

---

## 2. Mermaid Star-Schema Diagram

```mermaid
erDiagram
    DIM_ARTIST ||--o{ FACT_TRACK : "artist_id"
    DIM_ALBUM  ||--o{ FACT_TRACK : "album_id"
    DIM_DATE   ||--o{ FACT_TRACK : "date_key"
    DIM_GENRE  ||--o{ FACT_TRACK : "primary_genre_id"
    FACT_TRACK ||--o{ FACT_PLAYLIST_ENTRY : "track_id"
    DIM_GENRE  ||--o{ FACT_PLAYLIST_ENTRY : "genre_id"

    DIM_ARTIST {
        NUMBER artist_id PK
        VARCHAR2 artist_name
        NUMBER is_unknown_artist
    }

    DIM_ALBUM {
        VARCHAR2 album_id PK
        VARCHAR2 album_name
        VARCHAR2 release_date_raw
        DATE release_date_iso
        NUMBER release_year
        NUMBER release_month
        NUMBER release_decade
        VARCHAR2 date_precision
        NUMBER is_date_imputed
    }

    DIM_DATE {
        NUMBER date_key PK
        DATE full_date
        NUMBER cal_year
        NUMBER cal_month
        NUMBER cal_decade
        NUMBER cal_quarter
    }

    DIM_GENRE {
        NUMBER genre_id PK
        VARCHAR2 playlist_genre
        VARCHAR2 playlist_subgenre
    }

    FACT_TRACK {
        VARCHAR2 track_id PK
        VARCHAR2 track_name
        NUMBER artist_id FK
        VARCHAR2 album_id FK
        NUMBER date_key FK
        NUMBER primary_genre_id FK
        NUMBER track_popularity
        VARCHAR2 popularity_tier
        NUMBER playlist_appearances
        NUMBER weighted_reach_score
        NUMBER danceability
        NUMBER energy
        NUMBER loudness
        NUMBER speechiness
        NUMBER acousticness
        NUMBER instrumentalness
        NUMBER liveness
        NUMBER valence
        NUMBER tempo
        NUMBER duration_min
        NUMBER is_zero_popularity
        NUMBER is_missing_metadata
        NUMBER is_outlier_duration
        NUMBER is_outlier_tempo
        NUMBER is_outlier_loudness
    }

    FACT_PLAYLIST_ENTRY {
        NUMBER entry_id PK
        VARCHAR2 track_id FK
        VARCHAR2 playlist_id
        VARCHAR2 playlist_name
        NUMBER genre_id FK
        NUMBER is_duplicate_track_occurrence
    }
```
