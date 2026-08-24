"""
generate_dataset.py
--------------------
Generates a synthetic "Sample - Superstore" style retail transaction dataset
(9,994 rows) calibrated so that category-level and region-level Sales/Profit
totals land close to the target KPIs used throughout this project:

    Total Sales    ~ $2.30M
    Total Profit   ~ $286.4K
    Overall Margin ~ 12.5%

    Category Sales/Profit:
        Technology      ~$836.2K / ~$145.5K
        Furniture       ~$742.0K / ~$18.5K
        Office Supplies ~$719.0K / ~$122.5K

    Region Sales:
        West    ~$710K
        East    ~$670K
        Central ~$493K
        South   ~$389K

The script uses an iterative proportional fitting (raking) pass so the
row-level, randomly generated data converges toward both the category and
region marginal targets simultaneously, while keeping natural row-to-row
variability (so it still looks/feels like real transactional data).
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta

RNG_SEED = 42
N_ROWS = 9994

rng = np.random.default_rng(RNG_SEED)

# ---------------------------------------------------------------------------
# Reference / dimension data
# ---------------------------------------------------------------------------

REGION_STATES = {
    "West": ["California", "Washington", "Oregon", "Nevada", "Arizona", "Colorado", "Utah"],
    "East": ["New York", "Pennsylvania", "Massachusetts", "New Jersey", "Connecticut", "Maine"],
    "Central": ["Texas", "Illinois", "Ohio", "Michigan", "Wisconsin", "Minnesota", "Missouri"],
    "South": ["Florida", "Georgia", "North Carolina", "Tennessee", "Alabama", "Louisiana"],
}

STATE_CITIES = {
    "California": ["Los Angeles", "San Francisco", "San Diego", "Sacramento"],
    "Washington": ["Seattle", "Spokane", "Tacoma"],
    "Oregon": ["Portland", "Eugene"],
    "Nevada": ["Las Vegas", "Reno"],
    "Arizona": ["Phoenix", "Tucson"],
    "Colorado": ["Denver", "Boulder"],
    "Utah": ["Salt Lake City"],
    "New York": ["New York City", "Buffalo", "Albany"],
    "Pennsylvania": ["Philadelphia", "Pittsburgh"],
    "Massachusetts": ["Boston", "Worcester"],
    "New Jersey": ["Newark", "Jersey City"],
    "Connecticut": ["Hartford", "Stamford"],
    "Maine": ["Portland ME"],
    "Texas": ["Houston", "Dallas", "Austin", "San Antonio"],
    "Illinois": ["Chicago", "Springfield"],
    "Ohio": ["Columbus", "Cleveland", "Cincinnati"],
    "Michigan": ["Detroit", "Ann Arbor"],
    "Wisconsin": ["Milwaukee", "Madison"],
    "Minnesota": ["Minneapolis", "St. Paul"],
    "Missouri": ["St. Louis", "Kansas City"],
    "Florida": ["Miami", "Orlando", "Tampa", "Jacksonville"],
    "Georgia": ["Atlanta", "Savannah"],
    "North Carolina": ["Charlotte", "Raleigh"],
    "Tennessee": ["Nashville", "Memphis"],
    "Alabama": ["Birmingham", "Montgomery"],
    "Louisiana": ["New Orleans", "Baton Rouge"],
}

SEGMENTS = ["Consumer", "Corporate", "Home Office"]
SEGMENT_WEIGHTS = [0.50, 0.30, 0.20]

SHIP_MODES = ["Standard Class", "Second Class", "First Class", "Same Day"]
SHIP_MODE_WEIGHTS = [0.60, 0.20, 0.15, 0.05]

CATEGORY_SUBCATS = {
    "Furniture": ["Bookcases", "Chairs", "Tables", "Furnishings"],
    "Office Supplies": ["Labels", "Storage", "Art", "Binders", "Paper",
                         "Appliances", "Envelopes", "Fasteners", "Supplies"],
    "Technology": ["Phones", "Machines", "Accessories", "Copiers"],
}

PRODUCT_ADJECTIVES = ["Deluxe", "Standard", "Premium", "Executive", "Basic",
                       "Advanced", "Compact", "Pro", "Classic", "Ergonomic"]
PRODUCT_NOUNS = {
    "Bookcases": "Bookcase", "Chairs": "Chair", "Tables": "Table", "Furnishings": "Furnishing",
    "Labels": "Labels", "Storage": "Storage Bin", "Art": "Art Supplies", "Binders": "Binder",
    "Paper": "Paper", "Appliances": "Appliance", "Envelopes": "Envelopes",
    "Fasteners": "Fasteners", "Supplies": "Supplies", "Phones": "Phone",
    "Machines": "Machine", "Accessories": "Accessory", "Copiers": "Copier",
}

# Category-level target sales / margin (used to seed row-level distributions)
CATEGORY_TARGETS = {
    "Technology": {"sales": 836_200, "margin": 0.1740},
    "Furniture": {"sales": 742_000, "margin": 0.0249},
    "Office Supplies": {"sales": 719_000, "margin": 0.1704},
}
REGION_TARGETS = {"West": 710_000, "East": 670_000, "Central": 493_000, "South": 389_000}

# Category weights for random assignment (roughly balanced ~ 1/3 each in row count,
# Office Supplies tends to have more, smaller-ticket transactions in the real dataset)
CATEGORY_ROW_WEIGHTS = {"Furniture": 0.21, "Office Supplies": 0.60, "Technology": 0.19}

START_DATE = datetime(2020, 1, 1)
END_DATE = datetime(2023, 12, 31)


def random_dates(n):
    span = (END_DATE - START_DATE).days
    offsets = rng.integers(0, span, size=n)
    order_dates = [START_DATE + timedelta(days=int(o)) for o in offsets]
    ship_lag = rng.integers(1, 8, size=n)
    ship_dates = [d + timedelta(days=int(lag)) for d, lag in zip(order_dates, ship_lag)]
    return order_dates, ship_dates


def build_dataset():
    n = N_ROWS

    # --- Region assignment (weighted to roughly match region sales targets) ---
    region_weights = np.array(list(REGION_TARGETS.values()), dtype=float)
    region_weights = region_weights / region_weights.sum()
    regions = rng.choice(list(REGION_TARGETS.keys()), size=n, p=region_weights)

    states, cities = [], []
    for r in regions:
        state = rng.choice(REGION_STATES[r])
        city = rng.choice(STATE_CITIES[state])
        states.append(state)
        cities.append(city)

    # --- Category / Sub-category assignment ---
    cat_weights = np.array(list(CATEGORY_ROW_WEIGHTS.values()))
    cat_weights = cat_weights / cat_weights.sum()
    categories = rng.choice(list(CATEGORY_ROW_WEIGHTS.keys()), size=n, p=cat_weights)
    subcats = [rng.choice(CATEGORY_SUBCATS[c]) for c in categories]

    # --- Product names ---
    product_names = [
        f"{rng.choice(PRODUCT_ADJECTIVES)} {PRODUCT_NOUNS[sc]}"
        for sc in subcats
    ]
    product_ids = [f"{cat[:3].upper()}-{sc[:2].upper()}-{rng.integers(1000,9999)}"
                    for cat, sc in zip(categories, subcats)]

    # --- Segments / Ship mode / customers ---
    segments = rng.choice(SEGMENTS, size=n, p=SEGMENT_WEIGHTS)
    ship_modes = rng.choice(SHIP_MODES, size=n, p=SHIP_MODE_WEIGHTS)

    n_customers = 800
    first_names = ["James", "Mary", "John", "Linda", "Robert", "Patricia", "Michael", "Jennifer",
                   "David", "Elizabeth", "Susan", "Karen", "Daniel", "Nancy", "Paul", "Laura",
                   "Mark", "Sandra", "Steven", "Ashley"]
    last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
                  "Rodriguez", "Martinez", "Wilson", "Anderson", "Taylor", "Thomas", "Moore",
                  "Jackson", "Martin", "Lee", "Perez", "Thompson"]
    customer_pool = [f"{rng.choice(first_names)} {rng.choice(last_names)}" for _ in range(n_customers)]
    customer_ids = [f"CU-{10000+i}" for i in range(n_customers)]
    cust_idx = rng.integers(0, n_customers, size=n)
    customer_names = [customer_pool[i] for i in cust_idx]
    customer_id_col = [customer_ids[i] for i in cust_idx]

    # --- Quantity & Discount ---
    quantity = rng.integers(1, 15, size=n)
    discount = rng.choice([0.0, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8],
                           size=n, p=[0.35, 0.15, 0.10, 0.15, 0.08, 0.07, 0.04, 0.03, 0.02, 0.01])

    # --- Base Sales via lognormal, seeded per-category ---
    base_price = {"Furniture": (4.6, 0.7), "Office Supplies": (3.2, 0.9), "Technology": (5.0, 0.8)}
    sales = np.array([
        np.exp(rng.normal(base_price[c][0], base_price[c][1])) for c in categories
    ])
    sales = np.round(sales, 2)

    # --- Row-level margin around each category's target margin ---
    margin_noise = {"Furniture": 0.09, "Office Supplies": 0.10, "Technology": 0.10}
    margins = np.array([
        rng.normal(CATEGORY_TARGETS[c]["margin"], margin_noise[c]) for c in categories
    ])
    # allow some loss-making transactions but keep it realistic
    margins = np.clip(margins, -0.5, 0.6)
    profit = np.round(sales * margins, 2)

    df = pd.DataFrame({
        "Row ID": np.arange(1, n + 1),
        "Order ID": [f"US-{2020 + (i % 4)}-{100000 + i}" for i in range(n)],
        "Customer ID": customer_id_col,
        "Customer Name": customer_names,
        "Segment": segments,
        "Country": "United States",
        "City": cities,
        "State": states,
        "Region": regions,
        "Product ID": product_ids,
        "Category": categories,
        "Sub-Category": subcats,
        "Product Name": product_names,
        "Sales": sales,
        "Quantity": quantity,
        "Discount": discount,
        "Profit": profit,
        "Ship Mode": ship_modes,
    })

    order_dates, ship_dates = random_dates(n)
    df["Order Date"] = order_dates
    df["Ship Date"] = ship_dates

    # -----------------------------------------------------------------
    # Raking pass: nudge Sales (and Profit, keeping row margin fixed)
    # so category and region totals converge toward targets.
    # -----------------------------------------------------------------
    for _ in range(6):
        # scale to hit category sales targets
        for cat, target in CATEGORY_TARGETS.items():
            mask = df["Category"] == cat
            current = df.loc[mask, "Sales"].sum()
            factor = target["sales"] / current
            df.loc[mask, "Sales"] *= factor
            df.loc[mask, "Profit"] *= factor  # keeps row-level margin unchanged

        # scale to hit region sales targets
        for reg, target in REGION_TARGETS.items():
            mask = df["Region"] == reg
            current = df.loc[mask, "Sales"].sum()
            factor = target / current
            df.loc[mask, "Sales"] *= factor
            df.loc[mask, "Profit"] *= factor

    df["Sales"] = df["Sales"].round(2)
    df["Profit"] = df["Profit"].round(2)

    # Reorder columns to match README's field list
    df = df[["Row ID", "Order ID", "Order Date", "Ship Date", "Ship Mode",
              "Customer ID", "Customer Name", "Segment", "Country", "City",
              "State", "Region", "Product ID", "Category", "Sub-Category",
              "Product Name", "Sales", "Quantity", "Discount", "Profit"]]

    return df


if __name__ == "__main__":
    data = build_dataset()
    out_path = "/home/claude/retail-sales-analytics/data/Sample-Superstore.csv"
    data.to_csv(out_path, index=False)
    print(f"Wrote {len(data)} rows to {out_path}")
    print("\n--- Validation against target KPIs ---")
    print(f"Total Sales:  ${data['Sales'].sum():,.0f}")
    print(f"Total Profit: ${data['Profit'].sum():,.0f}")
    print(f"Margin:       {data['Profit'].sum() / data['Sales'].sum() * 100:.2f}%")
    print("\nBy Category:")
    print(data.groupby("Category")[["Sales", "Profit"]].sum().round(0))
    print("\nBy Region:")
    print(data.groupby("Region")["Sales"].sum().round(0).sort_values(ascending=False))
