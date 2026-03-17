"""
create_excel_template.py
Generates  data/GoalPraxis_SalesPlan_Template.xlsx

Run once:
    python create_excel_template.py
Then rename/copy to GoalPraxis_SalesPlan.xlsx in your Google Drive folder,
fill in the weekly visit plan, and upload it in the Dashboard → Records → Plan tab.
"""

from pathlib import Path
import datetime

try:
    import openpyxl
    from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
except ImportError:
    raise SystemExit("Run:  pip install openpyxl")

# ── Output path ───────────────────────────────────────────────────────────────
DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(exist_ok=True)
OUTPUT = DATA_DIR / "GoalPraxis_SalesPlan_Template.xlsx"

# ── Style helpers ──────────────────────────────────────────────────────────────
TEAL    = "0EAEB8"
GOLD    = "F0C040"
DARK    = "0D1B2A"
WHITE   = "FFFFFF"
LIGHT   = "F0F8FF"
BORDER_C= "BFE8EC"

header_fill  = PatternFill("solid", fgColor=TEAL)
header_font  = Font(bold=True, color=WHITE, size=10)
subhdr_fill  = PatternFill("solid", fgColor=DARK)
subhdr_font  = Font(bold=True, color=GOLD,  size=10)
alt_fill     = PatternFill("solid", fgColor=LIGHT)
center_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
left_align   = Alignment(horizontal="left",   vertical="center", wrap_text=True)

thin = Side(border_style="thin", color=BORDER_C)
cell_border = Border(left=thin, right=thin, top=thin, bottom=thin)


def style_header_row(ws, row: int, col_count: int):
    for col in range(1, col_count + 1):
        cell = ws.cell(row=row, column=col)
        cell.fill  = header_fill
        cell.font  = header_font
        cell.alignment = center_align
        cell.border = cell_border


def style_data_row(ws, row: int, col_count: int, alternate: bool = False):
    bg = alt_fill if alternate else None
    for col in range(1, col_count + 1):
        cell = ws.cell(row=row, column=col)
        if bg:
            cell.fill = bg
        cell.alignment = left_align
        cell.border = cell_border


# ── Workbook ───────────────────────────────────────────────────────────────────
wb = openpyxl.Workbook()

# ════════════════════════════════════════════════════════════════════════════════
#  Sheet 1 — Visit_Plan
# ════════════════════════════════════════════════════════════════════════════════
ws_plan = wb.active
ws_plan.title = "Visit_Plan"

PLAN_HEADERS = [
    "Week", "Sales_Rep", "Company", "Contact_Person",
    "Phone", "Email", "Industry", "Product",
    "Visit_Type", "Planned_Date", "Notes",
]

# Column widths
COL_WIDTHS_PLAN = [12, 14, 22, 20, 16, 26, 14, 22, 18, 14, 30]

for col, (header, width) in enumerate(zip(PLAN_HEADERS, COL_WIDTHS_PLAN), 1):
    ws_plan.cell(row=1, column=col, value=header)
    ws_plan.column_dimensions[get_column_letter(col)].width = width
ws_plan.row_dimensions[1].height = 28
style_header_row(ws_plan, 1, len(PLAN_HEADERS))

# Current + next 2 weeks
def week_str(d):
    return f"W{d.isocalendar()[1]:02d}-{d.year}"

today   = datetime.date.today()
monday  = today - datetime.timedelta(days=today.weekday())
weeks   = [monday + datetime.timedelta(weeks=i) for i in range(3)]

REPS     = ["Mauricio SR", "Erick E", "Adolfo S"]
PRODUCTS = ["MinePulse Locate", "MinePulse Optimize", "MinePulse Protect"]
INDS     = ["Mining", "Mining", "Mining"]
VTYPES   = ["Cold Call", "Known Contact", "Referral"]
COMPANIES = [
    ("Minera Antucoya",  "Carlos Soto",      "+56 9 1234 5678", "c.soto@antucoya.com"),
    ("Codelco Andina",   "Ana Ramírez",       "+56 9 2345 6789", "a.ramirez@codelco.cl"),
    ("BHP Escondida",    "Miguel Fuentes",    "+56 9 3456 7890", "m.fuentes@bhp.com"),
    ("Antofagasta PLC",  "Lorena Castro",     "+56 9 4567 8901", "l.castro@aminerals.com"),
    ("Kinross Maricunga","Roberto Arce",      "+56 9 5678 9012", "r.arce@kinross.com"),
    ("Teck QB",          "Patricia Valdes",   "+56 9 6789 0123", "p.valdes@teck.com"),
    ("Anglo American",   "Sebastián Morales", "+56 9 7890 1234", "s.morales@angloamerican.com"),
    ("Freeport Cerro V", "Daniela Herrera",   "+56 9 8901 2345", "d.herrera@freeport.com"),
    ("SQM",              "Eduardo Bravo",     "+56 9 9012 3456", "e.bravo@sqm.com"),
]

row_num = 2
for w_start in weeks:
    wk = week_str(w_start)
    for i, rep in enumerate(REPS):
        comp = COMPANIES[(i + (weeks.index(w_start) * len(REPS))) % len(COMPANIES)]
        planned_date = w_start + datetime.timedelta(days=i)
        row_data = [
            wk,
            rep,
            comp[0],        # Company
            comp[1],        # Contact Person
            comp[2],        # Phone
            comp[3],        # Email
            INDS[i % len(INDS)],
            PRODUCTS[i % len(PRODUCTS)],
            VTYPES[i % len(VTYPES)],
            planned_date.strftime("%Y-%m-%d"),
            "",
        ]
        for col, val in enumerate(row_data, 1):
            ws_plan.cell(row=row_num, column=col, value=val)
        style_data_row(ws_plan, row_num, len(PLAN_HEADERS), alternate=(row_num % 2 == 0))
        row_num += 1

# Freeze header row
ws_plan.freeze_panes = "A2"

# ════════════════════════════════════════════════════════════════════════════════
#  Sheet 2 — Instructions
# ════════════════════════════════════════════════════════════════════════════════
ws_inst = wb.create_sheet("Instructions")
ws_inst.column_dimensions["A"].width = 28
ws_inst.column_dimensions["B"].width = 60

INSTRUCTIONS = [
    ("Field",           "Description / Allowed Values"),
    ("Week",            "ISO week format: W11-2026  (auto-calculated in dashboard)"),
    ("Sales_Rep",       "Must match exactly: Mauricio SR  |  Erick E  |  Adolfo S"),
    ("Company",         "Company name as it should appear in reports"),
    ("Contact_Person",  "Full name of the contact (first + last name)"),
    ("Phone",           "Include country code, e.g. +56 9 1234 5678"),
    ("Email",           "Business email address"),
    ("Industry",        "Mining | Construction | Oil & Gas | Energy | Infrastructure | Government | Other"),
    ("Product",         "MinePulse Locate | MinePulse Optimize | MinePulse Protect | All Products (Bundle)"),
    ("Visit_Type",      "Cold Call | Referral | Known Contact | Conference / Event | Follow-up | Demo"),
    ("Planned_Date",    "YYYY-MM-DD format, e.g. 2026-03-18"),
    ("Notes",           "Any preparation notes, context, or priority information"),
    ("",                ""),
    ("⚡ Quick tips",   ""),
    ("→",               "Keep one row per planned visit/contact."),
    ("→",               "The dashboard reads this sheet to show your weekly plan."),
    ("→",               "After each visit, log it in the dashboard. Plan vs Actual will update automatically."),
    ("→",               "Add new rows for future weeks at any time."),
    ("→",               "No need to delete old rows — the dashboard filters by week."),
    ("",                ""),
    ("GoalPraxis",      "⛏️  MinePulse · Locate · Optimize · Protect"),
]

for r, (field, desc) in enumerate(INSTRUCTIONS, 1):
    c_field = ws_inst.cell(row=r, column=1, value=field)
    c_desc  = ws_inst.cell(row=r, column=2, value=desc)
    c_field.alignment = left_align
    c_desc.alignment  = left_align

    if r == 1:
        c_field.fill = subhdr_fill; c_field.font = subhdr_font
        c_desc.fill  = subhdr_fill; c_desc.font  = subhdr_font
    elif field.startswith("→"):
        c_desc.font = Font(italic=True, color="444444")
    elif field == "⚡ Quick tips":
        c_field.font = Font(bold=True, color=TEAL, size=11)
    elif field == "GoalPraxis":
        c_field.font = Font(bold=True, color=DARK)
        c_desc.font  = Font(italic=True, color=TEAL)

ws_inst.freeze_panes = "A2"

# ════════════════════════════════════════════════════════════════════════════════
#  Save
# ════════════════════════════════════════════════════════════════════════════════
wb.save(OUTPUT)
print(f"✅  Template created:  {OUTPUT}")
print()
print("Next steps:")
print("  1. Copy  data/GoalPraxis_SalesPlan_Template.xlsx  →  rename to  GoalPraxis_SalesPlan.xlsx")
print("  2. Move it to your Google Drive folder (e.g. G:\\My Drive\\GoalPraxis\\)")
print("  3. Update  .streamlit/secrets.toml  with the correct  plan_gdrive_path")
print("  4. Or just upload the file in the Dashboard → Records → Plan tab")
