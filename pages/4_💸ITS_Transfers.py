import streamlit as st
import pandas as pd
import requests
import time

# HTTP HELPER (browser-like headers, retries, clear errors) ----------------------
_BASE_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept": "application/json",
}


def get_json(url, params=None, timeout=60, retries=3):
    """GET a JSON payload; raises RuntimeError with the real reason on failure."""
    headers = dict(_BASE_HEADERS)
    if "axelarscan.io" in url:
        headers["Origin"] = "https://axelarscan.io"
        headers["Referer"] = "https://axelarscan.io/"
    last_err = "unknown error"
    for attempt in range(retries):
        try:
            try:
                from curl_cffi import requests as cr
                r = cr.get(url, params=params, headers=headers, timeout=timeout, impersonate="chrome")
            except ImportError:
                r = requests.get(url, params=params, headers=headers, timeout=timeout)
            if r.status_code == 200:
                return r.json()
            last_err = f"HTTP {r.status_code} for {url}"
            if r.status_code in (400, 404):
                break
        except Exception as e:
            last_err = f"{type(e).__name__}: {e}"
        time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(last_err)

import plotly.graph_objects as go
import plotly.express as px

# =====================================================
# PAGE CONFIG
# =====================================================

st.set_page_config(
    page_title="ITS Transfers",
    page_icon="https://axelarscan.io/logos/logo.png",
    layout="wide"
)

# =====================================================
# CSS
# =====================================================

st.markdown("""
<style>

.block-container{
    padding-top:2rem;
    padding-bottom:2rem;
}

[data-testid="metric-container"]{
    background:linear-gradient(145deg,#1c1c1c,#111111);
    border:1px solid rgba(255,255,255,0.05);
    padding:20px;
    border-radius:18px;
    box-shadow:0 4px 15px rgba(0,0,0,0.25);
    transition:0.25s ease;
}

[data-testid="metric-container"]:hover{
    transform:translateY(-4px);
    border:1px solid rgba(0,255,100,.35);
}

[data-testid="metric-container"] label{
    color:#9f9f9f !important;
    font-size:15px !important;
}

[data-testid="metric-container"] [data-testid="stMetricValue"]{
    color:white;
    font-size:32px;
}

</style>
""", unsafe_allow_html=True)

# =====================================================
# API URLs
# =====================================================

ITS_HUB_URL = (
    "https://api.axelarscan.io/gmp/GMPChart?"
    "contractAddress=axelar1aqcj54lzz0rk22gvqgcn8fr5tx4rzwdv5wv5j9dmnacgefvd7wzsy2j2mr"
)

ITS_SERVICE_URL = (
    "https://api.axelarscan.io/gmp/GMPChart?"
    "contractAddress=0xB5FB4BE02232B1bBA4dC8f81dc24C26980dE9e3C"
)

# =====================================================
# LOAD DATA
# =====================================================

@st.cache_data(ttl=3600)
def load_data():

    def load_contract(url, contract_name):

        data = get_json(url, timeout=30)["data"]

        df = pd.DataFrame(data)

        df["timestamp"] = pd.to_datetime(
            df["timestamp"],
            unit="ms"
        )

        df = df[
            [
                "timestamp",
                "volume",
                "num_txs"
            ]
        ]

        df["contract"] = contract_name

        return df

    hub = load_contract(
        ITS_HUB_URL,
        "Axelar ITS Hub"
    )

    its = load_contract(
        ITS_SERVICE_URL,
        "Interchain Token Service"
    )

    df = pd.concat(
        [
            hub,
            its
        ],
        ignore_index=True
    )

    return df


try:
    df = load_data()
except Exception as e:
    st.error(f"❌ Could not load data from Axelarscan: {e}")
    st.stop()

# =====================================================
# SIDEBAR
# =====================================================

st.sidebar.markdown(
    """
    <style>
    .sidebar-footer {
        position: fixed;
        bottom: 20px;
        width: 250px;
        font-size: 13px;
        color: gray;
        margin-left: 5px; # -- MOVE LEFT
        text-align: left;  
    }
    .sidebar-footer img {
        width: 16px;
        height: 16px;
        vertical-align: middle;
        border-radius: 50%;
        margin-right: 5px;
    }
    .sidebar-footer a {
        color: gray;
        text-decoration: none;
    }
    </style>

    <div class="sidebar-footer">
        <div>
            <a href="https://x.com/axelar" target="_blank">
                <img src="https://img.cryptorank.io/coins/axelar1663924228506.png" alt="Axelar Logo">
                Powered by Axelar
            </a>
        </div>
        <div style="margin-top: 5px;">
            <a href="https://x.com/0xeman_raz" target="_blank">
                <img src="https://pbs.twimg.com/profile_images/2060406047391559681/sA9zPNKM_400x400.jpg" alt="Eman Raz">
                Built by Eman Raz
            </a>
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

# =====================================================
# PRESENTATION HELPERS
# =====================================================

KPI_COLOR = "#ff7f27"
KPI_DARK = "#9a4a0c"
POS_COLOR, NEG_COLOR = "#16a34a", "#dc2626"


def kpi_card(col, label, value, sub=None, sub_color=KPI_DARK):
    """KPI card (same design as the AXL Markets tab); `sub` is the footnote under the value."""
    sub_html = (f'<div style="font-size:14px; font-weight:700; color:{sub_color}; margin-top:2px;">{sub}</div>'
                if sub else '<div style="font-size:14px; margin-top:2px;">&nbsp;</div>')
    col.markdown(
        f"""
<div style="background:linear-gradient(180deg,#fff6ef 0%,#ffe6d3 100%); border:1.5px solid {KPI_COLOR};
            border-left:6px solid {KPI_COLOR}; border-radius:14px; padding:14px 16px; margin-bottom:14px;
            box-shadow:0 2px 8px rgba(255,127,39,0.20); min-height:118px;">
  <div style="font-size:14px; font-weight:700; color:{KPI_DARK};">{label}</div>
  <div style="font-size:28px; font-weight:800; color:#1a1a1a; line-height:1.25; word-break:break-word;">{value}</div>
  {sub_html}
</div>
""",
        unsafe_allow_html=True,
    )


def delta_sub(delta, label):
    """Footnote (text, colour) for a % change; (None, ...) when it cannot be computed."""
    if delta is None:
        return None, KPI_DARK
    arrow = "▲" if delta > 0 else "▼" if delta < 0 else "●"
    color = POS_COLOR if delta > 0 else NEG_COLOR if delta < 0 else "#6b7280"
    return f"{arrow} {delta:+.2f}% vs {label}", color


# =====================================================
# TITLE
# =====================================================

st.markdown(
    """
<div style="display:flex; align-items:center; gap:15px; margin-bottom:6px;">
<img src="https://images.cryptorank.io/coins/150x150.axelar1663924228506.png" alt="Axelar" style="width:56px; height:56px; border-radius:50%;">
<h1 style="margin:0;">ITS Token Transfers</h1>
</div>
""",
    unsafe_allow_html=True
)

# =====================================================
# FILTERS
# =====================================================

col1, col2, col3 = st.columns(3)

with col1:

    timeframe = st.selectbox(
        "Timeframe",
        [
            "Month",
            "Week",
            "Day"
        ]
    )

with col2:

    start_date = st.date_input(
        "Start Date",
        df["timestamp"].min().date()
    )

with col3:

    end_date = st.date_input(
        "End Date",
        df["timestamp"].max().date()
    )

# =====================================================
# FILTER DATA
# =====================================================

df = df[
    (
        df["timestamp"] >=
        pd.to_datetime(start_date)
    )
    &
    (
        df["timestamp"] <=
        pd.to_datetime(end_date)
    )
].copy()

# =====================================================
# CREATE PERIOD
# =====================================================

if timeframe == "Day":

    df["period"] = df["timestamp"]

elif timeframe == "Week":

    df["period"] = (
        df["timestamp"]
        .dt
        .to_period("W")
        .apply(lambda r: r.start_time)
    )

else:

    df["period"] = (
        df["timestamp"]
        .dt
        .to_period("M")
        .apply(lambda r: r.start_time)
    )

# =====================================================
# COLOR MAP
# =====================================================

COLOR_MAP = {
    "Interchain Token Service": "#00C853",
    "Axelar ITS Hub": "#3F51B5"
}

# =====================================================
# KPI CALCULATIONS
# =====================================================

total_volume = df["volume"].sum()

total_transactions = int(df["num_txs"].sum())

avg_volume_per_tx = (
    total_volume /
    max(total_transactions, 1)
)

# =====================================================
# KPI ROW
# =====================================================

col1, col2, col3 = st.columns(3)

kpi_card(col1, "Total Volume", f"${total_volume:,.2f}")
kpi_card(col2, "Total Transactions", f"{total_transactions:,}")
kpi_card(col3, "Average Volume per Transaction", f"${avg_volume_per_tx:,.2f}")

# =====================================================
# TIME SERIES DATA
# =====================================================

time_contract = (
    df.groupby(
        [
            "period",
            "contract"
        ]
    )
    .agg(
        volume=("volume", "sum"),
        num_txs=("num_txs", "sum")
    )
    .reset_index()
)

# =====================================================
# ROW 2
# Transactions by Contract Over Time
# =====================================================

left, right = st.columns(2)

with left:

    fig = go.Figure()

    for contract in [
        "Interchain Token Service",
        "Axelar ITS Hub"
    ]:

        temp = time_contract[
            time_contract["contract"] == contract
        ]

        fig.add_trace(

            go.Bar(

                x=temp["period"],
                y=temp["num_txs"],

                name=contract,

                marker_color=COLOR_MAP[contract],

                hovertemplate=
                "<b>%{fullData.name}</b><br>" +
                "Date: %{x}<br>" +
                "Transactions: %{y:,}<extra></extra>"

            )

        )

    fig.update_layout(

        title="Transactions by Contract Over Time",

        barmode="stack",

        xaxis_title="",

        yaxis_title="Transactions",

        legend=dict(
            orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5, title_text=""
        ),

        title_x=0,
        title_y=0.97,
        title_yanchor="top",
        margin=dict(t=110),

        template="plotly_dark",

        height=500

    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# =====================================================
# Volume by Contract Over Time
# =====================================================

with right:

    fig = go.Figure()

    for contract in [
        "Interchain Token Service",
        "Axelar ITS Hub"
    ]:

        temp = time_contract[
            time_contract["contract"] == contract
        ]

        fig.add_trace(

            go.Bar(

                x=temp["period"],

                y=temp["volume"],

                name=contract,

                marker_color=COLOR_MAP[contract],

                hovertemplate=
                "<b>%{fullData.name}</b><br>" +
                "Date: %{x}<br>" +
                "Volume: $%{y:,.2f}<extra></extra>"

            )

        )

    fig.update_layout(

        title="Volume by Contract Over Time",

        barmode="stack",

        xaxis_title="",

        yaxis_title="Volume ($)",

        legend=dict(
            orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5, title_text=""
        ),

        title_x=0,
        title_y=0.97,
        title_yanchor="top",
        margin=dict(t=110),

        template="plotly_dark",

        height=500

    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# =====================================================
# CONTRACT SUMMARY
# =====================================================

contract_summary = (
    df.groupby("contract")
    .agg(
        volume=("volume", "sum"),
        num_txs=("num_txs", "sum")
    )
    .reset_index()
)

# =====================================================
# ROW 3
# PIE CHARTS (small slices are collapsed into "Others")
# =====================================================

left, right = st.columns(2)


def collapsed_pie(column, title, hover_name, hover_fmt, min_pct=3.0):
    d = contract_summary[["contract", column]].copy()
    total = d[column].sum()
    if total > 0:
        small = (d[column] / total * 100) < min_pct
        if small.sum() > 1:          # collapse only when there are at least two small slices
            others = d.loc[small, column].sum()
            d = pd.concat([d[~small], pd.DataFrame({"contract": ["Others"], column: [others]})],
                          ignore_index=True)

    fig = go.Figure(
        go.Pie(
            labels=d["contract"],
            values=d[column],
            hole=0,
            marker=dict(colors=[COLOR_MAP.get(c, "#9E9E9E") for c in d["contract"]]),
            textinfo="percent",
            textposition="inside",
            hovertemplate=
            "<b>%{label}</b><br>" +
            f"{hover_name}: {hover_fmt}<br>" +
            "Share: %{percent}<extra></extra>"
        )
    )

    fig.update_layout(
        title=title,
        template="plotly_dark",
        height=500,
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
        title_x=0, title_y=0.97, title_yanchor="top",
        margin=dict(t=110),
    )

    st.plotly_chart(fig, use_container_width=True)


with left:
    collapsed_pie("volume", "Volume Share by Contract", "Volume", "$%{value:,.2f}")

with right:
    collapsed_pie("num_txs", "Transaction Share by Contract", "Transactions", "%{value:,}")

# =====================================================
# PREPARE DATA FOR LAST ROW
# =====================================================

total_time = (
    df.groupby("period")
    .agg(
        volume=("volume", "sum"),
        num_txs=("num_txs", "sum")
    )
    .reset_index()
)

total_time = total_time.sort_values("period")

total_time["avg_volume_per_tx"] = (
    total_time["volume"] /
    total_time["num_txs"].replace(0, 1)
)

# =====================================================
# ROW 4
# =====================================================

left, right = st.columns(2)

# =====================================================
# Volume & Transactions Over Time
# =====================================================

with left:

    fig = go.Figure()

    # -------------------------------
    # BAR : Volume
    # -------------------------------

    fig.add_trace(

        go.Bar(

            x=total_time["period"],

            y=total_time["volume"],

            name="Volume",

            marker_color="#00C853",

            hovertemplate=
            "<b>Date:</b> %{x}<br>"
            "<b>Volume:</b> $%{y:,.2f}"
            "<extra></extra>"

        )

    )

    # -------------------------------
    # LINE : Transactions
    # -------------------------------

    fig.add_trace(

        go.Scatter(

            x=total_time["period"],

            y=total_time["num_txs"],

            mode="lines+markers",

            name="Transactions",

            line=dict(
                color="#3F51B5",
                width=3
            ),

            marker=dict(
                size=7
            ),

            yaxis="y2",

            hovertemplate=
            "<b>Date:</b> %{x}<br>"
            "<b>Transactions:</b> %{y:,}"
            "<extra></extra>"

        )

    )

    fig.update_layout(

        title="Volume & Transactions Over Time",

        template="plotly_dark",

        height=520,

        hovermode="x unified",

        legend=dict(
            orientation="h",
            y=1.08,
            x=0
        ),

        xaxis=dict(
            title=""
        ),

        yaxis=dict(
            title="Volume ($)",
            showgrid=True,
            zeroline=False
        ),

        yaxis2=dict(
            title="Transactions",
            overlaying="y",
            side="right",
            showgrid=False,
            zeroline=False
        )

    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# =====================================================
# Average Volume per Transaction
# =====================================================

with right:

    fig = go.Figure()

    fig.add_trace(

        go.Scatter(

            x=total_time["period"],

            y=total_time["avg_volume_per_tx"],

            mode="lines+markers",

            name="Average Volume",

            line=dict(
                color="#00C853",
                width=3
            ),

            marker=dict(
                size=7
            ),

            hovertemplate=
            "<b>Date:</b> %{x}<br>"
            "<b>Average:</b> $%{y:,.2f}"
            "<extra></extra>"

        )

    )

    fig.update_layout(

        title="Average Volume per Transaction",

        template="plotly_dark",

        height=520,

        hovermode="x unified",

        showlegend=False,

        xaxis=dict(
            title=""
        ),

        yaxis=dict(
            title="Average Volume ($)",
            zeroline=False
        )

    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# =====================================================
# YEAR-OVER-YEAR BARS (months / quarters of the selected range)
# =====================================================

yoy = df.copy()
yoy["year"] = yoy["timestamp"].dt.year
yoy["month_num"] = yoy["timestamp"].dt.month
yoy["quarter_num"] = yoy["timestamp"].dt.quarter

MONTH_LABELS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
QUARTER_LABELS = ["Q1", "Q2", "Q3", "Q4"]
YEAR_COLORS = ["#00C853", "#3F51B5", "#FF9800", "#E91E63", "#00BCD4", "#9C27B0", "#FFEB3B", "#795548"]


def yoy_bar(period_col, labels, value_col, title, ytitle, money):
    """Clustered bars: one group per month / quarter, one bar per year."""
    g = yoy.groupby(["year", period_col])[value_col].sum().reset_index()

    if g.empty:
        st.info("No data in the selected range.")
        return

    fig = go.Figure()

    for i, year in enumerate(sorted(g["year"].unique())):
        sub = g[g["year"] == year].set_index(period_col)[value_col]
        values = [sub.get(n + 1) for n in range(len(labels))]      # None = no data for that month / quarter

        fig.add_trace(
            go.Bar(
                x=labels,
                y=values,
                name=str(year),
                marker_color=YEAR_COLORS[i % len(YEAR_COLORS)],
                hovertemplate=
                "<b>%{fullData.name}</b> — %{x}<br>" +
                (f"{ytitle}: $%{{y:,.2f}}" if money else f"{ytitle}: %{{y:,}}") +
                "<extra></extra>"
            )
        )

    fig.update_layout(
        title=title,
        barmode="group",
        xaxis_title="",
        yaxis_title=ytitle + (" ($)" if money else ""),
        template="plotly_dark",
        height=500,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5, title_text=""),
        title_x=0, title_y=0.97, title_yanchor="top",
        margin=dict(t=110),
    )
    fig.update_xaxes(categoryorder="array", categoryarray=labels)

    st.plotly_chart(fig, use_container_width=True)


left, right = st.columns(2)

with left:
    yoy_bar("month_num", MONTH_LABELS, "volume", "Volume by Month of Year", "Volume", True)

with right:
    yoy_bar("month_num", MONTH_LABELS, "num_txs", "Transactions by Month of Year", "Transactions", False)

left, right = st.columns(2)

with left:
    yoy_bar("quarter_num", QUARTER_LABELS, "volume", "Volume by Quarter of Year", "Volume", True)

with right:
    yoy_bar("quarter_num", QUARTER_LABELS, "num_txs", "Transactions by Quarter of Year", "Transactions", False)

# =====================================================
# DAILY ACTIVITY DISTRIBUTION (days per year in each volume / transaction class)
# =====================================================

st.markdown(
    f"""
<div style="background:linear-gradient(180deg,#fff6ef 0%,#ffe6d3 100%); border:1.5px solid {KPI_COLOR};
            border-left:6px solid {KPI_COLOR}; border-radius:14px; padding:14px 18px; margin:18px 0 14px 0;
            box-shadow:0 2px 8px rgba(255,127,39,0.20); font-size:26px; font-weight:800; color:#1a1a1a;">
Daily Activity Distribution
</div>
""",
    unsafe_allow_html=True,
)

dist = df.copy()
dist["day"] = dist["timestamp"].dt.floor("D")
dist = dist.groupby("day")[["volume", "num_txs"]].sum()
if not dist.empty:                                   # days without any record count as zero-activity days
    dist = dist.reindex(pd.date_range(dist.index.min(), dist.index.max()), fill_value=0)
dist["year"] = dist.index.year.astype(str)

VOL_BINS = [-float("inf"), 1e5, 1e6, 1e7, 1e8, float("inf")]
VOL_LABELS = ["V<=100k$", "100k$<V<=1M$", "1M$<V<=10M$", "10M$<V<=100M$", "V>100M$"]
TX_BINS = [-float("inf"), 1e3, 2e3, 5e3, 1e4, float("inf")]
TX_LABELS = ["n<=1k", "1k<n<=2k", "2k<n<=5k", "5k<n<=10k", "n>10k"]


def days_table(value_col, bins, labels):
    """Number of days per year (rows) falling in each class (columns), classes in the given order."""
    cls = pd.cut(dist[value_col], bins=bins, labels=labels, right=True)
    return pd.crosstab(dist["year"], cls).reindex(columns=labels, fill_value=0).sort_index()


def days_bar(table, title, xtitle):
    fig = go.Figure()
    for i, year in enumerate(table.index):
        fig.add_trace(go.Bar(x=list(table.columns), y=table.loc[year].values, name=str(year),
                             marker_color=YEAR_COLORS[i % len(YEAR_COLORS)]))
    fig.update_layout(
        title=title, barmode="group", template="plotly_dark", height=450,
        xaxis_title=xtitle, yaxis_title="Number of Days",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5, title_text=""),
        title_x=0, title_y=0.97, title_yanchor="top", margin=dict(t=110),
    )
    fig.update_xaxes(categoryorder="array", categoryarray=list(table.columns))
    st.plotly_chart(fig, use_container_width=True)


def days_heatmap(table, title, xtitle, colorscale):
    fig = go.Figure(
        data=go.Heatmap(
            z=table.values, x=list(table.columns), y=list(table.index),
            colorscale=colorscale, colorbar_title="Days",
            text=table.values, texttemplate="%{text}",
            hovertemplate="Year: %{y}<br>%{x}<br>Days: %{z}<extra></extra>",
        )
    )
    fig.update_layout(title=title, xaxis_title=xtitle, yaxis_title="Year", template="plotly_dark", height=450,
                      title_x=0, margin=dict(t=70))
    fig.update_yaxes(type="category")
    st.plotly_chart(fig, use_container_width=True)


if dist.empty:
    st.info("No data in the selected range.")
else:
    vol_days = days_table("volume", VOL_BINS, VOL_LABELS)
    tx_days = days_table("num_txs", TX_BINS, TX_LABELS)

    left, right = st.columns(2)
    with left:
        days_bar(vol_days, "Number of Days by Daily Volume Range", "Daily Volume")
    with right:
        days_bar(tx_days, "Number of Days by Daily Transactions Range", "Daily Transactions")

    left, right = st.columns(2)
    with left:
        days_heatmap(vol_days, "Days by Daily Volume Range — Heatmap", "Daily Volume", "Oranges")
    with right:
        days_heatmap(tx_days, "Days by Daily Transactions Range — Heatmap", "Daily Transactions", "Blues")

# ===================================================================== Part 2 ==============================================================================================
# =====================================================
# GLOBAL KPI (NOT AFFECTED BY FILTERS)
# =====================================================

st.info(
    "⚠️ These KPIs are calculated using the complete historical dataset from both Axelar ITS APIs and are NOT affected by the selected Start Date, End Date, or Timeframe."
)

# ==========================================================
# API URLs
# ==========================================================

URLS = [
    "https://api.axelarscan.io/gmp/GMPChart?contractAddress=axelar1aqcj54lzz0rk22gvqgcn8fr5tx4rzwdv5wv5j9dmnacgefvd7wzsy2j2mr",
    "https://api.axelarscan.io/gmp/GMPChart?contractAddress=0xB5FB4BE02232B1bBA4dC8f81dc24C26980dE9e3C"
]


# ==========================================================
# Load Data
# ==========================================================

@st.cache_data(ttl=3600)
def load_data():

    dfs = []

    for url in URLS:

        data = get_json(url)["data"]

        df = pd.DataFrame(data)

        df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")

        dfs.append(df)

    # Merge two contracts
    df = pd.concat(dfs)

    df = (
        df.groupby("timestamp", as_index=False)
        .agg(
            volume=("volume", "sum"),
            num_txs=("num_txs", "sum"),
        )
        .sort_values("timestamp")
    )

    # ------------------------------------------------------
    # Fill Missing Dates
    # ------------------------------------------------------

    df = (
        df.set_index("timestamp")
          .resample("D")
          .sum()
          .fillna(0)
          .reset_index()
    )

    return df


try:
    df = load_data()
except Exception as e:
    st.error(f"❌ Could not load data from Axelarscan: {e}")
    st.stop()

# ==========================================================
# Historical KPIs
# ==========================================================

ath_volume_row = df.loc[df["volume"].idxmax()]
ath_volume = ath_volume_row["volume"]
ath_volume_date = ath_volume_row["timestamp"].strftime("%Y-%m-%d")

ath_tx_row = df.loc[df["num_txs"].idxmax()]
ath_tx = int(ath_tx_row["num_txs"])
ath_tx_date = ath_tx_row["timestamp"].strftime("%Y-%m-%d")


# ==========================================================
# Average (Last 30 Days)
# ==========================================================

avg_volume = df["volume"].tail(30).mean()
avg_tx = df["num_txs"].tail(30).mean()


# ==========================================================
# Helper Functions
# ==========================================================

def current_period(series, days):
    return series.tail(days).sum()


def previous_period(series, days):
    return series.iloc[-2 * days:-days].sum()


def pct_change(current, previous):

    if previous == 0:
        return None

    return ((current - previous) / previous) * 100


def delta_string(delta):

    if delta is None:
        return "N/A"

    return f"{delta:+.2f}%"


# ==========================================================
# Recent Activity
# ==========================================================

last7_volume = current_period(df["volume"], 7)
prev7_volume = previous_period(df["volume"], 7)

last30_volume = current_period(df["volume"], 30)
prev30_volume = previous_period(df["volume"], 30)

last7_tx = current_period(df["num_txs"], 7)
prev7_tx = previous_period(df["num_txs"], 7)

last30_tx = current_period(df["num_txs"], 30)
prev30_tx = previous_period(df["num_txs"], 30)


vol7_delta = pct_change(last7_volume, prev7_volume)
vol30_delta = pct_change(last30_volume, prev30_volume)

tx7_delta = pct_change(last7_tx, prev7_tx)
tx30_delta = pct_change(last30_tx, prev30_tx)

# ==========================================================
# Row 1
# ==========================================================

col1, col2, col3, col4 = st.columns(4)

kpi_card(col1, "ATH Volume", f"${ath_volume:,.2f}", ath_volume_date)
kpi_card(col2, "ATH Transactions", f"{ath_tx:,}", ath_tx_date)
kpi_card(col3, "Avg Daily Volume (30D)", f"${avg_volume:,.2f}")
kpi_card(col4, "Avg Daily Transactions (30D)", f"{avg_tx:,.0f}")

# ==========================================================
# Row 2
# ==========================================================

col1, col2, col3, col4 = st.columns(4)

kpi_card(col1, "7D Volume", f"${last7_volume:,.2f}", *delta_sub(vol7_delta, "previous 7D"))
kpi_card(col2, "30D Volume", f"${last30_volume:,.2f}", *delta_sub(vol30_delta, "previous 30D"))
kpi_card(col3, "7D Transactions", f"{last7_tx:,}", *delta_sub(tx7_delta, "previous 7D"))
kpi_card(col4, "30D Transactions", f"{last30_tx:,}", *delta_sub(tx30_delta, "previous 30D"))
