# 🏏 IPL Data Analysis

End-to-end analysis of 17 seasons of the Indian Premier League (2008-2024): data cleaning in Python, statistical testing, SQL analysis, an interactive Streamlit dashboard, and an LLM-powered "ask your data" feature.

**🔗 Live app: https://ipl-data-analysiss.streamlit.app/**

![Overview](docs/images/overview.png)

## What this project covers

| Stage | What I did |
|---|---|
| Cleaning | 1,095 matches and 260,920 deliveries. Standardised team names (franchise renames), merged 58 venue spellings into 36 grounds, and derived the season from the match date |
| Analysis | Hypothesis tests (binomial) with a multiple-comparison correction for venue effects |
| SQL | 8 queries using joins, CTEs, `RANK()` and `LAG()`, cross-checked against Pandas |
| Dashboard | Streamlit app with filters, team and player views, head-to-head and phase analysis |
| AI | Natural-language questions converted to read-only SQL by an LLM |

## Key findings

1. **Winning the toss gives no measurable advantage.** The toss winner won 50.8% of 1,090 completed matches (p = 0.61).
2. **Chasing teams won 54.1% of matches** (p = 0.007). This may partly reflect conditions captains respond to, so it isn't proof that chasing causes wins.
3. **Captains now field first far more often** (about 55% in 2020, then 73-80% in 2021-2024), while the chasing advantage stayed stable (55.1% in 2008-2016 vs 53.1% in 2017-2024).
4. **Venue differences are mostly noise.** Chasing win rates range from about 42% (Chennai) to 65% (Jaipur), but no venue differs significantly from the overall rate after correcting for multiple comparisons.
5. **Powerplay scoring grew most:** 6.87 to 8.33 runs per over between 2011-2013 and 2022-2024, versus 7.17 to 8.15 in the middle overs and 9.06 to 9.97 in the death overs.
6. **Run rates jumped in 2023-2024.** The Impact Player rule arrived in 2023, but this analysis can't separate it from other changes.
7. **Players:** Virat Kohli leads all run-scorers (8,014) and holds the best single season (973 in 2016). Yuzvendra Chahal leads wicket-takers (205). Among batters with 1,500+ balls, AB de Villiers has the highest strike rate (151.9) and KL Rahul the best average (44.7).

![Phases](docs/images/phases.png)

## The AI feature

The **Ask AI** page lets you type questions like "Who hit the most sixes in 2016?". An LLM writes a SQLite query against season-level summary tables, and the app runs it and explains the result.

![Ask AI](docs/images/ask-ai.png)

Guardrails:

- Only a single `SELECT` / `WITH` statement is accepted; write keywords are blocked
- The database connection is set to `query_only`
- Row limit on every query, a question cap per session, and a rule to refuse unanswerable questions
- The API key lives in Streamlit secrets and is never committed
- Automatic retries and model fallback when the free-tier API is busy

**Limitation:** the AI queries only season-level tables, so ball-by-ball questions (for example batter vs bowler) aren't supported. The free-tier API may occasionally be rate-limited.

## Tech stack

Python, Pandas, NumPy, SciPy, SQLite, Plotly, Streamlit, Google Gemini API, Git/GitHub

## Repository structure

```
├── app/                  Streamlit app (app.py, ai_sql.py) and small summary CSVs
├── notebooks/
│   ├── 01_data_cleaning.ipynb
│   ├── 02_eda.ipynb
│   ├── 03_sql_analysis.ipynb
│   └── 04_app_data_prep.ipynb
├── sql/                  queries.sql
├── docs/images/          screenshots
└── requirements.txt
```

## Run it locally

```bash
git clone https://github.com/yashgangate-1035/ipl-data-analysis.git
cd ipl-data-analysis
pip install -r requirements.txt
streamlit run app/app.py
```

For the AI page, create `.streamlit/secrets.toml` with `GEMINI_API_KEY = "your-key"`.

To rebuild the cleaned data, download the dataset below, put `matches.csv` and `deliveries.csv` in `data/`, and run the notebooks in order.

## Data and limitations

- Source: Kaggle, *IPL Complete Dataset (2008-2024)* by Prateek Bhardwaj. It covers seasons through 2024.
- Deccan Chargers and Sunrisers Hyderabad are treated as separate franchises.
- Run rates count every delivery (including wides and no-balls), so they approximate the official figures.
- Per-venue samples are small (20-85 matches), so venue comparisons are descriptive.

## Author

**Yash Gangate** · TODO: linkedin.com/in/yash-gangate1035 · TODO: yashgangate@gmail.com