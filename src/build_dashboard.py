"""Generate a self-contained interactive HTML dashboard preview (offline-ready) for Project 23."""

from __future__ import annotations

import json
from pathlib import Path
import pandas as pd


def build_dashboard_html(processed_dir: Path, output_html: Path) -> None:
    """Aggregate clean star-schema records into compact JSON and render dashboard/index.html."""
    tracks = pd.read_csv(processed_dir / "tracks_clean.csv")
    with open(processed_dir / "analysis_summary.json", encoding="utf-8") as f:
        analysis = json.load(f)
    with open(processed_dir / "data_quality_summary.json", encoding="utf-8") as f:
        quality = json.load(f)

    # Compact pre-aggregated cube by (genre, decade, popularity_tier, is_zero_popularity)
    # so client-side slicers filter instantaneously without shipping a huge 10MB HTML file!
    valid_tracks = tracks.copy()
    valid_tracks["release_decade"] = valid_tracks["release_decade"].fillna(-1).astype(int)
    valid_tracks["release_year"] = valid_tracks["release_year"].fillna(-1).astype(int)

    cube = (
        valid_tracks.groupby(
            ["playlist_genre", "release_decade", "popularity_tier", "is_zero_popularity"],
            as_index=False,
        )
        .agg(
            unique_tracks=("track_id", "count"),
            playlist_appearances=("playlist_appearances", "sum"),
            sum_popularity=("track_popularity", "sum"),
            sum_reach=("weighted_reach_score", "sum"),
            sum_danceability=("danceability", "sum"),
            sum_energy=("energy", "sum"),
            sum_loudness=("loudness", "sum"),
            sum_valence=("valence", "sum"),
            sum_acousticness=("acousticness", "sum"),
            sum_duration_min=("duration_min", "sum"),
            mega_hits=("track_popularity", lambda s: int((s >= 90).sum())),
        )
    )

    # Top artists per genre (plus overall) for dynamic artist chart filtering
    artist_genre_cube = (
        valid_tracks[valid_tracks["track_artist"] != "Unknown Artist"]
        .groupby(["playlist_genre", "release_decade", "is_zero_popularity", "track_artist"], as_index=False)
        .agg(
            unique_tracks=("track_id", "count"),
            playlist_appearances=("playlist_appearances", "sum"),
            sum_popularity=("track_popularity", "sum"),
            weighted_reach_score=("weighted_reach_score", "sum"),
        )
    )
    # Keep top 120 artists overall so payload stays lightweight while supporting genre/decade slicing accurately
    top_artist_names = set(
        valid_tracks[valid_tracks["track_artist"] != "Unknown Artist"]
        .groupby("track_artist")["weighted_reach_score"]
        .sum()
        .nlargest(120)
        .index
    )
    artist_cube = artist_genre_cube[artist_genre_cube["track_artist"].isin(top_artist_names)]

    # Yearly trend cube (1980-2020) by genre
    yearly_cube = (
        valid_tracks[(valid_tracks["release_year"] >= 1980) & (valid_tracks["release_year"] <= 2020)]
        .groupby(["release_year", "playlist_genre", "is_zero_popularity"], as_index=False)
        .agg(
            unique_tracks=("track_id", "count"),
            sum_popularity=("track_popularity", "sum"),
            sum_danceability=("danceability", "sum"),
            sum_energy=("energy", "sum"),
            sum_loudness=("loudness", "sum"),
            sum_valence=("valence", "sum"),
            sum_duration_min=("duration_min", "sum"),
        )
    )

    payload = {
        "cube": cube.to_dict(orient="records"),
        "artistCube": artist_cube.to_dict(orient="records"),
        "yearlyCube": yearly_cube.to_dict(orient="records"),
        "correlations": analysis["feature_correlations_with_popularity_all"],
        "correlationsNonZero": analysis["feature_correlations_with_popularity_nonzero"],
        "likedComparison": analysis.get("liked_vs_global_comparison", {}),
        "quality": {
            "rawRows": quality["raw_row_count"],
            "uniqueTracks": quality["unique_track_count"],
            "duplicateOccurrences": quality["duplicate_track_occurrences"],
            "multiGenreTracks": quality["multi_genre_tracks"],
            "zeroPopularityTracks": quality["zero_popularity_tracks_unique"],
            "missingMetadataTracks": quality["missing_metadata_tracks_unique"],
            "datePrecisionUnique": quality["date_precision_counts_unique"],
        },
    }

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Project 23 — Music Streaming Trends Analysis</title>
<style>
  :root {{
    --bg: #0f1419;
    --card: #182028;
    --border: #273340;
    --text: #eef3f8;
    --muted: #93a3b5;
    --accent: #1db954;
    --accent-2: #38bdf8;
    --warn: #f59e0b;
    --danger: #ef4444;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.45;
    padding: 20px 24px 40px;
  }}
  header {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 16px;
    border-bottom: 1px solid var(--border);
    padding-bottom: 16px;
    margin-bottom: 20px;
  }}
  .title-block h1 {{ font-size: 1.55rem; font-weight: 700; display: flex; align-items: center; gap: 10px; }}
  .badge {{
    background: rgba(29, 185, 84, 0.16);
    color: var(--accent);
    border: 1px solid rgba(29, 185, 84, 0.4);
    font-size: 0.75rem;
    padding: 2px 10px;
    border-radius: 999px;
    font-weight: 600;
  }}
  .subtitle {{ color: var(--muted); font-size: 0.9rem; margin-top: 4px; }}
  .slicers {{
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 14px 16px;
    margin-bottom: 20px;
    align-items: flex-end;
  }}
  .slicer-group {{ display: flex; flex-direction: column; gap: 5px; min-width: 160px; }}
  .slicer-group label {{ font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--muted); font-weight: 600; }}
  select, button {{
    background: #0f1419;
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 8px 10px;
    font-size: 0.88rem;
  }}
  button.reset-btn {{
    background: rgba(56, 189, 248, 0.15);
    border-color: rgba(56, 189, 248, 0.4);
    color: var(--accent-2);
    cursor: pointer;
    font-weight: 600;
  }}
  button.reset-btn:hover {{ background: rgba(56, 189, 248, 0.25); }}
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
    gap: 14px;
    margin-bottom: 20px;
  }}
  .kpi-card {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 14px 16px;
  }}
  .kpi-label {{ color: var(--muted); font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.04em; }}
  .kpi-value {{ font-size: 1.65rem; font-weight: 700; margin-top: 6px; color: var(--text); }}
  .kpi-sub {{ font-size: 0.78rem; color: var(--accent); margin-top: 4px; }}
  .grid-2 {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(460px, 1fr));
    gap: 18px;
    margin-bottom: 18px;
  }}
  .panel {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px 18px;
  }}
  .panel h2 {{ font-size: 1.02rem; font-weight: 600; margin-bottom: 4px; }}
  .panel p.desc {{ color: var(--muted); font-size: 0.82rem; margin-bottom: 14px; }}
  .bar-row {{
    display: grid;
    grid-template-columns: 145px 1fr 110px;
    align-items: center;
    gap: 10px;
    margin-bottom: 9px;
    font-size: 0.84rem;
  }}
  .bar-name {{ white-space: nowrap; overflow: hidden; text-overflow: ellipsis; color: var(--text); font-weight: 500; }}
  .bar-track {{ background: #0f1419; border-radius: 6px; height: 14px; overflow: hidden; border: 1px solid var(--border); }}
  .bar-fill {{ height: 100%; border-radius: 6px; transition: width 0.25s ease; }}
  .bar-val {{ text-align: right; color: var(--muted); font-variant-numeric: tabular-nums; font-size: 0.8rem; }}
  canvas {{ width: 100%; height: 270px; display: block; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 0.84rem; }}
  th, td {{ padding: 8px 10px; border-bottom: 1px solid var(--border); text-align: left; }}
  th {{ color: var(--muted); font-weight: 600; font-size: 0.76rem; text-transform: uppercase; }}
  td.num, th.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
  .pill {{
    display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 0.74rem; font-weight: 600;
  }}
  .pill-pos {{ background: rgba(29, 185, 84, 0.16); color: var(--accent); }}
  .pill-neg {{ background: rgba(239, 68, 68, 0.16); color: #f87171; }}
</style>
</head>
<body>
<header>
  <div class="title-block">
    <h1>Music Streaming Trends Analysis <span class="badge">Project 23 · Power BI Preview</span></h1>
    <div class="subtitle">Python + Oracle SQL Star Schema + Power BI Interactive Prototype · 28,356 Unique Tracks (1957–2020)</div>
  </div>
  <div class="subtitle" id="scopeLabel">Scope: All Genres | All Decades</div>
</header>

<section class="slicers">
  <div class="slicer-group">
    <label for="genreSelect">Primary Genre</label>
    <select id="genreSelect"><option value="ALL">All Genres (6)</option></select>
  </div>
  <div class="slicer-group">
    <label for="decadeSelect">Release Decade</label>
    <select id="decadeSelect"><option value="ALL">All Decades</option></select>
  </div>
  <div class="slicer-group">
    <label for="tierSelect">Popularity Tier</label>
    <select id="tierSelect"><option value="ALL">All Tiers</option></select>
  </div>
  <div class="slicer-group">
    <label for="zeroSelect">Zero-Popularity Filter</label>
    <select id="zeroSelect">
      <option value="ALL">Include Zero-Popularity</option>
      <option value="ACTIVE">Exclude Zero-Popularity (Active Only)</option>
    </select>
  </div>
  <div class="slicer-group">
    <button class="reset-btn" id="resetBtn">Reset Slicers</button>
  </div>
</section>

<section class="kpi-grid">
  <div class="kpi-card"><div class="kpi-label">Unique Tracks</div><div class="kpi-value" id="kpiTracks">-</div><div class="kpi-sub" id="kpiTracksSub"></div></div>
  <div class="kpi-card"><div class="kpi-label">Playlist Appearances</div><div class="kpi-value" id="kpiEntries">-</div><div class="kpi-sub">Cross-playlist reach</div></div>
  <div class="kpi-card"><div class="kpi-label">Avg Popularity</div><div class="kpi-value" id="kpiPop">-</div><div class="kpi-sub">0–100 Spotify index</div></div>
  <div class="kpi-card"><div class="kpi-label">Weighted Reach Score</div><div class="kpi-value" id="kpiReach">-</div><div class="kpi-sub">Popularity × Appearances</div></div>
  <div class="kpi-card"><div class="kpi-label">Avg Danceability / Energy</div><div class="kpi-value" id="kpiAudio">-</div><div class="kpi-sub" id="kpiLoudness"></div></div>
  <div class="kpi-card"><div class="kpi-label">Avg Duration</div><div class="kpi-value" id="kpiDur">-</div><div class="kpi-sub" id="kpiHits"></div></div>
</section>

<section class="grid-2">
  <div class="panel">
    <h2>Top 10 Artists by Weighted Streaming Reach</h2>
    <p class="desc">Filtered dynamically by Genre, Decade, and Active Popularity toggle.</p>
    <div id="topArtistsChart"></div>
  </div>
  <div class="panel">
    <h2>Genre Popularity & Audio Fingerprint</h2>
    <p class="desc">Average popularity, danceability, energy, and valence by primary genre.</p>
    <div style="overflow-x:auto;">
      <table>
        <thead>
          <tr><th>Genre</th><th class="num">Tracks</th><th class="num">Avg Pop</th><th class="num">Dance</th><th class="num">Energy</th><th class="num">Valence</th><th class="num">Dur (m)</th></tr>
        </thead>
        <tbody id="genreTableBody"></tbody>
      </table>
    </div>
  </div>
</section>

<section class="grid-2">
  <div class="panel">
    <h2>Yearly Audio Evolution (1980–2020)</h2>
    <p class="desc">Loudness War (dB) &amp; track duration shortening alongside danceability &amp; energy.</p>
    <canvas id="yearlyCanvas" width="640" height="270"></canvas>
  </div>
  <div class="panel">
    <h2>Audio Feature Correlation with Popularity (Pearson r)</h2>
    <p class="desc">Comparing all unique tracks vs. active non-zero popularity tracks.</p>
    <div id="corrChart"></div>
  </div>
</section>

<section class="grid-2">
  <div class="panel">
    <h2>Personal Kaggle Taste Profile (195 Tracks) vs. Global Catalog</h2>
    <p class="desc">Compares your uploaded Kaggle dataset (Liked=100 vs. Disliked=95) against the 28,356-track Spotify benchmark.</p>
    <table>
      <thead>
        <tr><th>Audio Feature</th><th class="num">User Liked (1)</th><th class="num">User Disliked (0)</th><th class="num">Global Spotify</th><th class="num">r with Liked</th></tr>
      </thead>
      <tbody id="likedTableBody"></tbody>
    </table>
  </div>
  <div class="panel">
    <h2>Data Quality &amp; Reconciliation Audit</h2>
    <p class="desc">Automated verification of Project 23 edge cases (duplicates, dates, outliers).</p>
    <table>
      <thead><tr><th>Audit Check</th><th class="num">Count</th><th>Resolution Rule</th></tr></thead>
      <tbody id="qualityTableBody"></tbody>
    </table>
  </div>
</section>

<script>
const DATA = {json.dumps(payload)};

const genreSelect = document.getElementById('genreSelect');
const decadeSelect = document.getElementById('decadeSelect');
const tierSelect = document.getElementById('tierSelect');
const zeroSelect = document.getElementById('zeroSelect');

const genres = [...new Set(DATA.cube.map(r => r.playlist_genre))].sort();
genres.forEach(g => genreSelect.add(new Option(g.toUpperCase(), g)));

const decades = [...new Set(DATA.cube.map(r => r.release_decade).filter(d => d > 0))].sort((a,b) => a-b);
decades.forEach(d => decadeSelect.add(new Option(d + 's', String(d))));

const tierOrder = ['Mega-Hit (90-100)', 'High (70-89)', 'Mid (40-69)', 'Low (1-39)', 'Zero (0)'];
tierOrder.forEach(t => tierSelect.add(new Option(t, t)));

function fmtNum(n) {{ return Math.round(n).toLocaleString(); }}

function renderDashboard() {{
  const gVal = genreSelect.value;
  const dVal = decadeSelect.value;
  const tVal = tierSelect.value;
  const zVal = zeroSelect.value;

  document.getElementById('scopeLabel').textContent =
    `Scope: ${{gVal === 'ALL' ? 'All Genres' : gVal.toUpperCase()}} | ${{dVal === 'ALL' ? 'All Decades' : dVal + 's'}} | ${{tVal === 'ALL' ? 'All Tiers' : tVal}}`;

  const rows = DATA.cube.filter(r =>
    (gVal === 'ALL' || r.playlist_genre === gVal) &&
    (dVal === 'ALL' || String(r.release_decade) === dVal) &&
    (tVal === 'ALL' || r.popularity_tier === tVal) &&
    (zVal === 'ALL' || !r.is_zero_popularity)
  );

  let tracks = 0, entries = 0, sumPop = 0, sumReach = 0, sumDance = 0, sumEnergy = 0, sumLoud = 0, sumDur = 0, hits = 0;
  for (const r of rows) {{
    tracks += r.unique_tracks;
    entries += r.playlist_appearances;
    sumPop += r.sum_popularity;
    sumReach += r.sum_reach;
    sumDance += r.sum_danceability;
    sumEnergy += r.sum_energy;
    sumLoud += r.sum_loudness;
    sumDur += r.sum_duration_min;
    hits += r.mega_hits;
  }}

  document.getElementById('kpiTracks').textContent = fmtNum(tracks);
  document.getElementById('kpiTracksSub').textContent = `${{((tracks / DATA.quality.uniqueTracks) * 100).toFixed(1)}}% of unique catalog`;
  document.getElementById('kpiEntries').textContent = fmtNum(entries);
  document.getElementById('kpiPop').textContent = tracks ? (sumPop / tracks).toFixed(2) : '0.00';
  document.getElementById('kpiReach').textContent = fmtNum(sumReach);
  document.getElementById('kpiAudio').textContent = tracks ? `${{(sumDance / tracks).toFixed(2)}} / ${{(sumEnergy / tracks).toFixed(2)}}` : '-';
  document.getElementById('kpiLoudness').textContent = tracks ? `Avg Loudness: ${{(sumLoud / tracks).toFixed(2)}} dB` : '';
  document.getElementById('kpiDur').textContent = tracks ? `${{(sumDur / tracks).toFixed(2)}} min` : '-';
  document.getElementById('kpiHits').textContent = `Mega-Hits (>=90): ${{fmtNum(hits)}}`;

  // Top 10 Artists (filtered by genre, decade, active)
  const aMap = new Map();
  for (const r of DATA.artistCube) {{
    if ((gVal === 'ALL' || r.playlist_genre === gVal) &&
        (dVal === 'ALL' || String(r.release_decade) === dVal) &&
        (zVal === 'ALL' || !r.is_zero_popularity)) {{
      const cur = aMap.get(r.track_artist) || {{ artist: r.track_artist, reach: 0, tracks: 0, apps: 0, pop: 0 }};
      cur.reach += r.weighted_reach_score;
      cur.tracks += r.unique_tracks;
      cur.apps += r.playlist_appearances;
      cur.pop += r.sum_popularity;
      aMap.set(r.track_artist, cur);
    }}
  }}
  const topArtists = [...aMap.values()].sort((a,b) => b.reach - a.reach).slice(0, 10);
  const maxReach = topArtists.length ? topArtists[0].reach : 1;
  document.getElementById('topArtistsChart').innerHTML = topArtists.map((a, idx) => `
    <div class="bar-row">
      <div class="bar-name" title="${{a.artist}}">${{idx+1}}. ${{a.artist}}</div>
      <div class="bar-track"><div class="bar-fill" style="width:${{(a.reach/maxReach*100).toFixed(1)}}%;background:var(--accent)"></div></div>
      <div class="bar-val">${{fmtNum(a.reach)}} (${{a.tracks}}t)</div>
    </div>
  `).join('') || '<p class="desc">No artist records match current filter.</p>';

  // Genre Table
  const gMap = new Map();
  for (const r of rows) {{
    const cur = gMap.get(r.playlist_genre) || {{ genre: r.playlist_genre, tracks: 0, pop: 0, dance: 0, energy: 0, val: 0, dur: 0 }};
    cur.tracks += r.unique_tracks;
    cur.pop += r.sum_popularity;
    cur.dance += r.sum_danceability;
    cur.energy += r.sum_energy;
    cur.val += r.sum_valence;
    cur.dur += r.sum_duration_min;
    gMap.set(r.playlist_genre, cur);
  }}
  const gList = [...gMap.values()].sort((a,b) => (b.pop/b.tracks) - (a.pop/a.tracks));
  document.getElementById('genreTableBody').innerHTML = gList.map(g => `
    <tr>
      <td><strong>${{g.genre.toUpperCase()}}</strong></td>
      <td class="num">${{fmtNum(g.tracks)}}</td>
      <td class="num">${{(g.pop/g.tracks).toFixed(2)}}</td>
      <td class="num">${{(g.dance/g.tracks).toFixed(3)}}</td>
      <td class="num">${{(g.energy/g.tracks).toFixed(3)}}</td>
      <td class="num">${{(g.val/g.tracks).toFixed(3)}}</td>
      <td class="num">${{(g.dur/g.tracks).toFixed(2)}}</td>
    </tr>
  `).join('');

  // Yearly Canvas Chart
  drawYearlyChart(gVal, zVal);
}}

function drawYearlyChart(gVal, zVal) {{
  const canvas = document.getElementById('yearlyCanvas');
  const ctx = canvas.getContext('2d');
  const W = canvas.width, H = canvas.height;
  ctx.clearRect(0, 0, W, H);

  const yMap = new Map();
  for (const r of DATA.yearlyCube) {{
    if ((gVal === 'ALL' || r.playlist_genre === gVal) &&
        (zVal === 'ALL' || !r.is_zero_popularity)) {{
      const cur = yMap.get(r.release_year) || {{ year: r.release_year, n: 0, dance: 0, energy: 0, dur: 0 }};
      cur.n += r.unique_tracks;
      cur.dance += r.sum_danceability;
      cur.energy += r.sum_energy;
      cur.dur += r.sum_duration_min;
      yMap.set(r.release_year, cur);
    }}
  }}
  const pts = [...yMap.values()].sort((a,b) => a.year - b.year);
  if (pts.length < 2) return;

  const padL = 44, padR = 44, padT = 26, padB = 34;
  const plotW = W - padL - padR, plotH = H - padT - padB;

  ctx.strokeStyle = '#273340';
  ctx.lineWidth = 1;
  for (let i = 0; i <= 4; i++) {{
    const y = padT + (plotH * i / 4);
    ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(W - padR, y); ctx.stroke();
    ctx.fillStyle = '#93a3b5'; ctx.font = '11px sans-serif';
    ctx.fillText((1 - i * 0.25).toFixed(2), 6, y + 4);
  }}

  const xFor = (yr) => padL + ((yr - 1980) / (2020 - 1980)) * plotW;
  const drawSeries = (color, valFn) => {{
    ctx.strokeStyle = color; ctx.lineWidth = 2.2; ctx.beginPath();
    pts.forEach((p, i) => {{
      const x = xFor(p.year);
      const y = padT + (1 - valFn(p)) * plotH;
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }});
    ctx.stroke();
  }};

  drawSeries('#1db954', p => p.dance / p.n);
  drawSeries('#38bdf8', p => p.energy / p.n);
  drawSeries('#f59e0b', p => Math.min(1, (p.dur / p.n) / 6.0)); // scaled out of 6 min

  // X ticks
  ctx.fillStyle = '#93a3b5'; ctx.font = '11px sans-serif';
  [1980, 1990, 2000, 2010, 2020].forEach(yr => {{
    ctx.fillText(String(yr), xFor(yr) - 14, H - 10);
  }});
  // Legend
  const items = [['Danceability', '#1db954'], ['Energy', '#38bdf8'], ['Duration (/6m)', '#f59e0b']];
  let lx = padL;
  items.forEach(([lbl, col]) => {{
    ctx.fillStyle = col; ctx.fillRect(lx, 8, 12, 8);
    ctx.fillStyle = '#eef3f8'; ctx.fillText(lbl, lx + 16, 16);
    lx += 110;
  }});
}}

// Static Panels: Correlations, Liked Comparison, Data Quality
(function initStatic() {{
  const entries = Object.entries(DATA.correlations).sort((a,b) => Math.abs(b[1]) - Math.abs(a[1]));
  const maxAbs = Math.max(...entries.map(e => Math.abs(e[1])), 0.15);
  document.getElementById('corrChart').innerHTML = entries.map(([feat, val]) => {{
    const nz = DATA.correlationsNonZero[feat];
    const color = val >= 0 ? 'var(--accent)' : '#f87171';
    return `
      <div class="bar-row">
        <div class="bar-name">${{feat}}</div>
        <div class="bar-track"><div class="bar-fill" style="width:${{(Math.abs(val)/maxAbs*100).toFixed(1)}}%;background:${{color}}"></div></div>
        <div class="bar-val">${{val >= 0 ? '+' : ''}}${{val.toFixed(4)}} (nz: ${{nz >= 0 ? '+' : ''}}${{nz.toFixed(3)}})</div>
      </div>
    `;
  }}).join('');

  const lc = DATA.likedComparison;
  if (lc && lc.liked_means) {{
    const feats = ['danceability', 'energy', 'speechiness', 'acousticness', 'instrumentalness', 'valence', 'duration_min'];
    document.getElementById('likedTableBody').innerHTML = feats.map(f => {{
      const r = lc.feature_correlation_with_liked[f];
      const cls = r >= 0 ? 'pill-pos' : 'pill-neg';
      return `
        <tr>
          <td>${{f}}</td>
          <td class="num">${{lc.liked_means[f].toFixed(3)}}</td>
          <td class="num">${{lc.disliked_means[f].toFixed(3)}}</td>
          <td class="num">${{lc.global_spotify_means[f].toFixed(3)}}</td>
          <td class="num"><span class="pill ${{cls}}">${{r >= 0 ? '+' : ''}}${{r.toFixed(3)}}</span></td>
        </tr>
      `;
    }}).join('');
  }}

  const q = DATA.quality;
  const qRows = [
    ['Raw Rows Ingested', fmtNum(q.rawRows), 'Preserved in fact_playlist_entry'],
    ['Duplicate track_id Occurrences', fmtNum(q.duplicateOccurrences), 'Deduplicated to 28,356 unique tracks + playlist_appearances'],
    ['Multi-Genre Tracks', fmtNum(q.multiGenreTracks), 'Bridge table preserves all genre memberships'],
    ['Year/Month-Only Release Dates', fmtNum((q.datePrecisionUnique.YEAR || 0) + (q.datePrecisionUnique.MONTH || 0)), 'Normalized to Jan 1 / 1st of month with is_date_imputed flag'],
    ['Missing Track/Artist Metadata', fmtNum(q.missingMetadataTracks), 'Imputed Unknown Track/Artist & flagged'],
    ['Zero-Popularity Tracks', fmtNum(q.zeroPopularityTracks), 'Flagged via is_zero_popularity slicer'],
  ];
  document.getElementById('qualityTableBody').innerHTML = qRows.map(r => `
    <tr><td>${{r[0]}}</td><td class="num">${{r[1]}}</td><td>${{r[2]}}</td></tr>
  `).join('');
}})();

[genreSelect, decadeSelect, tierSelect, zeroSelect].forEach(el => el.addEventListener('change', renderDashboard));
document.getElementById('resetBtn').addEventListener('click', () => {{
  genreSelect.value = 'ALL';
  decadeSelect.value = 'ALL';
  tierSelect.value = 'ALL';
  zeroSelect.value = 'ALL';
  renderDashboard();
}});

renderDashboard();
</script>
</body>
</html>
"""
    output_html.parent.mkdir(parents=True, exist_ok=True)
    output_html.write_text(html, encoding="utf-8")
    print(f"Interactive dashboard written to {output_html}")


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    build_dashboard_html(
        project_root / "data" / "processed",
        project_root / "dashboard" / "index.html",
    )


if __name__ == "__main__":
    main()
