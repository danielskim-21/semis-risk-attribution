-- 1) Warehouse, database, tables.  Run once in a Snowsight SQL worksheet (role ACCOUNTADMIN on a trial is fine).
CREATE WAREHOUSE IF NOT EXISTS SEMIS_WH
  WAREHOUSE_SIZE = 'XSMALL' AUTO_SUSPEND = 60 AUTO_RESUME = TRUE INITIALLY_SUSPENDED = TRUE;  -- smallest size, stops after 60 s idle
CREATE DATABASE IF NOT EXISTS SEMIS_RISK;
CREATE SCHEMA IF NOT EXISTS SEMIS_RISK.CORE;
USE WAREHOUSE SEMIS_WH;
USE SCHEMA SEMIS_RISK.CORE;

CREATE OR REPLACE TABLE HOLDINGS (
  FUND        VARCHAR,          -- 'Select Semiconductors Portfolio' (FSELX) or 'iShares Semiconductor ETF' (SOXX)
  PERIOD      VARCHAR,          -- t1 = Aug/Sep 2022, t2 = Aug/Sep 2023
  AS_OF       DATE,             -- N-PORT report date
  NAME        VARCHAR,
  CUSIP       VARCHAR,
  TICKER      VARCHAR,          -- NULL for holdings outside the 27 labeled companies
  VALUE_USD   FLOAT,
  WEIGHT_PCT  FLOAT             -- % of fund net assets
);

CREATE OR REPLACE TABLE LABELS (
  TICKER  VARCHAR,
  PERIOD  VARCHAR,
  LABEL   VARCHAR,              -- O specific / X generic / borderline
  LEVEL   INTEGER,              -- 0 generic, 1 specific qualitative, 2 quantified or products named
  SOURCE  VARCHAR,
  NOTE    VARCHAR
);

CREATE OR REPLACE TABLE FILINGS (
  TICKER VARCHAR, PERIOD VARCHAR, AS_OF DATE, FILED DATE, FISCAL_PERIOD DATE, URL VARCHAR
);

-- File format used by 02_load.sql (header row, quoted text fields)
CREATE OR REPLACE FILE FORMAT CSV_HEADER
  TYPE = CSV SKIP_HEADER = 1 FIELD_OPTIONALLY_ENCLOSED_BY = '"' EMPTY_FIELD_AS_NULL = TRUE;
CREATE OR REPLACE STAGE RAW_STAGE FILE_FORMAT = CSV_HEADER;
