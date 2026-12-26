import streamlit as st

# --- Page Config: Tab Title & Icon ---
st.set_page_config(
    page_title="Axelar Mega Dashboard",
    page_icon="https://axelarscan.io/logos/logo.png",
    layout="wide"
)

ACCENT = "#ff7f27"
ACCENT_DARK = "#9a4a0c"
LOGO = "https://images.cryptorank.io/coins/150x150.axelar1663924228506.png"

# --- Styles ---------------------------------------------------------------------------------
st.markdown(
    f"""
    <style>
    .block-container {{ padding-top: 2rem; padding-bottom: 3rem; max-width: 1200px; }}

    .hero {{
        background: linear-gradient(135deg, #1a1a1a 0%, #2b1a0e 55%, {ACCENT} 160%);
        border-radius: 20px; padding: 38px 40px; margin-bottom: 26px;
        box-shadow: 0 6px 24px rgba(255,127,39,0.18);
    }}
    .hero-top {{ display: flex; align-items: center; gap: 18px; }}
    .hero-top img {{ width: 68px; height: 68px; border-radius: 50%; border: 2px solid rgba(255,255,255,0.25); }}
    .hero h1 {{ margin: 0; color: #ffffff; font-size: 40px; font-weight: 800; letter-spacing: -0.5px; }}
    .hero p {{ color: #e9dccf; font-size: 17px; line-height: 1.65; margin: 18px 0 0 0; max-width: 820px; }}
    .hero b {{ color: #ffffff; }}
    .hero-byline {{ display: flex; align-items: center; gap: 10px; margin-top: 22px; font-size: 15px; color: #e9dccf; }}
    .hero-byline img {{ width: 28px; height: 28px; border-radius: 50%; }}
    .hero-byline a {{ color: {ACCENT}; font-weight: 700; text-decoration: none; }}

    .section-box {{
        background: linear-gradient(180deg,#fff6ef 0%,#ffe6d3 100%); border: 1.5px solid {ACCENT};
        border-left: 6px solid {ACCENT}; border-radius: 14px; padding: 12px 18px; margin: 26px 0 16px 0;
        box-shadow: 0 2px 8px rgba(255,127,39,0.20); font-size: 24px; font-weight: 800; color: #1a1a1a;
    }}

    .page-card {{
        background: linear-gradient(180deg,#fff6ef 0%,#ffe6d3 100%); border: 1.5px solid {ACCENT};
        border-left: 6px solid {ACCENT}; border-radius: 14px; padding: 16px 18px; margin-bottom: 16px;
        box-shadow: 0 2px 8px rgba(255,127,39,0.20); min-height: 128px;
        transition: transform .2s ease, box-shadow .2s ease;
    }}
    .page-card:hover {{ transform: translateY(-3px); box-shadow: 0 8px 20px rgba(255,127,39,0.30); }}
    .page-card .t {{ font-size: 17px; font-weight: 800; color: {ACCENT_DARK}; margin-bottom: 6px; }}
    .page-card .d {{ font-size: 14px; line-height: 1.55; color: #3a2a1d; }}

    .link-row {{ display: flex; flex-wrap: wrap; gap: 12px; }}
    .link-pill {{
        display: inline-flex; align-items: center; gap: 9px; padding: 9px 16px; border-radius: 999px;
        border: 1.5px solid {ACCENT}; background: #fff6ef; color: {ACCENT_DARK} !important; font-weight: 700;
        text-decoration: none !important; font-size: 15px; transition: background .2s ease;
    }}
    .link-pill:hover {{ background: #ffe6d3; }}
    .link-pill img {{ width: 20px; height: 20px; border-radius: 50%; }}

    .footer-note {{ margin-top: 34px; padding-top: 14px; border-top: 1px solid rgba(128,128,128,0.25);
                    font-size: 13px; color: gray; text-align: center; }}
    </style>
    """,
    unsafe_allow_html=True
)

# --- Hero -----------------------------------------------------------------------------------
st.markdown(
    f"""
    <div class="hero">
        <div class="hero-top">
            <img src="{LOGO}" alt="Axelar">
            <h1>Axelar Mega Dashboard</h1>
        </div>
        <p>
            With end-to-end visibility into the Axelar ecosystem, this dashboard serves as a unified platform for
            tracking, analyzing, and evaluating all <b>cross-chain activity</b> across Axelar.
        </p>
        <div class="hero-byline">
            <img src="https://pbs.twimg.com/profile_images/2060406047391559681/sA9zPNKM_400x400.jpg" alt="Eman Raz">
            <span>Built by <a href="https://x.com/0xeman_raz" target="_blank">Eman Raz</a></span>
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

# --- What is inside ---------------------------------------------------------------------------
st.markdown('<div class="section-box">Explore the Dashboard</div>', unsafe_allow_html=True)
st.caption("Use the sidebar to open any of the pages below.")

PAGES = [
    ("Interchain", "Cross-chain volume and transactions over time, split by GMP and token transfers, "
                   "with cohort and weekday analysis."),
    ("Token Analysis", "Token-level cross-chain activity across the Axelar network."),
    ("Validators", "Insights into the validator set securing the Axelar network."),
    ("ITS Transfers", "Interchain Token Service transfers: volume and transactions by contract."),
    ("ITS Deployments", "Tokens deployed through the Interchain Token Service, by chain and over time."),
    ("AXL Token", "Key metrics and activity of the AXL token."),
    ("TVL", "Total value locked across the Axelar ecosystem."),
    ("AXL Markets", "How AXL trades across CEXs and DEXs: volume, open interest, spreads, funding and liquidity."),
    ("AXL Competitors", "AXL compared with competing interoperability projects."),
    ("AXL History", "Daily recorded history of AXL and tracked projects, built from one snapshot per day."),
]

for i in range(0, len(PAGES), 3):
    cols = st.columns(3)
    for col, (title, desc) in zip(cols, PAGES[i:i + 3]):
        col.markdown(
            f'<div class="page-card"><div class="t">{title}</div><div class="d">{desc}</div></div>',
            unsafe_allow_html=True
        )

# --- Links ------------------------------------------------------------------------------------
st.markdown('<div class="section-box">Axelar Links</div>', unsafe_allow_html=True)
st.markdown(
    f"""
    <div class="link-row">
        <a class="link-pill" href="https://www.axelar.network/" target="_blank">
            <img src="{LOGO}" alt="Axelar"> Axelar Website
        </a>
        <a class="link-pill" href="https://x.com/axelar" target="_blank">
            <img src="{LOGO}" alt="Axelar"> Axelar X Account
        </a>
        <a class="link-pill" href="https://axelarscan.io/" target="_blank">
            <img src="https://axelarscan.io/logos/logo.png" alt="Axelarscan"> Axelarscan
        </a>
    </div>
    """,
    unsafe_allow_html=True
)

# --- Support ------------------------------------------------------------------------------------
st.markdown('<div class="section-box">Support This Dashboard</div>', unsafe_allow_html=True)
st.write(
    "If you find this dashboard useful, you can support its continued development. "
    "Your support helps improve data coverage and enhance analytics features."
)

WALLETS = [
    ("BTC", "bc1q7e9zzycg7v3jv9kwyyfh36fn6pyu66u2gl4qw8"),
    ("EVM Wallet", "0x621bd661e3d57da1c8237209824827f1027abf62"),
    ("TRX", "TQfmrWo9aruHca5F8mY9kGFmw9QWPeqDmG"),
    ("Axelar", "axelar1vscznk93f2feg7r90gqxz853fchwdm3hasakfx"),
]

for i in range(0, len(WALLETS), 2):
    cols = st.columns(2)
    for col, (name, addr) in zip(cols, WALLETS[i:i + 2]):
        with col:
            st.markdown(f"**{name}**")
            st.code(addr, language=None)

st.markdown(
    '<div class="footer-note">Data sources: Axelarscan and DefiLlama APIs</div>',
    unsafe_allow_html=True
)

# --- Sidebar Footer Slightly Left-Aligned ---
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
