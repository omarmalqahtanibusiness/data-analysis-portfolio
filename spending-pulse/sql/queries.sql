-- Saudi Spending Pulse: SQL used for the analysis (SQLite).
-- Table pos_weekly(week_start, level, name, parent, transactions_k, value_k_sar, source)
-- value_k_sar and transactions_k are in thousands, as published by SAMA.

-- Q1. Sector growth: average weekly value, first 4 weeks vs last 4 weeks
WITH p AS (
  SELECT name,
         AVG(CASE WHEN week_start <= '2026-09-13' THEN value_k_sar END) AS avg_first4,
         AVG(CASE WHEN week_start >= '2026-11-08' THEN value_k_sar END) AS avg_last4
  FROM pos_weekly WHERE level = 'sector' GROUP BY name)
SELECT name, ROUND(avg_first4/1000.0,1) AS first4_m_sar, ROUND(avg_last4/1000.0,1) AS last4_m_sar,
       ROUND(100.0*(avg_last4-avg_first4)/avg_first4,1) AS growth_pct
FROM p ORDER BY growth_pct DESC;

-- Q2. Average ticket (SAR per transaction) by sector, first 4 vs last 4 weeks
SELECT name,
  ROUND(SUM(CASE WHEN week_start <= '2026-09-13' THEN value_k_sar END)*1.0/
        SUM(CASE WHEN week_start <= '2026-09-13' THEN transactions_k END),1) AS ticket_first4,
  ROUND(SUM(CASE WHEN week_start >= '2026-11-08' THEN value_k_sar END)*1.0/
        SUM(CASE WHEN week_start >= '2026-11-08' THEN transactions_k END),1) AS ticket_last4
FROM pos_weekly WHERE level = 'sector' GROUP BY name ORDER BY ticket_last4 DESC;

-- Q3. Payday effect: payday weeks vs ordinary weeks (National Day week excluded)
SELECT CASE WHEN week_start IN ('2026-08-23','2026-09-27','2026-10-25','2026-11-22') THEN 'payday week' ELSE 'other week' END AS week_type,
       COUNT(*) AS weeks, ROUND(AVG(value_k_sar)/1000.0,1) AS avg_value_m_sar
FROM pos_weekly WHERE level = 'total' AND week_start <> '2026-09-20'
GROUP BY week_type;

-- Q4. National Day week (20-26 Sep) vs the average of the two weeks before
SELECT name,
  ROUND(100.0*SUM(CASE WHEN week_start='2026-09-20' THEN value_k_sar END) /
        AVG(CASE WHEN week_start IN ('2026-09-06','2026-09-13') THEN value_k_sar END) - 100,1) AS change_pct
FROM pos_weekly
WHERE level IN ('sector','sub_activity','total') AND week_start IN ('2026-09-06','2026-09-13','2026-09-20')
GROUP BY name ORDER BY change_pct DESC;

-- Q5. City share of national spending (whole period) and growth
SELECT c.name,
  ROUND(100.0*SUM(c.value_k_sar)/(SELECT SUM(value_k_sar) FROM pos_weekly WHERE level='total'),1) AS share_pct,
  ROUND(100.0*(AVG(CASE WHEN c.week_start >= '2026-11-08' THEN c.value_k_sar END) /
               AVG(CASE WHEN c.week_start <= '2026-09-13' THEN c.value_k_sar END) - 1),1) AS growth_pct
FROM pos_weekly c WHERE c.level='city' GROUP BY c.name ORDER BY share_pct DESC;
