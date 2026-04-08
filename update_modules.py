import shutil
import openpyxl
from openpyxl.styles import (
    Font, PatternFill, Alignment, Border, Side, GradientFill
)
from openpyxl.utils import get_column_letter
from copy import copy

# ── 1. Define the new module data ─────────────────────────────────────────────

MODULE_DATA = {
    "Administration": [
        "Choose/Create Company",
        "Web Client",
        "Exchange Rates and Indexes",
        "System Initialization",
        "Setup",
        "Data Import/Export",
        "Utilities",
        "Approval Process",
        "License",
        "Integration Service",
        "Add-Ons",
        "Workflow",
        "Alerts Management",
    ],
    "Financials": [
        "Chart of Accounts",
        "Edit Chart of Accounts",
        "Journal Entry",
        "Journal Vouchers",
        "Posting Templates",
        "Recurring Postings",
        "Reverse Transactions",
        "Exchange Rate Differences",
        "Conversion Differences",
        "Financial Report Templates",
        "Process Checklist",
        "Document Printing",
        "Journal Voucher Report",
        "Fixed Assets",
        "Internal Reconciliations",
        "Budget Setup",
        "Cost Accounting",
        "Financial Reports",
    ],
    "CRM": [
        "Business Partner Master Data",
        "Activity",
        "Campaign Generation Wizard",
        "Campaign",
        "Opportunity",
        "Sales Quotation",
        "Sales Order",
        "Customer 360",
        "CRM Report",
    ],
    "Opportunities": [
        "Opportunity",
        "Opportunities Reports",
    ],
    "Sales - A/R": [
        "Sales Blanket Agreement",
        "Sales Quotation",
        "Sales Order",
        "Delivery",
        "Return Request",
        "Return",
        "A/R Down Payment Request",
        "A/R Down Payment Invoice",
        "A/R Invoice",
        "A/R Invoice + Payment",
        "A/R Credit Memo",
        "A/R Reserve Invoice",
        "Document Generation Wizard",
        "Recurring Transactions",
        "Recurring Transaction Templates",
        "Document Printing",
        "Dunning Wizard",
        "Gross Profit Recalculation Wizard",
        "Sales Reports",
    ],
    "Purchasing - A/P": [
        "Purchase Blanket Agreement",
        "Purchase Request",
        "Purchase Quotation",
        "Purchase Order",
        "Goods Receipt PO",
        "Goods Return Request",
        "Goods Return",
        "A/P Down Payment Request",
        "A/P Down Payment Invoice",
        "A/P Invoice",
        "A/P Credit Memo",
        "A/P Reserve Invoice",
        "Recurring Transactions",
        "Recurring Transaction Templates",
        "Landed Costs",
        "Procurement Confirmation Wizard",
        "Purchase Quotation Generation Wizard",
        "Document Printing",
        "Purchasing Reports",
    ],
    "Business Partners": [
        "Business Partner Master Data",
        "Activity",
        "Campaign Generation Wizard",
        "Campaign",
        "Internal Reconciliations",
        "Business Partner Reports",
    ],
    "Banking": [
        "Incoming Payments",
        "Deposits",
        "Outgoing Payments",
        "Payment Wizard",
        "Bank Statements and External Reconciliation",
        "Check Number Confirmation",
        "Document Printing",
        "Payment Orders",
        "Banking Reports",
    ],
    "Inventory": [
        "Item Master Data",
        "Bar Codes",
        "Document Printing",
        "Item Management",
        "Inventory Transactions",
        "Price Lists",
        "Pick and Pack",
        "Inventory Reports",
    ],
    "Resources": [
        "Resource Master Data",
        "Resource Capacity",
        "Set Daily Internal Capacities",
    ],
    "Production": [
        "Bill of Materials",
        "Production Order",
        "Procurement Confirmation Wizard",
        "Receipt from Production",
        "Issue for Production",
        "Update Parent Item Prices Globally",
        "Production Cost Recalculation Wizard",
        "Bill of Materials Management",
        "Production Std Cost Management",
        "Production Reports",
    ],
    "MRP": [
        "Forecasts",
        "MRP Wizard",
        "Order Recommendation",
    ],
    "Service": [
        "Service Call",
        "Equipment Card",
        "Service Contract",
        "Solutions Knowledge Base",
        "Document Printing",
        "Service Reports",
    ],
    "Human Resources": [
        "Employee Master Data",
        "Time Sheet",
        "Human Resources Reports",
    ],
    "Reports": [
        "Financials",
        "CRM",
        "Opportunities",
        "Sales and Purchasing",
        "Business Partners",
        "Banking",
        "Inventory",
        "Production",
        "MRP",
    ],
}

# Phase assignments
PHASE_MAP = {
    "Administration":   ("Phase 1", "Mar 2026"),
    "Financials":       ("Phase 1", "Mar 2026"),
    "Purchasing - A/P": ("Phase 1", "Mar 2026"),
    "Inventory":        ("Phase 1", "Mar 2026"),
    "Production":       ("Phase 1", "Mar 2026"),
    "MRP":              ("Phase 1", "Mar 2026"),
    "Business Partners":("Phase 2", "Apr 2026"),
    "Banking":          ("Phase 2", "Apr 2026"),
    "Resources":        ("Phase 2", "Apr 2026"),
    "CRM":              ("Phase 3", "May 2026"),
    "Opportunities":    ("Phase 3", "May 2026"),
    "Sales - A/R":      ("Phase 3", "May 2026"),
    "Service":          ("Phase 3", "May 2026"),
    "Human Resources":  ("Phase 4", "Jun 2026"),
    "Reports":          ("Phase 4", "Jun 2026"),
}

# ── 2. Copy source file → destination ─────────────────────────────────────────

SRC = "D:/Downloads/Keyob/Dolce/SAP/SAP_B1_GoLive_Readiness_v5.xlsx"
DST = "D:/Downloads/Keyob/Dolce/SAP/SAP_B1_GoLive_Readiness_v6.xlsx"

shutil.copy2(SRC, DST)
print(f"Copied {SRC} -> {DST}")

wb = openpyxl.load_workbook(DST)
ws = wb["Modules"]

# ── 3. Capture reference styles from existing rows 4+ ─────────────────────────

def clone_border(border):
    """Deep-copy a Border object."""
    def s(side):
        return Side(style=side.style, color=copy(side.color)) if side else Side()
    return Border(left=s(border.left), right=s(border.right),
                  top=s(border.top), bottom=s(border.bottom))

def clone_font(font):
    return Font(name=font.name, size=font.size, bold=font.bold, italic=font.italic,
                color=copy(font.color), underline=font.underline,
                strike=font.strike, vertAlign=font.vertAlign)

def clone_fill(fill):
    if fill.fill_type == 'solid':
        return PatternFill(fill_type='solid', fgColor=copy(fill.fgColor))
    return PatternFill()  # blank

def clone_alignment(align):
    return Alignment(horizontal=align.horizontal, vertical=align.vertical,
                     wrap_text=align.wrap_text, shrink_to_fit=align.shrink_to_fit,
                     indent=align.indent, text_rotation=align.text_rotation)

# Reference: row 4, col A (main module cell) and col B (sub-module cell)
ref_main = ws.cell(4, 1)
ref_sub  = ws.cell(4, 2)
ref_c    = ws.cell(4, 3)   # phase column style reference

# Capture styles for main-module cell (col A)
main_font   = clone_font(ref_main.font)
main_fill   = clone_fill(ref_main.fill)
main_border = clone_border(ref_main.border)
main_align  = clone_alignment(ref_main.alignment)

# Capture styles for sub-module cell (col B)
sub_font   = clone_font(ref_sub.font)
sub_fill   = clone_fill(ref_sub.fill)
sub_border = clone_border(ref_sub.border)
sub_align  = clone_alignment(ref_sub.alignment)

# Capture styles for generic data columns (cols C-L) from row 4
col_styles = {}
for c in range(3, 13):
    cell = ws.cell(4, c)
    col_styles[c] = {
        'font':   clone_font(cell.font),
        'fill':   clone_fill(cell.fill),
        'border': clone_border(cell.border),
        'align':  clone_alignment(cell.alignment),
    }

# ── 4. Delete all existing data rows (row 4 onwards) ─────────────────────────

max_row = ws.max_row
# Delete from bottom up to avoid row-index shifting issues
for row_idx in range(max_row, 3, -1):
    ws.delete_rows(row_idx)

print(f"Cleared data rows 4-{max_row}")

# ── 5. Write new data rows ────────────────────────────────────────────────────

current_row = 4
total_count = 0
module_counts = {}

for module_name, sub_modules in MODULE_DATA.items():
    phase, target = PHASE_MAP[module_name]
    count = len(sub_modules)
    module_counts[module_name] = count
    total_count += count

    for sub in sub_modules:
        # Col A – Main Module
        cell_a = ws.cell(current_row, 1, value=module_name)
        cell_a.font   = clone_font(main_font)
        cell_a.fill   = clone_fill(main_fill)
        cell_a.border = clone_border(main_border)
        cell_a.alignment = clone_alignment(main_align)

        # Col B – Sub-Module
        cell_b = ws.cell(current_row, 2, value=sub)
        cell_b.font   = clone_font(sub_font)
        cell_b.fill   = clone_fill(sub_fill)
        cell_b.border = clone_border(sub_border)
        cell_b.alignment = clone_alignment(sub_align)

        # Cols C–L  (3–12)
        defaults = [
            phase,          # C  Phase
            target,         # D  Target
            "Native",       # E  Availability
            "Configuration",# F  Dev Type
            "Medium",       # G  Effort
            None,           # H  Owner
            "Not Started",  # I  Config Status
            "Not Started",  # J  Data Migration
            "Not Started",  # K  Testing
            None,           # L  Notes
        ]
        for idx, val in enumerate(defaults):
            c_idx = idx + 3
            cell = ws.cell(current_row, c_idx, value=val)
            s = col_styles[c_idx]
            cell.font      = clone_font(s['font'])
            cell.fill      = clone_fill(s['fill'])
            cell.border    = clone_border(s['border'])
            cell.alignment = clone_alignment(s['align'])

        # Row height  (preserve 30 pt from original)
        ws.row_dimensions[current_row].height = 30

        current_row += 1

last_data_row = current_row - 1
print(f"Written {total_count} data rows (rows 4 – {last_data_row})")

# ── 6. Summary section ────────────────────────────────────────────────────────

summary_start = last_data_row + 3   # 2 blank rows gap

# Header
hdr_font  = Font(bold=True, size=11, color="FFFFFFFF")
hdr_fill  = PatternFill(fill_type='solid', fgColor="FF1F4E79")
thin      = Side(style='thin')
hdr_border= Border(left=thin, right=thin, top=thin, bottom=thin)
hdr_align = Alignment(horizontal='center', vertical='center')

ws.cell(summary_start, 1, value="Module").font   = clone_font(hdr_font)
ws.cell(summary_start, 1).fill   = clone_fill(hdr_fill)
ws.cell(summary_start, 1).border = clone_border(hdr_border)
ws.cell(summary_start, 1).alignment = clone_alignment(hdr_align)

ws.cell(summary_start, 2, value="Sub-Module Count").font   = clone_font(hdr_font)
ws.cell(summary_start, 2).fill   = clone_fill(hdr_fill)
ws.cell(summary_start, 2).border = clone_border(hdr_border)
ws.cell(summary_start, 2).alignment = clone_alignment(hdr_align)

# Apply header font/fill (cells already created above — set fill/font properly)
for c in (1, 2):
    cell = ws.cell(summary_start, c)
    cell.font   = Font(bold=True, size=11, color="FFFFFFFF")
    cell.fill   = PatternFill(fill_type='solid', fgColor="FF1F4E79")
    cell.border = Border(left=thin, right=thin, top=thin, bottom=thin)
    cell.alignment = Alignment(horizontal='center', vertical='center')

# Per-module counts
data_font   = Font(size=11)
data_border = Border(left=thin, right=thin, top=thin, bottom=thin)
row_idx = summary_start + 1
for module_name, cnt in module_counts.items():
    cell_m = ws.cell(row_idx, 1, value=module_name)
    cell_m.font   = Font(size=11)
    cell_m.border = clone_border(data_border)

    cell_c = ws.cell(row_idx, 2, value=cnt)
    cell_c.font      = Font(size=11)
    cell_c.border    = clone_border(data_border)
    cell_c.alignment = Alignment(horizontal='center')
    row_idx += 1

# Total row
total_row = row_idx
cell_t1 = ws.cell(total_row, 1, value="TOTAL")
cell_t1.font   = Font(bold=True, size=11)
cell_t1.border = clone_border(data_border)

cell_t2 = ws.cell(total_row, 2, value=total_count)
cell_t2.font      = Font(bold=True, size=11)
cell_t2.border    = clone_border(data_border)
cell_t2.alignment = Alignment(horizontal='center')

print(f"Summary section written (rows {summary_start}–{total_row})")

# ── 7. Save ───────────────────────────────────────────────────────────────────

wb.save(DST)
print(f"\nSaved: {DST}")
print(f"Total sub-modules written: {total_count}")
print(f"Total rows in sheet: {ws.max_row}")
print("\nPer-module counts:")
for m, c in module_counts.items():
    print(f"  {m}: {c}")
