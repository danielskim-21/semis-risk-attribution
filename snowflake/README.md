# Snowflake version

The same attribution, run as SQL in Snowflake. Results should match the main README exactly
(FSELX strict definition: 0.0% → 31.1%, disclosure +27.0pp, weight +4.1pp).

| File | What it does |
|---|---|
| `data/*.csv` | holdings (167 rows), labels (56), filings (56), exported by `python -m src.export_csv` |
| `01_setup.sql` | extra-small warehouse that suspends after 60 s, database, tables, CSV file format, stage |
| `02_load.sql` | `COPY INTO` from the stage, row-count check |
| `03_attribution.sql` | exposure flags → per-company contributions (views) → fund-level answer |
| `04_more_queries.sql` | top holdings with `QUALIFY`, weight changes with `FULL OUTER JOIN`, label transitions, data checks |

The SQL logic was checked against the Python results with DuckDB before publishing.

## Steps (about 20 minutes)

1. Sign up for a free trial at signup.snowflake.com (no card needed for the trial; it includes credits).
   Edition: Standard. Cloud: AWS. Region: US West (Oregon).
2. In Snowsight open **Projects → Worksheets → + SQL Worksheet**. Paste `01_setup.sql`, select all, **Run** (⌘ + Shift + Enter runs everything).
3. Upload the CSVs: **Data → Databases → SEMIS_RISK → CORE → Stages → RAW_STAGE → + Files**, choose the three files in `snowflake/data/`.
4. Run `02_load.sql`. The last query should show 167 / 56 / 56.
5. Run `03_attribution.sql`. The fund-level query should show FSELX 0.0 → 31.1 and SOXX 4.1 → 19.8.
6. Optional: run `04_more_queries.sql`.

Cost: the XSMALL warehouse uses about 1 credit per running hour and stops after 60 seconds idle;
this whole exercise uses a small fraction of the trial credits. Menu names in Snowsight may differ slightly by version.
