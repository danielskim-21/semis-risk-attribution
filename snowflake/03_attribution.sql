-- 3) The project's main result in Snowflake SQL.  Expected (FSELX, strict level 2):
--    exposure 0.0% -> 31.1%, disclosure effect +27.0pp, weight effect +4.1pp  (same as README / src/attribution.py)
USE WAREHOUSE SEMIS_WH;
USE SCHEMA SEMIS_RISK.CORE;

-- 3a. Flag each company-year as exposed (1) or not (0).
--     Change MIN_LEVEL to 1 for the broad definition; BORDERLINE_AS to 1 to count borderline cases as exposed.
CREATE OR REPLACE VIEW EXPOSURE_FLAGS AS
WITH params AS (SELECT 2 AS min_level, 0 AS borderline_as)
SELECT l.ticker, l.period,
       CASE WHEN l.label = 'O' AND l.level >= p.min_level THEN 1
            WHEN l.label = 'borderline' AND p.min_level <= 1 THEN p.borderline_as
            ELSE 0 END AS exposed
FROM LABELS l CROSS JOIN params p
WHERE l.source = 'reference';

-- 3b. Per-company weights and flags at both dates, with both attribution orderings and their average.
CREATE OR REPLACE VIEW CONTRIBUTIONS AS
WITH w AS (
  SELECT fund, ticker,
         SUM(CASE WHEN period = 't1' THEN weight_pct ELSE 0 END) AS w1,
         SUM(CASE WHEN period = 't2' THEN weight_pct ELSE 0 END) AS w2
  FROM HOLDINGS WHERE ticker IS NOT NULL GROUP BY fund, ticker),
s AS (
  SELECT ticker,
         MAX(CASE WHEN period = 't1' THEN exposed END) AS s1,
         MAX(CASE WHEN period = 't2' THEN exposed END) AS s2
  FROM EXPOSURE_FLAGS GROUP BY ticker),
f AS (SELECT DISTINCT fund FROM HOLDINGS)
SELECT f.fund, s.ticker,
       COALESCE(w.w1, 0) AS w1, COALESCE(w.w2, 0) AS w2, s.s1, s.s2,
       ((COALESCE(w.w2,0) - COALESCE(w.w1,0)) * s.s1 + (COALESCE(w.w2,0) - COALESCE(w.w1,0)) * s.s2) / 2 AS weight_effect,
       (COALESCE(w.w2,0) * (s.s2 - s.s1) + COALESCE(w.w1,0) * (s.s2 - s.s1)) / 2                       AS disclosure_effect
FROM f CROSS JOIN s
LEFT JOIN w ON w.fund = f.fund AND w.ticker = s.ticker;

-- 3c. Fund-level answer.
SELECT fund,
       ROUND(SUM(w1 * s1), 1)               AS exposure_2022_pct,
       ROUND(SUM(w2 * s2), 1)               AS exposure_2023_pct,
       ROUND(SUM(w2 * s2) - SUM(w1 * s1), 1) AS change_pp,
       ROUND(SUM(disclosure_effect), 1)     AS disclosure_effect_pp,
       ROUND(SUM(weight_effect), 1)         AS weight_effect_pp,
       ROUND(SUM(w1), 0)                    AS labeled_weight_2022_pct
FROM CONTRIBUTIONS GROUP BY fund ORDER BY fund DESC;

-- 3d. Which companies drove it (FSELX).
SELECT ticker, ROUND(w1, 1) AS w1, ROUND(w2, 1) AS w2, s1, s2,
       ROUND(disclosure_effect, 2) AS disclosure_pp, ROUND(weight_effect, 2) AS weight_pp
FROM CONTRIBUTIONS
WHERE fund = 'Select Semiconductors Portfolio' AND ABS(disclosure_effect) + ABS(weight_effect) > 0.01
ORDER BY disclosure_effect + weight_effect DESC;
