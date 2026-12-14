# Demo Video Walkthrough & GitHub Publishing Guide — Project 23

## 1. 4-Minute Demo Video Script
1. **0:00 – 0:45 | Problem & Architecture Overview**
   - Show `README.md`, `docs/problem_statement_and_kpis.md`, and the Star Schema diagram (`docs/star_schema_diagram.md`).
   - Explain why deduplicating `32,833` playlist rows into `28,356` unique tracks (`fact_track`) + `fact_playlist_entry` prevents popularity double-counting.
2. **0:45 – 1:45 | Python Cleaning & Data-Quality Audit**
   - Run `python src/clean_data.py` and walk through `reports/data_quality_report.md` (4,477 duplicate track occurrences, 1,681 partial `YYYY`/`YYYY-MM` dates normalized, 5 null metadata rows imputed, zero-popularity and tempo/duration/loudness outliers flagged).
3. **1:45 – 2:35 | Oracle SQL Star Schema & Verification**
   - Show `sql/01_ddl_star_schema.sql`, `sql/02_load_data.sql`, `sql/03_analytical_queries.sql` (window functions `RANK()`, `LAG()`, `CORR()`), and `sql/04_views.sql`.
   - Run `pytest -v` to demonstrate Python vs. SQL reconciliation of Top 10 Artists, Genres, Yearly Trends, and all 3 Key Test Cases.
4. **2:35 – 4:00 | EDA Insights & Interactive Dashboard**
   - Open `reports/insights_summary.md` and `dashboard/index.html` (or your assembled `.pbix` in Power BI Desktop).
   - Toggle the Genre, Decade, Popularity Tier, and Active Popularity slicers live to highlight Martin Garrix (`7,600` reach), Pop vs. EDM differences, the Loudness War / shorter track duration trend (1980–2020), and the personal Kaggle `user_liked_songs.csv` taste comparison.

---

## 2. GitHub Repository Setup Commands
```powershell
git init
git add .
git commit -m "feat: implement Project 23 Music Streaming Trends Analysis (Python, Oracle SQL, Power BI)"
git branch -M main
git remote add origin https://github.com/<your-username>/music-streaming-trends-analysis.git
git push -u origin main
```
