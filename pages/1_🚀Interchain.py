import streamlit as st
import pandas as pd
import requests
import time
import plotly.graph_objects as go
import plotly.express as px

# ------ PAGE CONFIG ------------------------------------------------

st.set_page_config(
    page_title="Axelar Mega Dashboard",
    page_icon="https://axelarscan.io/logos/logo.png",
    layout="wide"
)

# ------ CSS ------------------------------------------------

st.markdown("""
<style>
.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
}

[data-testid="metric-container"] {
    background: linear-gradient(145deg, #1c1c1c, #111111);
    border: 1px solid rgba(255,255,255,0.05);
    padding: 20px;
    border-radius: 18px;
    box-shadow: 0 4px 15px rgba(0,0,0,0.25);
    transition: 0.25s ease;
}

[data-testid="metric-container"]:hover {
    transform: translateY(-4px);
    border: 1px solid rgba(255,116,0,0.35);
    box-shadow: 0 8px 24px rgba(255,116,0,0.15);
}

[data-testid="metric-container"] label {
    color: #9f9f9f !important;
    font-size: 15px !important;
}

[data-testid="metric-container"] [data-testid="stMetricValue"] {
    color: white;
    font-size: 32px;
}
</style>
""", unsafe_allow_html=True)

# --------- PRESENTATION HELPERS ------------------------------------------------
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


def section_box(title):
    """Full-width box in the KPI-card style used as a section title."""
    st.markdown(
        f"""
<div style="background:linear-gradient(180deg,#fff6ef 0%,#ffe6d3 100%); border:1.5px solid {KPI_COLOR};
            border-left:6px solid {KPI_COLOR}; border-radius:14px; padding:14px 18px; margin:18px 0 14px 0;
            box-shadow:0 2px 8px rgba(255,127,39,0.20); font-size:26px; font-weight:800; color:#1a1a1a;">
{title}
</div>
""",
        unsafe_allow_html=True,
    )


def change_sub(now, prev, label="previous 30d"):
    """Footnote (text, colour) with the % change vs the previous period; (None, ...) when not computable."""
    if prev is None or pd.isna(prev) or prev == 0 or now is None or pd.isna(now):
        return None, KPI_DARK
    chg = (now - prev) / prev * 100
    arrow = "▲" if chg > 0 else "▼" if chg < 0 else "●"
    color = POS_COLOR if chg > 0 else NEG_COLOR if chg < 0 else "#6b7280"
    return f"{arrow} {chg:+.1f}% vs {label}", color


def plot(fig, selected=True):
    """Show a chart: larger title and, for charts driven by the filters, a light 'Selected Range' sub-title."""
    ttl = fig.layout.title.text if (fig.layout.title is not None and fig.layout.title.text) else ""
    if selected and ttl:
        ttl = f'{ttl}<br><sup><span style="color:#9aa0a6;">Selected Range</span></sup>'
    fig.update_layout(title=dict(text=ttl, x=0, xanchor="left", y=0.97, yanchor="top"),
                      title_font_size=20, margin=dict(t=95 if (selected or "<br>" in ttl) else 70))
    st.plotly_chart(fig, use_container_width=True)


# --------- LOAD DATA ------------------------------------------------
def _fetch_interchain():
    """Fetch the Axelarscan chart; returns (records, error_message)."""
    url = "https://api.axelarscan.io/api/interchainChart"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
        "Accept": "application/json",
        "Origin": "https://axelarscan.io",
        "Referer": "https://axelarscan.io/",
    }
    last_err = "unknown error"
    for attempt in range(3):
        try:
            try:
                from curl_cffi import requests as cr
                r = cr.get(url, headers=headers, timeout=30, impersonate="chrome")
            except ImportError:
                r = requests.get(url, headers=headers, timeout=30)

            if r.status_code != 200:
                last_err = f"HTTP {r.status_code}: {r.text[:200]}"
            else:
                payload = r.json()
                records = payload.get("data") if isinstance(payload, dict) else payload
                if isinstance(records, list) and records:
                    return records, None
                last_err = f"Unexpected response (no 'data' list): {str(payload)[:200]}"
        except Exception as e:
            last_err = f"{type(e).__name__}: {e}"
        time.sleep(1.5 * (attempt + 1))
    return None, last_err


@st.cache_data(ttl=3600, show_spinner=False)
def load_data():
    records, err = _fetch_interchain()
    if records is None:
        # raise so Streamlit does NOT cache a failed result
        raise RuntimeError(err)

    df = pd.DataFrame(records)

    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        unit="ms"
    )

    return df


try:
    df_raw = load_data()
except Exception as e:
    st.error(f"❌ Could not load data from Axelarscan: {e}")
    st.stop()

df = df_raw.copy()


# ------ SIDEBAR ------------------------------------------------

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

# ----- TITLE ------------------------------------------------

st.markdown(
    """
<div style="display:flex; align-items:center; gap:15px; margin-bottom:6px;">
<img src="https://images.cryptorank.io/coins/150x150.axelar1663924228506.png" alt="Axelar" style="width:56px; height:56px; border-radius:50%;">
<h1 style="margin:0;">Interchain Analysis</h1>
</div>
""",
    unsafe_allow_html=True
)

# ------ FILTERS ------------------------------------------------

col1, col2, col3 = st.columns(3)

with col1:
    timeframe = st.selectbox(
        "Timeframe",
        ["month", "week", "day"]
    )

with col2:
    start_date = st.date_input(
        "Start Date",
        pd.to_datetime("2025-01-01")
    )

with col3:
    end_date = st.date_input(
        "End Date",
        pd.to_datetime("2027-01-01")
    )

# --------- FILTER DATA ------------------------------------------------
df = df[
    (df["timestamp"] >= pd.to_datetime(start_date)) &
    (df["timestamp"] <= pd.to_datetime(end_date))
]

# ----------- RESAMPLE ------------------------------------------------
if timeframe == "week":

    df["period"] = (
        df["timestamp"]
        .dt
        .to_period("W")
        .apply(lambda r: r.start_time)
    )

elif timeframe == "month":

    df["period"] = (
        df["timestamp"]
        .dt
        .to_period("M")
        .apply(lambda r: r.start_time)
    )

else:
    df["period"] = df["timestamp"]

grouped = (
    df.groupby("period")
    .sum(numeric_only=True)
    .reset_index()
)

grouped["total_txs"] = (
    grouped["gmp_num_txs"] +
    grouped["transfers_num_txs"]
)

grouped["total_volume"] = (
    grouped["gmp_volume"] +
    grouped["transfers_volume"]
)

# -------------- KPIs ------------------------------------------------
# Row 1 follows the filters; rows 2 and 3 always use the last 30 days of all data (not affected by the filters).
total_txs_sel = grouped["total_txs"].sum()
total_vol_sel = grouped["total_volume"].sum()

col1, col2, col3 = st.columns(3)
kpi_card(col1, "Total Transactions", f"{total_txs_sel:,.0f}")
kpi_card(col2, "Total Volume", f"${total_vol_sel:,.0f}")
kpi_card(col3, "Average Volume per Txn", f"${total_vol_sel / max(total_txs_sel, 1):,.2f}")

_all = df_raw.copy()
_all["day"] = _all["timestamp"].dt.floor("D")
_daily = _all.groupby("day").sum(numeric_only=True)
_daily["vol"] = _daily["gmp_volume"] + _daily["transfers_volume"]
_daily["txs"] = _daily["gmp_num_txs"] + _daily["transfers_num_txs"]
_last_day = _daily.index.max()


def _window(offset):
    """30 calendar days ending `offset` x 30 days before the last data day (None if not covered by the data)."""
    end = _last_day - pd.Timedelta(days=30 * offset)
    start = end - pd.Timedelta(days=29)
    if start < _daily.index.min():
        return None
    w = _daily.reindex(pd.date_range(start, end), fill_value=0)
    return {
        "txs": w["txs"].sum(), "vol": w["vol"].sum(),
        "avg_txs": w["txs"].mean(), "avg_vol": w["vol"].mean(),
        "per_tx": w["vol"].sum() / max(w["txs"].sum(), 1), "median_vol": w["vol"].median(),
    }


cur30, prev30 = _window(0), _window(1)


def kpi30(col, label, key, fmt):
    now = cur30[key] if cur30 else None
    prev = prev30[key] if prev30 else None
    sub, color = change_sub(now, prev)
    kpi_card(col, label, "-" if now is None else fmt(now), sub, color)


_f_int = lambda v: f"{v:,.0f}"
_f_usd = lambda v: f"${v:,.0f}"
_f_usd2 = lambda v: f"${v:,.2f}"

col1, col2, col3 = st.columns(3)
kpi30(col1, "Avg Daily Transactions (30d)", "avg_txs", _f_int)
kpi30(col2, "Avg Daily Volume (30d)", "avg_vol", _f_usd)
kpi30(col3, "Avg Volume per Txn (30d)", "per_tx", _f_usd2)

col1, col2, col3 = st.columns(3)
kpi30(col1, "Total Transactions (30d)", "txs", _f_int)
kpi30(col2, "Total Volume (30d)", "vol", _f_usd)
kpi30(col3, "Median Daily Volume (30d)", "median_vol", _f_usd)

# -------------- COLORS ------------------------------------------------
GMP_COLOR = "#ff7400"
TRANSFER_COLOR = "#00a1f7"

# -------------- VOLUME (BARS, LEFT AXIS) + TRANSACTIONS (LINE, RIGHT AXIS) ----------------------------
fig_combo = go.Figure()
fig_combo.add_trace(go.Bar(
    x=grouped["period"], y=grouped["total_volume"], name="Volume", marker_color="#2563EB", yaxis="y"))
fig_combo.add_trace(go.Scatter(
    x=grouped["period"], y=grouped["total_txs"], name="Transactions", mode="lines",
    line=dict(color="#16a34a", width=2.5), yaxis="y2"))
fig_combo.update_layout(
    title="Interchain Volume & Transactions Over Time",
    template="plotly_white", height=480, hovermode="x unified",
    xaxis_title="",
    yaxis=dict(title="Volume (USD)", side="left", tickprefix="$", tickformat=".3~s"),
    yaxis2=dict(title="Transactions", side="right", overlaying="y", showgrid=False),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
)
plot(fig_combo)

# -------------- CHARTS ROW 4 ---------------------------------------------------------

col1, col2 = st.columns(2)

with col1:

    fig1 = go.Figure()

    fig1.add_bar(
        x=grouped["period"],
        y=grouped["gmp_num_txs"],
        name="GMP",
        marker_color=GMP_COLOR
    )

    fig1.add_bar(
        x=grouped["period"],
        y=grouped["transfers_num_txs"],
        name="Transfers",
        marker_color=TRANSFER_COLOR
    )

    fig1.update_layout(
        barmode="stack",
        title="Transactions Over Time"
    )

    plot(fig1)

with col2:

    fig2 = go.Figure()

    fig2.add_bar(
        x=grouped["period"],
        y=grouped["gmp_volume"],
        name="GMP",
        marker_color=GMP_COLOR
    )

    fig2.add_bar(
        x=grouped["period"],
        y=grouped["transfers_volume"],
        name="Transfers",
        marker_color=TRANSFER_COLOR
    )

    fig2.update_layout(
        barmode="stack",
        title="Volume Over Time"
    )

    plot(fig2)

# -------------- CHARTS ROW 5 (NEW) -------------------------------------------------------------------

monthly_daily = df.copy()

monthly_daily["day"] = (
    monthly_daily["timestamp"]
    .dt
    .floor("D")
)

daily_month = (
    monthly_daily.groupby("day")
    .sum(numeric_only=True)
    .reset_index()
)

daily_month["daily_volume"] = (
    daily_month["gmp_volume"] +
    daily_month["transfers_volume"]
)

daily_month["daily_txs"] = (
    daily_month["gmp_num_txs"] +
    daily_month["transfers_num_txs"]
)

daily_month["month"] = (
    pd.to_datetime(daily_month["day"])
    .dt
    .to_period("M")
    .astype(str)
)

# -------------- MONTHLY VOLUME STATS ----------------------------------------------------------------------
monthly_volume_stats = (
    daily_month
    .groupby("month")["daily_volume"]
    .agg(["max", "mean", "min"])
    .reset_index()
)

monthly_volume_stats.columns = [
    "month",
    "max_volume",
    "avg_volume",
    "min_volume"
]

# ------------ MONTHLY TX STATS ----------------------------------------------
monthly_tx_stats = (
    daily_month
    .groupby("month")["daily_txs"]
    .agg(["max", "mean", "min"])
    .reset_index()
)

monthly_tx_stats.columns = [
    "month",
    "max_txs",
    "avg_txs",
    "min_txs"
]

col1, col2 = st.columns(2)

# ----------------- VOLUME CHART -------------------------------------------
with col1:

    fig5 = go.Figure()

    fig5.add_trace(
        go.Scatter(
            x=monthly_volume_stats["month"],
            y=monthly_volume_stats["max_volume"],
            mode="lines+markers",
            name="Max Daily Volume"
        )
    )

    fig5.add_trace(
        go.Scatter(
            x=monthly_volume_stats["month"],
            y=monthly_volume_stats["avg_volume"],
            mode="lines+markers",
            name="Avg Daily Volume"
        )
    )

    fig5.add_trace(
        go.Scatter(
            x=monthly_volume_stats["month"],
            y=monthly_volume_stats["min_volume"],
            mode="lines+markers",
            name="Min Daily Volume"
        )
    )

    fig5.update_layout(
        title="Monthly Daily Volume Statistics",
        xaxis_title="Month",
        yaxis_title="Volume",
        hovermode="x unified"
    )

    plot(fig5)

# ------------ TX CHART ----------------------------------------------------
with col2:

    fig6 = go.Figure()

    fig6.add_trace(
        go.Scatter(
            x=monthly_tx_stats["month"],
            y=monthly_tx_stats["max_txs"],
            mode="lines+markers",
            name="Max Daily Tx"
        )
    )

    fig6.add_trace(
        go.Scatter(
            x=monthly_tx_stats["month"],
            y=monthly_tx_stats["avg_txs"],
            mode="lines+markers",
            name="Avg Daily Tx"
        )
    )

    fig6.add_trace(
        go.Scatter(
            x=monthly_tx_stats["month"],
            y=monthly_tx_stats["min_txs"],
            mode="lines+markers",
            name="Min Daily Tx"
        )
    )

    fig6.update_layout(
        title="Monthly Daily Transaction Statistics",
        xaxis_title="Month",
        yaxis_title="Transactions",
        hovermode="x unified"
    )

    plot(fig6)

# ------------- COHORT ANALYSIS -------------------------------------------------------

st.markdown("---")
section_box("Cohort Analysis")

cohort_df = df.copy()

# DAILY
cohort_df["day"] = (
    cohort_df["timestamp"]
    .dt
    .floor("D")
)

# MONTH COHORT
cohort_df["cohort_month"] = (
    cohort_df["timestamp"]
    .dt
    .to_period("M")
    .astype(str)
)

# DAY INDEX INSIDE MONTH
cohort_df["day_index"] = (
    cohort_df["timestamp"]
    .dt
    .day
)

# TOTAL DAILY VOLUME
cohort_daily = (
    cohort_df
    .groupby(["cohort_month", "day_index"])
    .sum(numeric_only=True)
    .reset_index()
)

cohort_daily["total_volume"] = (
    cohort_daily["gmp_volume"] +
    cohort_daily["transfers_volume"]
)

cohort_daily["total_txs"] = (
    cohort_daily["gmp_num_txs"] +
    cohort_daily["transfers_num_txs"]
)

# ------------- VOLUME COHORT ----------------------------------------
volume_pivot = cohort_daily.pivot_table(
    index="cohort_month",
    columns="day_index",
    values="total_volume",
    aggfunc="sum"
)

# ----------------- TX COHORT ----------------------------------

tx_pivot = cohort_daily.pivot_table(
    index="cohort_month",
    columns="day_index",
    values="total_txs",
    aggfunc="sum"
)

# --------- HEATMAPS ---------------------------------------------

col1, col2 = st.columns(2)

# ----------- VOLUME HEATMAP --------------------------------------
with col1:

    fig_cohort_volume = go.Figure(
        data=go.Heatmap(
            z=volume_pivot.values,
            x=volume_pivot.columns,
            y=volume_pivot.index,
            colorscale="Oranges",
            colorbar_title="Volume"
        )
    )

    fig_cohort_volume.update_layout(
        title="Monthly Cohort Heatmap — Volume",
        xaxis_title="Day of Month",
        yaxis_title="Cohort Month",
        height=500
    )

    plot(fig_cohort_volume)

# -------------- TX HEATMAP -------------------------------------------------------
with col2:

    fig_cohort_tx = go.Figure(
        data=go.Heatmap(
            z=tx_pivot.values,
            x=tx_pivot.columns,
            y=tx_pivot.index,
            colorscale="Blues",
            colorbar_title="Transactions"
        )
    )

    fig_cohort_tx.update_layout(
        title="Monthly Cohort Heatmap — Transactions",
        xaxis_title="Day of Month",
        yaxis_title="Cohort Month",
        height=500
    )

    plot(fig_cohort_tx)

# ---------- YEAR-OVER-YEAR BARS (months / quarters) -------------------------------------
yoy = df.copy()
yoy["year"] = yoy["timestamp"].dt.year.astype(str)
yoy["month_num"] = yoy["timestamp"].dt.month
yoy["quarter_num"] = yoy["timestamp"].dt.quarter
yoy["total_volume"] = yoy["gmp_volume"] + yoy["transfers_volume"]
yoy["total_txs"] = yoy["gmp_num_txs"] + yoy["transfers_num_txs"]

MONTH_LABELS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
QUARTER_LABELS = ["Q1", "Q2", "Q3", "Q4"]


def yoy_bar(period_col, labels, value_col, title, ytitle):
    """Clustered bars: one group per month / quarter, one bar per year."""
    g = yoy.groupby(["year", period_col], as_index=False)[value_col].sum()
    if g.empty:
        st.info("No data in the selected range.")
        return
    g["period"] = g[period_col].map(lambda i: labels[int(i) - 1])
    fig = px.bar(
        g, x="period", y=value_col, color="year", barmode="group",
        category_orders={"period": labels, "year": sorted(g["year"].unique())},
        labels={"period": "", value_col: ytitle, "year": "Year"}, title=title,
    )
    fig.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5,
                                  title_text=""), height=450)
    plot(fig)


col1, col2 = st.columns(2)
with col1:
    yoy_bar("month_num", MONTH_LABELS, "total_volume", "Volume by Month of Year", "Volume (USD)")
with col2:
    yoy_bar("month_num", MONTH_LABELS, "total_txs", "Transactions by Month of Year", "Transactions")

col1, col2 = st.columns(2)
with col1:
    yoy_bar("quarter_num", QUARTER_LABELS, "total_volume", "Volume by Quarter of Year", "Volume (USD)")
with col2:
    yoy_bar("quarter_num", QUARTER_LABELS, "total_txs", "Transactions by Quarter of Year", "Transactions")

# ------------- ADVANCED ANALYTICS -------------------------------------------------
st.markdown("---")
section_box("Advanced Analytics")

# ---------------- PREPARE DAILY DATA ---------------------------------------------
advanced_df = df.copy()

advanced_df["day"] = (
    advanced_df["timestamp"]
    .dt
    .floor("D")
)

daily_adv = (
    advanced_df
    .groupby("day")
    .sum(numeric_only=True)
    .reset_index()
)

# TOTALS
daily_adv["total_volume"] = (
    daily_adv["gmp_volume"] +
    daily_adv["transfers_volume"]
)

daily_adv["total_txs"] = (
    daily_adv["gmp_num_txs"] +
    daily_adv["transfers_num_txs"]
)

# ----------- ROLLING COHORT --------------------------------------
section_box("Rolling Cohort Analysis")

daily_adv["rolling_7d_volume"] = (
    daily_adv["total_volume"]
    .rolling(7)
    .mean()
)

daily_adv["rolling_30d_volume"] = (
    daily_adv["total_volume"]
    .rolling(30)
    .mean()
)

daily_adv["rolling_7d_txs"] = (
    daily_adv["total_txs"]
    .rolling(7)
    .mean()
)

daily_adv["rolling_30d_txs"] = (
    daily_adv["total_txs"]
    .rolling(30)
    .mean()
)

col1, col2 = st.columns(2)

# ----------- ROLLING VOLUME ---------------------------------------------------
with col1:

    fig_roll_vol = go.Figure()

    fig_roll_vol.add_trace(
        go.Scatter(
            x=daily_adv["day"],
            y=daily_adv["rolling_7d_volume"],
            mode="lines",
            name="7D Rolling Volume"
        )
    )

    fig_roll_vol.add_trace(
        go.Scatter(
            x=daily_adv["day"],
            y=daily_adv["rolling_30d_volume"],
            mode="lines",
            name="30D Rolling Volume"
        )
    )

    fig_roll_vol.update_layout(
        title="Rolling Volume Trend",
        xaxis_title="Date",
        yaxis_title="Volume",
        hovermode="x unified"
    )

    plot(fig_roll_vol)

# --------- ROLLING TX ------------------------------------------
with col2:

    fig_roll_tx = go.Figure()

    fig_roll_tx.add_trace(
        go.Scatter(
            x=daily_adv["day"],
            y=daily_adv["rolling_7d_txs"],
            mode="lines",
            name="7D Rolling Tx"
        )
    )

    fig_roll_tx.add_trace(
        go.Scatter(
            x=daily_adv["day"],
            y=daily_adv["rolling_30d_txs"],
            mode="lines",
            name="30D Rolling Tx"
        )
    )

    fig_roll_tx.update_layout(
        title="Rolling Transaction Trend",
        xaxis_title="Date",
        yaxis_title="Transactions",
        hovermode="x unified"
    )

    plot(fig_roll_tx)

# ----------- VOLUME STABILITY BY YEAR (not affected by the filters) ----------------------------------
STABILITY_YEARS = [2022, 2023, 2024, 2025, 2026]
STABILITY_LEVELS = [   # (CV upper bound, rating, background colour)
    (0.5, "Strong — very steady", "#bbf7d0"),
    (0.8, "Good — fairly steady", "#d9f99d"),
    (1.2, "Moderate — noticeable swings", "#fde68a"),
    (2.0, "Weak — highly variable", "#fdba74"),
    (float("inf"), "Very weak — extremely volatile", "#fca5a5"),
]


def stability_rating(cv):
    for bound, label, color in STABILITY_LEVELS:
        if cv < bound:
            return label, color
    return STABILITY_LEVELS[-1][1:]


_sd = df_raw.copy()
_sd["day"] = _sd["timestamp"].dt.floor("D")
_sd = _sd.groupby("day").sum(numeric_only=True)
_sd["vol"] = _sd["gmp_volume"] + _sd["transfers_volume"]
_sd = _sd.reindex(pd.date_range(_sd.index.min(), _sd.index.max()), fill_value=0)

stab_rows = []
for _y in STABILITY_YEARS:
    _v = _sd.loc[_sd.index.year == _y, "vol"]
    if len(_v) >= 2 and _v.mean() > 0:
        _cv = _v.std() / _v.mean()
        _label, _color = stability_rating(_cv)
        stab_rows.append({"year": str(_y), "days": len(_v), "avg": _v.mean(), "std": _v.std(),
                          "cv": _cv, "label": _label, "color": _color})
    else:
        stab_rows.append({"year": str(_y), "days": len(_v), "avg": None, "std": None,
                          "cv": None, "label": "No data", "color": "#e5e7eb"})

STAB_H = 450          # chart height; the table block below has the same total height
STAB_TOP = 95         # chart title area (px); the table has a heading block of the same height

col1, col2 = st.columns(2)

with col1:
    _ok = [r for r in stab_rows if r["cv"] is not None]
    fig_stab = go.Figure(
        go.Bar(
            x=[r["year"] for r in _ok], y=[r["cv"] for r in _ok],
            marker_color=[r["color"] for r in _ok], marker_line_color="#6b7280", marker_line_width=1,
            text=[f"{r['cv']:.2f}" for r in _ok], textposition="outside", cliponaxis=False,
            hovertemplate="Year: %{x}<br>CV: %{y:.3f}<extra></extra>",
        )
    )
    fig_stab.update_layout(
        title='Volume Stability by Year<br><sup><span style="color:#9aa0a6;">'
              'Coefficient of variation of daily volume (std / mean) — not affected by the filters</span></sup>',
        xaxis_title="Year", yaxis_title="Coefficient of Variation", height=STAB_H, showlegend=False,
    )
    fig_stab.update_xaxes(type="category")
    plot(fig_stab, selected=False)

with col2:
    _rows_html = "".join(
        f"<tr><td><b>{r['year']}</b></td><td>{r['days']:,}</td>"
        f"<td>{'-' if r['avg'] is None else '$' + format(r['avg'], ',.0f')}</td>"
        f"<td>{'-' if r['std'] is None else '$' + format(r['std'], ',.0f')}</td>"
        f"<td><b>{'-' if r['cv'] is None else format(r['cv'], '.2f')}</b></td>"
        f"<td><span style='background:{r['color']}; color:#1a1a1a; padding:3px 10px; border-radius:999px; "
        f"font-size:13px; font-weight:600; white-space:nowrap;'>{r['label']}</span></td></tr>"
        for r in stab_rows
    )
    st.markdown(
        f"""
<div style="height:{STAB_TOP}px;">
  <div style="font-size:20px; font-weight:600; line-height:1.3; padding-top:6px;">Volume Stability Table</div>
  <div style="font-size:13px; color:#9aa0a6; margin-top:2px;">Same values as the chart — not affected by the filters</div>
</div>
<div style="height:{STAB_H - STAB_TOP}px; overflow:auto;">
<table style="width:100%; height:100%; border-collapse:collapse; font-size:14px;">
  <thead><tr style="text-align:left; border-bottom:2px solid rgba(128,128,128,0.45);">
    <th>Year</th><th>Days</th><th>Avg Daily Volume</th><th>Std Dev</th><th>CV</th><th>Volume Stability</th>
  </tr></thead>
  <tbody style="line-height:1.2;">{_rows_html}</tbody>
</table>
</div>
<style>tbody tr {{ border-bottom:1px solid rgba(128,128,128,0.25); }} th, td {{ padding:4px 8px; }}</style>
""",
        unsafe_allow_html=True,
    )

st.caption("CV = standard deviation / mean of daily volume (days without records count as zero). "
           "Rating: CV < 0.5 Strong, < 0.8 Good, < 1.2 Moderate, < 2.0 Weak, otherwise Very weak. "
           "The current year is incomplete, so its CV uses fewer days.")

# ----------- VOLUME DECAY COHORT ---------------------------------------------------
section_box("Volume Decay Cohort")
volume_decay = daily_adv.copy()
peak_volume = volume_decay["total_volume"].max()
volume_decay["decay_pct"] = (
    volume_decay["total_volume"] / peak_volume
) * 100

fig_decay = go.Figure()

fig_decay.add_trace(
    go.Scatter(
        x=volume_decay["day"],
        y=volume_decay["decay_pct"],
        mode="lines+markers",
        name="Volume Decay %"
    )
)

fig_decay.update_layout(
    title="Volume Decay From Historical Peak",
    xaxis_title="Date",
    yaxis_title="% Of Peak Volume",
    hovermode="x unified"
)

plot(fig_decay)

# ------------ WEEKDAY ANALYSIS --------------------------------------
section_box("Weekday Analysis")

# ------------ PREPARE DATA ----------------------------------------
weekday_df = df.copy()
weekday_df["weekday"] = (
    weekday_df["timestamp"]
    .dt
    .day_name()
)

weekday_order = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday"
]

# ---------- DAILY AGGREGATION --------------------------------------

weekday_daily = (
    weekday_df
    .groupby([
        weekday_df["timestamp"].dt.floor("D"),
        "weekday"
    ])
    .sum(numeric_only=True)
    .reset_index()
)
# ----- TOTALS -----------------------------------------------
weekday_daily["daily_volume"] = (
    weekday_daily["gmp_volume"] +
    weekday_daily["transfers_volume"]
)

weekday_daily["daily_txs"] = (
    weekday_daily["gmp_num_txs"] +
    weekday_daily["transfers_num_txs"]
)

# ----------- AVERAGES ----------------------------------------

avg_volume_weekday = (
    weekday_daily
    .groupby("weekday")["daily_volume"]
    .mean()
    .reindex(weekday_order)
    .reset_index()
)

avg_tx_weekday = (
    weekday_daily
    .groupby("weekday")["daily_txs"]
    .mean()
    .reindex(weekday_order)
    .reset_index()
)
# -------------- BEAUTIFUL NUMBER FORMAT -------------------------------
def human_format(num):

    if num >= 1_000_000_000:
        return f"{num/1_000_000_000:.2f}B"

    elif num >= 1_000_000:
        return f"{num/1_000_000:.2f}M"

    elif num >= 1_000:
        return f"{num/1_000:.2f}K"

    return f"{num:.2f}"

# --------- COLOR FUNCTION -------------------------------------
def generate_colors(values):
    max_value = values.max()
    min_value = values.min()
    colors = []
    for v in values:
        if v == max_value:
            colors.append("#90faae")  # GREEN

        elif v == min_value:
            colors.append("#ec9085")  # RED

        else:
            colors.append("#ff9951")  # ORANGE

    return colors

# ----- ADD LABELS -------------------------------------------
avg_volume_weekday["label"] = (
    avg_volume_weekday["daily_volume"]
    .apply(human_format)
)

avg_tx_weekday["label"] = (
    avg_tx_weekday["daily_txs"]
    .apply(human_format)
)


# -------- COLUMNS ----------------------------------------------------


col1, col2 = st.columns(2)

# ---------- VOLUME CHART ----------------------------------------------

with col1:

    fig_volume = px.bar(

        avg_volume_weekday,

        x="weekday",
        y="daily_volume",

        text="label"
    )

    fig_volume.update_traces(

        marker_color=generate_colors(
            avg_volume_weekday["daily_volume"]
        ),

        textposition="outside",

        textfont_size=13,

        marker_line_width=0,

        cliponaxis=False
    )

    fig_volume.update_layout(

        title="Average Volume by Weekday",

        xaxis_title="Weekday",
        yaxis_title="Average Volume",

        template="plotly_dark",

        showlegend=False,

        height=500,

        yaxis=dict(
            range=[
                0,
                avg_volume_weekday["daily_volume"].max() * 1.20
            ]
        )
    )

    plot(fig_volume)

# TRANSACTION CHART

with col2:

    fig_tx = px.bar(

        avg_tx_weekday,

        x="weekday",
        y="daily_txs",

        text="label"
    )

    fig_tx.update_traces(

        marker_color=generate_colors(
            avg_tx_weekday["daily_txs"]
        ),

        textposition="outside",

        textfont_size=13,

        marker_line_width=0,

        cliponaxis=False
    )

    fig_tx.update_layout(

        title="Average Transactions by Weekday",

        xaxis_title="Weekday",
        yaxis_title="Average Transactions",

        template="plotly_dark",

        showlegend=False,

        height=500,

        yaxis=dict(
            range=[
                0,
                avg_tx_weekday["daily_txs"].max() * 1.20
            ]
        )
    )

    plot(fig_tx)


# ------------- DISTRIBUTION OF DAILY VOLUME / TRANSACTIONS (DAYS PER YEAR) ---------------------------
section_box("Daily Activity Distribution")

dist = df.copy()
dist["day"] = dist["timestamp"].dt.floor("D")
dist = dist.groupby("day").sum(numeric_only=True)
dist["daily_volume"] = dist["gmp_volume"] + dist["transfers_volume"]
dist["daily_txs"] = dist["gmp_num_txs"] + dist["transfers_num_txs"]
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
    return (
        pd.crosstab(dist["year"], cls)
        .reindex(columns=labels, fill_value=0)
        .sort_index()
    )


def days_bar(table, title, xtitle):
    fig = go.Figure()
    for year in table.index:
        fig.add_trace(go.Bar(x=list(table.columns), y=table.loc[year].values, name=str(year)))
    fig.update_layout(
        title=title, barmode="group", xaxis_title=xtitle, yaxis_title="Number of Days",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5, title_text=""),
        height=450,
    )
    fig.update_xaxes(categoryorder="array", categoryarray=list(table.columns))
    plot(fig)


def days_heatmap(table, title, xtitle, colorscale):
    fig = go.Figure(
        data=go.Heatmap(
            z=table.values, x=list(table.columns), y=list(table.index),
            colorscale=colorscale, colorbar_title="Days",
            text=table.values, texttemplate="%{text}",
            hovertemplate="Year: %{y}<br>%{x}<br>Days: %{z}<extra></extra>",
        )
    )
    fig.update_layout(title=title, xaxis_title=xtitle, yaxis_title="Year", height=450)
    fig.update_yaxes(type="category")
    plot(fig)


if dist.empty:
    st.info("No data in the selected range.")
else:
    vol_days = days_table("daily_volume", VOL_BINS, VOL_LABELS)
    tx_days = days_table("daily_txs", TX_BINS, TX_LABELS)

    col1, col2 = st.columns(2)
    with col1:
        days_bar(vol_days, "Number of Days by Daily Volume Range", "Daily Volume")
    with col2:
        days_bar(tx_days, "Number of Days by Daily Transactions Range", "Daily Transactions")

    col1, col2 = st.columns(2)
    with col1:
        days_heatmap(vol_days, "Days by Daily Volume Range — Heatmap", "Daily Volume", "Oranges")
    with col2:
        days_heatmap(tx_days, "Days by Daily Transactions Range — Heatmap", "Daily Transactions", "Blues")
