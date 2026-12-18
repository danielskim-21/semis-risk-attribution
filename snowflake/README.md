# Snowflake SQL port

These scripts reproduce the SQLite attribution in Snowflake SQL. The attribution query was checked locally in DuckDB against the bundled data. The warehouse setup and load scripts require a Snowflake account.

1. Run `01_setup.sql` in a Snowflake worksheet.
2. Upload the three CSVs in `data/` to `SEMIS_RISK.CORE.RAW_STAGE`.
3. Run `02_load.sql`. Expected rows are 167 holdings, 56 labels, and 56 filings.
4. Run `03_attribution.sql`. FSELX should show 0.0% to 31.1%, split into +27.0 pp from disclosure labels and +4.1 pp from weights. SOXX should show 4.1% to 19.8%.

`04_more_queries.sql` contains optional holdings, label-transition, and data checks.
