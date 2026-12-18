-- 4) Extra analysis queries (joins, window functions, data checks).
USE WAREHOUSE SEMIS_WH;
USE SCHEMA SEMIS_RISK.CORE;

-- 4a. Top 10 holdings of each fund at each date (window function + QUALIFY, a Snowflake feature).
SELECT fund, period, name, ticker, ROUND(weight_pct, 2) AS weight_pct,
       RANK() OVER (PARTITION BY fund, period ORDER BY weight_pct DESC) AS rnk
FROM HOLDINGS
QUALIFY rnk <= 10
ORDER BY fund, period, rnk;

-- 4b. Biggest weight changes in FSELX between the two dates.
--     Key = ticker, else name (many CUSIPs are 'N/A'); rows with the same key, such as the two
--     Fidelity cash funds, are summed first.
WITH h AS (
  SELECT period, COALESCE(ticker, name) AS holding, SUM(weight_pct) AS w
  FROM HOLDINGS
  WHERE fund = 'Select Semiconductors Portfolio'
  GROUP BY period, COALESCE(ticker, name))
SELECT COALESCE(t2.holding, t1.holding) AS holding,
       ROUND(COALESCE(t1.w, 0), 2) AS w_2022, ROUND(COALESCE(t2.w, 0), 2) AS w_2023,
       ROUND(COALESCE(t2.w, 0) - COALESCE(t1.w, 0), 2) AS change_pp
FROM (SELECT * FROM h WHERE period = 't1') t1
FULL OUTER JOIN (SELECT * FROM h WHERE period = 't2') t2 ON t1.holding = t2.holding
ORDER BY ABS(COALESCE(t2.w, 0) - COALESCE(t1.w, 0)) DESC   -- expression repeated: safest across SQL engines
LIMIT 10;

-- 4c. How label categories moved from 2022 to 2023 (a transition table).
SELECT a.label AS label_2022, b.label AS label_2023, COUNT(*) AS companies
FROM LABELS a JOIN LABELS b ON a.ticker = b.ticker AND a.period = 't1' AND b.period = 't2'
WHERE a.source = 'reference' AND b.source = 'reference'
GROUP BY 1, 2 ORDER BY 3 DESC;

-- 4d. Data checks: no 10-K filed after the holdings date (look-ahead), weights add up to about 100%.
SELECT f.ticker, f.period, f.filed, h.as_of
FROM FILINGS f
JOIN (SELECT period, MIN(as_of) AS as_of FROM HOLDINGS GROUP BY period) h ON h.period = f.period
WHERE f.filed > h.as_of;                                    -- expect no rows

SELECT fund, period, ROUND(SUM(weight_pct), 1) AS total_weight_pct
FROM HOLDINGS GROUP BY fund, period ORDER BY fund, period;  -- slightly above 100: includes cash collateral from securities lending, which is offset by a liability
