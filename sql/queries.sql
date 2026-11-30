-- IPL Data Analysis: SQL queries
-- Database: SQLite, built from matches_clean.csv and deliveries_clean.csv
-- Tables: matches, deliveries (see notebooks/03_sql_analysis.ipynb)

-- 1. Top run-scorers with strike rate (wides excluded from balls faced)
SELECT batter,
       SUM(batsman_runs) AS runs,
       COUNT(*) AS balls,
       ROUND(SUM(batsman_runs) * 100.0 / COUNT(*), 1) AS strike_rate
FROM deliveries
WHERE extras_type IS NULL OR extras_type != 'wides'
GROUP BY batter
ORDER BY runs DESC
LIMIT 10;

-- 2. Top wicket-takers (excludes dismissals not credited to the bowler)
SELECT bowler, COUNT(*) AS wickets
FROM deliveries
WHERE is_wicket = 1
  AND dismissal_kind NOT IN ('run out', 'retired hurt', 'retired out', 'obstructing the field')
GROUP BY bowler
ORDER BY wickets DESC
LIMIT 10;

-- 3. Run rate by phase: 2011-2013 vs 2022-2024
SELECT CASE WHEN season <= 2013 THEN '2011-2013' ELSE '2022-2024' END AS period,
       CASE WHEN "over" <= 5 THEN 'Powerplay'
            WHEN "over" <= 14 THEN 'Middle'
            ELSE 'Death' END AS phase,
       ROUND(SUM(total_runs) * 6.0 / COUNT(*), 2) AS runs_per_over
FROM deliveries
WHERE season BETWEEN 2011 AND 2013 OR season >= 2022
GROUP BY period, phase
ORDER BY phase, period;

-- 4. Orange Cap winner per season (CTE + RANK window function)
WITH season_runs AS (
    SELECT season, batter, SUM(batsman_runs) AS runs
    FROM deliveries
    GROUP BY season, batter
),
ranked AS (
    SELECT season, batter, runs,
           RANK() OVER (PARTITION BY season ORDER BY runs DESC) AS rnk
    FROM season_runs
)
SELECT season, batter, runs
FROM ranked
WHERE rnk = 1
ORDER BY season;

-- 5. JOIN: Kohli's runs per match in wins vs losses
SELECT CASE WHEN m.winner = d.batting_team THEN 'Won' ELSE 'Lost' END AS outcome,
       COUNT(DISTINCT d.match_id) AS matches,
       SUM(d.batsman_runs) AS runs,
       ROUND(SUM(d.batsman_runs) * 1.0 / COUNT(DISTINCT d.match_id), 1) AS runs_per_match
FROM deliveries d
JOIN matches m ON d.match_id = m.id
WHERE d.batter = 'V Kohli' AND m.winner != 'No Result'
GROUP BY outcome;

-- 6. Team(s) with most league-stage wins each season (RANK keeps ties)
WITH wins AS (
    SELECT season, winner AS team, COUNT(*) AS wins
    FROM matches
    WHERE match_type = 'League' AND winner != 'No Result'
    GROUP BY season, winner
)
SELECT season, team, wins
FROM (SELECT *, RANK() OVER (PARTITION BY season ORDER BY wins DESC) AS rnk FROM wins)
WHERE rnk = 1
ORDER BY season;

-- 7. Kohli's season-over-season change in runs (LAG)
WITH s AS (
    SELECT season, SUM(batsman_runs) AS runs
    FROM deliveries
    WHERE batter = 'V Kohli'
    GROUP BY season
)
SELECT season, runs,
       LAG(runs) OVER (ORDER BY season) AS prev_season_runs,
       runs - LAG(runs) OVER (ORDER BY season) AS change
FROM s
ORDER BY season;

-- 8. Best death-over bowlers by economy (overs 16-20, 600+ legal balls)
SELECT bowler,
       COUNT(CASE WHEN extras_type IS NULL OR extras_type NOT IN ('wides', 'noballs')
                  THEN 1 END) AS legal_balls,
       SUM(CASE WHEN extras_type IN ('byes', 'legbyes') THEN 0 ELSE total_runs END) AS runs_conceded,
       ROUND(SUM(CASE WHEN extras_type IN ('byes', 'legbyes') THEN 0 ELSE total_runs END) * 6.0
             / COUNT(CASE WHEN extras_type IS NULL OR extras_type NOT IN ('wides', 'noballs')
                          THEN 1 END), 2) AS economy
FROM deliveries
WHERE "over" >= 15
GROUP BY bowler
HAVING legal_balls >= 600
ORDER BY economy
LIMIT 10;