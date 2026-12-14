# Executive Insights Summary — Music Streaming Trends Analysis (Project 23)

## 1. Portfolio Snapshot
- Analyzed **28,356 unique tracks** (**32,833 playlist entries**) across **10,692 artists**, **6 major genres** (24 subgenres), spanning **1957–2020**.
- Mean track popularity across all unique tracks is **39.33** (median **42.0**); excluding zero-popularity tracks, mean popularity is **43.33**.

## 2. Top 10 Artists by Weighted Streaming Reach
*(Weighted Reach Score = sum of `track_popularity × playlist_appearances`, verified across Python and SQL)*

| Rank | Artist | Unique Tracks | Playlist Appearances | Avg Popularity | Weighted Reach Score |
|---:|---|---:|---:|---:|---:|
| 1 | Martin Garrix | 87 | 161 | 41.40 | 7,600 |
| 2 | The Chainsmokers | 66 | 123 | 49.23 | 7,097 |
| 3 | David Guetta | 81 | 110 | 49.37 | 5,878 |
| 4 | Queen | 130 | 136 | 42.40 | 5,848 |
| 5 | Calvin Harris | 49 | 91 | 51.14 | 5,625 |
| 6 | Kygo | 42 | 83 | 57.29 | 5,405 |
| 7 | Ed Sheeran | 34 | 69 | 65.06 | 5,122 |
| 8 | Drake | 68 | 100 | 41.81 | 4,643 |
| 9 | The Weeknd | 52 | 76 | 46.98 | 4,304 |
| 10 | Khalid | 28 | 57 | 71.64 | 4,292 |

![Top 10 Artists](figures/01_top_artists.png)

## 3. Genre Performance & Audio Fingerprint
| Genre | Playlist Entries | Unique Tracks | Avg Popularity | Avg Danceability | Avg Energy | Avg Valence | Avg Duration (min) |
|---|---:|---:|---:|---:|---:|---:|---:|
| POP | 5,507 | 5,132 | 47.74 | 0.639 | 0.701 | 0.504 | 3.63 |
| LATIN | 5,155 | 4,641 | 47.03 | 0.713 | 0.708 | 0.606 | 3.61 |
| RAP | 5,746 | 5,486 | 43.22 | 0.718 | 0.651 | 0.505 | 3.57 |
| ROCK | 4,951 | 4,451 | 41.73 | 0.521 | 0.733 | 0.537 | 4.14 |
| R&B | 5,431 | 5,138 | 41.22 | 0.670 | 0.591 | 0.531 | 3.96 |
| EDM | 6,043 | 5,537 | 34.83 | 0.655 | 0.802 | 0.401 | 3.71 |

![Genre Audio Profile](figures/02_genre_audio_profile.png)

## 4. Decade & Yearly Audio-Feature Trends
| Decade | Unique Tracks | Avg Popularity | Avg Loudness (dB) | Avg Energy | Avg Danceability | Avg Acousticness | Avg Duration (min) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1950s | 3 | 44.33 | -5.85 | 0.714 | 0.562 | 0.538 | 2.44 |
| 1960s | 132 | 46.45 | -9.92 | 0.591 | 0.514 | 0.342 | 3.63 |
| 1970s | 783 | 44.26 | -9.69 | 0.638 | 0.540 | 0.244 | 4.29 |
| 1980s | 1,090 | 42.19 | -9.49 | 0.695 | 0.610 | 0.156 | 4.47 |
| 1990s | 2,081 | 37.97 | -8.55 | 0.665 | 0.668 | 0.143 | 4.42 |
| 2000s | 3,807 | 31.93 | -6.64 | 0.714 | 0.646 | 0.164 | 4.13 |
| 2010s | 19,834 | 40.38 | -6.39 | 0.703 | 0.661 | 0.180 | 3.60 |
| 2020s | 626 | 42.78 | -6.89 | 0.672 | 0.668 | 0.211 | 3.24 |

![Yearly Audio Trends](figures/03_yearly_trends.png)

## 5. Correlation Between Audio Features and Popularity
| Audio Feature | Pearson r (All Tracks) | Pearson r (Non-Zero Popularity) |
|---|---:|---:|
| `duration_min` | -0.1397 | -0.1075 |
| `instrumentalness` | -0.1244 | -0.1286 |
| `energy` | -0.1036 | -0.0772 |
| `acousticness` | +0.0917 | +0.0688 |
| `liveness` | -0.0528 | -0.0342 |
| `danceability` | +0.0466 | +0.0395 |
| `loudness` | +0.0373 | +0.0516 |
| `valence` | +0.0226 | +0.0375 |
| `speechiness` | +0.0052 | +0.0111 |
| `tempo` | +0.0044 | +0.0094 |

- **Key Takeaway**: Individual audio features alone have modest linear correlations with popularity (highlighting that playlist curation, artist brand, and release recency drive reach alongside sonic traits), with **duration** (shorter tracks perform slightly better in streaming) and **instrumentalness** (vocal tracks outperform purely instrumental tracks) showing the clearest negative correlations.

![Feature Popularity Correlation](figures/04_feature_popularity_correlation.png)

![Popularity & Duration Outliers](figures/05_popularity_distribution_outliers.png)

## 6. Personal Taste Profile (`user_liked_songs.csv`) vs. Global Spotify Benchmark
- Evaluated **195 unique tracks** (`liked=1`: 100, `liked=0`: 95).
- **Liked tracks** average significantly higher **danceability** (`0.757` vs `0.510` disliked / `0.653` global), **speechiness** (`0.218` vs `0.076` disliked / `0.108` global), and **valence** (`0.564` vs `0.420` disliked), while showing much lower **instrumentalness** (`0.001` vs `0.394` disliked; correlation with `liked` = `-0.5694`).

![User Liked vs Global](figures/06_user_liked_vs_global.png)
