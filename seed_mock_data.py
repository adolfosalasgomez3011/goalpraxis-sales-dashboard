"""
seed_mock_data.py
-----------------
Populates the GoalPraxis_Sales_DB Google Sheet with realistic mock data
for 3-4 weeks of activity across all three sales reps.

Usage:
    python seed_mock_data.py

Requires secrets.toml to be configured with Google credentials.
"""

import sys
import os
from pathlib import Path
from datetime import date, timedelta
import random

# ── Make sure the app package is importable ──────────────────────────────────
sys.path.insert(0, str(Path(__file__).parent))

# Load Streamlit secrets without launching the app
import streamlit as st

# ── Override secrets path before importing database ─────────────────────────
os.environ.setdefault("STREAMLIT_SECRETS_FILE", str(
    Path(__file__).parent / ".streamlit" / "secrets.toml"
))

from app.database import (
    create_visit, create_opportunity, create_sale, get_week_str,
    clear_sheet, VISIT_HEADERS, OPP_HEADERS, SALE_HEADERS, PLAN_HEADERS,
    batch_create_visits, batch_create_opportunities, batch_create_sales,
    batch_create_plan,
)

# ════════════════════════════════════════════════════════════════════
# MOCK DATA CONFIG
# ════════════════════════════════════════════════════════════════════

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
    "All Products (Bundle)",
]

OPP_STAGES = ["Cold", "Warm", "Hot", "Closed Won", "Closed Lost"]

# Realistic value ranges per product (USD)
PRODUCT_VALUES = {
    "MinePulse Locate":       (15_000, 45_000),
    "MinePulse Optimize":     (25_000, 60_000),
    "MinePulse Protect":      (30_000, 85_000),
    "All Products (Bundle)":  (65_000, 120_000),
}

CONTACT_NAMES = {
    "Antucoya Copper (BHP)":           "Carlos Muñoz",
    "Compañia Minera Antamina":         "Rodrigo Vargas",
    "Codelco El Salvador":              "Luis Pizarro",
    "Sociedad Minera Corona":           "Ana Flores",
    "Southern Copper Cuajone":          "Fernando Torres",
    "Gold Fields Cerro Corona":         "Miguel Ríos",
    "Glencore Antapaccay":              "Patricia Salas",
    "Teck Carmen de Andacollo":         "Diego Molina",
    "Newmont Yanacocha":                "Sandra Castro",
    "AngloAmerican Los Bronces":        "Jorge Herrera",
    "Barrick Lagunas Norte":            "Claudia Mendez",
    "Pan American Silver Morococha":    "Andrés Huanca",
}

VISIT_TYPES = [
    "Cold Call", "Referral", "Known Contact",
    "Conference / Event", "Follow-up", "Demo",
]

VISIT_NOTES = [
    "Follow-up call — addressed connectivity questions.",
    "Site visit — walked the haul truck fleet with ops manager.",
    "Executive presentation with mine director.",
    "Proposal sent and reviewed together.",
    "Negotiation call — discussed volume discount.",
    "Technical deep-dive on UWB sensor placement.",
    "ROI analysis presentation — strong interest.",
    "Contract review call with legal team.",
    "Pilot kickoff planning session.",
    "Cold outreach — left product brochure with receptionist.",
    "Webinar attended by 3 engineers from their team.",
    "Reference call arranged with existing client.",
    "Pricing discussion — budget confirmed for H2.",
]

LOST_REASONS = [
    "Budget frozen — revisit Q1 next year.",
    "Chose competitor solution (Trackvia).",
    "Project delayed — mine expansion on hold.",
    "No internal champion — contact left company.",
]


# ════════════════════════════════════════════════════════════════════
# SEED FUNCTIONS
# ════════════════════════════════════════════════════════════════════

def make_date(weeks_ago: int, day_offset: int = 0) -> str:
    """Return an ISO date string relative to today."""
    d = date.today() - timedelta(weeks=weeks_ago) + timedelta(days=day_offset)
    return d.isoformat()


def seed_visits() -> int:
    """Build ~120 visit rows across 12 weeks and write them in one batch API call."""
    batch = []
    for rep in REPS:
        for weeks_ago in range(12, 0, -1):
            n = random.randint(3, 5) if weeks_ago > 8 else random.randint(4, 7)
            used_companies = random.sample(COMPANIES, min(n, len(COMPANIES)))
            for company in used_companies:
                product    = random.choice(PRODUCTS[:3])
                day_off    = random.randint(0, 4)
                visit_date = make_date(weeks_ago, day_off)
                vtype      = random.choices(
                    VISIT_TYPES,
                    weights=[15, 20, 15, 10, 25, 15],
                    k=1,
                )[0]
                batch.append({
                    "sales_rep":  rep,
                    "company":    company,
                    "product":    product,
                    "date":       visit_date,
                    "week":       get_week_str(date.fromisoformat(visit_date)),
                    "notes":      random.choice(VISIT_NOTES),
                    "visit_type": vtype,
                    "industry":   "Mining",
                })
    print(f"  Writing {len(batch)} visits in one batch call…")
    count = batch_create_visits(batch)
    print(f"  ✅ {count} visits written")
    return count


def seed_opportunities() -> list[dict]:
    """Create 28 opportunities at various stages covering the full pipeline."""
    opps = [
        # ── Mauricio SR ──────────────────────────────────────
        {"rep": "Mauricio SR", "company": "Antucoya Copper (BHP)",        "product": "MinePulse Locate",      "stage": "Hot",         "weeks_close": 2,  "created_wks": 4},
        {"rep": "Mauricio SR", "company": "Compañia Minera Antamina",     "product": "MinePulse Protect",     "stage": "Warm",        "weeks_close": 5,  "created_wks": 6},
        {"rep": "Mauricio SR", "company": "Codelco El Salvador",          "product": "All Products (Bundle)", "stage": "Cold",        "weeks_close": 10, "created_wks": 2},
        {"rep": "Mauricio SR", "company": "Southern Copper Cuajone",      "product": "MinePulse Optimize",    "stage": "Closed Won",  "weeks_close": -1, "created_wks": 8},
        {"rep": "Mauricio SR", "company": "Sociedad Minera Corona",       "product": "MinePulse Locate",      "stage": "Closed Lost", "weeks_close": -2, "created_wks": 10},
        {"rep": "Mauricio SR", "company": "Gold Fields Cerro Corona",     "product": "MinePulse Protect",     "stage": "Warm",        "weeks_close": 6,  "created_wks": 5},
        {"rep": "Mauricio SR", "company": "Barrick Lagunas Norte",         "product": "MinePulse Optimize",    "stage": "Closed Won",  "weeks_close": -4, "created_wks": 12},
        {"rep": "Mauricio SR", "company": "Pan American Silver Morococha", "product": "MinePulse Locate",      "stage": "Hot",         "weeks_close": 3,  "created_wks": 3},
        # ── Erick E ─────────────────────────────────────────
        {"rep": "Erick E",     "company": "Glencore Antapaccay",          "product": "MinePulse Optimize",    "stage": "Hot",         "weeks_close": 1,  "created_wks": 3},
        {"rep": "Erick E",     "company": "Teck Carmen de Andacollo",     "product": "MinePulse Locate",      "stage": "Warm",        "weeks_close": 4,  "created_wks": 5},
        {"rep": "Erick E",     "company": "Newmont Yanacocha",            "product": "All Products (Bundle)", "stage": "Cold",        "weeks_close": 12, "created_wks": 2},
        {"rep": "Erick E",     "company": "AngloAmerican Los Bronces",    "product": "MinePulse Protect",     "stage": "Closed Won",  "weeks_close": -1, "created_wks": 7},
        {"rep": "Erick E",     "company": "Compañia Minera Antamina",     "product": "MinePulse Optimize",    "stage": "Cold",        "weeks_close": 8,  "created_wks": 3},
        {"rep": "Erick E",     "company": "Codelco El Salvador",          "product": "MinePulse Protect",     "stage": "Closed Won",  "weeks_close": -6, "created_wks": 12},
        {"rep": "Erick E",     "company": "Barrick Lagunas Norte",         "product": "MinePulse Optimize",    "stage": "Warm",        "weeks_close": 7,  "created_wks": 4},
        # ── Adolfo S ──────────────────────────────────────────
        {"rep": "Adolfo S",    "company": "Codelco El Salvador",          "product": "MinePulse Locate",      "stage": "Warm",        "weeks_close": 6,  "created_wks": 4},
        {"rep": "Adolfo S",    "company": "Southern Copper Cuajone",      "product": "MinePulse Protect",     "stage": "Cold",        "weeks_close": 10, "created_wks": 2},
        {"rep": "Adolfo S",    "company": "Antucoya Copper (BHP)",        "product": "MinePulse Optimize",    "stage": "Hot",         "weeks_close": 3,  "created_wks": 5},
        {"rep": "Adolfo S",    "company": "Gold Fields Cerro Corona",     "product": "All Products (Bundle)", "stage": "Closed Won",  "weeks_close": -1, "created_wks": 8},
        {"rep": "Adolfo S",    "company": "Sociedad Minera Corona",       "product": "MinePulse Locate",      "stage": "Cold",        "weeks_close": 9,  "created_wks": 2},
        {"rep": "Adolfo S",    "company": "Glencore Antapaccay",          "product": "MinePulse Protect",     "stage": "Warm",        "weeks_close": 5,  "created_wks": 4},
        {"rep": "Adolfo S",    "company": "Teck Carmen de Andacollo",     "product": "MinePulse Optimize",    "stage": "Closed Lost", "weeks_close": -3, "created_wks": 10},
        {"rep": "Adolfo S",    "company": "Pan American Silver Morococha", "product": "MinePulse Protect",     "stage": "Closed Won",  "weeks_close": -8, "created_wks": 12},
        {"rep": "Adolfo S",    "company": "Newmont Yanacocha",            "product": "All Products (Bundle)", "stage": "Hot",         "weeks_close": 2,  "created_wks": 3},
        {"rep": "Adolfo S",    "company": "Barrick Lagunas Norte",         "product": "MinePulse Locate",      "stage": "Warm",        "weeks_close": 8,  "created_wks": 5},
        {"rep": "Adolfo S",    "company": "Southern Copper Cuajone",      "product": "MinePulse Optimize",    "stage": "Closed Won",  "weeks_close": -2, "created_wks": 6},
        {"rep": "Erick E",     "company": "Sociedad Minera Corona",       "product": "MinePulse Locate",      "stage": "Closed Won",  "weeks_close": -3, "created_wks": 9},
        {"rep": "Mauricio SR", "company": "Newmont Yanacocha",            "product": "MinePulse Optimize",    "stage": "Closed Won",  "weeks_close": -2, "created_wks": 7},
    ]

    saved = []
    stage_prob = {"Cold": 20, "Warm": 40, "Hot": 70, "Closed Won": 100, "Closed Lost": 0}
    batch = []
    for o in opps:
        lo, hi = PRODUCT_VALUES[o["product"]]
        value      = round(random.randint(lo, hi) / 1000) * 1000
        close_date = (date.today() + timedelta(weeks=max(o["weeks_close"], 0))).isoformat()
        created_d  = make_date(o["created_wks"])
        notes      = random.choice(LOST_REASONS) if o["stage"] == "Closed Lost" else random.choice(VISIT_NOTES)
        row = {
            "sales_rep":      o["rep"],
            "company":        o["company"],
            "product":        o["product"],
            "stage":          o["stage"],
            "value_usd":      value,
            "est_close_date": close_date,
            "notes":          notes,
            "created_date":   created_d,
            "probability":    stage_prob.get(o["stage"], 20),
            "industry":       "Mining",
        }
        batch.append(row)
        saved.append({**o, "value": value, "close_date": close_date})
    print(f"  Writing {len(batch)} opportunities in one batch call…")
    batch_create_opportunities(batch)
    print(f"  ✅ {len(saved)} opportunities written")
    for o in saved:
        print(f"      {o['rep']} → {o['company']} [{o['stage']}] ${o['value']:,}")
    return saved


def seed_sales(opps: list[dict]) -> int:
    """Create sale records for every Closed Won opportunity, each with a distinct past date."""
    count = 0
    won = [o for o in opps if o["stage"] == "Closed Won"]
    for o in won:
        close_date = (date.today() - timedelta(weeks=abs(o["weeks_close"]))).isoformat()
        week_str   = get_week_str(date.fromisoformat(close_date))
        row = {
            "sales_rep":  o["rep"],
            "company":    o["company"],
            "product":    o["product"],
            "amount_usd": o["value"],
            "date":       close_date,
            "week":       week_str,
            "notes":      "Contract signed. Deployment scheduled within 60 days.",
        }
        result = create_sale(row)
        if result:
            count += 1
            print(f"  ✅ Sale: {o['rep']} → {o['company']} ${o['value']:,} ({close_date})")
        else:
            print(f"  ⚠️  Failed: Sale {o['rep']} → {o['company']}")
    return count


def seed_plan() -> int:
    """
    Seed the Plan tab with 6 weeks of scheduled visits (W010–W015-2026).
    W012-2026 is the current week (March 17 2026).
    Each rep gets 4-5 planned visits per week, spread across companies.
    """
    today = date.today()
    # Current ISO week number
    cur_week_num = today.isocalendar()[1]
    cur_year     = today.year

    # Generate weeks: 2 past + current + 3 future
    week_offsets = range(-2, 4)   # -2, -1, 0, +1, +2, +3
    batch = []

    # Assign each rep a rotating slice of companies per week
    rep_companies = {
        "Mauricio SR": ["Antucoya Copper (BHP)", "Compañia Minera Antamina",
                        "Codelco El Salvador", "Southern Copper Cuajone",
                        "Barrick Lagunas Norte"],
        "Erick E":     ["Glencore Antapaccay", "Teck Carmen de Andacollo",
                        "Newmont Yanacocha", "AngloAmerican Los Bronces",
                        "Sociedad Minera Corona"],
        "Adolfo S":    ["Gold Fields Cerro Corona", "Pan American Silver Morococha",
                        "Southern Copper Cuajone", "Barrick Lagunas Norte",
                        "Newmont Yanacocha"],
    }

    for offset in week_offsets:
        monday = today - timedelta(days=today.weekday()) + timedelta(weeks=offset)
        wk_num  = monday.isocalendar()[1]
        wk_year = monday.year
        week_str = f"W{wk_num:03d}-{wk_year}"

        for rep, companies in rep_companies.items():
            # Rotate company list slightly each week so it's not always the same order
            rotated = companies[offset % len(companies):] + companies[:offset % len(companies)]
            for i, company in enumerate(rotated):
                planned_date = (monday + timedelta(days=i % 5)).isoformat()
                batch.append({
                    "week":         week_str,
                    "sales_rep":    rep,
                    "company":      company,
                    "contact_person": CONTACT_NAMES.get(company, "Operations Manager"),
                    "phone":        "+51 1 " + str(random.randint(200, 999)) + "-" + str(random.randint(1000, 9999)),
                    "email":        company.lower().split()[0].replace("ñ", "n") + "@mining.com",
                    "industry":     "Mining",
                    "product":      random.choice(PRODUCTS),
                    "visit_type":   random.choice(["Cold Call", "Follow-up", "Demo", "Known Contact"]),
                    "planned_date": planned_date,
                    "notes":        f"Scheduled visit — week {week_str}",
                })

    count = batch_create_plan(batch)
    print(f"  ✅ {count} plan entries written ({len(week_offsets)} weeks × 3 reps × 5 visits)")
    return count


# ════════════════════════════════════════════════════════════════════
# MAIN
# ════════════════════════════════════════════════════════════════════

def main():
    print("\n🌱 GoalPraxis — Full Reseed (clear + seed)")
    print("=" * 55)

    print("\n🗑️  Clearing existing data…")
    clear_sheet("Visits",        VISIT_HEADERS)
    print("   ✅ Visits cleared")
    clear_sheet("Opportunities", OPP_HEADERS)
    print("   ✅ Opportunities cleared")
    clear_sheet("Sales",         SALE_HEADERS)
    print("   ✅ Sales cleared")
    clear_sheet("Plan",          PLAN_HEADERS)
    print("   ✅ Plan cleared")

    print("\n📍 Seeding Visits (12 weeks history)…")
    v_count = seed_visits()

    print("\n🎯 Seeding Opportunities (full pipeline)…")
    saved_opps = seed_opportunities()

    print("\n💰 Seeding Sales (Closed Won deals)…")
    s_count = seed_sales(saved_opps)

    print("\n📅 Seeding Plan (6 weeks W010–W015-2026)…")
    p_count = seed_plan()

    print("\n" + "=" * 55)
    print(f"✅ Done!")
    print(f"   Visits created:        {v_count}")
    print(f"   Opportunities created: {len(saved_opps)}")
    print(f"   Sales created:         {s_count}")
    print(f"   Plan entries created:  {p_count}")
    won = [o for o in saved_opps if o["stage"] == "Closed Won"]
    total_rev = sum(o["value"] for o in won)
    print(f"   Total revenue seeded:  ${total_rev:,}")
    print("\n👉 Refresh the dashboard to see your data.\n")


if __name__ == "__main__":
    main()
