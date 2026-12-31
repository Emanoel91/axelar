import html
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
POS, NEG = "#16a34a", "#dc2626"
PALETTE = px.colors.qualitative.Bold + px.colors.qualitative.Safe

st.markdown("""
<style>
.block-container { padding-top: 2rem; padding-bottom: 2rem; }
</style>
""", unsafe_allow_html=True)


# ---------------- DATA ----------------
def get_json(url, params=None, timeout=60, retries=3):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                             "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
               "Accept": "application/json",
               "Origin": "https://axelarscan.io", "Referer": "https://axelarscan.io/"}
    err = "unknown error"
    for attempt in range(retries):
        try:
            try:
                from curl_cffi import requests as cr
                r = cr.get(url, params=params, headers=headers, timeout=timeout, impersonate="chrome")
            except ImportError:
                r = requests.get(url, params=params, headers=headers, timeout=timeout)
            if r.status_code == 200:
                return r.json()
            err = f"HTTP {r.status_code}"
        except Exception as e:
            err = f"{type(e).__name__}: {e}"
        time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(err)


TOKENS = {"evm": "EVM", "xrpl": "XRPL", "bnb": "BNB", "opbnb": "opBNB", "zksync": "zkSync", "zkevm": "zkEVM",
          "axelarnet": "Axelar", "axelar": "Axelar"}


def pretty(key):
    """Readable chain name from an Axelarscan chain key."""
    return " ".join(TOKENS.get(p.lower(), p.capitalize()) for p in str(key).split("-"))


def _fetch_rows(scale):
    rows = []
    for y in YEARS:
        start = int(datetime(y, 1, 1, tzinfo=timezone.utc).timestamp())
        end = int(datetime(y + 1, 1, 1, tzinfo=timezone.utc).timestamp()) - 1
        data = get_json(API, {"fromTime": start * scale, "toTime": end * scale})
        for s in (data or {}).get("source_chains", []):
            for d in s.get("destination_chains", []):
                rows.append((y, pretty(s["key"]), pretty(d["key"]), d.get("num_txs") or 0, d.get("volume") or 0))
    return rows


@st.cache_data(ttl=3600, show_spinner="Loading route statistics...")
def load_data():
    rows = _fetch_rows(1)            # epoch seconds
    if not rows:
        rows = _fetch_rows(1000)     # fall back to epoch milliseconds
    df = pd.DataFrame(rows, columns=["year", "source", "destination", "txs", "volume"])
    # merge keys that map to the same display name
    df = df.groupby(["year", "source", "destination"], as_index=False)[["txs", "volume"]].sum()
    df["route"] = df["source"] + " → " + df["destination"]
    return df


try:
    df = load_data()
except Exception as e:
    st.error(f"Could not load data from Axelarscan: {e}")
    st.stop()
if df.empty:
    st.warning("The API returned no route data.")
    st.stop()

years = sorted(int(y) for y in df["year"].unique())


# ---------------- HELPERS ----------------
def fmt(v, money=False):
    sign, v = ("-" if v < 0 else ""), abs(v)
    for limit, suffix in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if v >= limit:
            return f"{sign}{'$' if money else ''}{v / limit:.2f}{suffix}"
    return f"{sign}{'$' if money else ''}{v:,.0f}"


def kpi_card(col, label, value, now=None, prev=None, prev_label=""):
    sub, color = "&nbsp;", DARK
    if prev and now is not None:
        chg = (now - prev) / prev * 100
        sub = f"{'▲' if chg > 0 else '▼' if chg < 0 else '●'} {chg:+.1f}% vs {prev_label}"
        color = POS if chg > 0 else NEG if chg < 0 else "#6b7280"
    col.markdown(f"""
<div style="background:linear-gradient(180deg,#fff6ef 0%,#ffe6d3 100%); border:1.5px solid {ORANGE};
            border-left:6px solid {ORANGE}; border-radius:14px; padding:14px 16px; margin-bottom:14px;
            box-shadow:0 2px 8px rgba(255,127,39,0.20); min-height:118px;">
  <div style="font-size:14px; font-weight:700; color:{DARK};">{label}</div>
  <div style="font-size:28px; font-weight:800; color:#1a1a1a; line-height:1.25;">{value}</div>
  <div style="font-size:14px; font-weight:700; color:{color}; margin-top:2px;">{sub}</div>
</div>""", unsafe_allow_html=True)


def section_box(title):
    st.markdown(f"""
<div style="background:linear-gradient(180deg,#fff6ef 0%,#ffe6d3 100%); border:1.5px solid {ORANGE};
            border-left:6px solid {ORANGE}; border-radius:14px; padding:14px 18px; margin:22px 0 14px 0;
            box-shadow:0 2px 8px rgba(255,127,39,0.20); font-size:26px; font-weight:800; color:#1a1a1a;">
{title}
</div>""", unsafe_allow_html=True)


AXIS_NAMES = {"txs": "Transactions", "volume": "Volume (USD)", "share": "Share (%)", "routes": "Routes",
              "avg": "Average per route", "net": "Net flow", "change": ""}


def show(fig, title, sub=None, legend=True, cat=True, **layout):
    """Show a chart: left title with optional grey subtitle, legend top-centre."""
    ttl = f'{title}<br><sup><span style="color:#9aa0a6;">{sub}</span></sup>' if sub else title
    top = (125 if sub else 100) if legend else (95 if sub else 70)
    fig.update_layout(title=dict(text=ttl, x=0, xanchor="left", y=0.97, yanchor="top"), title_font_size=20,
                      margin=dict(t=top), legend_title_text="", showlegend=legend, **layout)
    if legend:
        fig.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5))
    if cat:
        fig.update_xaxes(type="category")
    fig.update_xaxes(title_text=layout.get("xaxis", {}).get("title", ""))
    ytxt = fig.layout.yaxis.title.text if fig.layout.yaxis.title is not None else None
    if ytxt in AXIS_NAMES:
        fig.update_yaxes(title_text=AXIS_NAMES[ytxt])
    st.plotly_chart(fig, use_container_width=True)


def top_with_others(dim, metric, n):
    top = df.groupby(dim)[metric].sum().nlargest(n).index
    d = df.assign(name=df[dim].where(df[dim].isin(top), "Others"))
    d = d.groupby(["year", "name"], as_index=False)[metric].sum()
    d["share"] = d[metric] / d.groupby("year")[metric].transform("sum").replace(0, 1) * 100
    order = list(top) + ["Others"]
    colors = {name: PALETTE[i % len(PALETTE)] for i, name in enumerate(top)}
    colors["Others"] = "#9ca3af"
    return d, order, colors


def breakdown(dim, label, metric, metric_name, n, skip_trend=False):
    """Trend, share, heatmap, ranking and YoY movers for routes / sources / destinations."""
    d, order, colors = top_with_others(dim, metric, n)
    args = dict(x="year", color="name", category_orders={"name": order, "year": years},
                color_discrete_map=colors)
    if skip_trend:   # the absolute trend by route is already shown in the overview
        show(px.bar(d, y="share", **args), f"Share of {metric_name} by {label} (%)", f"Top {n} + Others")
    else:
        c1, c2 = st.columns(2)
        with c1:
            show(px.bar(d, y=metric, **args), f"{metric_name} by {label} per Year", f"Top {n} + Others")
        with c2:
            show(px.bar(d, y="share", **args), f"Share of {metric_name} by {label} (%)", f"Top {n} + Others")

    pivot = df.pivot_table(index=dim, columns="year", values=metric, aggfunc="sum", fill_value=0)
    pivot = pivot.reindex(columns=years, fill_value=0)
    head = pivot.loc[pivot.sum(axis=1).nlargest(n).index]

    c1, c2 = st.columns(2)
    with c1:
        text = head.apply(lambda col: col.map(lambda v: fmt(v, metric == "volume")))
        fig = go.Figure(go.Heatmap(
            z=head.div(head.max(axis=1).replace(0, 1), axis=0).values, x=[str(y) for y in years],
            y=list(head.index), text=text.values, texttemplate="%{text}", colorscale="Oranges",
            showscale=False, hoverinfo="x+y+text"))
        show(fig, f"Top {label}s: {metric_name}", "Colour = share of the row's own peak year",
             legend=False, cat=False, height=max(420, 30 * len(head)), yaxis=dict(autorange="reversed"))
    with c2:
        rank = pivot.where(pivot > 0).rank(ascending=False, method="min")
        fig = go.Figure()
        for i, name in enumerate(head.index):
            fig.add_scatter(x=[str(y) for y in years], y=rank.loc[name].tolist(), name=name,
                            mode="lines+markers", line=dict(color=PALETTE[i % len(PALETTE)]))
        show(fig, f"{label} Rank over Time", "1 = highest", legend=False,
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
        x=movers.values, y=list(movers.index), orientation="h",
        marker_color=[POS if v > 0 else NEG for v in movers.values]))
    show(fig, f"Biggest Gainers & Losers: {metric_name}", f"{base} → {target}", legend=False, cat=False,
         height=max(420, 26 * len(movers)))


# ---------------- HEADER ----------------
st.sidebar.markdown(
    """
    <style>
    .sidebar-footer { position: fixed; bottom: 20px; width: 250px; font-size: 13px; color: gray;
                      margin-left: 5px; text-align: left; }
    .sidebar-footer img { width: 16px; height: 16px; vertical-align: middle; border-radius: 50%; margin-right: 5px; }
    .sidebar-footer a { color: gray; text-decoration: none; }
    </style>
    <div class="sidebar-footer">
        <div><a href="https://x.com/axelar" target="_blank">
            <img src="https://img.cryptorank.io/coins/axelar1663924228506.png" alt="Axelar Logo">Powered by Axelar</a></div>
        <div style="margin-top: 5px;"><a href="https://x.com/0xeman_raz" target="_blank">
            <img src="https://pbs.twimg.com/profile_images/2060406047391559681/sA9zPNKM_400x400.jpg" alt="Eman Raz">Built by Eman Raz</a></div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("""
<div style="display:flex; align-items:center; gap:15px; margin-bottom:10px;">
<img src="https://images.cryptorank.io/coins/150x150.axelar1663924228506.png" alt="Axelar" style="width:56px; height:56px; border-radius:50%;">
<h1 style="margin:0;">Cross-Chain Routes</h1>
</div>
""", unsafe_allow_html=True)

st.markdown(f"""
<div style="background:#fff6ef; border:1.5px solid {ORANGE}; border-radius:12px; padding:12px 16px;
            color:{DARK}; font-size:15px; margin-bottom:14px;">
Yearly <b>GMP</b> activity by source → destination route (UTC). The current year is year-to-date.
Volume covers only what Axelarscan can value, so compare it alongside transaction count.
</div>""", unsafe_allow_html=True)

c1, c2, c3 = st.columns(3)
metric_name = c1.radio("Metric", ["Transactions", "Volume (USD)"], horizontal=True)
metric = "txs" if metric_name == "Transactions" else "volume"
top_n = c2.slider("Top N", 5, 20, 10)
focus = int(c3.selectbox("Focus year", years, index=len(years) - 1))
prev_year = focus - 1

# ---------------- SUMMARY & KPIs ----------------
act = df[df["txs"] > 0]
summary = pd.DataFrame({
    "txs": df.groupby("year")["txs"].sum(),
    "volume": df.groupby("year")["volume"].sum(),
    "routes": act.groupby("year")["route"].nunique(),
    "sources": act.groupby("year")["source"].nunique(),
    "destinations": act.groupby("year")["destination"].nunique(),
    "chains": pd.Series({y: len(set(act.loc[act.year == y, "source"]) | set(act.loc[act.year == y, "destination"]))
                         for y in years}),
}).reindex(years).fillna(0)
summary.index.name = "year"

if len(years) > 1 and summary["txs"].nunique() == 1:
    st.warning("All years return identical totals, so the API may be ignoring fromTime / toTime.")


def kpi(col, key, label, money=False):
    now = summary.at[focus, key]
    prev = summary.at[prev_year, key] if prev_year in summary.index else None
    kpi_card(col, f"{label} ({focus})", fmt(now, money), now, prev, str(prev_year))


r1 = st.columns(3)
kpi(r1[0], "txs", "Transactions")
kpi(r1[1], "volume", "Volume", money=True)
kpi(r1[2], "routes", "Active Routes")
r2 = st.columns(3)
kpi(r2[0], "chains", "Unique Chains")
kpi(r2[1], "sources", "Source Chains")
kpi(r2[2], "destinations", "Destination Chains")

# ---------------- OVERVIEW ----------------
section_box("Overview")


def route_total_chart(col_name, title, money):
    d, order, colors = top_with_others("route", col_name, top_n)
    fig = px.bar(d, x="year", y=col_name, color="name",
                 category_orders={"name": order, "year": years}, color_discrete_map=colors)
    tot = summary[col_name]
    fig.add_scatter(x=[str(y) for y in years], y=tot.tolist(), name="Total", mode="lines+markers+text",
                    line=dict(color="#111111", dash="dash"), text=[fmt(v, money) for v in tot],
                    textposition="top center")
    show(fig, title, f"Top {top_n} routes + Others; dashed line = total",
         yaxis=dict(range=[0, float(tot.max()) * 1.15 or 1]))


c1, c2 = st.columns(2)
with c1:
    route_total_chart("txs", "Transactions by Route per Year", False)
with c2:
    route_total_chart("volume", "Volume by Route per Year", True)

# route lifecycle: a route is active in a year if it has at least one tx
sets = {y: set(act.loc[act.year == y, "route"]) for y in years}
seen, life = set(), []
for i, y in enumerate(years):
    cur, last = sets[y], sets[years[i - 1]] if i else set()
    life.append({"year": y, "Retained": len(cur & last), "New": len(cur - seen),
                 "Reactivated": len((cur & seen) - last), "Lost": -len(last - cur)})
    seen |= cur

s = summary.reset_index()
c1, c2 = st.columns(2)
with c1:
    show(px.bar(s, x="year", y="routes", text="routes", color_discrete_sequence=[ORANGE]),
         "Active Routes per Year", legend=False)
with c2:
    show(px.bar(pd.DataFrame(life), x="year", y=["Retained", "New", "Reactivated", "Lost"],
                color_discrete_sequence=["#9ca3af", POS, "#3b82f6", NEG]),
         "Route Lifecycle", "Lost = active in the previous year but not in this one", barmode="relative")

conc = []
for y, g in df.groupby("year"):
    total = g[metric].sum() or 1
    conc.append({"year": int(y), **{f"Top {k} routes": g[metric].nlargest(k).sum() / total * 100 for k in (1, 5, 10)}})
conc = pd.DataFrame(conc)
c1, c2 = st.columns(2)
with c1:
    fig = go.Figure()
    for name, color, pos in zip(["Top 1 routes", "Top 5 routes", "Top 10 routes"], [ORANGE, "#3b82f6", DARK],
                                ["bottom center", "middle right", "top center"]):
        vals = conc[name].tolist()
        fig.add_scatter(x=[str(y) for y in conc["year"]], y=vals, name=name, mode="markers+text",
                        marker=dict(color=color, size=[12 + v * 0.45 for v in vals], opacity=0.8,
                                    line=dict(color="white", width=1)),
                        text=[f"{v:.1f}%" for v in vals], textposition=pos)
    show(fig, "Route Concentration", f"Share of {metric_name} (%); bubble size = value",
         yaxis=dict(range=[-8, 120], title="Share (%)"))
with c2:
    avg = s.assign(avg=s[metric] / s["routes"].replace(0, 1))
    show(px.bar(avg, x="year", y="avg", text_auto=".3s", color_discrete_sequence=[ORANGE]),
         f"Average {metric_name} per Route", legend=False)

# ---------------- ROUTES ----------------
section_box("Routes")
breakdown("route", "Route", metric, metric_name, top_n, skip_trend=True)

# ---------------- SOURCE / DESTINATION CHAINS ----------------
for dim, other, label, title in [("source", "destination", "Source Chain", "Source Chains"),
                                 ("destination", "source", "Destination Chain", "Destination Chains")]:
    section_box(title)
    breakdown(dim, label, metric, metric_name, top_n)
    top = df.groupby(dim)[metric].sum().nlargest(top_n).index
    reach = act[act[dim].isin(top)].groupby(["year", dim])[other].nunique().reset_index()
    show(px.bar(reach, x="year", y=other, color=dim, barmode="group", category_orders={"year": years}),
         f"Connected {other.title()} Chains per {label}", f"Top {top_n} {title.lower()}")

# ---------------- MATRIX ----------------
section_box("Source × Destination Matrix")
top_src = df.groupby("source")[metric].sum().nlargest(top_n).index
top_dst = df.groupby("destination")[metric].sum().nlargest(top_n).index
m = df[df.year == focus].pivot_table(index="source", columns="destination", values=metric, aggfunc="sum")
m = m.reindex(index=top_src, columns=top_dst).fillna(0)
show(px.imshow(m, color_continuous_scale="Oranges", aspect="auto", text_auto=".2s"),
     f"Source × Destination: {metric_name}", f"{focus}", legend=False, cat=False, height=650)

# net flow = incoming - outgoing
flow = (df.groupby(["year", "destination"])[metric].sum().rename_axis(["year", "chain"])
        .sub(df.groupby(["year", "source"])[metric].sum().rename_axis(["year", "chain"]), fill_value=0))
flow = flow.unstack("year", fill_value=0)
flow = flow.loc[flow.abs().sum(axis=1).nlargest(top_n).index]
long = flow.reset_index().melt(id_vars="chain", var_name="year", value_name="net")
show(px.bar(long, x="year", y="net", color="chain", barmode="group"),
     f"Net Flow per Chain: {metric_name}", "Incoming minus outgoing")

# ---------------- USAGE TIERS ----------------
section_box("Usage Tiers")

TIERS = [("Core Hubs", "Carry the first 80% of activity: top priority", 0.80, "#15803d"),
         ("Established", "Next 15% (80-95%): steady usage, worth maintaining", 0.95, "#2563eb"),
         ("Low Usage", "Next 4% (95-99%): small but alive, selective attention", 0.99, "#f59e0b"),
         ("Marginal", "Last 1%: negligible activity, safe to deprioritise", 1.01, "#dc2626")]
DORMANT = ("Dormant", "No transactions in the focus year, but active earlier: unused or lost", "#9ca3af")
TIER_META = [(n, d, c) for n, d, _, c in TIERS] + [DORMANT]
TIER_ORDER = [t[0] for t in TIER_META]
TIER_COLOR = {t[0]: t[2] for t in TIER_META}
CAP = 200


def classify(dim):
    """Tier of every source chain / destination chain / route in the focus year, by the selected metric."""
    pt = df.pivot_table(index=dim, columns="year", values="txs", aggfunc="sum", fill_value=0)
    pt = pt.reindex(columns=years, fill_value=0)
    pm = df.pivot_table(index=dim, columns="year", values=metric, aggfunc="sum", fill_value=0)
    pm = pm.reindex(columns=years, fill_value=0)
    earlier = [y for y in years if y < focus]
    was_active = (pt[earlier].sum(axis=1) > 0) if earlier else pd.Series(False, index=pt.index)
    is_active = pt[focus] > 0
    t = pd.DataFrame({"value": pm[focus], "prev": pm[prev_year] if prev_year in pm.columns else float("nan"),
                      "lifetime": pt.sum(axis=1)})
    live = t[is_active].sort_values("value", ascending=False)
    total = live["value"].sum()
    share = live["value"] / total if total else live["value"] * 0
    prior = share.cumsum() - share
    live = live.assign(share=share * 100, tier=[next(n for n, _, thr, _ in TIERS if p < thr) for p in prior])
    dormant = t[~is_active & was_active].sort_values("lifetime", ascending=False)
    dormant = dormant.assign(value=0.0, share=0.0, tier="Dormant")
    res = pd.concat([live, dormant])
    res["yoy"] = (res["value"] / res["prev"].where(res["prev"] > 0) - 1) * 100
    return res


def tier_counts_chart(res, title):
    counts = res["tier"].value_counts().reindex(TIER_ORDER, fill_value=0)
    fig = go.Figure(go.Bar(x=TIER_ORDER, y=counts.tolist(), text=counts.tolist(), textposition="outside",
                           marker_color=[TIER_COLOR[t] for t in TIER_ORDER]))
    show(fig, title, f"{metric_name}, {focus}", legend=False,
         yaxis=dict(range=[0, max(1, float(counts.max())) * 1.2]))


def priority_map(res, label, label_top):
    live = res[res["value"] > 0]
    if prev_year not in years:
        st.info(f"No earlier year to compare with {focus}.")
        return
    labelled = set(live.nlargest(label_top, "value").index)
    fig = go.Figure()
    for tier in TIER_ORDER[:-1]:
        g = live[live["tier"] == tier]
        if g.empty:
            continue
        y = g["yoy"].fillna(CAP).clip(-100, CAP)
        hover = [f"{n}<br>{fmt(v, metric == 'volume')}<br>" + ("new vs previous year" if pd.isna(c) else f"{c:+.0f}% YoY")
                 for n, v, c in zip(g.index, g["value"], g["yoy"])]
        fig.add_scatter(x=g["value"].tolist(), y=y.tolist(), name=tier, mode="markers+text",
                        marker=dict(color=TIER_COLOR[tier], size=11, line=dict(color="white", width=1)),
                        text=[n if n in labelled else "" for n in g.index], textposition="top center",
                        textfont=dict(size=10), hovertext=hover, hoverinfo="text")
    fig.add_hline(y=0, line_dash="dot", line_color="#9ca3af")
    show(fig, f"{label}: Activity vs Momentum", f"{focus} vs {prev_year}; YoY capped at +{CAP}%, new = cap",
         cat=False, height=480,
         xaxis=dict(type="log", title=f"{metric_name} in {focus} (log scale)"),
         yaxis=dict(title="YoY change (%)", range=[-115, CAP * 1.15]))


def tier_table(res, limit):
    total = res["value"].sum()
    rows = []
    for name, desc, color in TIER_META:
        g = res[res["tier"] == name]
        names = [html.escape(str(n)) for n in g.index]
        members = ", ".join(names[:limit]) + (f" <i>(+{len(names) - limit} more)</i>" if len(names) > limit else "")
        pct = "-" if name == "Dormant" or not total else f"{g['value'].sum() / total * 100:.1f}%"
        rows.append(
            f'<tr style="border-top:1px solid #f3d3b8;">'
            f'<td style="padding:8px 10px; border-left:6px solid {color}; white-space:nowrap;"><b>{name}</b></td>'
            f'<td style="padding:8px 10px; text-align:center;"><b>{len(g)}</b></td>'
            f'<td style="padding:8px 10px; text-align:center;">{pct}</td>'
            f'<td style="padding:8px 10px;"><span style="color:#6b7280;">{desc}</span><br>{members or "-"}</td></tr>')
    th = 'style="padding:8px 10px; text-align:left; background:#ffe6d3; color:#9a4a0c;"'
    st.markdown(
        '<div style="border:1.5px solid #ff7f27; border-radius:12px; overflow:hidden; background:#fff; '
        'color:#1a1a1a; font-size:13px;"><table style="width:100%; border-collapse:collapse;">'
        f'<tr><th {th}>Tier</th><th {th}>Count</th><th {th}>Share</th><th {th}>Members</th></tr>'
        + "".join(rows) + "</table></div>", unsafe_allow_html=True)


st.markdown(f"""
<div style="background:#fff6ef; border:1.5px solid {ORANGE}; border-radius:12px; padding:12px 16px;
            color:{DARK}; font-size:15px; margin-bottom:14px;">
Every source chain, destination chain and route is ranked by <b>{metric_name}</b> in <b>{focus}</b> and placed in a tier
by its cumulative share of activity: <b>Core Hubs</b> (first 80%), <b>Established</b> (80-95%),
<b>Low Usage</b> (95-99%) and <b>Marginal</b> (last 1%). <b>Dormant</b> entities had no transactions in {focus}
but were active in an earlier year.
</div>""", unsafe_allow_html=True)

tiers = {"Source Chains": ("source", 30, len(df)), "Destination Chains": ("destination", 30, len(df)),
         "Routes": ("route", 12, 8)}
results = {name: classify(dim) for name, (dim, _, _) in tiers.items()}

cols = st.columns(3)
for col, (name, res) in zip(cols, results.items()):
    with col:
        tier_counts_chart(res, f"{name} by Usage Tier")

for name, (dim, limit, label_top) in tiers.items():
    st.markdown(f"#### {name}")
    c1, c2 = st.columns([3, 2])
    with c1:
        priority_map(results[name], name, label_top)
    with c2:
        tier_table(results[name], limit)

# ---------------- DATA TABLE ----------------
section_box("Route Table")
wide = df.pivot_table(index=["source", "destination"], columns="year", values=metric, aggfunc="sum", fill_value=0)
wide = wide.reindex(columns=years, fill_value=0)
wide = wide.loc[wide.sum(axis=1).sort_values(ascending=False).index].reset_index()
ycols = [str(y) for y in years]
wide.columns = ["Source", "Destination"] + ycols

q = st.text_input("Search chain", "", placeholder="Filter by source or destination name")
if q.strip():
    mask = (wide["Source"].str.contains(q.strip(), case=False, regex=False)
            | wide["Destination"].str.contains(q.strip(), case=False, regex=False))
    wide = wide[mask]
st.caption(f"{metric_name} per route. Green = higher than the previous year, red = lower; "
           f"{years[0]} has no colour because it is the first year.")


def colour(row):
    out = [""] * len(row)
    for i in range(1, len(ycols)):
        a, b = row[ycols[i - 1]], row[ycols[i]]
        pos = row.index.get_loc(ycols[i])
        if b > a:
            out[pos] = "background-color:#bbf7d0; color:#14532d"
        elif b < a:
            out[pos] = "background-color:#fecaca; color:#7f1d1d"
    return out


number = "${:,.0f}" if metric == "volume" else "{:,.0f}"
styler = wide.style.apply(colour, axis=1).format({c: number for c in ycols})
st.dataframe(styler, use_container_width=True, hide_index=True, height=600)
st.download_button("Download CSV", wide.to_csv(index=False), "axelar_routes_yearly.csv", "text/csv")
