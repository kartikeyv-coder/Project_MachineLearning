# Problem Statement & KPI Definitions — Project 23: Music Streaming Trends Analysis

## 1. Business Problem Statement
Music streaming platforms, A&R teams, and playlist curators manage tens of thousands of tracks spanning multiple decades, genres, and sonic profiles. However, raw streaming metadata routinely suffers from cross-playlist track duplication, inconsistent release-date granularity (`YYYY`, `YYYY-MM`, `YYYY-MM-DD`), missing artist/track metadata, and zero-popularity catalog noise.

**Objective**: Build an end-to-end **Python + Oracle SQL + Power BI** analytics pipeline that cleans and reconciles Spotify track data into an analytical **Star Schema**, identifies top-performing artists and genres by streaming reach, quantifies how audio features (loudness, danceability, energy, valence, duration, instrumentalness) evolved from 1957 to 2020, and evaluates how sonic features correlate with track popularity—augmented by a comparative analysis against a personal Kaggle track-preference dataset (`liked` vs. `disliked`).

---

## 2. Core Stakeholders & Questions Answered
1. **A&R / Content Strategy**: Which artists and genres achieve the highest streaming reach and playlist penetration?
2. **Audio & Mastering Analytics**: How have song duration, loudness ("Loudness War"), danceability, and energy shifted across decades and years?
3. **Catalog Quality & Curation**: How prevalent are duplicate playlist entries, zero-popularity tracks, and incomplete release dates, and how do audio features correlate with popularity?
4. **Personal Taste Benchmarking**: How do a listener's liked tracks (`user_liked_songs.csv`) differ sonically from disliked tracks and global Spotify averages?

---

## 3. Formal KPI Definitions & Formulas

| KPI Name | Grain | Formula / Logic | Expected Unfiltered Value |
|---|---|---|---|
| **Total Unique Tracks** | `fact_track` | `COUNT(DISTINCT track_id)` | `28,356` |
| **Total Playlist Entries** | `fact_playlist_entry` | `COUNT(entry_id)` | `32,833` |
| **Total Unique Artists** | `dim_artist` | `COUNT(DISTINCT artist_id)` excluding `Unknown Artist` | `10,691` known (`10,692` incl. Unknown) |
| **Playlist Appearances (per track)** | `fact_track` | Count of raw playlist memberships per `track_id` | Min `1`, sum `32,833` |
| **Weighted Streaming Reach Score** | `fact_track` | `SUM(track_popularity × playlist_appearances)` | Top artist: Martin Garrix (`7,600`) |
| **Average Track Popularity (All)** | `fact_track` | `AVG(track_popularity)` across all unique tracks | `39.33` |
| **Average Track Popularity (Active)** | `fact_track` | `AVG(track_popularity)` where `is_zero_popularity = 0` | `43.33` |
| **Mega-Hit Track Count** | `fact_track` | `COUNT(track_id)` where `track_popularity >= 90` | `56` |
| **Zero-Popularity Share (%)** | `fact_track` | `COUNT(track_popularity = 0) / COUNT(*)` | `9.24%` (`2,620` tracks) |
| **Average Track Duration (min)** | `fact_track` | `AVG(duration_ms / 60000.0)` | `3.78 min` |
| **Feature–Popularity Correlation** | `fact_track` | Pearson $r$ between each audio feature and `track_popularity` | Strongest: `duration_min` (`-0.1397`), `instrumentalness` (`-0.1244`) |
