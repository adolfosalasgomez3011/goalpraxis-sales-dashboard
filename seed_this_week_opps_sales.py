"""
seed_this_week_opps_sales.py
----------------------------
Appends mock opportunity and sale records for the current week (W012-2026).
Safe to run independently — does NOT clear any sheet.

Usage:
    python seed_this_week_opps_sales.py
"""

import sys
import os
from pathlib import Path
from datetime import date, timedelta

sys.path.insert(0, str(Path(__file__).parent))

os.environ.setdefault(
    "STREAMLIT_SECRETS_FILE",
    str(Path(__file__).parent / ".streamlit" / "secrets.toml"),
)

from app.database import batch_create_opportunities, batch_create_sales, get_week_str, create_sale

today   = date.today()                                # March 17
monday  = today - timedelta(days=today.weekday())     # March 16
tuesday = monday + timedelta(days=1)                  # March 17
WEEK_STR = get_week_str(today)                        # W012-2026

print(f"Current week: {WEEK_STR}  ({monday} → {tuesday})")

PRODUCT_VALUES = {
    "MinePulse Locate":       35_000,
    "MinePulse Optimize":     48_000,
    "MinePulse Protect":      72_000,
    "All Products (Bundle)": 105_000,
}

# ── Opportunities created this week ──────────────────────────────────────────
# Mix of stages: new cold/warm entries + one hot moving fast
OPP_SCHEDULE = [
    # (rep, company, product, stage, probability, est_close_weeks_from_now, created_date)
    ("Mauricio SR", "Pan American Silver Morococha", "MinePulse Protect",     "Warm", 40, 6,  monday.isoformat()),
    ("Mauricio SR", "Compañia Minera Antamina",      "All Products (Bundle)", "Hot",  70, 2,  tuesday.isoformat()),
    ("Erick E",     "Sociedad Minera Corona",        "MinePulse Optimize",    "Warm", 40, 5,  monday.isoformat()),
    ("Erick E",     "AngloAmerican Los Bronces",     "MinePulse Locate",      "Cold", 20, 10, tuesday.isoformat()),
    ("Adolfo S",    "Codelco El Salvador",           "MinePulse Protect",     "Hot",  70, 3,  monday.isoformat()),
    ("Adolfo S",    "Southern Copper Cuajone",       "MinePulse Optimize",    "Cold", 20, 8,  tuesday.isoformat()),
]

opp_batch = []
for rep, company, product, stage, prob, weeks_out, created in OPP_SCHEDULE:
    est_close = (today + timedelta(weeks=weeks_out)).isoformat()
    opp_batch.append({
        "sales_rep":      rep,
        "company":        company,
        "product":        product,
        "stage":          stage,
        "value_usd":      PRODUCT_VALUES[product],
        "est_close_date": est_close,
        "notes":          "New opportunity identified this week.",
        "created_date":   created,
        "probability":    prob,
        "industry":       "Mining",
    })

print(f"\nWriting {len(opp_batch)} opportunities for {WEEK_STR}…")
batch_create_opportunities(opp_batch)
print(f"✅  {len(opp_batch)} opportunities added.")

# ── Sales closed this week ────────────────────────────────────────────────────
# 2 deals that closed Mon/Tue this week
SALE_SCHEDULE = [
    # (rep, company, product, amount, date)
    ("Mauricio SR", "Glencore Antapaccay",      "MinePulse Optimize", 48_000, monday.isoformat()),
    ("Adolfo S",    "Barrick Lagunas Norte",     "MinePulse Protect",  72_000, tuesday.isoformat()),
]

sale_batch = []
for rep, company, product, amount, sale_date in SALE_SCHEDULE:
    sale_batch.append({
        "sales_rep":  rep,
        "company":    company,
        "product":    product,
        "amount_usd": amount,
        "date":       sale_date,
        "week":       WEEK_STR,
        "notes":      "Contract signed. Deployment scheduled within 60 days.",
    })

print(f"\nWriting {len(sale_batch)} sales for {WEEK_STR}…")
batch_create_sales(sale_batch)
print(f"✅  {len(sale_batch)} sales added.")

print("\n— Done. Refresh the dashboard to see this week's data. —")
