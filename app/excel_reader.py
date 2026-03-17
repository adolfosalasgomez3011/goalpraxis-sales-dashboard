"""
GoalPraxis Sales Dashboard — Excel Plan Reader
Reads the visit/contact plan from:
  1. Local Google Drive sync path (when running locally)
  2. Streamlit file uploader (when running on Streamlit Cloud)
"""

import pandas as pd
from pathlib import Path
import os
import streamlit as st

# ── Local Google Drive path (Windows sync folder) ────────────────────────────
# Update this in .streamlit/secrets.toml under [excel] plan_gdrive_path
def _plan_path() -> str:
    try:
        return st.secrets["excel"]["plan_gdrive_path"]
    except Exception:
        return r"G:\My Drive\GoalPraxis\GoalPraxis_SalesPlan.xlsx"


IS_CLOUD = not os.path.exists(_plan_path())

PLAN_COLUMNS = [
    "Week", "Sales_Rep", "Company", "Contact_Person", "Phone",
    "Email", "Industry", "Product", "Visit_Type", "Planned_Date", "Notes",
]


def _parse_plan_df(df: pd.DataFrame) -> pd.DataFrame:
    """Normalise a raw plan DataFrame."""
    if df.empty:
        return pd.DataFrame(columns=PLAN_COLUMNS)
    # Accept either sheet name
    if "Planned_Date" in df.columns:
        df["Planned_Date"] = pd.to_datetime(df["Planned_Date"], errors="coerce")
    # Drop fully empty rows
    df = df[df["Week"].notna() & (df["Week"].astype(str).str.strip() != "")]
    return df.reset_index(drop=True)


def read_plan_excel(path: str = None) -> pd.DataFrame:
    """
    Read plan from local Excel file (Google Drive sync folder).
    Returns empty DataFrame if file not accessible (cloud environment).
    """
    if path is None:
        path = _plan_path()
    try:
        if not Path(path).exists():
            return pd.DataFrame(columns=PLAN_COLUMNS)
        df = pd.read_excel(path, sheet_name="Visit_Plan")
        return _parse_plan_df(df)
    except Exception as exc:
        print(f"Plan read error: {exc}")
        return pd.DataFrame(columns=PLAN_COLUMNS)


def read_plan_from_uploaded(uploaded_file) -> pd.DataFrame:
    """Read plan from a Streamlit UploadedFile object."""
    try:
        df = pd.read_excel(uploaded_file, sheet_name="Visit_Plan")
        return _parse_plan_df(df)
    except Exception as exc:
        st.error(f"Could not read plan file: {exc}")
        return pd.DataFrame(columns=PLAN_COLUMNS)


def get_plan_by_week(week_str: str, df: pd.DataFrame = None) -> pd.DataFrame:
    if df is None:
        df = read_plan_excel()
    if df.empty:
        return df
    return df[df["Week"].astype(str) == week_str].reset_index(drop=True)


def get_plan_by_rep(sales_rep: str, df: pd.DataFrame = None) -> pd.DataFrame:
    if df is None:
        df = read_plan_excel()
    if df.empty:
        return df
    return df[df["Sales_Rep"] == sales_rep].reset_index(drop=True)
