# Power BI Dashboard Build Guide (`.pbix`) — Project 23

Because `.pbix` is a proprietary binary file created inside **Power BI Desktop**, this guide provides the exact data model, relationships, DAX measures, slicers, drill-down hierarchies, and page layouts so you can assemble and save `Music_Streaming_Trends_Analysis.pbix` in under 15 minutes (or connect directly to the Oracle views in `sql/04_views.sql`).

---

## 1. Data Ingestion (2 Options)
- **Option A — Star Schema CSVs (Fastest / No DB Required)**:
  Load all 6 CSVs from `data/processed/star_schema/`:
  `dim_artist.csv`, `dim_album.csv`, `dim_genre.csv`, `dim_date.csv`, `fact_track.csv`, `fact_playlist_entry.csv` (see `powerbi/PowerQuery_M_Scripts.pq`).
- **Option B — Oracle Database**:
  Run `sql/01_ddl_star_schema.sql`, `sql/02_load_data.sql`, and `sql/04_views.sql`, then connect Power BI via **Get Data → Oracle Database** and import the 6 Star Schema tables or the reporting views (`VW_TRACK_ANALYTICS`, `VW_ARTIST_LEADERBOARD`, `VW_GENRE_YEARLY_TRENDS`).

---

## 2. Star Schema Relationships (Model View)
Configure the following relationships:
1. `dim_artist[artist_id]` (1) → `fact_track[artist_id]` (*) — Single direction
2. `dim_album[album_id]` (1) → `fact_track[album_id]` (*) — Single direction
3. `dim_date[date_key]` (1) → `fact_track[date_key]` (*) — Single direction *(exclude `date_key = -1` in trend visuals)*
4. `dim_genre[genre_id]` (1) → `fact_track[primary_genre_id]` (*) — Single direction
5. `fact_track[track_id]` (1) → `fact_playlist_entry[track_id]` (*) — Single direction *(or Bi-directional if filtering tracks by playlist genre)*
6. `dim_genre[genre_id]` (1) → `fact_playlist_entry[genre_id]` (*) — Inactive *(use `USERELATIONSHIP` for playlist-grain genre visuals, or keep active to `fact_playlist_entry` and make `primary_genre_id` inactive)*

### Hierarchies to Create
- **Genre Hierarchy** (`dim_genre`): `playlist_genre` → `playlist_subgenre`
- **Release Date Hierarchy** (`dim_date`): `decade` → `year` → `quarter` → `month`
- **Catalog Hierarchy**: `dim_artist[artist_name]` → `dim_album[album_name]` → `fact_track[track_name]`

---

## 3. Global Slicers (Place on Left/Top Panel of Every Page)
1. **Genre / Subgenre** (`dim_genre[playlist_genre]` & `dim_genre[playlist_subgenre]`)
2. **Release Decade / Year** (`dim_date[decade]` & `dim_date[year]` between-slider)
3. **Popularity Tier** (`fact_track[popularity_tier]`: `Mega-Hit (90-100)`, `High (70-89)`, `Mid (40-69)`, `Low (1-39)`, `Zero (0)`)
4. **Exclude Zero Popularity** (`fact_track[is_zero_popularity]`: `False` toggle)

---

## 4. Dashboard Pages & Visuals (3 Pages + Drill-Downs)

### Page 1: Executive Streaming Overview
- **6 KPI Cards** (from `powerbi/DAX_Measures.dax`):
  - `[Total Unique Tracks]` (`28,356`)
  - `[Total Playlist Appearances]` (`32,833`)
  - `[Total Unique Artists]` (`10,692`)
  - `[Average Track Popularity]` (`39.33` / `43.33` active)
  - `[Mega-Hit Tracks (>=90)]` (`56`)
  - `[Average Duration (Minutes)]` (`3.78 min`)
- **Visual 1 (Horizontal Bar Chart)**: Top 10 Artists by `[Total Weighted Reach Score]` (Tooltip: `[Total Unique Tracks]`, `[Average Track Popularity]`, `[Total Playlist Appearances]`). Enable **Drill-through** to Page 3 (Artist & Track Explorer).
- **Visual 2 (Clustered Bar/Column Chart)**: Genre Performance (`dim_genre[playlist_genre]` → Drill down to `playlist_subgenre`) showing `[Average Track Popularity]` and `[Total Unique Tracks]`.
- **Visual 3 (Donut / Treemap)**: Popularity Tier Share (`fact_track[popularity_tier]`).

### Page 2: Audio Features & Yearly Evolution
- **Visual 1 (Dual-Axis Line Chart)**: Release Year (`dim_date[decade]` → drill down to `dim_date[year]`, filter `year >= 1980`) with `[Avg Loudness dB]` on primary Y-axis and `[Average Duration (Minutes)]` on secondary Y-axis.
- **Visual 2 (Multi-Line Chart)**: Yearly `[Avg Danceability]`, `[Avg Energy]`, `[Avg Valence]`, `[Avg Acousticness]`.
- **Visual 3 (Scatter Plot)**: `fact_track[danceability]` vs `fact_track[energy]` (Legend: `dim_genre[playlist_genre]`, Size: `[Total Playlist Appearances]`, Details: `track_name`) to inspect sonic clusters vs. popularity.
- **Visual 4 (Ribbon / Bar Chart)**: Feature Comparison across Popularity Tiers (`Avg Danceability`, `Avg Energy`, `Avg Instrumentalness`, `Avg Duration (Minutes)`).

### Page 3: Data Quality & Artist/Track Drill-Through
- **KPIs**: `[Zero-Popularity Share %]` (`9.24%`), `is_date_imputed` track count (`1,681` unique tracks), outlier counts.
- **Matrix / Table (Drill-Down)**: `Artist` → `Album` → `Track` showing `Track Popularity`, `Playlist Appearances`, `Weighted Reach Score`, `Danceability`, `Energy`, `Loudness`, `Duration (min)`, `Date Precision`.
- **Bookmark / Filter**: Toggle between "All Tracks" and "Outlier / Data Quality Audit".

---

## 5. Verification Checklist Before Saving `.pbix`
- [ ] Confirm `[Total Unique Tracks]` = **28,356** with no filters applied.
- [ ] Confirm `[Total Playlist Appearances]` = **32,833**.
- [ ] Confirm Top #1 Artist by `[Total Weighted Reach Score]` = **Martin Garrix (7,600)**.
- [ ] Confirm Genre with highest `[Average Track Popularity]` = **POP (47.74 at entry grain)**.
- [ ] Save final file as `powerbi/Music_Streaming_Trends_Analysis.pbix`.
