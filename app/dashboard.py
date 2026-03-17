"""
GoalPraxis Sales Dashboard
MinePulse Product Line — Visits · Opportunities · Sales
Reps: Mauricio SR · Erick E · Adolfo S
"""

import streamlit as st
import pandas as pd
from datetime import datetime, date, timedelta
from pathlib import Path
import base64
import sys

sys.path.append(str(Path(__file__).parent))

from database import (
    init_db, create_visit, create_opportunity, create_sale,
    update_opportunity_stage, get_visits_by_period,
    get_opportunities, get_sales_by_period,
    get_all_visits, get_all_opportunities, get_all_sales,
    get_week_str, SALES_REPS,
)
from excel_reader import (
    read_plan_excel, read_plan_from_uploaded,
    get_plan_by_week, IS_CLOUD,
)
from database import get_plan_from_db
from i18n import t

# ─── Page config ──────────────────────────────────────────────────────────────
_ICON_PATH = Path(__file__).parent / "assets" / "goalpraxis_dashboard_icon.png"
st.set_page_config(
    page_title="GoalPraxis · MinePulse Sales",
    page_icon=str(_ICON_PATH) if _ICON_PATH.exists() else "⛏️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Domain constants ──────────────────────────────────────────────────────────
PRODUCTS = [
    "MinePulse Locate",
    "MinePulse Optimize",
    "MinePulse Protect",
    "All Products (Bundle)",
]
PRODUCT_EMOJI = {
    "MinePulse Locate":        "📍",
    "MinePulse Optimize":      "📊",
    "MinePulse Protect":       "🛡️",
    "All Products (Bundle)":   "📦",
}
INDUSTRIES = [
    "Mining", "Construction", "Oil & Gas",
    "Energy", "Infrastructure", "Government", "Other",
]
VISIT_TYPES = [
    "Cold Call", "Referral", "Known Contact",
    "Conference / Event", "Follow-up", "Demo",
]
STAGES     = ["Cold", "Warm", "Hot"]
OPP_STAGES = ["Cold", "Warm", "Hot", "Closed Won", "Closed Lost"]
STAGE_EMOJI = {
    "Cold": "❄️", "Warm": "🔶", "Hot": "🔥",
    "Closed Won": "✅", "Closed Lost": "❌",
}

WEEKLY_TARGETS  = {"visits": 3, "opportunities": 1}
MONTHLY_TARGETS = {"visits": 12, "opportunities": 4, "sales": 1}

# ─── Session state defaults ───────────────────────────────────────────────────
_DEFAULTS = {
    "page":         "home",
    "lang":         "en",
    "filter_rep":   "All",
    "plan_df":      None,
    "plan_loaded":  False,
    "prefill":      {},
}
for _k, _v in _DEFAULTS.items():
    if _k not in st.session_state:
        st.session_state[_k] = _v

# Translation shorthand
def T(key: str) -> str:
    return t(key, st.session_state["lang"])

# ─── Init DB ──────────────────────────────────────────────────────────────────
init_db()

# ─── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@700;800;900&family=Inter:wght@400;500;600;700&display=swap');

/* ── Global ──────────────────────────────────────────────── */
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
h1,h2,h3,h4 { font-family: 'Montserrat', sans-serif !important; font-weight: 800 !important; }

/* ── Sidebar ─────────────────────────────────────────────── */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0a1628 0%, #0f2040 60%, #162d55 100%) !important;
    border-right: 1px solid rgba(212,160,23,0.15);
}
[data-testid="stSidebar"] * { color: #e2e8f0 !important; }
[data-testid="stSidebar"] .stSelectbox label { color: #94a3b8 !important; font-size: 0.75rem !important; }
[data-testid="stSidebar"] hr { border-color: rgba(212,160,23,0.2) !important; }

/* ── ALL buttons — ensure always visible ────────────────── */
div[data-testid="stButton"] > button {
    font-family: 'Montserrat', sans-serif !important;
    font-weight: 700 !important;
    font-size: 0.82rem !important;
    border-radius: 8px !important;
    padding: 0.45rem 1rem !important;
    border: 2px solid #162d55 !important;
    background: #162d55 !important;
    color: #e2e8f0 !important;
    transition: all 0.18s ease !important;
}
div[data-testid="stButton"] > button:hover {
    background: #1a6ed8 !important;
    border-color: #1a6ed8 !important;
    color: #ffffff !important;
    box-shadow: 0 0 12px rgba(26,110,216,0.35) !important;
}

/* PRIMARY button — gold CTA (used OUTSIDE sidebar only) */
div[data-testid="stButton"] > button[kind="primary"] {
    background: linear-gradient(135deg, #d4a017, #f0bf3a) !important;
    border-color: #d4a017 !important;
    color: #0a1628 !important;
    box-shadow: 0 4px 14px rgba(212,160,23,0.35) !important;
}
div[data-testid="stButton"] > button[kind="primary"]:hover {
    background: linear-gradient(135deg, #f0bf3a, #d4a017) !important;
    box-shadow: 0 6px 20px rgba(212,160,23,0.55) !important;
    color: #0a1628 !important;
}

/* SECONDARY button — visible dark */
div[data-testid="stButton"] > button[kind="secondary"] {
    background: #0f2040 !important;
    border-color: #1a6ed8 !important;
    color: #3d9bff !important;
}
div[data-testid="stButton"] > button[kind="secondary"]:hover {
    background: #162d55 !important;
    color: #ffffff !important;
}

/* ── SIDEBAR nav buttons — clean menu look, NOT badges ──── */
[data-testid="stSidebar"] div[data-testid="stButton"] > button {
    background: transparent !important;
    border: none !important;
    border-left: 3px solid transparent !important;
    border-radius: 0 8px 8px 0 !important;
    color: #94a3b8 !important;
    font-family: 'Inter', sans-serif !important;
    font-weight: 500 !important;
    font-size: 0.88rem !important;
    text-align: left !important;
    padding: 8px 14px !important;
    box-shadow: none !important;
    transition: all 0.15s ease !important;
}
[data-testid="stSidebar"] div[data-testid="stButton"] > button:hover {
    background: rgba(212,160,23,0.08) !important;
    border-left-color: rgba(212,160,23,0.5) !important;
    color: #e2e8f0 !important;
    box-shadow: none !important;
}
/* Active nav item (primary kind used only for active page) */
[data-testid="stSidebar"] div[data-testid="stButton"] > button[kind="primary"] {
    background: rgba(212,160,23,0.12) !important;
    border-left: 3px solid #d4a017 !important;
    color: #d4a017 !important;
    font-weight: 700 !important;
    box-shadow: none !important;
}
[data-testid="stSidebar"] div[data-testid="stButton"] > button[kind="primary"]:hover {
    background: rgba(212,160,23,0.18) !important;
    color: #f0bf3a !important;
    box-shadow: none !important;
}
/* Language toggle buttons keep their look */
[data-testid="stSidebar"] div[data-testid="stButton"][data-key="btn_lang_en"] > button,
[data-testid="stSidebar"] div[data-testid="stButton"][data-key="btn_lang_es"] > button {
    border-radius: 6px !important;
    border: 1px solid rgba(212,160,23,0.3) !important;
    padding: 4px 8px !important;
    font-size: 0.75rem !important;
}

/* ── Metric cards ───────────────────────────────────────── */
div[data-testid="stMetric"] {
    background: #ffffff;
    border-radius: 12px;
    padding: 18px 20px;
    box-shadow: 0 4px 16px rgba(10,22,40,0.10);
    border-left: 4px solid #d4a017;
    border-top: 1px solid #e2e8f0;
}
div[data-testid="stMetric"] label { color: #334155 !important; font-size: 0.76rem !important; font-weight: 600 !important; text-transform: uppercase; letter-spacing: 0.05em; }
div[data-testid="stMetric"] [data-testid="stMetricValue"] { color: #0a1628 !important; font-family: 'Montserrat', sans-serif !important; font-weight: 800 !important; }
div[data-testid="stMetric"] [data-testid="stMetricDelta"] { font-size: 0.75rem !important; }

/* ── Tabs ───────────────────────────────────────────────── */
[data-testid="stTabs"] [data-baseweb="tab"] {
    font-family: 'Montserrat', sans-serif !important;
    font-weight: 700 !important;
    font-size: 0.8rem !important;
    color: #334155 !important;
}
[data-testid="stTabs"] [aria-selected="true"] {
    color: #d4a017 !important;
    border-bottom-color: #d4a017 !important;
}

/* ── Form inputs ────────────────────────────────────────── */
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stSelectbox"] div[data-baseweb="select"] {
    border-color: #cbd5e1 !important;
    border-radius: 8px !important;
    font-family: 'Inter', sans-serif !important;
}
[data-testid="stTextInput"] input:focus,
[data-testid="stTextArea"] textarea:focus {
    border-color: #d4a017 !important;
    box-shadow: 0 0 0 2px rgba(212,160,23,0.20) !important;
}

/* ── Submit / form buttons ──────────────────────────────── */
[data-testid="stFormSubmitButton"] > button {
    background: linear-gradient(135deg, #d4a017, #f0bf3a) !important;
    color: #0a1628 !important;
    font-family: 'Montserrat', sans-serif !important;
    font-weight: 800 !important;
    border: none !important;
    border-radius: 8px !important;
    font-size: 0.9rem !important;
    box-shadow: 0 4px 14px rgba(212,160,23,0.4) !important;
    padding: 0.65rem 1.5rem !important;
}
[data-testid="stFormSubmitButton"] > button:hover {
    box-shadow: 0 6px 22px rgba(212,160,23,0.6) !important;
}

/* ── Stage badges ───────────────────────────────────────── */
.badge-cold { background:#dbeafe; color:#1d4ed8; border-radius:12px; padding:2px 10px; font-size:.72rem; font-weight:700; }
.badge-warm { background:#ffedd5; color:#c2410c; border-radius:12px; padding:2px 10px; font-size:.72rem; font-weight:700; }
.badge-hot  { background:#fee2e2; color:#b91c1c; border-radius:12px; padding:2px 10px; font-size:.72rem; font-weight:700; }
.badge-won  { background:#dcfce7; color:#15803d; border-radius:12px; padding:2px 10px; font-size:.72rem; font-weight:700; }
.badge-lost { background:#f1f5f9; color:#64748b; border-radius:12px; padding:2px 10px; font-size:.72rem; font-weight:700; }

.rep-pill {
    display:inline-block; padding:2px 10px; border-radius:20px;
    font-size:.7rem; font-weight:700;
    background:rgba(26,110,216,0.12); color:#1a6ed8;
    border:1px solid rgba(26,110,216,0.3);
}

/* ── Page titles ────────────────────────────────────────── */
h1 { color: #0a1628 !important; border-bottom: 3px solid #d4a017; padding-bottom: 0.4rem; display: inline-block; }
h2 { color: #0f2040 !important; }
h3 { color: #162d55 !important; }

hr { border-top: 1px solid #e2e8f0 !important; }

/* ── Success / info / warning banners ───────────────────── */
[data-testid="stSuccess"] { border-left: 4px solid #22c55e !important; border-radius: 8px; }
[data-testid="stInfo"]    { border-left: 4px solid #1a6ed8 !important; border-radius: 8px; }
[data-testid="stWarning"] { border-left: 4px solid #d4a017 !important; border-radius: 8px; }
[data-testid="stError"]   { border-left: 4px solid #ef4444 !important; border-radius: 8px; }
</style>
""", unsafe_allow_html=True)

# ─── Nav icon CSS (injected once, outside sidebar, nth-child targeting) ────────
# Sidebar stVerticalBlock direct children:
#   1=logo  2=brand  3=divider  4=lang-cols  5=divider  6..12=nav buttons
_NAV_ICON_DIR = Path(__file__).parent / "assets" / "icons"
_NAV_ICON_LIST = [
    ("nav_home.png",    6),
    ("nav_visit.png",   7),
    ("nav_opp.png",     8),
    ("nav_sale.png",    9),
    ("nav_records.png", 10),
    ("nav_kpis.png",    11),
    ("nav_guide.png",   12),
]
_nav_icon_css = ""
for _ico_file, _pos in _NAV_ICON_LIST:
    _ico_path = _NAV_ICON_DIR / _ico_file
    if _ico_path.exists():
        _b64 = base64.b64encode(_ico_path.read_bytes()).decode()
        _nav_icon_css += f"""
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] > div:nth-child({_pos}) button {{
    padding-left: 60px !important;
    position: relative !important;
}}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] > div:nth-child({_pos}) button::before {{
    content: "" !important;
    position: absolute !important;
    left: 10px !important;
    top: 50% !important;
    transform: translateY(-50%) !important;
    width: 39px !important;
    height: 39px !important;
    background-image: url("data:image/png;base64,{_b64}") !important;
    background-repeat: no-repeat !important;
    background-size: contain !important;
    background-position: center !important;
}}
"""
if _nav_icon_css:
    st.markdown(f"<style>{_nav_icon_css}</style>", unsafe_allow_html=True)

# ─── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    _logo = Path(r"C:\Users\USER\OneDrive\GoalPraxis\Logos\Final_logo\logo_variant_4.png")
    if not _logo.exists():
        _logo = Path(__file__).parent / "assets" / "goalpraxis_dashboard_icon.png"
    if _logo.exists():
        st.image(str(_logo), width=140)
    else:
        st.markdown("## ⛏️ GoalPraxis")
    st.markdown("<p style='color:#d4a017;font-weight:700;font-size:1rem;margin:4px 0 0'>MinePulse Sales</p>", unsafe_allow_html=True)
    st.markdown("---")

    # Language toggle
    lc1, lc2 = st.columns(2)
    with lc1:
        if st.button("🇺🇸 EN", use_container_width=True,
                     type="primary" if st.session_state["lang"] == "en" else "secondary",
                     key="btn_lang_en"):
            st.session_state["lang"] = "en"
            st.rerun()
    with lc2:
        if st.button("🇪🇸 ES", use_container_width=True,
                     type="primary" if st.session_state["lang"] == "es" else "secondary",
                     key="btn_lang_es"):
            st.session_state["lang"] = "es"
            st.rerun()

    st.markdown("---")

    # Navigation
    NAV = [
        ("home",       T("nav_home"),    ),
        ("log_visit",  T("nav_visit"),   ),
        ("log_opp",    T("nav_opp"),     ),
        ("log_sale",   T("nav_sale"),    ),
        ("records",    T("nav_records"), ),
        ("kpis",       T("nav_kpis"),    ),
        ("guide",      "Seller Guide",   ),
    ]

    for _key, _label in NAV:
        _type = "primary" if st.session_state["page"] == _key else "secondary"
        if st.button(_label, key=f"nav_{_key}", use_container_width=True, type=_type):
            st.session_state["page"] = _key
            st.session_state["prefill"] = {}
            st.rerun()

    st.markdown("---")

    # Rep filter
    _rep_opts = ["All"] + SALES_REPS
    _rep_idx  = _rep_opts.index(st.session_state["filter_rep"])
    _sel_rep  = st.selectbox("👤 Filter by Rep", _rep_opts, index=_rep_idx, key="rep_sel")
    if _sel_rep != st.session_state["filter_rep"]:
        st.session_state["filter_rep"] = _sel_rep
        st.rerun()

    st.markdown("---")
    _today = date.today()
    st.info(f"📅 {_today.strftime('%d %b %Y')}\n\n🗓️ {get_week_str(_today)}")

# ─── Convenience variables ────────────────────────────────────────────────────
page      = st.session_state["page"]
rep_filt  = st.session_state["filter_rep"]
rep_arg   = None if rep_filt == "All" else rep_filt
today     = date.today()


def _periods():
    week_start  = today - timedelta(days=today.weekday())
    month_start = date(today.year, today.month, 1)
    q           = (today.month - 1) // 3 + 1
    q_start     = date(today.year, (q - 1) * 3 + 1, 1)
    year_start  = date(today.year, 1, 1)
    return week_start, month_start, q_start, year_start


def _target_delta(actual: int, target: int) -> str:
    if actual >= target:
        return T("target_met")
    return f"{target - actual} {T('to_target')}"


def _stage_badge(stage: str) -> str:
    css = {"Cold": "cold", "Warm": "warm", "Hot": "hot",
           "Closed Won": "won", "Closed Lost": "lost"}.get(stage, "cold")
    emoji = STAGE_EMOJI.get(stage, "")
    return f'<span class="badge-{css}">{emoji} {stage}</span>'


_PAGE_ICON_DIR = Path(__file__).parent / "assets" / "icons"

def _page_title(icon_file: str, text: str) -> None:
    """Render a page <h1> with a 40px custom PNG icon on the left."""
    ico_path = _PAGE_ICON_DIR / icon_file
    if ico_path.exists():
        b64 = base64.b64encode(ico_path.read_bytes()).decode()
        img_tag = (
            f'<img src="data:image/png;base64,{b64}" '
            f'style="width:40px;height:40px;object-fit:contain;'
            f'vertical-align:middle;margin-right:12px;" />'
        )
    else:
        img_tag = ""
    st.markdown(
        f"<h1 style='color:#0a1628;font-family:Montserrat,sans-serif;font-weight:900;"
        f"font-size:2rem;margin-bottom:4px;border-bottom:3px solid #d4a017;"
        f"padding-bottom:6px;display:flex;align-items:center;'>"
        f"{img_tag}{text}</h1>",
        unsafe_allow_html=True,
    )


# ══════════════════════════════════════════════════════════════════════════════
#  HOME
# ══════════════════════════════════════════════════════════════════════════════
if page == "home":
    _page_title("nav_home.png", "GoalPraxis Sales Dashboard")
    st.caption(
        T("home_subtitle")
        + (f"  ·  Rep: **{rep_filt}**" if rep_filt != "All" else "  ·  All Reps")
    )

    week_start, month_start, q_start, year_start = _periods()

    # Load all data
    v_week   = get_visits_by_period(week_start,  today, rep_arg)
    v_month  = get_visits_by_period(month_start, today, rep_arg)
    v_q      = get_visits_by_period(q_start,     today, rep_arg)
    v_year   = get_visits_by_period(year_start,  today, rep_arg)

    opps_active = get_opportunities(include_closed=False, sales_rep=rep_arg)
    opps_all    = get_opportunities(include_closed=True,  sales_rep=rep_arg)
    opps_hot    = opps_active[opps_active["Stage"] == "Hot"] if not opps_active.empty else pd.DataFrame()
    opps_won    = opps_all[opps_all["Stage"] == "Closed Won"] if not opps_all.empty else pd.DataFrame()

    s_week  = get_sales_by_period(week_start,  today, rep_arg)
    s_month = get_sales_by_period(month_start, today, rep_arg)
    s_q     = get_sales_by_period(q_start,     today, rep_arg)
    s_year  = get_sales_by_period(year_start,  today, rep_arg)

    hot_val  = opps_hot["Value_USD"].sum()  if not opps_hot.empty  else 0
    won_val  = opps_won["Value_USD"].sum()  if not opps_won.empty  else 0
    rev_year = (s_year["Amount_USD"].sum()  if not s_year.empty    else 0)
    rev_q    = (s_q["Amount_USD"].sum()     if not s_q.empty       else 0)

    mult = len(SALES_REPS) if rep_filt == "All" else 1

    # ── Load plan once (shared across all tabs) ────────────────────────────────
    _home_plan_df = read_plan_excel() if not IS_CLOUD else (st.session_state.get("plan_df") or pd.DataFrame())
    if _home_plan_df.empty or get_week_str(today) not in _home_plan_df.get("Week", pd.Series()).astype(str).values:
        _home_plan_df = get_plan_from_db()

    # ── Period tabs ────────────────────────────────────────────────────────────
    tab_w, tab_m, tab_q, tab_y = st.tabs([
        f"📅 {T('this_week')}",
        f"📆 {T('this_month')}",
        f"📊 {T('this_quarter')}",
        f"🗓️ {T('this_year')}",
    ])

    with tab_w:
        wt = WEEKLY_TARGETS["visits"] * mult
        wot = WEEKLY_TARGETS["opportunities"] * mult
        c1, c2, c3, c4 = st.columns(4)
        c1.metric(T("visits"),        len(v_week),        _target_delta(len(v_week), wt))
        c2.metric(T("opportunities"), len(opps_active))
        c3.metric(T("hot_pipeline"),  f"${hot_val:,.0f}")
        c4.metric(T("sales"),         len(s_week))

        # Plan vs actual this week
        st.markdown("---")
        week_str = get_week_str(today)
        week_plan = get_plan_by_week(week_str, _home_plan_df)
        if rep_arg:
            week_plan = week_plan[week_plan["Sales_Rep"] == rep_arg] if not week_plan.empty else week_plan

        if not week_plan.empty:
            st.subheader(f"📋 {T('visits_plan')} — {week_str}")
            with st.container(height=220):
                for _, row in week_plan.iterrows():
                    done = False
                    if not v_week.empty and "Company" in v_week.columns:
                        done = not v_week[
                            v_week["Company"].str.lower() == str(row.get("Company", "")).lower()
                        ].empty
                    icon = "✅" if done else "⏳"
                    st.markdown(
                        f"{icon} **{row.get('Company', '')}** — {row.get('Contact_Person', '')} &nbsp;&nbsp;"
                        f"📦 {row.get('Product', '')} &nbsp;&nbsp;"
                        f'<span class="rep-pill">{row.get("Sales_Rep", "")}</span>',
                        unsafe_allow_html=True,
                    )
        else:
            st.info(f"No plan found for {week_str}. Upload the Excel plan in the Records tab.")

    with tab_m:
        mt = MONTHLY_TARGETS["visits"] * mult
        c1, c2, c3, c4 = st.columns(4)
        c1.metric(T("visits"),        len(v_month), _target_delta(len(v_month), mt))
        c2.metric(T("active_opps"),   len(opps_active))
        c3.metric(T("hot_pipeline"),  f"${hot_val:,.0f}")
        c4.metric(T("sales"),         len(s_month), _target_delta(len(s_month), MONTHLY_TARGETS["sales"] * mult))

        st.markdown("---")
        if not _home_plan_df.empty:
            # Filter rows by Planned_Date within this month
            _month_end = date(today.year, 12, 31) if today.month == 12 else (
                date(today.year, today.month + 1, 1) - timedelta(days=1))
            _pm = _home_plan_df.copy()
            _pm["_pd"] = pd.to_datetime(_pm["Planned_Date"], errors="coerce").dt.date
            _pm = _pm[(_pm["_pd"] >= month_start) & (_pm["_pd"] <= _month_end)]
            if rep_arg:
                _pm = _pm[_pm["Sales_Rep"] == rep_arg]
            if not _pm.empty:
                st.subheader(f"📋 {T('visits_plan')} — {today.strftime('%B %Y')}")
                with st.container(height=220):
                    for wk in sorted(_pm["Week"].unique()):
                        st.markdown(f"**{wk}**")
                        for _, row in _pm[_pm["Week"] == wk].iterrows():
                            done = not v_month.empty and "Company" in v_month.columns and not v_month[
                                v_month["Company"].str.lower() == str(row.get("Company", "")).lower()].empty
                            icon = "✅" if done else "⏳"
                            st.markdown(
                                f"{icon} **{row.get('Company', '')}** — {row.get('Contact_Person', '')} &nbsp;&nbsp;"
                                f"📦 {row.get('Product', '')} &nbsp;&nbsp;"
                                f'<span class="rep-pill">{row.get("Sales_Rep", "")}</span>',
                                unsafe_allow_html=True,
                            )

    with tab_q:
        qt = MONTHLY_TARGETS["visits"] * 3 * mult
        c1, c2, c3, c4 = st.columns(4)
        c1.metric(T("visits"),       len(v_q),    _target_delta(len(v_q), qt))
        c2.metric(T("active_opps"),  len(opps_active))
        c3.metric(T("won_value"),    f"${won_val:,.0f}")
        c4.metric(T("total_revenue"),f"${rev_q:,.0f}")

        st.markdown("---")
        if not _home_plan_df.empty:
            _q_end_month = ((today.month - 1) // 3 + 1) * 3
            _q_end = date(today.year, 12, 31) if _q_end_month == 12 else (
                date(today.year, _q_end_month + 1, 1) - timedelta(days=1))
            _pq = _home_plan_df.copy()
            _pq["_pd"] = pd.to_datetime(_pq["Planned_Date"], errors="coerce").dt.date
            _pq = _pq[(_pq["_pd"] >= q_start) & (_pq["_pd"] <= _q_end)]
            if rep_arg:
                _pq = _pq[_pq["Sales_Rep"] == rep_arg]
            if not _pq.empty:
                q_num = (today.month - 1) // 3 + 1
                st.subheader(f"📋 {T('visits_plan')} — Q{q_num} {today.year}")
                with st.container(height=220):
                    for wk in sorted(_pq["Week"].unique()):
                        st.markdown(f"**{wk}**")
                        for _, row in _pq[_pq["Week"] == wk].iterrows():
                            done = not v_q.empty and "Company" in v_q.columns and not v_q[
                                v_q["Company"].str.lower() == str(row.get("Company", "")).lower()].empty
                            icon = "✅" if done else "⏳"
                            st.markdown(
                                f"{icon} **{row.get('Company', '')}** — {row.get('Contact_Person', '')} &nbsp;&nbsp;"
                                f"📦 {row.get('Product', '')} &nbsp;&nbsp;"
                                f'<span class="rep-pill">{row.get("Sales_Rep", "")}</span>',
                                unsafe_allow_html=True,
                            )

    with tab_y:
        yt = MONTHLY_TARGETS["visits"] * 12 * mult
        c1, c2, c3, c4 = st.columns(4)
        c1.metric(T("visits"),       len(v_year),  _target_delta(len(v_year), yt))
        c2.metric("Pipeline",        len(opps_all) if not opps_all.empty else 0)
        c3.metric(T("won_value"),    f"${won_val:,.0f}")
        c4.metric(T("total_revenue"),f"${rev_year:,.0f}")

        st.markdown("---")
        if not _home_plan_df.empty:
            _py = _home_plan_df.copy()
            _py["_pd"] = pd.to_datetime(_py["Planned_Date"], errors="coerce").dt.date
            _py = _py[(_py["_pd"] >= year_start) & (_py["_pd"] <= date(today.year, 12, 31))]
            if rep_arg:
                _py = _py[_py["Sales_Rep"] == rep_arg]
            if not _py.empty:
                st.subheader(f"📋 {T('visits_plan')} — {today.year}")
                with st.container(height=220):
                    for wk in sorted(_py["Week"].unique()):
                        st.markdown(f"**{wk}**")
                        for _, row in _py[_py["Week"] == wk].iterrows():
                            done = not v_year.empty and "Company" in v_year.columns and not v_year[
                                v_year["Company"].str.lower() == str(row.get("Company", "")).lower()].empty
                            icon = "✅" if done else "⏳"
                            st.markdown(
                                f"{icon} **{row.get('Company', '')}** — {row.get('Contact_Person', '')} &nbsp;&nbsp;"
                                f"📦 {row.get('Product', '')} &nbsp;&nbsp;"
                                f'<span class="rep-pill">{row.get("Sales_Rep", "")}</span>',
                                unsafe_allow_html=True,
                            )

    # ── Quick action buttons ────────────────────────────────────────────────────
    st.markdown("---")
    st.subheader(T("quick_actions"))
    bc1, bc2, bc3 = st.columns(3)
    with bc1:
        if st.button(T("nav_visit"), use_container_width=True, type="primary"):
            st.session_state["page"] = "log_visit"
            st.rerun()
    with bc2:
        if st.button(T("nav_opp"), use_container_width=True):
            st.session_state["page"] = "log_opp"
            st.rerun()
    with bc3:
        if st.button(T("nav_sale"), use_container_width=True):
            st.session_state["page"] = "log_sale"
            st.rerun()

    # ── Follow-up alerts ────────────────────────────────────────────────────────
    all_v = get_all_visits()
    if not all_v.empty and "Follow_Up_Date" in all_v.columns:
        due = all_v[pd.to_datetime(all_v["Follow_Up_Date"], errors="coerce").dt.date == today]
        if rep_arg:
            due = due[due["Sales_Rep"] == rep_arg]
        if not due.empty:
            st.warning(f"⏰ **{len(due)} {T('followups_due')}**")
            for _, row in due.iterrows():
                st.write(
                    f"→ **{row.get('Company','')}** — {row.get('Contact_Person','')} "
                    f"({row.get('Sales_Rep','')})"
                )


# ══════════════════════════════════════════════════════════════════════════════
#  LOG VISIT
# ══════════════════════════════════════════════════════════════════════════════
elif page == "log_visit":
    _page_title("nav_visit.png", T("nav_visit"))
    st.caption("Record a client visit or contact")

    # Load plan for auto-fill suggestions
    plan_df = read_plan_excel() if not IS_CLOUD else (st.session_state.get("plan_df") or pd.DataFrame())
    week_str = get_week_str(today)
    week_plan = get_plan_by_week(week_str, plan_df)
    # Fall back to DB if Excel is empty or doesn't contain the current week
    if week_plan.empty:
        plan_df = get_plan_from_db()
        week_plan = get_plan_by_week(week_str, plan_df)
    if rep_arg:
        week_plan = week_plan[week_plan["Sales_Rep"] == rep_arg] if not week_plan.empty else week_plan

    prefill = st.session_state.get("prefill", {})

    # Plan selector
    plan_choices = [T("fill_manually")]
    if not week_plan.empty:
        plan_choices += [
            f"{r['Company']} — {r['Contact_Person']} ({r.get('Sales_Rep','')})"
            for _, r in week_plan.iterrows()
        ]
    if len(plan_choices) > 1:
        selected_plan = st.selectbox(
            f"📋 {T('load_from_plan')} ({week_str})",
            plan_choices,
            key="plan_sel_visit",
        )
        if selected_plan != T("fill_manually"):
            idx = plan_choices.index(selected_plan) - 1
            row = week_plan.iloc[idx]
            prefill = {
                "company":    row.get("Company", ""),
                "contact":    row.get("Contact_Person", ""),
                "industry":   row.get("Industry", "Mining"),
                "product":    row.get("Product", PRODUCTS[0]),
                "visit_type": row.get("Visit_Type", VISIT_TYPES[0]),
                "sales_rep":  row.get("Sales_Rep", SALES_REPS[0]),
            }

    with st.form("form_visit", clear_on_submit=True):
        c1, c2 = st.columns(2)
        with c1:
            company       = st.text_input(T("company") + " *",       value=prefill.get("company", ""))
            contact_person = st.text_input(T("contact_person") + " *", value=prefill.get("contact", ""))
            contact_title  = st.text_input(T("contact_title"),          value=prefill.get("contact_title", ""))
            ind_i = INDUSTRIES.index(prefill["industry"]) if prefill.get("industry") in INDUSTRIES else 0
            industry = st.selectbox(T("industry"), INDUSTRIES, index=ind_i)
        with c2:
            sr_i = SALES_REPS.index(prefill["sales_rep"]) if prefill.get("sales_rep") in SALES_REPS else 0
            sales_rep = st.selectbox(T("sales_rep") + " *", SALES_REPS, index=sr_i)
            pr_i = PRODUCTS.index(prefill["product"]) if prefill.get("product") in PRODUCTS else 0
            product   = st.selectbox(T("product") + " *", PRODUCTS, index=pr_i)
            stage     = st.selectbox(
                T("stage") + " *", STAGES,
                format_func=lambda s: STAGE_EMOJI.get(s, "") + " " + s,
            )
            vt_i = VISIT_TYPES.index(prefill["visit_type"]) if prefill.get("visit_type") in VISIT_TYPES else 0
            visit_type = st.selectbox(T("visit_type"), VISIT_TYPES, index=vt_i)

        dc1, dc2 = st.columns(2)
        with dc1:
            visit_date = st.date_input(T("date"), value=today)
        with dc2:
            follow_up  = st.date_input(T("follow_up"), value=today + timedelta(days=7))

        notes   = st.text_area(T("notes"), placeholder="Key discussion points, next steps…")
        promote = st.checkbox(
            T("promote_opp"),
            value=(stage in ["Warm", "Hot"]) if stage else False,
        )
        submitted = st.form_submit_button(T("save"), type="primary", use_container_width=True)

    if submitted:
        if not company.strip() or not contact_person.strip():
            st.error(T("required"))
        else:
            try:
                vid = create_visit({
                    "date":           visit_date.isoformat(),
                    "week":           get_week_str(visit_date),
                    "sales_rep":      sales_rep,
                    "company":        company.strip(),
                    "contact_person": contact_person.strip(),
                    "contact_title":  contact_title.strip(),
                    "industry":       industry,
                    "product":        product,
                    "stage":          stage,
                    "visit_type":     visit_type,
                    "notes":          notes.strip(),
                    "follow_up":      follow_up.isoformat(),
                })
                st.success(T("visit_saved") + f"  `{vid}`")
                if promote:
                    prob = {"Cold": 20, "Warm": 40, "Hot": 70}.get(stage, 20)
                    oid = create_opportunity({
                        "visit_id":       vid,
                        "company":        company.strip(),
                        "contact_person": contact_person.strip(),
                        "industry":       industry,
                        "product":        product,
                        "stage":          stage,
                        "value_usd":      0,
                        "probability":    prob,
                        "sales_rep":      sales_rep,
                        "created_date":   visit_date.isoformat(),
                        "est_close_date": (visit_date + timedelta(days=60)).isoformat(),
                        "notes":          notes.strip(),
                    })
                    st.info(f"🎯 Opportunity created: `{oid}`")
                st.session_state["prefill"] = {}
            except Exception as exc:
                st.error(f"{T('error_save')}: {exc}")


# ══════════════════════════════════════════════════════════════════════════════
#  LOG OPPORTUNITY
# ══════════════════════════════════════════════════════════════════════════════
elif page == "log_opp":
    _page_title("nav_opp.png", T("nav_opp"))
    st.caption("Track opportunities through Cold → Warm → Hot → Closed")

    tab_new, tab_upd = st.tabs([T("new_record"), T("update_stage")])

    with tab_new:
        with st.form("form_opp", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                company       = st.text_input(T("company") + " *")
                contact_person = st.text_input(T("contact_person") + " *")
                industry      = st.selectbox(T("industry"), INDUSTRIES)
                product       = st.selectbox(T("product") + " *", PRODUCTS)
            with c2:
                sales_rep  = st.selectbox(T("sales_rep") + " *", SALES_REPS)
                stage      = st.selectbox(
                    T("stage"), OPP_STAGES[:3],
                    format_func=lambda s: STAGE_EMOJI.get(s, "") + " " + s,
                )
                value_usd  = st.number_input(T("value_usd"),   min_value=0, step=5000, value=0)
                probability = st.slider(T("probability"), 0, 100, 30)

            dc1, dc2 = st.columns(2)
            with dc1:
                created_date = st.date_input(T("date"), value=today)
            with dc2:
                est_close    = st.date_input(T("est_close"), value=today + timedelta(days=45))

            notes = st.text_area(T("notes"))

            all_v = get_all_visits()
            if not all_v.empty:
                v_opts = ["None"] + [
                    f"{r['ID']} — {r['Company']} ({r.get('Sales_Rep', '')})"
                    for _, r in all_v.iterrows()
                ]
                linked = st.selectbox(T("link_visit"), v_opts)
                visit_id = linked.split(" — ")[0] if linked != "None" else ""
            else:
                visit_id = ""

            submitted = st.form_submit_button(T("save"), type="primary", use_container_width=True)

        if submitted:
            if not company.strip() or not contact_person.strip():
                st.error(T("required"))
            else:
                try:
                    oid = create_opportunity({
                        "visit_id":       visit_id,
                        "company":        company.strip(),
                        "contact_person": contact_person.strip(),
                        "industry":       industry,
                        "product":        product,
                        "stage":          stage,
                        "value_usd":      value_usd,
                        "probability":    probability,
                        "sales_rep":      sales_rep,
                        "created_date":   created_date.isoformat(),
                        "est_close_date": est_close.isoformat(),
                        "notes":          notes.strip(),
                    })
                    st.success(T("opp_saved") + f"  `{oid}`")
                except Exception as exc:
                    st.error(f"{T('error_save')}: {exc}")

    with tab_upd:
        active_opps = get_opportunities(sales_rep=rep_arg)
        if active_opps.empty:
            st.info("No active opportunities yet. Log one first!")
        else:
            opp_labels = [
                f"{r['ID']} — {r['Company']} · {STAGE_EMOJI.get(r['Stage'],'')} {r['Stage']} "
                f"(${r.get('Value_USD', 0):,.0f})"
                for _, r in active_opps.iterrows()
            ]
            sel = st.selectbox("Select Opportunity", opp_labels)
            opp_id = sel.split(" — ")[0]

            new_stage = st.selectbox(
                "New Stage", OPP_STAGES,
                format_func=lambda s: STAGE_EMOJI.get(s, "") + " " + s,
            )
            uc1, uc2 = st.columns(2)
            with uc1:
                if st.button(T("update"), type="primary"):
                    ok = update_opportunity_stage(opp_id, new_stage)
                    if ok:
                        st.success(f"✅ Updated to {new_stage}")
                        if new_stage == "Closed Won":
                            st.balloons()
                    else:
                        st.error("Opportunity not found.")
            with uc2:
                if new_stage == "Closed Won":
                    if st.button("💰 Also Log Sale"):
                        st.session_state["page"] = "log_sale"
                        st.session_state["prefill"] = {"opp_id": opp_id}
                        st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
#  LOG SALE
# ══════════════════════════════════════════════════════════════════════════════
elif page == "log_sale":
    _page_title("nav_sale.png", T("nav_sale"))
    st.caption("🏆 Register a closed deal")

    prefill  = st.session_state.get("prefill", {})
    all_opps = get_all_opportunities()

    with st.form("form_sale", clear_on_submit=True):
        c1, c2 = st.columns(2)
        with c1:
            company       = st.text_input(T("company") + " *",       value=prefill.get("company", ""))
            contact_person = st.text_input(T("contact_person"),        value=prefill.get("contact_person", ""))
            product       = st.selectbox(T("product") + " *", PRODUCTS)
        with c2:
            sales_rep  = st.selectbox(T("sales_rep") + " *", SALES_REPS)
            amount_usd = st.number_input(T("amount_usd"), min_value=0, step=5000, value=0)
            sale_date  = st.date_input(T("date"), value=today)

        notes = st.text_area(
            T("notes"),
            placeholder="Contract details, delivery timeline, implementation notes…"
        )

        opp_id = ""
        if not all_opps.empty:
            hot_opps = all_opps[all_opps["Stage"].isin(["Hot", "Warm", "Closed Won"])]
            if not hot_opps.empty:
                opp_labels = ["None"] + [
                    f"{r['ID']} — {r['Company']} (${r.get('Value_USD', 0):,.0f})"
                    for _, r in hot_opps.iterrows()
                ]
                default_idx = 0
                if prefill.get("opp_id"):
                    matches = [i for i, l in enumerate(opp_labels) if prefill["opp_id"] in l]
                    if matches:
                        default_idx = matches[0]
                linked = st.selectbox(T("link_opp"), opp_labels, index=default_idx)
                opp_id = linked.split(" — ")[0] if linked != "None" else ""

        submitted = st.form_submit_button(T("save"), type="primary", use_container_width=True)

    if submitted:
        if not company.strip() or amount_usd == 0:
            st.error(T("amount_required"))
        else:
            try:
                sid = create_sale({
                    "opp_id":         opp_id,
                    "company":        company.strip(),
                    "contact_person": contact_person.strip(),
                    "product":        product,
                    "amount_usd":     amount_usd,
                    "date":           sale_date.isoformat(),
                    "week":           get_week_str(sale_date),
                    "sales_rep":      sales_rep,
                    "notes":          notes.strip(),
                })
                if opp_id:
                    update_opportunity_stage(opp_id, "Closed Won")
                st.success(T("sale_saved") + f"  `{sid}`  —  **${amount_usd:,} USD**")
                st.balloons()
                st.session_state["prefill"] = {}
            except Exception as exc:
                st.error(f"{T('error_save')}: {exc}")


# ══════════════════════════════════════════════════════════════════════════════
#  RECORDS
# ══════════════════════════════════════════════════════════════════════════════
elif page == "records":
    _page_title("nav_records.png", T("nav_records"))

    tab_v, tab_o, tab_s, tab_p = st.tabs([
        T("visits"), T("opportunities"), T("sales"), "📋 Plan",
    ])

    # ── Visits ────────────────────────────────────────────────────────────────
    with tab_v:
        df = get_all_visits()
        if rep_arg and not df.empty:
            df = df[df["Sales_Rep"] == rep_arg]

        # Period filter
        week_start, month_start, q_start, year_start = _periods()
        cur_week_str = get_week_str(today)
        period_v = st.radio(
            "🗓️ Period",
            ["All", "Week", "Month", "Quarter", "Year"],
            horizontal=True,
            key="rec_v_period",
        )
        if not df.empty:
            if period_v == "Week":
                # Match by ISO week string so current week always shows correctly
                if "Week" in df.columns:
                    df = df[df["Week"].astype(str) == cur_week_str]
                else:
                    df["_date"] = pd.to_datetime(df["Date"], errors="coerce").dt.date
                    df = df[(df["_date"] >= week_start) & (df["_date"] <= today)]
            elif period_v == "Month" and "Date" in df.columns:
                df["_date"] = pd.to_datetime(df["Date"], errors="coerce").dt.date
                df = df[df["_date"] >= month_start]
            elif period_v == "Quarter" and "Date" in df.columns:
                df["_date"] = pd.to_datetime(df["Date"], errors="coerce").dt.date
                df = df[df["_date"] >= q_start]
            elif period_v == "Year" and "Date" in df.columns:
                df["_date"] = pd.to_datetime(df["Date"], errors="coerce").dt.date
                df = df[df["_date"] >= year_start]

        fc1, fc2, fc3 = st.columns(3)
        with fc1:
            prod_f = st.multiselect("Product", PRODUCTS, default=PRODUCTS, key="v_prd")
        with fc2:
            vtype_f = st.multiselect("Visit Type", VISIT_TYPES, default=VISIT_TYPES, key="v_vtype")
        with fc3:
            rep_f = st.multiselect("Rep", SALES_REPS, default=SALES_REPS, key="v_rep") if rep_filt == "All" else None

        if not df.empty:
            if prod_f:
                df = df[df["Product"].isin(prod_f)]
            if vtype_f and "Visit_Type" in df.columns:
                df = df[df["Visit_Type"].isin(vtype_f)]
            if rep_f:
                df = df[df["Sales_Rep"].isin(rep_f)]
            st.caption(f"{len(df)} {T('records_found')}")
            cols = ["Date", "Week", "Sales_Rep", "Company", "Contact_Person", "Product", "Visit_Type", "Notes"]
            cols = [c for c in cols if c in df.columns]
            st.dataframe(
                df[cols].sort_values("Date", ascending=False),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info(T("no_data"))

    # ── Opportunities ─────────────────────────────────────────────────────────
    with tab_o:
        df = get_all_opportunities()
        if rep_arg and not df.empty:
            df = df[df["Sales_Rep"] == rep_arg]

        # Period filter
        period_o = st.radio(
            "🗓️ Period",
            ["All", "Week", "Month", "Quarter", "Year"],
            horizontal=True,
            key="rec_o_period",
        )
        if not df.empty and "Created_Date" in df.columns:
            df["_date"] = pd.to_datetime(df["Created_Date"], errors="coerce").dt.date
            if period_o == "Week":
                df = df[(df["_date"] >= week_start) & (df["_date"] <= today)]
            elif period_o == "Month":
                df = df[df["_date"] >= month_start]
            elif period_o == "Quarter":
                df = df[df["_date"] >= q_start]
            elif period_o == "Year":
                df = df[df["_date"] >= year_start]

        fc1, fc2 = st.columns(2)
        with fc1:
            stg_f = st.multiselect("Stage", OPP_STAGES, default=OPP_STAGES[:3], key="o_stg")
        with fc2:
            pr_f = st.multiselect("Product", PRODUCTS, default=PRODUCTS, key="o_prd")

        if not df.empty:
            if stg_f:
                df = df[df["Stage"].isin(stg_f)]
            if pr_f:
                df = df[df["Product"].isin(pr_f)]

            total_val = df["Value_USD"].sum() if "Value_USD" in df.columns else 0
            c1, c2 = st.columns(2)
            c1.metric(T("pipeline_value"), f"${total_val:,.0f}")
            c2.metric(T("opportunities"),  len(df))

            cols = ["Created_Date", "Sales_Rep", "Company", "Contact_Person",
                    "Product", "Stage", "Value_USD", "Probability", "Est_Close_Date"]
            cols = [c for c in cols if c in df.columns]
            st.dataframe(
                df[cols].sort_values("Created_Date", ascending=False),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info(T("no_data"))

    # ── Sales ─────────────────────────────────────────────────────────────────
    with tab_s:
        df = get_all_sales()
        if rep_arg and not df.empty:
            df = df[df["Sales_Rep"] == rep_arg]

        # Period filter
        period_s = st.radio(
            "🗓️ Period",
            ["All", "Week", "Month", "Quarter", "Year"],
            horizontal=True,
            key="rec_s_period",
        )
        if not df.empty and "Date" in df.columns:
            df["_date"] = pd.to_datetime(df["Date"], errors="coerce").dt.date
            if period_s == "Week":
                df = df[(df["_date"] >= week_start) & (df["_date"] <= today)]
            elif period_s == "Month":
                df = df[df["_date"] >= month_start]
            elif period_s == "Quarter":
                df = df[df["_date"] >= q_start]
            elif period_s == "Year":
                df = df[df["_date"] >= year_start]

        if not df.empty:
            total = df["Amount_USD"].sum() if "Amount_USD" in df.columns else 0
            c1, c2 = st.columns(2)
            c1.metric(T("total_revenue"), f"${total:,.0f}")
            c2.metric(T("sales"),         len(df))
            cols = ["Date", "Sales_Rep", "Company", "Product", "Amount_USD", "Notes"]
            cols = [c for c in cols if c in df.columns]
            st.dataframe(
                df[cols].sort_values("Date", ascending=False),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info(T("no_data"))

    # ── Plan ──────────────────────────────────────────────────────────────────
    with tab_p:
        st.subheader("📋 Visit Plan")

        uploaded = st.file_uploader(T("upload_plan"), type=["xlsx"], key="plan_uploader")
        if uploaded:
            plan_df = read_plan_from_uploaded(uploaded)
            st.session_state["plan_df"]     = plan_df
            st.session_state["plan_loaded"] = True
            st.success(f"✅ Plan loaded: {len(plan_df)} rows")

        plan_df = None
        if st.session_state.get("plan_loaded"):
            plan_df = st.session_state["plan_df"]
        elif not IS_CLOUD:
            plan_df = read_plan_excel()

        # Fallback: read from the Plan tab in Google Sheets
        # Also fall back if Excel exists but doesn't have the current week
        cur_week_check = get_week_str(today)
        if plan_df is None or plan_df.empty or (
            "Week" in (plan_df.columns if plan_df is not None else [])
            and cur_week_check not in plan_df["Week"].astype(str).values
        ):
            plan_df = get_plan_from_db()

        if plan_df is not None and not plan_df.empty:
            if rep_arg:
                plan_df = plan_df[plan_df["Sales_Rep"] == rep_arg]

            weeks = sorted(plan_df["Week"].dropna().unique().tolist())
            cur_week = get_week_str(today)
            default_idx = weeks.index(cur_week) if cur_week in weeks else max(0, len(weeks) - 1)
            sel_week = st.selectbox(T("plan_week"), weeks, index=default_idx, key="plan_week_sel")
            week_plan = plan_df[plan_df["Week"] == sel_week]

            actual_v = get_all_visits()
            st.subheader(f"{T('plan_vs_actual')} — {sel_week}")

            for _, row in week_plan.iterrows():
                done = False
                if not actual_v.empty and "Company" in actual_v.columns:
                    done = not actual_v[
                        (actual_v["Company"].str.lower() == str(row.get("Company", "")).lower())
                        & (actual_v["Week"] == sel_week)
                    ].empty
                icon = "✅" if done else "⏳"
                pc1, pc2, pc3, pc4, pc5 = st.columns([0.4, 2.5, 2, 1.5, 0.7])
                pc1.write(icon)
                pc2.write(f"**{row.get('Company','')}** — {row.get('Contact_Person','')}")
                pc3.write(f"{PRODUCT_EMOJI.get(row.get('Product',''),'📦')} {row.get('Product','')}")
                pc4.markdown(f'<span class="rep-pill">{row.get("Sales_Rep","")}</span>', unsafe_allow_html=True)
                with pc5:
                    if not done and st.button(T("log_it"), key=f"log_{row.name}_{sel_week}"):
                        st.session_state["prefill"] = {
                            "company":    row.get("Company", ""),
                            "contact":    row.get("Contact_Person", ""),
                            "industry":   row.get("Industry", "Mining"),
                            "product":    row.get("Product", PRODUCTS[0]),
                            "visit_type": row.get("Visit_Type", VISIT_TYPES[0]),
                            "sales_rep":  row.get("Sales_Rep", SALES_REPS[0]),
                        }
                        st.session_state["page"] = "log_visit"
                        st.rerun()
        else:
            st.info(T("no_plan"))
            st.markdown(
                "👉 Run `create_excel_template.py` to generate the template, "
                "fill it in Google Drive, then upload it here."
            )


# ══════════════════════════════════════════════════════════════════════════════
#  KPIs & REPORTS
# ══════════════════════════════════════════════════════════════════════════════
elif page == "kpis":
    _page_title("nav_kpis.png", T("nav_kpis"))
    st.caption("Performance analytics — GoalPraxis MinePulse sales team")

    week_start, month_start, q_start, year_start = _periods()

    period = st.radio(
        "Period",
        ["Week", "Month", "Quarter", "Year"],
        horizontal=True,
        key="kpi_period",
    )
    period_map = {
        "Week":    (week_start,  T("this_week")),
        "Month":   (month_start, T("this_month")),
        "Quarter": (q_start,     T("this_quarter")),
        "Year":    (year_start,  T("this_year")),
    }
    start, label = period_map[period]

    visits = get_visits_by_period(start, today, rep_arg)
    sales  = get_sales_by_period(start, today, rep_arg)
    opps   = get_opportunities(include_closed=True, sales_rep=rep_arg)

    won      = opps[opps["Stage"] == "Closed Won"]   if not opps.empty else pd.DataFrame()
    active_o = opps[~opps["Stage"].isin(["Closed Won", "Closed Lost"])] if not opps.empty else pd.DataFrame()
    won_val  = won["Value_USD"].sum()  if not won.empty   else 0
    rev_tot  = sales["Amount_USD"].sum() if not sales.empty else 0

    # ── Summary KPIs ──────────────────────────────────────────────────────────
    k1, k2, k3, k4 = st.columns(4)
    k1.metric(T("visits"),        len(visits))
    k2.metric(T("active_opps"),   len(active_o))
    k3.metric(T("won_value"),     f"${won_val:,.0f}")
    k4.metric(T("total_revenue"), f"${rev_tot:,.0f}")

    st.markdown("---")

    col_l, col_r = st.columns(2)

    # ── LEFT ──────────────────────────────────────────────────────────────────
    with col_l:
        # Visits by rep bar chart
        st.subheader(f"📍 {T('by_rep')} — {T('visits')}")
        if not visits.empty and "Sales_Rep" in visits.columns:
            rep_vc = visits.groupby("Sales_Rep").size().reset_index(name="Visits")
            tgt    = (WEEKLY_TARGETS["visits"] if period == "Week" else
                      MONTHLY_TARGETS["visits"] if period == "Month" else
                      MONTHLY_TARGETS["visits"] * 3 if period == "Quarter" else
                      MONTHLY_TARGETS["visits"] * 12)
            rep_vc["Target"] = tgt
            st.bar_chart(rep_vc.set_index("Sales_Rep")[["Visits", "Target"]])
        else:
            st.info(T("no_data"))

        # Visits by product
        st.subheader(f"📦 {T('by_product')} — {T('visits')}")
        if not visits.empty and "Product" in visits.columns:
            prod_vc = visits.groupby("Product").size().reset_index(name="Visits")
            st.bar_chart(prod_vc.set_index("Product")["Visits"])
        else:
            st.info(T("no_data"))

        # Sales by rep
        st.subheader(f"💰 {T('by_rep')} — {T('sales')}")
        if not sales.empty and "Sales_Rep" in sales.columns:
            s_rep = sales.groupby("Sales_Rep")["Amount_USD"].sum().reset_index()
            st.bar_chart(s_rep.set_index("Sales_Rep")["Amount_USD"])
        else:
            st.info(T("no_data"))

    # ── RIGHT ─────────────────────────────────────────────────────────────────
    with col_r:
        # Pipeline by stage
        st.subheader(f"🎯 Pipeline — {T('by_stage')}")
        if not opps.empty and "Stage" in opps.columns:
            stg_summ = (
                opps.groupby("Stage")
                .agg(Count=("ID", "count"), Value=("Value_USD", "sum"))
                .reindex(OPP_STAGES)
                .fillna(0)
            )
            for stage in OPP_STAGES:
                row = stg_summ.loc[stage] if stage in stg_summ.index else None
                if row is None:
                    continue
                cnt = int(row["Count"])
                val = row["Value"]
                st.markdown(
                    f"{STAGE_EMOJI.get(stage,'')} **{stage}**: "
                    f"{cnt} opp{'s' if cnt != 1 else ''} · ${val:,.0f}",
                )
        else:
            st.info(T("no_data"))

        st.markdown("---")

        # Conversion funnel
        st.subheader(f"🔄 {T('conversion_funnel')}")
        visits_cnt = len(visits)
        funnel = {
            "Leads (Visits)": visits_cnt,
            "Cold ❄️":        len(opps[opps["Stage"] == "Cold"])    if not opps.empty else 0,
            "Warm 🔶":        len(opps[opps["Stage"] == "Warm"])    if not opps.empty else 0,
            "Hot 🔥":         len(opps[opps["Stage"] == "Hot"])     if not opps.empty else 0,
            "Won ✅":         len(won),
        }
        funnel_df = pd.DataFrame.from_dict(funnel, orient="index", columns=["Count"])
        funnel_df.index.name = "Stage"
        st.dataframe(funnel_df, use_container_width=True)

        # Pipeline by product
        st.markdown("---")
        st.subheader(f"📦 Pipeline — {T('by_product')}")
        if not opps.empty and "Product" in opps.columns:
            p_val = (
                opps[~opps["Stage"].isin(["Closed Lost"])]
                .groupby("Product")["Value_USD"]
                .sum()
                .reset_index()
                .sort_values("Value_USD", ascending=False)
            )
            for _, row in p_val.iterrows():
                prd = row["Product"]
                val = row["Value_USD"]
                em  = PRODUCT_EMOJI.get(prd, "📦")
                st.markdown(f"{em} **{prd}**: ${val:,.0f}")
        else:
            st.info(T("no_data"))

    # ── Conversion Rates ───────────────────────────────────────────────────────
    st.markdown("---")
    st.subheader("🔁 Conversion Rates")
    st.caption(
        "Visit → Opportunity: how many visits in the period resulted in a new opportunity being opened.  "
        "Opportunity → Sale: how many opportunities created in the period were closed as Won."
    )

    # Filter opps by Created_Date within the period
    all_opps_cd = get_all_opportunities()
    if rep_arg and not all_opps_cd.empty:
        all_opps_cd = all_opps_cd[all_opps_cd["Sales_Rep"] == rep_arg]

    opps_in_period = pd.DataFrame()
    if not all_opps_cd.empty and "Created_Date" in all_opps_cd.columns:
        cd = pd.to_datetime(all_opps_cd["Created_Date"], errors="coerce").dt.date
        opps_in_period = all_opps_cd[(cd >= start) & (cd <= today)]

    won_in_period  = opps_in_period[opps_in_period["Stage"] == "Closed Won"]  if not opps_in_period.empty else pd.DataFrame()
    lost_in_period = opps_in_period[opps_in_period["Stage"] == "Closed Lost"] if not opps_in_period.empty else pd.DataFrame()
    closed_in_period = len(won_in_period) + len(lost_in_period)

    v_count  = len(visits)
    o_count  = len(opps_in_period)
    wo_count = len(won_in_period)

    v2o = round(o_count / v_count * 100, 1) if v_count > 0 else 0.0
    o2s = round(wo_count / closed_in_period * 100, 1) if closed_in_period > 0 else 0.0

    cr1, cr2, cr3, cr4 = st.columns(4)
    cr1.metric(
        "Visits in Period",
        v_count,
        help=f"Recorded visits between {start} and {today}",
    )
    cr2.metric(
        "Opps Opened in Period",
        o_count,
        help="Opportunities whose Created_Date falls in the selected period",
    )
    cr3.metric(
        "Visit → Opportunity Rate",
        f"{v2o}%",
        help="Opportunities opened ÷ visits recorded × 100",
    )
    cr4.metric(
        "Opportunity → Sale Rate",
        f"{o2s}%",
        help=f"Closed Won ({wo_count}) ÷ total closed ({closed_in_period} won+lost) × 100 for opps created in period",
    )

    # Per-rep breakdown
    if rep_filt == "All":
        all_v_rep = get_all_visits()
        all_o_rep = get_all_opportunities()
        rep_rows = []
        for r in SALES_REPS:
            rv = all_v_rep[all_v_rep["Sales_Rep"] == r] if not all_v_rep.empty else pd.DataFrame()
            rv_date = pd.to_datetime(rv["Date"], errors="coerce").dt.date if not rv.empty and "Date" in rv.columns else pd.Series(dtype="object")
            rv_p = rv[(rv_date >= start) & (rv_date <= today)] if not rv.empty and len(rv_date) == len(rv) else pd.DataFrame()

            ro = all_o_rep[all_o_rep["Sales_Rep"] == r] if not all_o_rep.empty else pd.DataFrame()
            ro_cd = pd.to_datetime(ro["Created_Date"], errors="coerce").dt.date if not ro.empty and "Created_Date" in ro.columns else pd.Series(dtype="object")
            ro_p = ro[(ro_cd >= start) & (ro_cd <= today)] if not ro.empty and len(ro_cd) == len(ro) else pd.DataFrame()

            won_r  = len(ro_p[ro_p["Stage"] == "Closed Won"])  if not ro_p.empty else 0
            lost_r = len(ro_p[ro_p["Stage"] == "Closed Lost"]) if not ro_p.empty else 0
            closed_r = won_r + lost_r

            v2o_r = round(len(ro_p) / len(rv_p) * 100, 1) if len(rv_p) > 0 else 0.0
            o2s_r = round(won_r / closed_r * 100, 1)        if closed_r > 0   else 0.0

            rep_rows.append({
                "Rep":            r,
                "Visits":         len(rv_p),
                "Opps Opened":    len(ro_p),
                "Visit→Opp %":   v2o_r,
                "Opp→Sale %":    o2s_r,
            })

        if rep_rows:
            rep_conv_df = pd.DataFrame(rep_rows).set_index("Rep")
            st.dataframe(rep_conv_df, use_container_width=True)

    # ── Plan vs Actual ─────────────────────────────────────────────────────────
    st.markdown("---")
    st.subheader(f"📊 {T('plan_vs_actual')}")
    st.caption(
        "**Planned visits** (from the sales plan) vs **recorded visits** (logged in the app), grouped by week. "
        "The plan is set in Records → Plan; actual = visits logged for that week."
    )

    # Load plan — fall back to DB just like the Home page
    kpi_plan_df = read_plan_excel() if not IS_CLOUD else (st.session_state.get("plan_df") or pd.DataFrame())
    if kpi_plan_df is None or kpi_plan_df.empty:
        kpi_plan_df = get_plan_from_db()
    else:
        # Make sure DB weeks are covered even when Excel template lacks them
        db_weeks = set(get_plan_from_db()["Week"].dropna().astype(str).tolist()) if not get_plan_from_db().empty else set()
        excel_weeks = set(kpi_plan_df["Week"].dropna().astype(str).tolist())
        if not db_weeks.issubset(excel_weeks):
            kpi_plan_df = get_plan_from_db()

    all_v = get_all_visits()

    if kpi_plan_df is not None and not kpi_plan_df.empty:
        # Determine which weeks fall inside the selected period
        if "Planned_Date" in kpi_plan_df.columns:
            kpi_plan_df["_pd"] = pd.to_datetime(kpi_plan_df["Planned_Date"], errors="coerce").dt.date
            period_plan = kpi_plan_df[(kpi_plan_df["_pd"] >= start) & (kpi_plan_df["_pd"] <= today)]
        else:
            period_plan = kpi_plan_df  # fallback: use all rows

        weeks = sorted(period_plan["Week"].dropna().astype(str).unique().tolist())

        if not weeks:
            st.info(f"No planned visits found for the selected period ({label}).")
        else:
            # Build summary rows for the table
            pva_rows = []
            for wk in weeks:
                planned = kpi_plan_df[kpi_plan_df["Week"].astype(str) == wk]
                if "Week" in all_v.columns:
                    actual = all_v[all_v["Week"].astype(str) == wk]
                else:
                    actual = pd.DataFrame()
                if rep_arg:
                    planned = planned[planned["Sales_Rep"] == rep_arg] if not planned.empty else planned
                    actual  = actual[actual["Sales_Rep"]  == rep_arg] if not actual.empty  else actual
                p_cnt = len(planned)
                a_cnt = len(actual)
                pct   = int(a_cnt / p_cnt * 100) if p_cnt > 0 else 0
                status = "🟢 On target" if pct >= 100 else "🟡 In progress" if pct >= 60 else "🔴 Behind"
                pva_rows.append({
                    "Week": wk,
                    "Planned": p_cnt,
                    "Recorded": a_cnt,
                    "Remaining": max(p_cnt - a_cnt, 0),
                    "% Complete": pct,
                    "Status": status,
                })

            # Metric cards — explicit labels so order is never ambiguous
            st.caption("**📋 Planned** = visits on the sales plan  ·  **📍 Recorded** = visits actually logged")
            n_cols = min(len(weeks), 6)
            pva_cols = st.columns(n_cols)
            for i, row in enumerate(pva_rows):
                pct = row["% Complete"]
                col = pva_cols[i % n_cols]
                col.metric(
                    label=row["Week"],
                    value=f"📍 {row['Recorded']}  /  📋 {row['Planned']}",
                    delta=f"{row['Status']}  {pct}%",
                    help=f"{row['Recorded']} visits recorded out of {row['Planned']} planned for {row['Week']}. "
                         f"{row['Remaining']} still to go.",
                )

            # Summary table — unambiguous at a glance
            st.markdown("&nbsp;")
            pva_df = pd.DataFrame(pva_rows).set_index("Week")
            st.dataframe(pva_df, use_container_width=True)
    else:
        st.info(
            "No plan data found. Add visits in the **Records → Plan** tab to see Plan vs Actual."
        )

# ══════════════════════════════════════════════════════════════════
# PAGE: SELLER GUIDE
# ══════════════════════════════════════════════════════════════════
elif page == "guide":
    _page_title("nav_guide.png", "Seller Guide — MinePulse")
    st.caption("Everything you need to log activities, manage your pipeline, and close deals.")
    st.markdown("---")

    tab_workflow, tab_products, tab_excel, tab_faq = st.tabs([
        "🔄 Daily Workflow",
        "📦 Products",
        "📊 Excel Plan",
        "❓ FAQ",
    ])

    # ─── TAB 1: DAILY WORKFLOW ──────────────────────────────────────
    with tab_workflow:
        st.subheader("Your Daily Sales Workflow")
        st.markdown("""
Follow this sequence every day to keep your pipeline accurate and your manager informed.

---

### 1️⃣  Log a Client Visit
> Every time you visit or call a prospect — log it first.

1. Click **Log Visit** in the left sidebar.
2. Fill in:
   - **Sales Rep** — select your name
   - **Company** — the mining company you visited
   - **Product** — which MinePulse product you discussed
   - **Notes** — key takeaways (1-2 sentences is enough)
3. Click **Save Visit**. Done — a row is added to the database instantly.

---

### 2️⃣  Log an Opportunity (when there's real interest)
> After a visit generates interest, create an opportunity.

1. Click **Log Opportunity**.
2. Fill in:
   - **Company**, **Product**, **Sales Rep**
   - **Stage** — start at `Cold` for new leads
   - **Value (USD)** — estimated deal size
   - **Expected Close Date** — your best estimate
3. Click **Save Opportunity**.

**Updating stages** — return to Log Opportunity whenever the deal moves forward:

| Stage | What it means |
|---|---|
| ❄️ Cold | First contact made, interest confirmed |
| 🔶 Warm | Demo done or proposal sent |
| 🔥 Hot  | Negotiating price / legal review |
| ✅ Closed Won | Contract signed — log the sale too! |
| ❌ Closed Lost | Deal fell through — add reason in notes |

---

### 3️⃣  Log a Sale (when you close)
> Every Closed Won opportunity needs a corresponding sale record.

1. Click **Log Sale**.
2. Fill in **Company**, **Product**, **Amount (USD)**, and **Close Date**.
3. Click **Save Sale**.

This feeds into the **KPIs** page — your numbers will appear in real time.

---

### 4️⃣  Review your KPIs weekly
> Every Friday — spend 5 minutes reviewing your numbers.

- Go to **KPIs** → check your visit count vs plan.
- Review open pipeline: any Hot deals you can push to close?
- Update stage on any Warm/Hot opportunities that moved.
""")

    # ─── TAB 2: PRODUCTS ────────────────────────────────────────────
    with tab_products:
        st.subheader("MinePulse Product Overview")

        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown("""
<div style='background:#dbeafe;border-left:4px solid #1a6ed8;border-radius:10px;padding:16px 18px;'>
<h3 style='color:#1d4ed8;font-family:Montserrat,sans-serif;margin:0 0 8px'>🔵 MinePulse Locate</h3>
<p style='color:#1e3a8a;font-size:.85rem;margin:0'>
<b>What it does:</b> Real-time GPS + UWB indoor/outdoor tracking of equipment and personnel on mine sites.<br><br>
<b>Key value:</b> Operators know where every asset is — zero search time, fewer accidents.<br><br>
<b>Best prospect:</b> Open-pit or underground mines with &gt;50 mobile assets.<br><br>
<b>Typical deal:</b> $15,000 – $45,000
</p></div>
""", unsafe_allow_html=True)

        with c2:
            st.markdown("""
<div style='background:#fefce8;border-left:4px solid #d4a017;border-radius:10px;padding:16px 18px;'>
<h3 style='color:#92400e;font-family:Montserrat,sans-serif;margin:0 0 8px'>🟡 MinePulse Optimize</h3>
<p style='color:#78350f;font-size:.85rem;margin:0'>
<b>What it does:</b> Equipment utilization analytics — idle time, shift efficiency, cycle time dashboards.<br><br>
<b>Key value:</b> Mines typically recover 15-25% of lost equipment hours after 90 days.<br><br>
<b>Best prospect:</b> Operations with haul trucks, loaders, or drills that management suspects are underutilized.<br><br>
<b>Typical deal:</b> $25,000 – $60,000
</p></div>
""", unsafe_allow_html=True)

        with c3:
            st.markdown("""
<div style='background:#ccfbf1;border-left:4px solid #0eaeb8;border-radius:10px;padding:16px 18px;'>
<h3 style='color:#0f766e;font-family:Montserrat,sans-serif;margin:0 0 8px'>🩵 MinePulse Protect</h3>
<p style='color:#134e4a;font-size:.85rem;margin:0'>
<b>What it does:</b> Proximity warning + collision avoidance between vehicles and workers — alerts in &lt;200ms.<br><br>
<b>Key value:</b> Directly reduces fatalities and LTI incidents. Strong ESG / compliance angle.<br><br>
<b>Best prospect:</b> Any operation that has had a proximity incident or is under regulatory pressure.<br><br>
<b>Typical deal:</b> $30,000 – $85,000
</p></div>
""", unsafe_allow_html=True)

        st.markdown("")
        st.info("💡 **Bundle tip**: Prospects who start with Locate often upgrade to Optimize/Protect within 12 months. Mention the bundle discount early.")

        st.markdown("---")
        st.subheader("Objection → Response Cheat Sheet")
        st.markdown("""
| Objection | Response |
|---|---|
| *"We already have a tracking system"* | Ask which one and focus on what it **doesn't** do (utilization analytics, indoor UWB, real-time proximity). Offer a side-by-side demo. |
| *"Too expensive right now"* | Anchor to cost of one lost production hour. Locate pays back in <6 months at most sites. |
| *"We need approval from HQ"* | Offer a 30-day pilot — low commitment, tangible data to show HQ. |
| *"Our team isn't technical"* | Emphasize the dashboard takes < 1 hour to learn. We handle all installation and training. |
| *"What about connectivity underground?"* | Explain UWB mesh does not require cellular — works completely offline. |
""")

    # ─── TAB 3: EXCEL PLAN ──────────────────────────────────────────
    with tab_excel:
        st.subheader("📊 Sales Plan Excel — How It Works")
        st.markdown("""
The Excel plan is your **personal weekly target sheet**. It lives in Google Drive and connects directly to this dashboard.

---

### Structure of the Excel file

| Column | Type | Description |
|---|---|---|
| **Week** | Text | e.g. `2025-W01`, `2025-W02` — ISO week label |
| **Sales_Rep** | Text | Your exact name as entered in the app |
| **Planned_Visits** | Number | How many client visits you plan for the week |
| **Planned_Opportunities** | Number | How many new opps you plan to open |
| **Planned_Revenue_USD** | Number | Forecasted closed revenue for the week |

---

### How to update the plan

1. Open the Excel file in Google Drive → **GoalPraxis_SalesPlan.xlsx**
2. Add or edit rows for each upcoming week
3. Make sure your name matches exactly what you use in the app
4. The **KPIs** page will compare your actual logged activities vs plan automatically

---

### Loading the plan into the dashboard (local / offline)

If you're using the app offline (not cloud):

1. Go to **Records** → **Plan** tab
2. Upload your `.xlsx` file using the file uploader
3. The KPIs page will immediately show Plan vs Actual

---

### Good habits

- Fill in next week's targets **every Friday afternoon**
- If your territory changes, update the Excel and reload the dashboard
- Keep past weeks — they're used for trend analysis
""")

    # ─── TAB 4: FAQ ─────────────────────────────────────────────────
    with tab_faq:
        st.subheader("Frequently Asked Questions")

        with st.expander("How do I fix a wrong entry?"):
            st.markdown("""
Currently edits are done directly in the Google Sheet:
1. Ask your manager or open Google Sheets and navigate to the **GoalPraxis_Sales_DB** sheet
2. Find the row (sort by Date or use Ctrl+F to search)
3. Edit the cell value directly
4. Changes appear in the dashboard after the next refresh (up to 60 seconds)
""")

        with st.expander("Why isn't my data showing up?"):
            st.markdown("""
- Make sure you clicked **Save** — look for the green success message
- Check your internet connection (data goes to Google Sheets)
- Try pressing **R** to force a dashboard refresh
- If the KPI numbers look stale, click **🔄 Refresh Data** on the Home page
""")

        with st.expander("What's the difference between a Visit and an Opportunity?"):
            st.markdown("""
- A **Visit** is any contact with a prospect — in person, phone, video call. Log every one.
- An **Opportunity** is created when the prospect shows real buying interest. One prospect can have multiple visits before becoming an opportunity.
- One opportunity can lead to one **Sale** when closed.
""")

        with st.expander("Who sees my data?"):
            st.markdown("""
All data is stored in a shared Google Sheet accessible to GoalPraxis management and all sales reps. There are no private records — be accurate and honest in your entries.
""")

        with st.expander("Can I use the dashboard on my phone?"):
            st.markdown("""
Yes. Open the same URL in your mobile browser. The layout adapts to smaller screens. For the best experience use Chrome or Safari in landscape mode.
""")

        with st.expander("How are KPI targets set?"):
            st.markdown("""
Targets come from the Excel plan file. Your manager sets weekly visit, opportunity, and revenue targets per rep. If you don't see your targets in KPIs, make sure your name in the Excel matches exactly what you select in the app (check for extra spaces or accents).
""")
