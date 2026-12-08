"""
Generate a realistic Kaggle-style Retail & E-Commerce Sales raw CSV dataset
with deterministic, documented data-quality anomalies for testing.

Schema mirrors standard Kaggle Superstore / Retail & E-Commerce Sales datasets
and includes injected test cases:
- Null values (Sales, Region, Customer_ID)
- Exact duplicate rows
- Negative Sales and Quantity rows
- Data format errors (currency symbols, alternate dates, invalid dates/amounts, whitespace/casing)
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 42
BASE_RECORDS = 5000

PRODUCTS = [
    ("PROD-001", "Apple AirPods Pro 2", "Electronics", "Audio", 249.00, 0.28),
    ("PROD-002", "Sony WH-1000XM5 Headphones", "Electronics", "Audio", 399.00, 0.26),
    ("PROD-003", "Dell UltraSharp 27 4K Monitor", "Electronics", "Monitors", 579.00, 0.22),
    ("PROD-004", "Logitech MX Master 3S Mouse", "Electronics", "Accessories", 99.00, 0.35),
    ("PROD-005", "Apple MacBook Air M3 13\"", "Electronics", "Computers", 1099.00, 0.18),
    ("PROD-006", "Samsung Galaxy Tab S9", "Electronics", "Computers", 799.00, 0.21),
    ("PROD-007", "Anker 737 Power Bank", "Electronics", "Accessories", 149.00, 0.34),
    ("PROD-008", "Keychron K8 Pro Keyboard", "Electronics", "Accessories", 119.00, 0.32),
    ("PROD-009", "Bose SoundLink Revolve+", "Electronics", "Audio", 329.00, 0.25),
    ("PROD-010", "LG C4 42\" OLED Display", "Electronics", "Monitors", 1199.00, 0.19),
    ("PROD-011", "Herman Miller Aeron Chair", "Furniture", "Chairs", 1295.00, 0.24),
    ("PROD-012", "Secretlab TITAN Evo Chair", "Furniture", "Chairs", 549.00, 0.27),
    ("PROD-013", "FlexiSpot E7 Standing Desk", "Furniture", "Desks", 479.00, 0.25),
    ("PROD-014", "IKEA Bekant Conference Table", "Furniture", "Desks", 349.00, 0.28),
    ("PROD-015", "Safran Modular Bookshelf", "Furniture", "Storage", 229.00, 0.30),
    ("PROD-016", "Steelcase Leap Ergonomic Chair", "Furniture", "Chairs", 995.00, 0.23),
    ("PROD-017", "Uplift V2 Bamboo Desk", "Furniture", "Desks", 699.00, 0.24),
    ("PROD-018", "Bush Business File Cabinet", "Furniture", "Storage", 279.00, 0.29),
    ("PROD-019", "HP LaserJet Pro MFP Printer", "Office Supplies", "Machines", 389.00, 0.20),
    ("PROD-020", "Fellowes Powershred 99Ci", "Office Supplies", "Machines", 299.00, 0.25),
    ("PROD-021", "Hammermill Copy Paper Case", "Office Supplies", "Paper", 54.00, 0.40),
    ("PROD-022", "Moleskine Classic Notebook Pack", "Office Supplies", "Paper", 42.00, 0.42),
    ("PROD-023", "Pilot G2 Gel Pens (36-Pack)", "Office Supplies", "Binders & Pens", 38.00, 0.45),
    ("PROD-024", "Avery Heavy-Duty Binders (6-Pack)", "Office Supplies", "Binders & Pens", 46.00, 0.43),
    ("PROD-025", "Quartet Glass Whiteboard 48x36", "Office Supplies", "Presentation", 189.00, 0.31),
    ("PROD-026", "Dymo LabelWriter 550 Turbo", "Office Supplies", "Machines", 149.00, 0.28),
    ("PROD-027", "Patagonia Nano Puff Jacket", "Apparel", "Outerwear", 239.00, 0.38),
    ("PROD-028", "North Face Thermoball Eco", "Apparel", "Outerwear", 229.00, 0.36),
    ("PROD-029", "Nike Air Zoom Pegasus 41", "Apparel", "Footwear", 139.00, 0.35),
    ("PROD-030", "Adidas Ultraboost Light", "Apparel", "Footwear", 189.00, 0.34),
    ("PROD-031", "Lululemon ABC Classic Pant", "Apparel", "Activewear", 128.00, 0.40),
    ("PROD-032", "Levi's 511 Slim Fit Jeans", "Apparel", "Casualwear", 69.50, 0.42),
    ("PROD-033", "Allbirds Wool Runners", "Apparel", "Footwear", 110.00, 0.37),
    ("PROD-034", "Columbia Rainier Shell", "Apparel", "Outerwear", 159.00, 0.36),
    ("PROD-035", "SanDisk 2TB Extreme SSD", "Electronics", "Storage", 179.00, 0.29),
    ("PROD-036", "Logitech Brio 4K Webcam", "Electronics", "Accessories", 169.00, 0.31),
    ("PROD-037", "Elgato Key Light Air", "Electronics", "Accessories", 129.00, 0.33),
    ("PROD-038", "Post-it Super Sticky Notes Bulk", "Office Supplies", "Paper", 29.00, 0.46),
    ("PROD-039", "Tripp Lite 12-Outlet Surge", "Office Supplies", "Accessories", 44.00, 0.39),
    ("PROD-040", "Samsonite Pro Slim Backpack", "Apparel", "Accessories", 155.00, 0.37),
]

REGIONS = {
    "North": [("Illinois", "Chicago"), ("Michigan", "Detroit"), ("Minnesota", "Minneapolis"), ("Ohio", "Columbus")],
    "South": [("Texas", "Austin"), ("Florida", "Miami"), ("Georgia", "Atlanta"), ("North Carolina", "Charlotte")],
    "East": [("New York", "New York"), ("Massachusetts", "Boston"), ("Pennsylvania", "Philadelphia"), ("New Jersey", "Newark")],
    "West": [("California", "San Francisco"), ("Washington", "Seattle"), ("Colorado", "Denver"), ("Arizona", "Phoenix")],
}

REGION_WEIGHTS = {"East": 0.31, "West": 0.29, "South": 0.23, "North": 0.17}
CHANNELS = [("E-Commerce", 0.52), ("Retail Store", 0.32), ("Mobile App", 0.16)]
SEGMENTS = [("Consumer", 0.52), ("Corporate", 0.30), ("Home Office", 0.18)]

FIRST_NAMES = [
    "Aarav", "Sophia", "Liam", "Olivia", "Noah", "Emma", "Ethan", "Maya",
    "Lucas", "Ava", "Mason", "Isabella", "James", "Mia", "Benjamin", "Charlotte",
    "Daniel", "Amelia", "Henry", "Harper", "Elijah", "Evelyn", "Vikram", "Priya",
]
LAST_NAMES = [
    "Patel", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
    "Rodriguez", "Martinez", "Hernandez", "Lopez", "Wilson", "Anderson", "Thomas",
    "Taylor", "Moore", "Jackson", "Martin", "Lee", "Thompson", "White", "Sharma", "Nair",
]


def _weighted_choice(rng: random.Random, items_with_weights: list[tuple[str, float]]) -> str:
    items = [x[0] for x in items_with_weights]
    weights = [x[1] for x in items_with_weights]
    return rng.choices(items, weights=weights, k=1)[0]


def generate_dataset(output_path: Path) -> dict[str, int]:
    rng = random.Random(SEED)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Pre-generate 450 customers
    customers = []
    for idx in range(1, 451):
        cid = f"CUST-{idx:04d}"
        name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
        segment = _weighted_choice(rng, SEGMENTS)
        customers.append((cid, name, segment))

    # Skew product weights so a clear Top 10 emerges realistically
    prod_weights = [max(1.0, 28.0 - i * 0.55) for i in range(len(PRODUCTS))]

    start_date = date(2024, 1, 1)
    total_days = 730  # 2024-01-01 to 2025-12-30

    rows: list[dict[str, str]] = []
    region_list = list(REGION_WEIGHTS.items())

    for i in range(1, BASE_RECORDS + 1):
        order_id = f"ORD-{2024 + (i % 2)}-{i:05d}"

        # Slight Q4 holiday seasonality
        day_offset = rng.randint(0, total_days - 1)
        order_dt = start_date + timedelta(days=day_offset)
        if order_dt.month in (11, 12) or rng.random() < 0.14:
            # boost holiday months slightly
            if rng.random() < 0.35:
                year = rng.choice([2024, 2025])
                month = rng.choice([11, 12])
                day = rng.randint(1, 28)
                order_dt = date(year, month, day)

        ship_dt = order_dt + timedelta(days=rng.randint(1, 6))
        channel = _weighted_choice(rng, CHANNELS)
        cid, cname, segment = rng.choice(customers)
        region = _weighted_choice(rng, region_list)
        state, city = rng.choice(REGIONS[region])

        prod = rng.choices(PRODUCTS, weights=prod_weights, k=1)[0]
        pid, pname, cat, subcat, unit_price, margin = prod

        qty = rng.choices([1, 2, 3, 4, 5, 6], weights=[0.42, 0.28, 0.14, 0.08, 0.05, 0.03], k=1)[0]
        discount = rng.choices([0.0, 0.05, 0.10, 0.15, 0.20, 0.25], weights=[0.45, 0.15, 0.18, 0.10, 0.08, 0.04], k=1)[0]

        sales_val = round(unit_price * qty * (1.0 - discount), 2)
        profit_val = round(sales_val * (margin - discount * 0.45), 2)

        rows.append({
            "Order_ID": order_id,
            "Order_Date": order_dt.isoformat(),
            "Ship_Date": ship_dt.isoformat(),
            "Sales_Channel": channel,
            "Customer_ID": cid,
            "Customer_Name": cname,
            "Segment": segment,
            "Country": "United States",
            "Region": region,
            "State": state,
            "City": city,
            "Product_ID": pid,
            "Product_Name": pname,
            "Category": cat,
            "Sub_Category": subcat,
            "Unit_Price": f"{unit_price:.2f}",
            "Quantity": str(qty),
            "Discount": f"{discount:.2f}",
            "Sales": f"{sales_val:.2f}",
            "Profit": f"{profit_val:.2f}",
        })

    stats = {
        "base_clean_rows": len(rows),
        "injected_recoverable_currency_rows": 15,
        "injected_recoverable_date_format_rows": 12,
        "injected_recoverable_casing_whitespace_rows": 20,
        "injected_recoverable_null_region_with_state": 8,
        "injected_recoverable_null_customer": 10,
        "injected_quarantine_null_sales": 10,
        "injected_quarantine_null_region_no_state": 4,
        "injected_quarantine_negative_sales": 12,
        "injected_quarantine_invalid_sales_format": 10,
        "injected_quarantine_invalid_date": 8,
        "injected_quarantine_exact_duplicates": 18,
    }

    # Apply recoverable formatting anomalies directly to distinct base rows (non-overlapping indices)
    cursor = 0

    # 1) 15 currency-formatted Sales strings (recoverable)
    for idx in range(cursor, cursor + 15):
        val = float(rows[idx]["Sales"])
        if idx % 3 == 0:
            rows[idx]["Sales"] = f"${val:,.2f}"
        elif idx % 3 == 1:
            rows[idx]["Sales"] = f"USD {val:.2f}"
        else:
            rows[idx]["Sales"] = f"  {val:.2f}  "
    cursor += 15

    # 2) 12 alternate date formats (recoverable)
    for idx in range(cursor, cursor + 12):
        dt = date.fromisoformat(rows[idx]["Order_Date"])
        if idx % 3 == 0:
            rows[idx]["Order_Date"] = dt.strftime("%d-%m-%Y")
        elif idx % 3 == 1:
            rows[idx]["Order_Date"] = dt.strftime("%m/%d/%Y")
        else:
            rows[idx]["Order_Date"] = dt.strftime("%Y.%m.%d")
    cursor += 12

    # 3) 20 casing / whitespace variants in Region and Sales_Channel (recoverable)
    for idx in range(cursor, cursor + 20):
        rows[idx]["Region"] = f"  {rows[idx]['Region'].lower()} " if idx % 2 == 0 else rows[idx]["Region"].upper()
        rows[idx]["Sales_Channel"] = f" {rows[idx]['Sales_Channel'].lower()} "
    cursor += 20

    # 4) 8 null Region with valid State (recoverable via State -> Region lookup)
    for idx in range(cursor, cursor + 8):
        rows[idx]["Region"] = ""
    cursor += 8

    # 5) 10 null Customer_ID (recoverable via CUST-UNKNOWN sentinel)
    for idx in range(cursor, cursor + 10):
        rows[idx]["Customer_ID"] = ""
        rows[idx]["Customer_Name"] = ""
    cursor += 10

    # Now append quarantine-destined anomalous rows (starting at ORD-ERR-...)
    err_rows: list[dict[str, str]] = []
    err_seq = 1

    def make_template_row() -> dict[str, str]:
        nonlocal err_seq
        base = dict(rows[100 + err_seq])
        base["Order_ID"] = f"ORD-ERR-{err_seq:04d}"
        err_seq += 1
        return base

    # 6) 10 rows with null Sales
    for _ in range(10):
        r = make_template_row()
        r["Sales"] = ""
        err_rows.append(r)

    # 7) 4 rows with null Region AND null State
    for _ in range(4):
        r = make_template_row()
        r["Region"] = ""
        r["State"] = ""
        err_rows.append(r)

    # 8) 12 rows with negative Sales / negative Quantity
    for k in range(12):
        r = make_template_row()
        r["Sales"] = f"-{abs(float(r['Sales'])):.2f}"
        if k % 2 == 0:
            r["Quantity"] = f"-{abs(int(r['Quantity']))}"
        err_rows.append(r)

    # 9) 10 rows with unparseable Sales format
    bad_sales_tokens = ["N/A", "ERROR", "TBD", "--", "INVALID", "null", "NaN", "?", "ERR_VAL", "NONE"]
    for tok in bad_sales_tokens:
        r = make_template_row()
        r["Sales"] = tok
        err_rows.append(r)

    # 10) 8 rows with invalid dates
    bad_dates = ["2024-13-45", "INVALID_DATE", "2025-02-30", "99/99/9999", "", "TBD", "0000-00-00", "2024-00-10"]
    for bd in bad_dates:
        r = make_template_row()
        r["Order_Date"] = bd
        err_rows.append(r)

    # 11) 18 exact duplicate rows copied from clean rows (indices 200..217)
    dup_rows = [dict(rows[200 + k]) for k in range(18)]

    all_rows = rows + err_rows + dup_rows
    # Shuffle deterministically while keeping exact row set
    rng.shuffle(all_rows)

    fieldnames = list(rows[0].keys())
    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_rows)

    stats["total_raw_rows"] = len(all_rows)
    return stats


if __name__ == "__main__":
    out = Path(__file__).resolve().parents[1] / "data" / "raw" / "retail_sales_raw.csv"
    summary = generate_dataset(out)
    print(f"Generated raw dataset at: {out}")
    for k, v in summary.items():
        print(f"  {k}: {v}")
