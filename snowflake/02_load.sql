-- 2) Load the three CSVs (snowflake/data/*.csv).
-- Upload them first: Snowsight > Data > Databases > SEMIS_RISK > CORE > Stages > RAW_STAGE > "+ Files"
-- (or with SnowSQL:  PUT file://snowflake/data/*.csv @RAW_STAGE;)
USE WAREHOUSE SEMIS_WH;
USE SCHEMA SEMIS_RISK.CORE;

LIST @RAW_STAGE;                                   -- should show holdings.csv, labels.csv, filings.csv

COPY INTO HOLDINGS FROM @RAW_STAGE/holdings.csv ON_ERROR = 'ABORT_STATEMENT';
COPY INTO LABELS   FROM @RAW_STAGE/labels.csv   ON_ERROR = 'ABORT_STATEMENT';
COPY INTO FILINGS  FROM @RAW_STAGE/filings.csv  ON_ERROR = 'ABORT_STATEMENT';

-- Row counts: expect 167, 56, 56
SELECT 'holdings' t, COUNT(*) n FROM HOLDINGS UNION ALL
SELECT 'labels', COUNT(*) FROM LABELS UNION ALL
SELECT 'filings', COUNT(*) FROM FILINGS;
