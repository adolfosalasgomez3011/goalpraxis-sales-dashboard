"""
GoalPraxis Sales Dashboard — Database module
Backend: Google Sheets (free, reliable, visible to team)
One spreadsheet "GoalPraxis_Sales_DB" with 4 tabs:
  Visits | Opportunities | Sales | Plan
"""

import gspread
from gspread.exceptions import APIError
from google.oauth2.service_account import Credentials
import streamlit as st
import pandas as pd
from datetime import datetime, date
import random
import string
import time
from typing import Optional

# ── Constants ─────────────────────────────────────────────────────────────────
SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

SALES_REPS = ["Mauricio SR", "Erick E", "Adolfo S"]

VISIT_HEADERS = [
    "ID", "Date", "Week", "Sales_Rep", "Company", "Contact_Person",
    "Contact_Title", "Industry", "Product", "Stage", "Visit_Type",
    "Notes", "Follow_Up_Date", "Created_At",
]

OPP_HEADERS = [
    "ID", "Visit_ID", "Company", "Contact_Person", "Industry",
    "Product", "Stage", "Value_USD", "Probability", "Sales_Rep",
    "Created_Date", "Est_Close_Date", "Notes", "Updated_At",
]

SALE_HEADERS = [
    "ID", "Opp_ID", "Company", "Contact_Person", "Product",
    "Amount_USD", "Date", "Week", "Sales_Rep", "Notes", "Created_At",
]

PLAN_HEADERS = [
    "Week", "Sales_Rep", "Company", "Contact_Person", "Phone",
    "Email", "Industry", "Product", "Visit_Type", "Planned_Date", "Notes",
]


# ── Helpers ───────────────────────────────────────────────────────────────────
def get_week_str(d: date) -> str:
    """Returns 'W012-2026' format (3-digit zero-padded ISO week number)."""
    return f"W{d.isocalendar()[1]:03d}-{d.year}"


def generate_id(prefix: str) -> str:
    """Generate unique ID like VIS-2026-A3F2K1."""
    year = datetime.now().year
    suffix = "".join(random.choices(string.ascii_uppercase + string.digits, k=6))
    return f"{prefix}-{year}-{suffix}"


# ── Google Sheets client ───────────────────────────────────────────────────────
@st.cache_resource
def _get_gc():
    """Authenticated gspread client — cached for the whole session."""
    try:
        cred_info = {k: v for k, v in st.secrets["google"].items() if k != "db_sheet_id"}
        creds = Credentials.from_service_account_info(cred_info, scopes=SCOPES)
        return gspread.authorize(creds)
    except Exception as exc:
        st.error(
            f"❌ Google credentials not found.\n\n"
            f"Copy `.streamlit/secrets.toml.example` → `.streamlit/secrets.toml` "
            f"and fill in your Google service account credentials.\n\nError: {exc}"
        )
        st.stop()


@st.cache_resource
def _get_spreadsheet():
    """Open the GoalPraxis_Sales_DB spreadsheet — cached."""
    gc = _get_gc()
    sheet_id = st.secrets["google"]["db_sheet_id"]
    return gc.open_by_key(sheet_id)


# Module-level worksheet cache — avoids repeated metadata reads
_ws_cache: dict = {}


def _worksheet(name: str, headers: list, retries: int = 5):
    """Get (or create) a worksheet and ensure headers are in row 1.
    Caches the worksheet object per name to avoid repeated read requests.
    Handles 429 rate-limit errors with a 65-second cooldown.
    """
    global _ws_cache
    if name in _ws_cache:
        return _ws_cache[name]
    for attempt in range(retries):
        try:
            sh = _get_spreadsheet()
            try:
                ws = sh.worksheet(name)
            except gspread.WorksheetNotFound:
                ws = sh.add_worksheet(title=name, rows=2000, cols=len(headers) + 2)
            # Ensure headers
            existing = ws.row_values(1)
            if existing != headers:
                ws.update("A1", [headers])
            _ws_cache[name] = ws
            return ws
        except APIError as exc:
            status = getattr(exc.response, "status_code", None)
            if status == 429 and attempt < retries - 1:
                wait = 65  # Sheets quota resets every 60 s
                print(f"  ⏳ Rate limit hit — waiting {wait}s before retry ({attempt+1}/{retries-1})…")
                time.sleep(wait)
            elif attempt < retries - 1:
                time.sleep(2 * (attempt + 1))
            else:
                raise
        except Exception as exc:
            if attempt < retries - 1:
                time.sleep(2 * (attempt + 1))
            else:
                raise


# ── DB init ──────────────────────────────────────────────────────────────────
def init_db():
    """Ensure all worksheets exist with correct headers."""
    try:
        _worksheet("Visits", VISIT_HEADERS)
        _worksheet("Opportunities", OPP_HEADERS)
        _worksheet("Sales", SALE_HEADERS)
        _worksheet("Plan", PLAN_HEADERS)
    except Exception as exc:
        st.warning(f"⚠️ Could not initialise DB tabs: {exc}")


def clear_sheet(name: str, headers: list):
    """Delete all data rows (keep header) from a worksheet. Used by seed scripts."""
    global _ws_cache
    _ws_cache.pop(name, None)          # evict cache so next call re-fetches
    ws = _worksheet(name, headers)
    all_rows = ws.get_all_values()
    if len(all_rows) > 1:
        ws.delete_rows(2, len(all_rows))
    _ws_cache.pop(name, None)          # evict again so next write uses fresh ws
    time.sleep(2)                      # small pause to avoid 429 after bulk delete


# ── Read helpers ──────────────────────────────────────────────────────────────
@st.cache_data(ttl=60)
def get_all_visits() -> pd.DataFrame:
    ws = _worksheet("Visits", VISIT_HEADERS)
    data = ws.get_all_records()
    if not data:
        return pd.DataFrame(columns=VISIT_HEADERS)
    df = pd.DataFrame(data)
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    return df


@st.cache_data(ttl=60)
def get_all_opportunities() -> pd.DataFrame:
    ws = _worksheet("Opportunities", OPP_HEADERS)
    data = ws.get_all_records()
    if not data:
        return pd.DataFrame(columns=OPP_HEADERS)
    df = pd.DataFrame(data)
    df["Created_Date"] = pd.to_datetime(df["Created_Date"], errors="coerce")
    df["Value_USD"] = pd.to_numeric(df["Value_USD"], errors="coerce").fillna(0)
    df["Probability"] = pd.to_numeric(df["Probability"], errors="coerce").fillna(0)
    return df


@st.cache_data(ttl=60)
def get_all_sales() -> pd.DataFrame:
    ws = _worksheet("Sales", SALE_HEADERS)
    data = ws.get_all_records()
    if not data:
        return pd.DataFrame(columns=SALE_HEADERS)
    df = pd.DataFrame(data)
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df["Amount_USD"] = pd.to_numeric(df["Amount_USD"], errors="coerce").fillna(0)
    return df


@st.cache_data(ttl=120)
def get_plan_from_db() -> pd.DataFrame:
    """Read the visit plan stored in the Plan tab (optional alternative to Excel)."""
    ws = _worksheet("Plan", PLAN_HEADERS)
    data = ws.get_all_records()
    if not data:
        return pd.DataFrame(columns=PLAN_HEADERS)
    return pd.DataFrame(data)


# ── Filtered reads ────────────────────────────────────────────────────────────
def get_visits_by_period(
    start: date, end: date, sales_rep: Optional[str] = None
) -> pd.DataFrame:
    df = get_all_visits()
    if df.empty:
        return df
    mask = (df["Date"].dt.date >= start) & (df["Date"].dt.date <= end)
    df = df[mask]
    if sales_rep:
        df = df[df["Sales_Rep"] == sales_rep]
    return df.reset_index(drop=True)


def get_opportunities(
    include_closed: bool = False, sales_rep: Optional[str] = None
) -> pd.DataFrame:
    df = get_all_opportunities()
    if df.empty:
        return df
    if not include_closed:
        df = df[~df["Stage"].isin(["Closed Won", "Closed Lost"])]
    if sales_rep:
        df = df[df["Sales_Rep"] == sales_rep]
    return df.reset_index(drop=True)


def get_sales_by_period(
    start: date, end: date, sales_rep: Optional[str] = None
) -> pd.DataFrame:
    df = get_all_sales()
    if df.empty:
        return df
    mask = (df["Date"].dt.date >= start) & (df["Date"].dt.date <= end)
    df = df[mask]
    if sales_rep:
        df = df[df["Sales_Rep"] == sales_rep]
    return df.reset_index(drop=True)


# ── Write operations ──────────────────────────────────────────────────────────
def create_visit(data: dict) -> str:
    ws = _worksheet("Visits", VISIT_HEADERS)
    vid = generate_id("VIS")
    row = [
        vid,
        data.get("date", ""),
        data.get("week", ""),
        data.get("sales_rep", ""),
        data.get("company", ""),
        data.get("contact_person", ""),
        data.get("contact_title", ""),
        data.get("industry", ""),
        data.get("product", ""),
        data.get("stage", ""),
        data.get("visit_type", ""),
        data.get("notes", ""),
        data.get("follow_up", ""),
        datetime.now().isoformat(timespec="seconds"),
    ]
    ws.append_row(row, value_input_option="USER_ENTERED")
    get_all_visits.clear()
    return vid


def create_opportunity(data: dict) -> str:
    ws = _worksheet("Opportunities", OPP_HEADERS)
    oid = generate_id("OPP")
    row = [
        oid,
        data.get("visit_id", ""),
        data.get("company", ""),
        data.get("contact_person", ""),
        data.get("industry", ""),
        data.get("product", ""),
        data.get("stage", ""),
        data.get("value_usd", 0),
        data.get("probability", 20),
        data.get("sales_rep", ""),
        data.get("created_date", date.today().isoformat()),
        data.get("est_close_date", ""),
        data.get("notes", ""),
        datetime.now().isoformat(timespec="seconds"),
    ]
    ws.append_row(row, value_input_option="USER_ENTERED")
    get_all_opportunities.clear()
    return oid


def update_opportunity_stage(opp_id: str, new_stage: str) -> bool:
    """Find opportunity by ID and update its Stage and Updated_At columns."""
    ws = _worksheet("Opportunities", OPP_HEADERS)
    try:
        cell = ws.find(opp_id, in_column=1)
        if cell is None:
            return False
        stage_col = OPP_HEADERS.index("Stage") + 1
        updated_col = OPP_HEADERS.index("Updated_At") + 1
        ws.update_cell(cell.row, stage_col, new_stage)
        ws.update_cell(cell.row, updated_col, datetime.now().isoformat(timespec="seconds"))
        get_all_opportunities.clear()
        return True
    except Exception:
        return False


def create_sale(data: dict) -> str:
    ws = _worksheet("Sales", SALE_HEADERS)
    sid = generate_id("SALE")
    row = [
        sid,
        data.get("opp_id", ""),
        data.get("company", ""),
        data.get("contact_person", ""),
        data.get("product", ""),
        data.get("amount_usd", 0),
        data.get("date", ""),
        data.get("week", ""),
        data.get("sales_rep", ""),
        data.get("notes", ""),
        datetime.now().isoformat(timespec="seconds"),
    ]
    ws.append_row(row, value_input_option="USER_ENTERED")
    get_all_sales.clear()
    return sid


# ── Batch write (seed / import) ───────────────────────────────────────────────
def batch_create_visits(rows: list[dict]) -> int:
    """Append many visit rows in a single API call. Returns number written."""
    if not rows:
        return 0
    ws = _worksheet("Visits", VISIT_HEADERS)
    now = datetime.now().isoformat(timespec="seconds")
    batch = []
    for data in rows:
        batch.append([
            generate_id("VIS"),
            data.get("date", ""),
            data.get("week", ""),
            data.get("sales_rep", ""),
            data.get("company", ""),
            data.get("contact_person", ""),
            data.get("contact_title", ""),
            data.get("industry", ""),
            data.get("product", ""),
            data.get("stage", ""),
            data.get("visit_type", ""),
            data.get("notes", ""),
            data.get("follow_up", ""),
            now,
        ])
    ws.append_rows(batch, value_input_option="USER_ENTERED")
    get_all_visits.clear()
    return len(batch)


def batch_create_opportunities(rows: list[dict]) -> int:
    """Append many opportunity rows in a single API call."""
    if not rows:
        return 0
    ws = _worksheet("Opportunities", OPP_HEADERS)
    now = datetime.now().isoformat(timespec="seconds")
    batch = []
    for data in rows:
        batch.append([
            generate_id("OPP"),
            data.get("visit_id", ""),
            data.get("company", ""),
            data.get("contact_person", ""),
            data.get("industry", ""),
            data.get("product", ""),
            data.get("stage", ""),
            data.get("value_usd", 0),
            data.get("probability", 20),
            data.get("sales_rep", ""),
            data.get("created_date", date.today().isoformat()),
            data.get("est_close_date", ""),
            data.get("notes", ""),
            now,
        ])
    ws.append_rows(batch, value_input_option="USER_ENTERED")
    get_all_opportunities.clear()
    return len(batch)


def batch_create_sales(rows: list[dict]) -> int:
    """Append many sale rows in a single API call."""
    if not rows:
        return 0
    ws = _worksheet("Sales", SALE_HEADERS)
    now = datetime.now().isoformat(timespec="seconds")
    batch = []
    for data in rows:
        batch.append([
            generate_id("SALE"),
            data.get("opp_id", ""),
            data.get("company", ""),
            data.get("contact_person", ""),
            data.get("product", ""),
            data.get("amount_usd", 0),
            data.get("date", ""),
            data.get("week", ""),
            data.get("sales_rep", ""),
            data.get("notes", ""),
            now,
        ])
    ws.append_rows(batch, value_input_option="USER_ENTERED")
    get_all_sales.clear()
    return len(batch)


def batch_create_plan(rows: list[dict]) -> int:
    """Append many plan rows in a single API call."""
    if not rows:
        return 0
    ws = _worksheet("Plan", PLAN_HEADERS)
    batch = []
    for data in rows:
        batch.append([
            data.get("week", ""),
            data.get("sales_rep", ""),
            data.get("company", ""),
            data.get("contact_person", ""),
            data.get("phone", ""),
            data.get("email", ""),
            data.get("industry", "Mining"),
            data.get("product", ""),
            data.get("visit_type", ""),
            data.get("planned_date", ""),
            data.get("notes", ""),
        ])
    ws.append_rows(batch, value_input_option="USER_ENTERED")
    get_plan_from_db.clear()
    return len(batch)
