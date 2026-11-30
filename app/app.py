import pandas as pd
import plotly.express as px
import streamlit as st
from pathlib import Path
import ai_sql

px.defaults.template = "plotly_dark"
st.set_page_config(page_title="IPL Analytics", page_icon="🏏", layout="wide")

DATA = Path(__file__).parent / "data"

TEAM_COLORS = {
    "Chennai Super Kings": "#F9CD05", "Mumbai Indians": "#2D7FF9",
    "Kolkata Knight Riders": "#7B4FBF", "Rajasthan Royals": "#EA1A85",
    "Royal Challengers Bengaluru": "#D1171B", "Sunrisers Hyderabad": "#F7A721",
    "Delhi Capitals": "#4C8DF6", "Punjab Kings": "#E8454B",
    "Gujarat Titans": "#8FA3C9", "Lucknow Super Giants": "#00B5B8",
    "Deccan Chargers": "#9A9A9A", "Gujarat Lions": "#E04F16",
    "Rising Pune Supergiant": "#A86FD1", "Pune Warriors": "#2F9BE3",
    "Kochi Tuskers Kerala": "#C77DFF",
}
PHASE_ORDER = ["Powerplay", "Middle", "Death"]


@st.cache_data
def load_data():
    matches = pd.read_csv(DATA / "matches_app.csv", parse_dates=["date"])
    bat = pd.read_csv(DATA / "batting_app.csv")
    bowl = pd.read_csv(DATA / "bowling_app.csv")
    phase = pd.read_csv(DATA / "phase_app.csv")
    return matches, bat, bowl, phase


matches, bat, bowl, phase = load_data()

# ---------------- Sidebar ----------------
st.sidebar.title("🏏 IPL Analytics")
page = st.sidebar.radio("Page", ["Overview", "Teams", "Players", "Phases", "Ask AI"])
lo, hi = st.sidebar.slider("Seasons", 2008, 2024, (2008, 2024))

m = matches[matches["season"].between(lo, hi)]
bat_f = bat[bat["season"].between(lo, hi)]
bowl_f = bowl[bowl["season"].between(lo, hi)]
ph = phase[phase["season"].between(lo, hi)]
valid = m[m["winner"] != "No Result"]

# ---------------- Overview ----------------
if page == "Overview":
    st.title("IPL Data Analysis")
    st.caption(f"Seasons {lo}-{hi} | Source: Kaggle IPL Complete Dataset (2008-2024)")

    toss_pct = (valid["toss_winner"] == valid["winner"]).mean() * 100
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Matches", f"{len(m):,}")
    c2.metric("Total runs (incl. extras)", f"{int(ph['runs'].sum()):,}")
    c3.metric("Sixes", f"{int(bat_f['sixes'].sum()):,}")
    c4.metric("Toss winner won match", f"{toss_pct:.1f}%")

    left, right = st.columns(2)
    per_season = ph.groupby("season")[["runs", "balls"]].sum().reset_index()
    per_season["runs_per_over"] = per_season["runs"] / per_season["balls"] * 6
    left.plotly_chart(px.line(per_season, x="season", y="runs_per_over", markers=True,
                              title="Average run rate per season"))

    dec = m.groupby(["season", "toss_decision"]).size().reset_index(name="n")
    dec["pct"] = dec["n"] / dec.groupby("season")["n"].transform("sum") * 100
    fig = px.bar(dec, x="season", y="pct", color="toss_decision",
                 title="Toss decision (% of matches)")
    fig.update_yaxes(title="% of matches", range=[0, 100])
    right.plotly_chart(fig)

    st.subheader("Key findings (all seasons)")
    st.markdown(
        "- Winning the toss gives no measurable advantage (50.8%, p = 0.61).\n"
        "- Chasing teams won 54.1% of matches (p = 0.007), though conditions may explain part of it.\n"
        "- Powerplay scoring grew most: 6.87 to 8.33 runs per over (2011-13 vs 2022-24)."
    )

# ---------------- Teams ----------------
elif page == "Teams":
    st.title("Teams")
    long = pd.concat([
        valid[["team1", "winner"]].rename(columns={"team1": "team"}),
        valid[["team2", "winner"]].rename(columns={"team2": "team"}),
    ])
    long["won"] = long["team"] == long["winner"]
    ts = long.groupby("team").agg(matches=("won", "count"), wins=("won", "sum")).reset_index()
    ts["win_pct"] = ts["wins"] / ts["matches"] * 100

    min_m = st.slider("Minimum matches played", 1, 100, 20)
    ts = ts[ts["matches"] >= min_m].sort_values("win_pct")
    fig = px.bar(ts, x="win_pct", y="team", orientation="h", color="team",
                 color_discrete_map=TEAM_COLORS, hover_data=["matches", "wins"],
                 title="Win % (completed matches)")
    fig.add_vline(x=50, line_dash="dash")
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig)

    st.subheader("Head to head")
    teams = sorted(set(m["team1"]) | set(m["team2"]))
    c1, c2 = st.columns(2)
    team_a = c1.selectbox("Team A", teams, index=0)
    team_b = c2.selectbox("Team B", teams, index=min(1, len(teams) - 1))
    if team_a == team_b:
        st.warning("Pick two different teams.")
    else:
        h = valid[((valid["team1"] == team_a) & (valid["team2"] == team_b)) |
                  ((valid["team1"] == team_b) & (valid["team2"] == team_a))]
        if h.empty:
            st.info("These teams did not meet in the selected seasons.")
        else:
            k1, k2, k3 = st.columns(3)
            k1.metric(f"{team_a} wins", int((h["winner"] == team_a).sum()))
            k2.metric(f"{team_b} wins", int((h["winner"] == team_b).sum()))
            k3.metric("Matches", len(h))

# ---------------- Players ----------------
elif page == "Players":
    st.title("Players")
    tab1, tab2, tab3 = st.tabs(["Batting", "Bowling", "Player explorer"])

    with tab1:
        bt = bat_f.groupby("batter")[["runs", "balls", "fours", "sixes", "dismissals"]].sum().reset_index()
        bt["strike_rate"] = bt["runs"] / bt["balls"] * 100
        bt["average"] = bt["runs"] / bt["dismissals"].replace(0, float("nan"))
        c1, c2, c3 = st.columns(3)
        min_balls = c1.slider("Minimum balls faced", 0, 2000, 300, 50)
        metric = c2.selectbox("Rank by", ["runs", "strike_rate", "average", "sixes"])
        n = c3.slider("Show top", 5, 20, 10, key="bat_n")
        top = bt[bt["balls"] >= min_balls].nlargest(n, metric)
        st.plotly_chart(px.bar(top.sort_values(metric), x=metric, y="batter", orientation="h",
                               hover_data=["runs", "strike_rate", "average"],
                               title=f"Top {n} batters by {metric}"))
        st.dataframe(top.round(1), hide_index=True)

    with tab2:
        bw = bowl_f.groupby("bowler")[["wickets", "legal_balls", "runs_conceded"]].sum().reset_index()
        bw["economy"] = bw["runs_conceded"] / bw["legal_balls"] * 6
        c1, c2, c3 = st.columns(3)
        min_lb = c1.slider("Minimum legal balls bowled", 0, 2000, 300, 50)
        bmetric = c2.selectbox("Rank by", ["wickets", "economy"])
        bn = c3.slider("Show top", 5, 20, 10, key="bowl_n")
        pool = bw[bw["legal_balls"] >= min_lb]
        topb = pool.nsmallest(bn, "economy") if bmetric == "economy" else pool.nlargest(bn, "wickets")
        st.plotly_chart(px.bar(topb.sort_values(bmetric, ascending=(bmetric != "economy")),
                               x=bmetric, y="bowler", orientation="h",
                               title=f"Top {bn} bowlers by {bmetric}"))
        st.dataframe(topb.round(2), hide_index=True)

    with tab3:
        players = bat.groupby("batter")["runs"].sum().sort_values(ascending=False).index.tolist()
        player = st.selectbox("Choose a batter", players)
        pdf = bat[bat["batter"] == player].sort_values("season").copy()
        pdf["strike_rate"] = pdf["runs"] / pdf["balls"] * 100
        total_runs, total_balls = pdf["runs"].sum(), pdf["balls"].sum()
        outs = pdf["dismissals"].sum()
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Runs", f"{int(total_runs):,}")
        k2.metric("Strike rate", f"{total_runs / total_balls * 100:.1f}")
        k3.metric("Average", f"{total_runs / outs:.1f}" if outs else "n/a")
        k4.metric("Sixes", int(pdf["sixes"].sum()))
        a, b = st.columns(2)
        a.plotly_chart(px.bar(pdf, x="season", y="runs", title="Runs per season"))
        b.plotly_chart(px.line(pdf, x="season", y="strike_rate", markers=True,
                               title="Strike rate per season"))

# ---------------- Phases ----------------
elif page == "Phases":
    st.title("Scoring by phase")
    pp = ph.groupby(["season", "phase"])[["runs", "balls"]].sum().reset_index()
    pp["runs_per_over"] = pp["runs"] / pp["balls"] * 6
    st.plotly_chart(px.line(pp, x="season", y="runs_per_over", color="phase", markers=True,
                            category_orders={"phase": PHASE_ORDER},
                            title="Run rate by phase and season"))
    st.caption("Run rate is runs per six deliveries, including wides and no-balls, "
               "so it is a close approximation of the official figure.")

else:
    ai_sql.render()