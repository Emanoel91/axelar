import time
from datetime import datetime, timezone

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st

st.set_page_config(page_title="Axelar Mega Dashboard",
                   page_icon="https://axelarscan.io/logos/logo.png", layout="wide")

API = "https://api.axelarscan.io/gmp/GMPStatsByChains"
YEARS = [2023, 2024, 2025, 2026]
ORANGE, DARK = "#ff7f27", "#9a4a0c"
PALETTE = px.colors.qualitative.Bold + px.colors.qualitative.Safe


# ---------------- DATA ----------------
def get_json(url, params):
    headers = {"User-Agent": "Mozilla/5.0", "Accept": "application/json",
               "Origin": "https://axelarscan.io", "Referer": "https://axelarscan.io/"}
    err = "unknown error"
    for attempt in range(3):
        try:
            try:
                from curl_cffi import requests as cr
                r = cr.get(url, params=params, headers=headers, timeout=60, impersonate="chrome")
            except ImportError:
                r = requests.get(url, params=params, headers=headers, timeout=60)
            if r.status_code == 200:
                return r.json()
            err = f"HTTP {r.status_code}"
        except Exception as e:
            err = f"{type(e).__name__}: {e}"
        time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(err)


@st.cache_data(ttl=3600, show_spinner="Loading route statistics...")
def load_data():
    rows = []
    for y in YEARS:
        start = int(datetime(y, 1, 1, tzinfo=timezone.utc).timestamp())
        end = int(datetime(y + 1, 1, 1, tzinfo=timezone.utc).timestamp()) - 1
        data = get_json(API, {"fromTime": start, "toTime": end})
        for s in data.get("source_chains", []):
            for d in s.get("destination_chains", []):
                rows.append((y, str(s["key"]).lower(), str(d["key"]).lower(),
                             d.get("num_txs") or 0, d.get("volume") or 0))
    df = pd.DataFrame(rows, columns=["year", "source", "destination", "txs", "volume"])
    # merge keys that differ only in letter case
    df = df.groupby(["year", "source", "destination"], as_index=False)[["txs", "volume"]].sum()
    df["route"] = df["source"] + " → " + df["destination"]
    return df


try:
    df = load_data()
except Exception as e:
    st.error(f"❌ Could not load data from Axelarscan: {e}")
    st.stop()
if df.empty:
    st.warning("The API returned no route data.")
    st.stop()

years = sorted(df["year"].unique())


# ---------------- HELPERS ----------------
def fmt(v, money=False):
    sign, v = ("-" if v < 0 else ""), abs(v)
    for limit, suffix in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if v >= limit:
            return f"{sign}{'$' if money else ''}{v / limit:.2f}{suffix}"
    return f"{sign}{'$' if money else ''}{v:,.0f}"


def kpi(col, label, now, prev, money=False):
    sub, color = "&nbsp;", DARK
    if prev:
        chg = (now - prev) / prev * 100
        sub = f"{'▲' if chg >= 0 else '▼'} {chg:+.1f}% YoY"
        color = "#16a34a" if chg >= 0 else "#dc2626"
    col.markdown(f"""
<div style="background:linear-gradient(180deg,#fff6ef,#ffe6d3); border:1.5px solid {ORANGE};
            border-left:6px solid {ORANGE}; border-radius:14px; padding:14px 16px; margin-bottom:14px;">
  <div style="font-size:14px; font-weight:700; color:{DARK};">{label}</div>
  <div style="font-size:28px; font-weight:800; color:#1a1a1a;">{fmt(now, money)}</div>
  <div style="font-size:14px; font-weight:700; color:{color};">{sub}</div>
</div>""", unsafe_allow_html=True)


def show(fig, title, **layout):
    fig.update_layout(title=title, margin=dict(t=70), legend_title_text="", **layout)
    if fig.data and fig.data[0].type != "heatmap":
        fig.update_xaxes(type="category")
    st.plotly_chart(fig, use_container_width=True)


def top_with_others(dim, metric, n):
    top = df.groupby(dim)[metric].sum().nlargest(n).index
    d = df.assign(name=df[dim].where(df[dim].isin(top), "Others"))
    d = d.groupby(["year", "name"], as_index=False)[metric].sum()
    d["share"] = d[metric] / d.groupby("year")[metric].transform("sum").replace(0, 1) * 100
    order = [x for x in top] + ["Others"]
    colors = {name: PALETTE[i % len(PALETTE)] for i, name in enumerate(top)}
    colors["Others"] = "#9ca3af"
    return d, order, colors


def breakdown(dim, label, metric, metric_name, n):
    """Trend, share, heatmap, ranking and YoY movers for routes / sources / destinations."""
    d, order, colors = top_with_others(dim, metric, n)
    args = dict(x="year", color="name", category_orders={"name": order, "year": years},
                color_discrete_map=colors)
    c1, c2 = st.columns(2)
    with c1:
        show(px.bar(d, y=metric, **args), f"{metric_name} by {label} per Year")
    with c2:
        show(px.bar(d, y="share", **args), f"Share of {metric_name} by {label} (%)")

    pivot = df.pivot_table(index=dim, columns="year", values=metric, aggfunc="sum", fill_value=0)
    pivot = pivot.reindex(columns=years, fill_value=0)
    head = pivot.loc[pivot.sum(axis=1).nlargest(n).index]

    c1, c2 = st.columns(2)
    with c1:
        text = head.apply(lambda col: col.map(lambda v: fmt(v, metric == "volume")))
        fig = go.Figure(go.Heatmap(
            z=head.div(head.max(axis=1).replace(0, 1), axis=0), x=[str(y) for y in years], y=head.index,
            text=text, texttemplate="%{text}", colorscale="Oranges", showscale=False, hoverinfo="x+y+text"))
        show(fig, f"Top {label}s: {metric_name} (colour = own peak)",
             height=max(420, 30 * len(head)), yaxis=dict(autorange="reversed"))
    with c2:
        rank = pivot.where(pivot > 0).rank(ascending=False, method="min")
        fig = go.Figure()
        for i, name in enumerate(head.index):
            fig.add_scatter(x=years, y=rank.loc[name], name=name, mode="lines+markers",
                            line=dict(color=PALETTE[i % len(PALETTE)]))
        show(fig, f"{label} Rank over Time (1 = highest)",
             height=max(420, 30 * len(head)), yaxis=dict(autorange="reversed"))

    if len(years) < 2:
        return
    c1, c2 = st.columns(2)
    base = c1.selectbox("Compare from", years[:-1], index=len(years) - 2, key=f"{dim}_from")
    later = [y for y in years if y > base]
    target = c2.selectbox("Compare to", later, index=0, key=f"{dim}_to")
    delta = (pivot[target] - pivot[base]).rename("change")
    movers = pd.concat([delta[delta > 0].nlargest(10), delta[delta < 0].nsmallest(10)]).sort_values()
    fig = go.Figure(go.Bar(
        x=movers.values, y=movers.index, orientation="h",
        marker_color=["#16a34a" if v > 0 else "#dc2626" for v in movers.values]))
    fig.update_layout(title=f"Biggest Gainers & Losers: {metric_name}, {base} → {target}",
                      height=max(420, 26 * len(movers)))
    st.plotly_chart(fig, use_container_width=True)


# ---------------- HEADER & FILTERS ----------------
st.title("🔀 Cross-Chain Routes Analysis")
st.caption("Yearly GMP activity by source → destination route (UTC). The current year is year-to-date. "
           "Volume covers only what Axelarscan can value, so compare it alongside transaction count.")

c1, c2, c3 = st.columns(3)
metric_name = c1.radio("Metric", ["Transactions", "Volume (USD)"], horizontal=True)
metric = "txs" if metric_name == "Transactions" else "volume"
top_n = c2.slider("Top N", 5, 20, 10)
focus = c3.selectbox("Focus year", years, index=len(years) - 1)

# ---------------- YEARLY SUMMARY ----------------
summary = df.groupby("year").agg(txs=("txs", "sum"), volume=("volume", "sum"), routes=("route", "nunique"),
                                 sources=("source", "nunique"), destinations=("destination", "nunique"))
prev_year = focus - 1
cols = st.columns(5)
for col, (key, label) in zip(cols, [("txs", "Transactions"), ("volume", "Volume"), ("routes", "Active Routes"),
                                    ("sources", "Source Chains"), ("destinations", "Destination Chains")]):
    prev = summary.at[prev_year, key] if prev_year in summary.index else None
    kpi(col, f"{label} ({focus})", summary.at[focus, key], prev, money=key == "volume")

tab_over, tab_route, tab_src, tab_dst, tab_matrix, tab_data = st.tabs(
    ["📊 Overview", "🔀 Routes", "📤 Source Chains", "📥 Destination Chains", "🧮 Matrix", "🗂 Data"])

with tab_over:
    s = summary.reset_index()
    c1, c2 = st.columns(2)
    with c1:
        show(px.bar(s, x="year", y="txs", text_auto=".3s", color_discrete_sequence=[ORANGE]), "Transactions per Year")
    with c2:
        show(px.bar(s, x="year", y="volume", text_auto=".3s", color_discrete_sequence=[DARK]), "Volume (USD) per Year")

    # route lifecycle: a route is active in a year if it has at least one tx
    sets = {y: set(df.loc[(df.year == y) & (df.txs > 0), "route"]) for y in years}
    seen, life = set(), []
    for i, y in enumerate(years):
        cur, last = sets[y], sets[years[i - 1]] if i else set()
        life.append({"year": y, "Retained": len(cur & last), "New": len(cur - seen),
                     "Reactivated": len((cur & seen) - last), "Lost": -len(last - cur)})
        seen |= cur
    c1, c2 = st.columns(2)
    with c1:
        show(px.bar(pd.DataFrame(life), x="year", y=["Retained", "New", "Reactivated", "Lost"],
                    color_discrete_sequence=["#9ca3af", "#16a34a", "#3b82f6", "#dc2626"]),
             "Route Lifecycle (Lost vs previous year)", barmode="relative")
    with c2:
        show(px.line(s, x="year", y=["routes", "sources", "destinations"], markers=True),
             "Active Routes and Chains")

    conc = []
    for y, g in df.groupby("year"):
        total = g[metric].sum() or 1
        conc.append({"year": y, **{f"Top {k} routes": g[metric].nlargest(k).sum() / total * 100 for k in (1, 5, 10)}})
    c1, c2 = st.columns(2)
    with c1:
        show(px.line(pd.DataFrame(conc), x="year", y=["Top 1 routes", "Top 5 routes", "Top 10 routes"], markers=True),
             f"Route Concentration: share of {metric_name} (%)")
    with c2:
        avg = s.assign(avg=s[metric] / s["routes"])
        show(px.bar(avg, x="year", y="avg", text_auto=".3s", color_discrete_sequence=[ORANGE]),
             f"Average {metric_name} per Route")

with tab_route:
    breakdown("route", "Route", metric, metric_name, top_n)

for tab, dim, other, label in [(tab_src, "source", "destination", "Source Chain"),
                               (tab_dst, "destination", "source", "Destination Chain")]:
    with tab:
        breakdown(dim, label, metric, metric_name, top_n)
        top = df.groupby(dim)[metric].sum().nlargest(top_n).index
        reach = df[df[dim].isin(top) & (df.txs > 0)].groupby(["year", dim])[other].nunique().reset_index()
        show(px.bar(reach, x="year", y=other, color=dim, barmode="group"),
             f"Connected {other.title()} Chains per {label}")

with tab_matrix:
    top_src = df.groupby("source")[metric].sum().nlargest(top_n).index
    top_dst = df.groupby("destination")[metric].sum().nlargest(top_n).index
    m = df[df.year == focus].pivot_table(index="source", columns="destination", values=metric, aggfunc="sum")
    m = m.reindex(index=top_src, columns=top_dst).fillna(0)
    show(px.imshow(m, color_continuous_scale="Oranges", aspect="auto", text_auto=".2s"),
         f"Source × Destination: {metric_name} in {focus}", height=650)

    # net flow = incoming - outgoing
    flow = (df.groupby(["year", "destination"])[metric].sum().rename_axis(["year", "chain"])
            .sub(df.groupby(["year", "source"])[metric].sum().rename_axis(["year", "chain"]), fill_value=0))
    flow = flow.unstack("year", fill_value=0)
    flow = flow.loc[flow.abs().sum(axis=1).nlargest(top_n).index]
    long = flow.reset_index().melt(id_vars="chain", var_name="year", value_name="net")
    show(px.bar(long, x="year", y="net", color="chain", barmode="group"),
         f"Net Flow per Chain (in − out): {metric_name}")

with tab_data:
    table = df.sort_values(["year", metric], ascending=[True, False])
    table = table[["year", "source", "destination", "txs", "volume"]]
    st.dataframe(table, use_container_width=True, hide_index=True)
    st.download_button("⬇️ Download CSV", table.to_csv(index=False), "axelar_routes_yearly.csv", "text/csv")
