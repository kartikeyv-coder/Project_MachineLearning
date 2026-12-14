"""Automated tests for Project 23 edge cases and Python-vs-SQL reconciliation."""

from __future__ import annotations

import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src.clean_data import clean_spotify_dataset, parse_release_date
from src.analyze_trends import compute_analysis


PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
STAR_DIR = PROCESSED_DIR / "star_schema"


class TestKeyEdgeCases(unittest.TestCase):
    """Test Project 23 Key Test Cases: duplicate tracks, missing/partial dates, outlier popularity."""

    def test_release_date_normalization(self) -> None:
        iso, yr, mo, dec, prec, imp = parse_release_date("2019-07-15")
        self.assertEqual((iso, yr, mo, dec, prec, imp), ("2019-07-15", 2019, 7, 2010, "DAY", False))

        iso, yr, mo, dec, prec, imp = parse_release_date("1981-03")
        self.assertEqual((iso, yr, mo, dec, prec, imp), ("1981-03-01", 1981, 3, 1980, "MONTH", True))

        iso, yr, mo, dec, prec, imp = parse_release_date("1998")
        self.assertEqual((iso, yr, mo, dec, prec, imp), ("1998-01-01", 1998, 1, 1990, "YEAR", True))

        iso, yr, mo, dec, prec, imp = parse_release_date(None)
        self.assertEqual((iso, yr, mo, dec, prec, imp), (None, None, None, None, "MISSING", True))

    def test_synthetic_etl_duplicates_nulls_and_outliers(self) -> None:
        sample_rows = [
            # Duplicate track across two playlists/genres
            {
                "track_id": "T1", "track_name": "Hit Song", "track_artist": "Artist A",
                "track_popularity": 85, "track_album_id": "A1", "track_album_name": "Album 1",
                "track_album_release_date": "2019-05-10", "playlist_name": "Pop Hits",
                "playlist_id": "P1", "playlist_genre": "pop", "playlist_subgenre": "dance pop",
                "danceability": 0.8, "energy": 0.75, "key": 5, "loudness": -5.0, "mode": 1,
                "speechiness": 0.05, "acousticness": 0.1, "instrumentalness": 0.0,
                "liveness": 0.1, "valence": 0.7, "tempo": 120.0, "duration_ms": 200000,
            },
            {
                "track_id": "T1", "track_name": "Hit Song", "track_artist": "Artist A",
                "track_popularity": 85, "track_album_id": "A1", "track_album_name": "Album 1",
                "track_album_release_date": "2019-05-10", "playlist_name": "EDM Club",
                "playlist_id": "P2", "playlist_genre": "edm", "playlist_subgenre": "electro house",
                "danceability": 0.8, "energy": 0.75, "key": 5, "loudness": -5.0, "mode": 1,
                "speechiness": 0.05, "acousticness": 0.1, "instrumentalness": 0.0,
                "liveness": 0.1, "valence": 0.7, "tempo": 120.0, "duration_ms": 200000,
            },
            # Missing metadata + missing date + zero popularity + tempo/duration/loudness outliers
            {
                "track_id": "T2", "track_name": None, "track_artist": None,
                "track_popularity": 0, "track_album_id": "A2", "track_album_name": None,
                "track_album_release_date": None, "playlist_name": "Chill",
                "playlist_id": "P3", "playlist_genre": "r&b", "playlist_subgenre": "urban contemporary",
                "danceability": 0.5, "energy": 0.3, "key": 1, "loudness": 0.5, "mode": 0,
                "speechiness": 0.04, "acousticness": 0.8, "instrumentalness": 0.5,
                "liveness": 0.12, "valence": 0.4, "tempo": 0.0, "duration_ms": 12000,
            },
            # Outlier popularity > 100 clamped + year-only release date
            {
                "track_id": "T3", "track_name": "Viral Track", "track_artist": "Artist B",
                "track_popularity": 125, "track_album_id": "A3", "track_album_name": "Album 3",
                "track_album_release_date": "1999", "playlist_name": "Throwback",
                "playlist_id": "P4", "playlist_genre": "rock", "playlist_subgenre": "classic rock",
                "danceability": 0.6, "energy": 0.9, "key": 7, "loudness": -6.0, "mode": 1,
                "speechiness": 0.06, "acousticness": 0.05, "instrumentalness": 0.01,
                "liveness": 0.2, "valence": 0.6, "tempo": 135.0, "duration_ms": 240000,
            },
        ]
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            raw_csv = tmp_path / "raw.csv"
            out_dir = tmp_path / "processed"
            pd.DataFrame(sample_rows).to_csv(raw_csv, index=False)

            summary = clean_spotify_dataset(raw_csv, out_dir)
            self.assertEqual(summary["raw_row_count"], 4)
            self.assertEqual(summary["unique_track_count"], 3)
            self.assertEqual(summary["duplicate_track_occurrences"], 1)
            self.assertEqual(summary["multi_genre_tracks"], 1)
            self.assertEqual(summary["missing_metadata_tracks_unique"], 1)
            self.assertEqual(summary["zero_popularity_tracks_unique"], 1)
            self.assertEqual(summary["outlier_tempo_tracks_unique"], 1)
            self.assertEqual(summary["outlier_duration_tracks_unique"], 1)
            self.assertEqual(summary["outlier_loudness_tracks_unique"], 1)

            clean = pd.read_csv(out_dir / "tracks_clean.csv").set_index("track_id")
            self.assertEqual(int(clean.loc["T1", "playlist_appearances"]), 2)
            self.assertEqual(int(clean.loc["T1", "weighted_reach_score"]), 170)
            self.assertEqual(clean.loc["T2", "track_artist"], "Unknown Artist")
            self.assertEqual(int(clean.loc["T2", "date_key"]), -1)
            self.assertEqual(int(clean.loc["T3", "track_popularity"]), 100)
            self.assertEqual(clean.loc["T3", "date_precision"], "YEAR")


class TestPythonVsSqlReconciliation(unittest.TestCase):
    """Verify exact numerical reconciliation between Python analytics and SQL Star Schema queries."""

    @classmethod
    def setUpClass(cls) -> None:
        with open(PROCESSED_DIR / "analysis_summary.json", encoding="utf-8") as f:
            cls.analysis = json.load(f)
        with open(PROCESSED_DIR / "data_quality_summary.json", encoding="utf-8") as f:
            cls.quality = json.load(f)

        cls.conn = sqlite3.connect(":memory:")
        for tbl in ["dim_artist", "dim_album", "dim_genre", "dim_date", "fact_track", "fact_playlist_entry"]:
            df = pd.read_csv(STAR_DIR / f"{tbl}.csv")
            df.to_sql(tbl, cls.conn, index=False, if_exists="replace")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.conn.close()

    def test_star_schema_row_counts_match(self) -> None:
        for tbl, expected in self.quality["star_schema_row_counts"].items():
            actual = self.conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
            self.assertEqual(actual, expected, f"Row count mismatch for {tbl}")

    def test_top_10_artists_sql_matches_python(self) -> None:
        sql = """
            SELECT
                da.artist_name,
                COUNT(ft.track_id) AS unique_tracks,
                SUM(ft.playlist_appearances) AS total_playlist_appearances,
                SUM(ft.weighted_reach_score) AS weighted_reach_score,
                ROUND(AVG(ft.track_popularity), 2) AS avg_popularity
            FROM fact_track ft
            JOIN dim_artist da ON ft.artist_id = da.artist_id
            WHERE da.is_unknown_artist = 0
            GROUP BY da.artist_id, da.artist_name
            ORDER BY weighted_reach_score DESC, total_playlist_appearances DESC, unique_tracks DESC, da.artist_name ASC
            LIMIT 10
        """
        sql_rows = self.conn.execute(sql).fetchall()
        py_rows = self.analysis["top_10_artists_by_reach"]
        self.assertEqual(len(sql_rows), 10)
        for sql_r, py_r in zip(sql_rows, py_rows):
            self.assertEqual(sql_r[0], py_r["track_artist"])
            self.assertEqual(sql_r[1], py_r["unique_tracks"])
            self.assertEqual(sql_r[2], py_r["total_playlist_appearances"])
            self.assertEqual(sql_r[3], py_r["weighted_reach_score"])
            self.assertAlmostEqual(sql_r[4], py_r["avg_popularity"], places=2)

    def test_genre_summary_sql_matches_python(self) -> None:
        sql = """
            SELECT
                dg.playlist_genre,
                COUNT(fpe.entry_id) AS playlist_entries,
                COUNT(DISTINCT fpe.track_id) AS unique_tracks,
                ROUND(AVG(ft.track_popularity), 3) AS avg_popularity,
                ROUND(AVG(ft.danceability), 3) AS avg_danceability,
                ROUND(AVG(ft.energy), 3) AS avg_energy
            FROM fact_playlist_entry fpe
            JOIN fact_track ft ON fpe.track_id = ft.track_id
            JOIN dim_genre dg ON fpe.genre_id = dg.genre_id
            GROUP BY dg.playlist_genre
            ORDER BY avg_popularity DESC, dg.playlist_genre ASC
        """
        sql_rows = self.conn.execute(sql).fetchall()
        py_rows = self.analysis["genre_summary"]
        self.assertEqual(len(sql_rows), len(py_rows))
        for sql_r, py_r in zip(sql_rows, py_rows):
            self.assertEqual(sql_r[0], py_r["playlist_genre"])
            self.assertEqual(sql_r[1], py_r["playlist_entries"])
            self.assertEqual(sql_r[2], py_r["unique_tracks"])
            self.assertAlmostEqual(sql_r[3], py_r["avg_popularity"], places=2)
            self.assertAlmostEqual(sql_r[4], py_r["avg_danceability"], places=3)
            self.assertAlmostEqual(sql_r[5], py_r["avg_energy"], places=3)

    def test_yearly_trends_sql_matches_python(self) -> None:
        sql = """
            SELECT
                CAST(dd.year AS INTEGER) AS release_year,
                COUNT(ft.track_id) AS unique_tracks,
                ROUND(AVG(ft.loudness), 3) AS avg_loudness,
                ROUND(AVG(ft.duration_min), 3) AS avg_duration_min
            FROM fact_track ft
            JOIN dim_date dd ON ft.date_key = dd.date_key
            WHERE dd.year IS NOT NULL AND dd.year >= 1980
            GROUP BY CAST(dd.year AS INTEGER)
            ORDER BY release_year ASC
        """
        sql_rows = {r[0]: r for r in self.conn.execute(sql).fetchall()}
        py_rows = {r["release_year"]: r for r in self.analysis["yearly_trends"] if r["release_year"] >= 1980}
        self.assertEqual(set(sql_rows.keys()), set(py_rows.keys()))
        for yr, sql_r in sql_rows.items():
            self.assertEqual(sql_r[1], py_rows[yr]["unique_tracks"])
            self.assertAlmostEqual(sql_r[2], py_rows[yr]["avg_loudness"], places=2)
            self.assertAlmostEqual(sql_r[3], py_rows[yr]["avg_duration_min"], places=2)


if __name__ == "__main__":
    unittest.main()
