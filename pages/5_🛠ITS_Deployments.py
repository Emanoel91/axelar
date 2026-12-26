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
    page_title="ITS Deployments",
    page_icon="https://axelarscan.io/logos/logo.png",
    layout="wide"
)
st.markdown(
    """
<div style="display:flex; align-items:center; gap:15px; margin-bottom:6px;">
<img src="https://images.cryptorank.io/coins/150x150.axelar1663924228506.png" alt="Axelar" style="width:56px; height:56px; border-radius:50%;">
<h1 style="margin:0;">ITS Token Deployments</h1>
</div>
""",
    unsafe_allow_html=True
)

KPI_COLOR = "#ff7f27"
KPI_DARK = "#9a4a0c"


def kpi_card(col, label, value, sub=None, sub_color=KPI_DARK):
    """KPI card (same design as the AXL Markets tab)."""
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


# ------ SIDEBAR ---------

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

from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# =====================================================
# ITS TOKEN DEPLOYMENTS TABLE
# =====================================================

API_URL = "https://api.axelarscan.io/gmp/getITSTokenDeployments"


@st.cache_data(ttl=300)  # Cache for 5 minutes
def load_deployments():

    return get_json(API_URL)["data"]


try:

    # Load data (cached)
    data = load_deployments()

    # Create DataFrame
    df = pd.DataFrame(data)

    # Convert Timestamp
    df["Deployment Date"] = pd.to_datetime(
        df["timestamp"],
        unit="s",
        utc=True
    )

    # Rename columns
    df.rename(columns={
        "chain": "Chain",
        "symbol": "Symbol",
        "name": "Name",
        "tokenID": "Token_ID"
    }, inplace=True)

    # Keep required columns
    df = df[
        [
            "Deployment Date",
            "Chain",
            "Symbol",
            "Name",
            "Token_ID",
            "timestamp"
        ]
    ]

    # Sort by newest
    df = (
        df.sort_values(by="timestamp", ascending=False)
          .drop(columns=["timestamp"])
    )

    # Display Date
    df["Deployment Date"] = df["Deployment Date"].dt.strftime(
        "%Y-%m-%d %H:%M UTC"
    )

    st.subheader("📃Deployed Tokens Sorted by Deployment Time")

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        height=700,
        column_config={
            "Deployment Date": st.column_config.TextColumn(
                "Deployment Date",
                width="medium"
            ),
            "Chain": st.column_config.TextColumn(
                "Chain",
                width="small"
            ),
            "Symbol": st.column_config.TextColumn(
                "Symbol",
                width="small"
            ),
            "Name": st.column_config.TextColumn(
                "Name",
                width="medium"
            ),
            "Token_ID": st.column_config.TextColumn(
                "Token ID",
                width="large"
            ),
        }
    )

except Exception as e:
    st.error(f"❌ Error loading deployment data: {e}")
    st.stop()

# =====================================================
# TOKEN DEPLOYMENTS CHART
# =====================================================

st.markdown("##### Please select your desired time range:")
col1, col2, col3 = st.columns([1,1,2])

with col1:
    timeframe = st.selectbox(
        "Timeframe",
        ["Month", "Week", "Day"],
        index=0
    )

with col2:
    start_date = st.date_input(
        "Start Date",
        value=pd.Timestamp("2024-01-01").date()
    )

with col3:
    end_date = st.date_input(
        "End Date",
        value=pd.Timestamp.utcnow().date()
    )

# -----------------------------------------------------
# Prepare dataframe
# -----------------------------------------------------
st.subheader("Token Deployments Over Time")
chart_df = pd.DataFrame(data)

chart_df["Deployment Date"] = pd.to_datetime(
    chart_df["timestamp"],
    unit="s",
    utc=True
).dt.tz_localize(None)

# Filter dates
chart_df = chart_df[
    (chart_df["Deployment Date"] >= pd.Timestamp(start_date))
    &
    (chart_df["Deployment Date"] <= pd.Timestamp(end_date) + pd.Timedelta(days=1))
]

# Grouping
if timeframe == "Day":

    chart_df["Period"] = chart_df["Deployment Date"].dt.strftime("%Y-%m-%d")

elif timeframe == "Week":

    chart_df["Period"] = (
        chart_df["Deployment Date"]
        .dt.to_period("W")
        .astype(str)
    )

else:

    chart_df["Period"] = (
        chart_df["Deployment Date"]
        .dt.strftime("%Y-%m")
    )

# Count unique Token IDs
deployments = (
    chart_df
    .groupby("Period")["tokenID"]
    .nunique()
    .reset_index(name="Deployments")
)

# Plot
fig = px.bar(
    deployments,
    x="Period",
    y="Deployments",
    text="Deployments"
)

fig.update_layout(

    template="plotly_dark",

    height=450,

    xaxis_title="",

    yaxis_title="Unique Token Deployments",

    margin=dict(
        l=20,
        r=20,
        t=20,
        b=20
    ),

    showlegend=False
)

fig.update_traces(
    textposition="outside"
)

st.plotly_chart(
    fig,
    use_container_width=True
)

# =====================================================
# YEAR-OVER-YEAR BARS (months / quarters of the selected range)
# =====================================================

yoy = chart_df.copy()
yoy["year"] = yoy["Deployment Date"].dt.year
yoy["month_num"] = yoy["Deployment Date"].dt.month
yoy["quarter_num"] = yoy["Deployment Date"].dt.quarter

MONTH_LABELS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
QUARTER_LABELS = ["Q1", "Q2", "Q3", "Q4"]
YEAR_COLORS = ["#00C853", "#3F51B5", "#FF9800", "#E91E63", "#00BCD4", "#9C27B0", "#FFEB3B", "#795548"]


def yoy_bar(period_col, labels, title):
    """Clustered bars: one group per month / quarter, one bar per year (unique tokens deployed)."""
    g = yoy.groupby(["year", period_col])["tokenID"].nunique().reset_index(name="Deployments")

    if g.empty:
        st.info("No data in the selected range.")
        return

    fig = go.Figure()

    for i, year in enumerate(sorted(g["year"].unique())):
        sub = g[g["year"] == year].set_index(period_col)["Deployments"]
        values = [sub.get(n + 1) for n in range(len(labels))]      # None = no deployments data

        fig.add_trace(
            go.Bar(
                x=labels,
                y=values,
                name=str(year),
                marker_color=YEAR_COLORS[i % len(YEAR_COLORS)],
                hovertemplate="<b>%{fullData.name}</b> — %{x}<br>Deployments: %{y:,}<extra></extra>"
            )
        )

    fig.update_layout(
        title=title,
        barmode="group",
        template="plotly_dark",
        height=450,
        xaxis_title="",
        yaxis_title="Unique Token Deployments",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5, title_text=""),
        title_x=0, title_y=0.97, title_yanchor="top",
        margin=dict(l=20, r=20, t=110, b=20)
    )
    fig.update_xaxes(categoryorder="array", categoryarray=labels)

    st.plotly_chart(fig, use_container_width=True)


col1, col2 = st.columns(2)

with col1:
    yoy_bar("month_num", MONTH_LABELS, "Token Deployments by Month of Year")

with col2:
    yoy_bar("quarter_num", QUARTER_LABELS, "Token Deployments by Quarter of Year")

# =====================================================
# KPI CARDS
# =====================================================

# Total Deployments
total_deployments = len(chart_df)

# Total Unique Tokens
total_unique_tokens = chart_df["tokenID"].nunique()

# Active Chains
active_chains = chart_df["chain"].nunique()

# Average Chains per Token
avg_chains_per_token = (
    chart_df
    .groupby("tokenID")["chain"]
    .nunique()
    .mean()
)

if pd.isna(avg_chains_per_token):
    avg_chains_per_token = 0

# Latest Deployment 
if len(chart_df) > 0:
    latest_deployment = (
        chart_df["Deployment Date"]
        .max()
        .strftime("%Y-%m-%d")
    )
else:
    latest_deployment = "-"


# =====================================================
# Deployments (Last 30 Days)
# =====================================================

all_df = pd.DataFrame(data)

all_df["Deployment Date"] = pd.to_datetime(
    all_df["timestamp"],
    unit="s",
    utc=True
).dt.tz_localize(None)

today = pd.Timestamp.utcnow().tz_localize(None)
last_30_days = today - pd.Timedelta(days=30)

deployments_30d = (
    all_df[
        all_df["Deployment Date"] >= last_30_days
    ]["tokenID"]
    .nunique()
)


# =====================================================
# SHOW KPIs
# =====================================================

row1_col1, row1_col2, row1_col3 = st.columns(3)

kpi_card(row1_col1, "Total Deployments", f"{total_deployments:,}")
kpi_card(row1_col2, "Total Unique Tokens", f"{total_unique_tokens:,}")
kpi_card(row1_col3, "Active Chains", f"{active_chains:,}")

row2_col1, row2_col2, row2_col3 = st.columns(3)

kpi_card(row2_col1, "Average Chains / Token", f"{avg_chains_per_token:.2f}")
kpi_card(row2_col2, "Latest Deployment", latest_deployment)
kpi_card(row2_col3, "Deployments (Last 30 Days)", f"{deployments_30d:,}")

# =====================================================
# STACKED BAR CHARTS
# =====================================================

stack_df = chart_df.copy()

stack_df = stack_df.drop_duplicates(
    subset=["tokenID", "chain"]
)

if timeframe == "Day":

    stack_df["Period"] = stack_df["Deployment Date"].dt.strftime("%Y-%m-%d")

elif timeframe == "Week":

    stack_df["Period"] = (
        stack_df["Deployment Date"]
        .dt.to_period("W")
        .astype(str)
    )

else:

    stack_df["Period"] = (
        stack_df["Deployment Date"]
        .dt.strftime("%Y-%m")
    )

stack_summary = (
    stack_df
    .groupby(["Period", "chain"])["tokenID"]
    .nunique()
    .reset_index(name="Deployments")
)

col1, col2 = st.columns(2)

# ----------------------------------------------------
# Stacked Bar Chart
# ----------------------------------------------------

with col1:

    fig1 = px.bar(
        stack_summary,
        x="Period",
        y="Deployments",
        color="chain",
        barmode="stack",
        labels={
            "chain": "Chain",
            "Deployments": "Deployments"
        },
        title="Token Deployments by Chain"
    )

    fig1.update_layout(
        template="plotly_dark",
        height=450,
        legend_title="Chain",
        margin=dict(l=20, r=20, t=50, b=20)
    )

    st.plotly_chart(
        fig1,
        use_container_width=True
    )

# ----------------------------------------------------
# Normalized Stacked Bar Chart
# ----------------------------------------------------

with col2:

    # Calculate percentage
    normalized = stack_summary.copy()

    normalized["Percentage"] = (
        normalized["Deployments"] /
        normalized.groupby("Period")["Deployments"].transform("sum")
    ) * 100

    fig2 = px.bar(
        normalized,
        x="Period",
        y="Percentage",
        color="chain",
        barmode="stack",
        labels={
            "chain": "Chain",
            "Percentage": "Percentage (%)"
        },
        title="Normalized Token Deployments by Chain"
    )

    fig2.update_layout(
        template="plotly_dark",
        height=450,
        legend_title="Chain",
        margin=dict(l=20, r=20, t=50, b=20),
        yaxis=dict(
            range=[0, 100],
            ticksuffix="%"
        )
    )

    st.plotly_chart(
        fig2,
        use_container_width=True
    )

# =====================================================
# CUMULATIVE + PIE
# =====================================================

col1, col2 = st.columns(2)

# -----------------------------------------------------
# Cumulative Deployments by Chain
# -----------------------------------------------------

with col1:

    cumulative_df = chart_df.copy()  
    cumulative_df = cumulative_df.drop_duplicates(
        subset=["tokenID", "chain"]
    )

    cumulative_df = cumulative_df.sort_values("Deployment Date")
    cumulative = (
        cumulative_df
        .groupby(["chain", "Deployment Date"])
        .size()
        .reset_index(name="Deployments")
    )

    cumulative["Cumulative"] = (
        cumulative
        .groupby("chain")["Deployments"]
        .cumsum()
    )

    fig = px.line(
        cumulative,
        x="Deployment Date",
        y="Cumulative",
        color="chain",
        title="Cumulative Token Deployments by Chain"
    )

    fig.update_layout(
        template="plotly_dark",
        height=450,
        xaxis_title="",
        yaxis_title="Cumulative Deployments",
        legend_title="Chain"
    )

    st.plotly_chart(fig, use_container_width=True)

# -----------------------------------------------------
# Pie Chart
# -----------------------------------------------------

with col2:

    pie_df = (
        chart_df
        .drop_duplicates(["tokenID", "chain"])
        .groupby("chain")["tokenID"]
        .nunique()
        .reset_index(name="Deployments")
        .sort_values("Deployments", ascending=False)
    )

    fig = px.pie(
        pie_df,
        values="Deployments",
        names="chain",
        hole=0.45,
        title="Share of Deployments by Chain"
    )

    fig.update_layout(
        template="plotly_dark",
        height=450
    )

    fig.update_traces(
        textposition="inside",
        textinfo="percent+label"
    )

    st.plotly_chart(fig, use_container_width=True)

# =====================================================
# UNIQUE TOKENS BY CHAIN
# =====================================================

unique_chain = (
    chart_df
    .drop_duplicates(["tokenID", "chain"])
    .groupby("chain")["tokenID"]
    .nunique()
    .reset_index(name="Unique Tokens")
    .sort_values("Unique Tokens", ascending=False)
)

fig = px.bar(
    unique_chain,
    x="chain",
    y="Unique Tokens",
    text="Unique Tokens",
    title="Unique Tokens Deployed by Chain"
)

fig.update_layout(
    template="plotly_dark",
    height=500,
    xaxis_title="Chain",
    yaxis_title="Unique Tokens"
)

fig.update_traces(
    textposition="outside"
)

st.plotly_chart(
    fig,
    use_container_width=True
)

# =====================================================
# DISTRIBUTION OF TOKENS BY NUMBER OF CHAINS
# =====================================================

distribution = (
    chart_df
    .drop_duplicates(["tokenID", "chain"])
    .groupby("tokenID")["chain"]
    .nunique()
    .reset_index(name="Number of Chains")
)

distribution = (
    distribution
    .groupby("Number of Chains")
    .size()
    .reset_index(name="Tokens")
    .sort_values("Number of Chains")
)

distribution["Label"] = distribution["Number of Chains"].astype(str) + " Chain"

distribution.loc[
    distribution["Number of Chains"] > 1,
    "Label"
] = distribution["Number of Chains"].astype(str) + " Chains"

col1, col2 = st.columns(2)

# =====================================================
# DISTRIBUTION OF TOKENS BY NUMBER OF CHAINS
# =====================================================

distribution = (
    chart_df
    .drop_duplicates(["tokenID", "chain"])
    .groupby("tokenID")["chain"]
    .nunique()
    .reset_index(name="Chains")
)


def bucket(n):
    if n == 1:
        return "1 Chain"
    elif n == 2:
        return "2 Chains"
    elif 3 <= n <= 5:
        return "3–5 Chains"
    elif 6 <= n <= 10:
        return "6–10 Chains"
    elif 11 <= n <= 15:
        return "11–15 Chains"
    elif 16 <= n <= 20:
        return "16–20 Chains"
    else:
        return "20+ Chains"


distribution["Category"] = distribution["Chains"].apply(bucket)

bucket_order = [
    "1 Chain",
    "2 Chains",
    "3–5 Chains",
    "6–10 Chains",
    "11–15 Chains",
    "16–20 Chains",
    "20+ Chains"
]

bucket_df = (
    distribution
    .groupby("Category")
    .size()
    .reindex(bucket_order, fill_value=0)
    .reset_index(name="Tokens")
)

col1, col2 = st.columns(2)

# -----------------------------------------------------
# Donut Chart
# -----------------------------------------------------

with col1:

    fig = px.pie(
        bucket_df,
        names="Category",
        values="Tokens",
        hole=0.55,
        title="Distribution of Tokens by Number of Chains"
    )

    fig.update_layout(
        template="plotly_dark",
        height=450
    )

    fig.update_traces(
        textinfo="percent+label"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# -----------------------------------------------------
# Horizontal Bar
# -----------------------------------------------------

with col2:

    fig = px.bar(
        bucket_df.iloc[::-1],
        x="Tokens",
        y="Category",
        orientation="h",
        text="Tokens",
        title="Distribution of Tokens by Number of Chains"
    )

    fig.update_layout(
        template="plotly_dark",
        height=450,
        xaxis_title="Tokens",
        yaxis_title=""
    )

    fig.update_traces(
        textposition="outside"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# =====================================================
# EXACT DISTRIBUTION
# =====================================================

exact_distribution = (
    distribution
    .groupby("Chains")
    .size()
    .reset_index(name="Tokens")
    .sort_values("Chains")
)

fig = px.bar(
    exact_distribution,
    x="Chains",
    y="Tokens",
    text="Tokens",
    title="Exact Distribution of Tokens by Number of Chains"
)

fig.update_layout(
    template="plotly_dark",
    height=500,
    xaxis_title="Number of Chains",
    yaxis_title="Number of Tokens"
)

fig.update_traces(
    textposition="outside"
)

st.plotly_chart(
    fig,
    use_container_width=True
)
# =====================================================
# ALL-TIME TOKENS BY NUMBER OF CHAINS
# (NOT AFFECTED BY DATE FILTERS)
# =====================================================

st.subheader("All-Time Tokens by Number of Chains")
st.caption("This table is not affected by the selected date range.")

all_tokens = pd.DataFrame(data)
all_tokens = all_tokens.drop_duplicates(
    subset=["tokenID", "chain"]
)
 
token_summary = (
    all_tokens
    .groupby("tokenID")
    .agg(
        Symbol=("symbol", "first"),
        Name=("name", "first"),
        Number_of_Chains=("chain", "nunique"),
        Chains=("chain", lambda x: ", ".join(sorted(x.unique())))
    )
    .reset_index()
)

token_summary.rename(
    columns={
        "tokenID": "Token_ID"
    },
    inplace=True
)

token_summary = token_summary.sort_values(
    by=["Number_of_Chains", "Symbol"],
    ascending=[False, True]
).reset_index(drop=True)

st.dataframe(
    token_summary,
    use_container_width=True,
    hide_index=True,
    height=700,
    column_config={
        "Symbol": st.column_config.TextColumn(
            "Symbol",
            width="small"
        ),
        "Name": st.column_config.TextColumn(
            "Name",
            width="medium"
        ),
        "Token_ID": st.column_config.TextColumn(
            "Token ID",
            width="large"
        ),
        "Number_of_Chains": st.column_config.NumberColumn(
            "Number of Chains",
            format="%d",
            width="small"
        ),
        "Chains": st.column_config.TextColumn(
            "Chains",
            width="large"
        ),
    }
)

st.write(" ")
st.write(" ")
st.info("🔗For token deployments using Interchain Token Service (ITS), you can visit: https://interchain.axelar.dev/")
