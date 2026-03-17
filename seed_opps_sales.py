"""
seed_opps_sales.py
------------------
Continue seeding after visits are already populated.
Runs only: Opportunities + Sales (Closed Won).

Usage:
    python seed_opps_sales.py
"""

import sys, os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
os.environ.setdefault("STREAMLIT_SECRETS_FILE", str(
    Path(__file__).parent / ".streamlit" / "secrets.toml"
))

# Import seed functions from the main script
from seed_mock_data import seed_opportunities, seed_sales

def main():
    print("\n🌱 GoalPraxis — Seeding Opportunities & Sales Only")
    print("=" * 55)

    print("\n🎯 Seeding Opportunities...")
    saved_opps = seed_opportunities()

    print("\n💰 Seeding Sales (Closed Won)...")
    s_count = seed_sales(saved_opps)

    print("\n" + "=" * 55)
    print(f"✅ Done!")
    print(f"   Opportunities created: {len(saved_opps)}")
    print(f"   Sales created:         {s_count}")
    print("\n👉 Refresh the dashboard to see your data.\n")

if __name__ == "__main__":
    main()
