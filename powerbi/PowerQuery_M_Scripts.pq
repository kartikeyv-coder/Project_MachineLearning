// =============================================================================
// Project 23: Music Streaming Trends Analysis
// File: PowerQuery_M_Scripts.pq
// Description: Power Query (M) scripts to load Star Schema CSVs into Power BI
// Note: Update pProjectFolder parameter to your local path before Refresh.
// =============================================================================

// -----------------------------------------------------------------------------
// Parameter: pProjectFolder
// -----------------------------------------------------------------------------
"C:\Users\karti\OneDrive\Desktop\HCL Project\data\processed\star_schema" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]

// -----------------------------------------------------------------------------
// Query: dim_artist
// -----------------------------------------------------------------------------
let
    Source = Csv.Document(File.Contents(pProjectFolder & "\dim_artist.csv"), [Delimiter=",", Columns=3, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedTable = Table.TransformColumnTypes(PromotedHeaders, {
        {"artist_id", Int64.Type},
        {"artist_name", type text},
        {"is_unknown_artist", type logical}
    })
in
    TypedTable

// -----------------------------------------------------------------------------
// Query: dim_album
// -----------------------------------------------------------------------------
let
    Source = Csv.Document(File.Contents(pProjectFolder & "\dim_album.csv"), [Delimiter=",", Columns=9, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedTable = Table.TransformColumnTypes(PromotedHeaders, {
        {"album_id", type text},
        {"album_name", type text},
        {"release_date_raw", type text},
        {"release_date_iso", type date},
        {"release_year", Int64.Type},
        {"release_month", Int64.Type},
        {"release_decade", Int64.Type},
        {"date_precision", type text},
        {"is_date_imputed", type logical}
    })
in
    TypedTable

// -----------------------------------------------------------------------------
// Query: dim_genre
// -----------------------------------------------------------------------------
let
    Source = Csv.Document(File.Contents(pProjectFolder & "\dim_genre.csv"), [Delimiter=",", Columns=3, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedTable = Table.TransformColumnTypes(PromotedHeaders, {
        {"genre_id", Int64.Type},
        {"playlist_genre", type text},
        {"playlist_subgenre", type text}
    })
in
    TypedTable

// -----------------------------------------------------------------------------
// Query: dim_date
// -----------------------------------------------------------------------------
let
    Source = Csv.Document(File.Contents(pProjectFolder & "\dim_date.csv"), [Delimiter=",", Columns=6, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedTable = Table.TransformColumnTypes(PromotedHeaders, {
        {"date_key", Int64.Type},
        {"full_date", type date},
        {"year", Int64.Type},
        {"month", Int64.Type},
        {"decade", Int64.Type},
        {"quarter", Int64.Type}
    })
in
    TypedTable

// -----------------------------------------------------------------------------
// Query: fact_track
// -----------------------------------------------------------------------------
let
    Source = Csv.Document(File.Contents(pProjectFolder & "\fact_track.csv"), [Delimiter=",", Columns=29, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedTable = Table.TransformColumnTypes(PromotedHeaders, {
        {"track_id", type text},
        {"track_name", type text},
        {"artist_id", Int64.Type},
        {"album_id", type text},
        {"date_key", Int64.Type},
        {"primary_genre_id", Int64.Type},
        {"track_popularity", Int64.Type},
        {"popularity_tier", type text},
        {"playlist_appearances", Int64.Type},
        {"distinct_genres", Int64.Type},
        {"weighted_reach_score", Int64.Type},
        {"danceability", type number},
        {"energy", type number},
        {"key", Int64.Type},
        {"loudness", type number},
        {"mode", Int64.Type},
        {"speechiness", type number},
        {"acousticness", type number},
        {"instrumentalness", type number},
        {"liveness", type number},
        {"valence", type number},
        {"tempo", type number},
        {"duration_ms", Int64.Type},
        {"duration_min", type number},
        {"is_zero_popularity", type logical},
        {"is_missing_metadata", type logical},
        {"is_outlier_duration", type logical},
        {"is_outlier_tempo", type logical},
        {"is_outlier_loudness", type logical}
    })
in
    TypedTable

// -----------------------------------------------------------------------------
// Query: fact_playlist_entry
// -----------------------------------------------------------------------------
let
    Source = Csv.Document(File.Contents(pProjectFolder & "\fact_playlist_entry.csv"), [Delimiter=",", Columns=6, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedTable = Table.TransformColumnTypes(PromotedHeaders, {
        {"entry_id", Int64.Type},
        {"track_id", type text},
        {"playlist_id", type text},
        {"playlist_name", type text},
        {"genre_id", Int64.Type},
        {"is_duplicate_track_occurrence", type logical}
    })
in
    TypedTable
