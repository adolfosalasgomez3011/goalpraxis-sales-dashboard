"""
seed_this_week.py
-----------------
Adds mock visit records for the current week (W012-2026, March 16-17 2026).
Safe to run after the initial seed — only appends rows, does not clear any sheet.

Usage:
    python seed_this_week.py
"""

import sys
import os
from pathlib import Path
from datetime import date, timedelta
import random

sys.path.insert(0, str(Path(__file__).parent))

os.environ.setdefault(
    "STREAMLIT_SECRETS_FILE",
    str(Path(__file__).parent / ".streamlit" / "secrets.toml"),
)

from app.database import batch_create_visits, get_week_str

# ── This-week dates ───────────────────────────────────────────────────────────
today = date.today()                          # March 17
monday = today - timedelta(days=today.weekday())  # March 16
tuesday = monday + timedelta(days=1)          # March 17

THIS_WEEK = monday.isoformat()
TODAY_STR  = tuesday.isoformat()
WEEK_STR   = get_week_str(today)             # W012-2026

print(f"Current week: {WEEK_STR}  ({monday} → {tuesday})")

# ── Static mock data ──────────────────────────────────────────────────────────
REPS = ["Mauricio SR", "Erick E", "Adolfo S"]

COMPANIES = [
    "Antucoya Copper (BHP)",
    "Compañia Minera Antamina",
    "Codelco El Salvador",
    "Sociedad Minera Corona",
    "Southern Copper Cuajone",
    "Gold Fields Cerro Corona",
    "Glencore Antapaccay",
    "Teck Carmen de Andacollo",
    "Newmont Yanacocha",
    "AngloAmerican Los Bronces",
    "Barrick Lagunas Norte",
    "Pan American Silver Morococha",
]

PRODUCTS = [
    "MinePulse Locate",
    "MinePulse Optimize",
    "MinePulse Protect",
]

VISIT_TYPES = [
    "Cold Call", "Referral", "Known Contact",
    "Conference / Event", "Follow-up", "Demo",
]

NOTES = [
    "Follow-up call — addressed connectivity questions.",
    "Site visit — walked the haul truck fleet with ops manager.",
    "Executive presentation with mine director.",
    "Proposal sent and reviewed together.",
    "Negotiation call — discussed volume discount.",
    "Technical deep-dive on UWB sensor placement.",
    "ROI analysis presentation — strong interest.",
    "Cold outreach — left product brochure with receptionist.",
    "Webinar attended by 3 engineers from their team.",
    "Pricing discussion — budget confirmed for H2.",
]

# ── Build batch ───────────────────────────────────────────────────────────────
# Rep schedule for this week:
# Mauricio SR: 3 visits (Mon + Tue)
# Erick E:     3 visits (Mon + Tue)
# Adolfo S:    2 visits (Tue only)

SCHEDULE = [
    # (rep, company, product, date_str, visit_type)
    ("Mauricio SR", "Codelco El Salvador",          "MinePulse Locate",   THIS_WEEK,  "Follow-up"),
    ("Mauricio SR", "AngloAmerican Los Bronces",     "MinePulse Optimize", THIS_WEEK,  "Demo"),
    ("Mauricio SR", "Glencore Antapaccay",           "MinePulse Protect",  TODAY_STR,  "Known Contact"),
    ("Erick E",     "Newmont Yanacocha",             "MinePulse Locate",   THIS_WEEK,  "Cold Call"),
    ("Erick E",     "Southern Copper Cuajone",       "MinePulse Optimize", TODAY_STR,  "Follow-up"),
    ("Erick E",     "Barrick Lagunas Norte",         "MinePulse Protect",  TODAY_STR,  "Referral"),
    ("Adolfo S",    "Antucoya Copper (BHP)",         "MinePulse Optimize", THIS_WEEK,  "Demo"),
    ("Adolfo S",    "Teck Carmen de Andacollo",      "MinePulse Locate",   TODAY_STR,  "Follow-up"),
    ("Adolfo S",    "Gold Fields Cerro Corona",      "MinePulse Protect",  TODAY_STR,  "Known Contact"),
]

batch = []
for rep, company, product, visit_date, vtype in SCHEDULE:
    batch.append(
        {
            "sales_rep":  rep,
            "company":    company,
            "product":    product,
            "date":       visit_date,
            "week":       WEEK_STR,
            "notes":      random.choice(NOTES),
            "visit_type": vtype,
            "industry":   "Mining",
        }
    )

print(f"Writing {len(batch)} visits for {WEEK_STR}…")
count = batch_create_visits(batch)
print(f"✅  {count} visits added for this week.")
