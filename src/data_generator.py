from pathlib import Path
import numpy as np
import pandas as pd

SEED = 42
# Folder data selalu relatif terhadap folder proyek, dari mana pun skrip dijalankan.
DEFAULT_OUTPUT = Path(__file__).resolve().parent.parent / "data" / "raw"

def generate_data(output_dir=DEFAULT_OUTPUT, n_orders=650):
    """Membuat dataset sintetis restoran dengan tabel-tabel yang saling berelasi."""
    rng = np.random.default_rng(SEED)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    branches = pd.DataFrame([
        {"branch_id": "B001", "branch_name": "NARA Sudirman", "city": "Padang",
         "latitude": -0.9471, "longitude": 100.3601},
        {"branch_id": "B002", "branch_name": "NARA Andalas", "city": "Padang",
         "latitude": -0.9147, "longitude": 100.4580},
        {"branch_id": "B003", "branch_name": "NARA Khatib", "city": "Padang",
         "latitude": -0.8950, "longitude": 100.3970},
    ])

    menu = pd.DataFrame([
        ("M01", "Nasi Ayam Rempah", "Makanan Utama", 32000, 17000),
        ("M02", "Rendang Rice Bowl", "Makanan Utama", 38000, 22000),
        ("M03", "Mie Lado Mudo", "Makanan Utama", 30000, 14500),
        ("M04", "Dori Sambal Matah", "Makanan Utama", 36000, 19500),
        ("M05", "Sate Padang Mini", "Makanan Utama", 28000, 16000),
        ("M06", "Es Teh serai", "Minuman", 12000, 4000),
        ("M07", "Kopi Susu NARA", "Minuman", 18000, 7000),
        ("M08", "Lemon Mint", "Minuman", 16000, 5500),
        ("M09", "Pisang Karamel", "Dessert", 20000, 9000),
        ("M10", "Puding Gula Aren", "Dessert", 18000, 7500),
        ("M11", "Kentang Rempah", "Snack", 22000, 10500),
        ("M12", "Tahu Crispy", "Snack", 17000, 7000),
    ], columns=["menu_id", "menu_name", "category", "selling_price", "food_cost"])
    menu["gross_margin"] = (menu["selling_price"] - menu["food_cost"]) / menu["selling_price"]

    n_tables = 18
    tables = pd.DataFrame({
        "table_id": [f"T{i:02d}" for i in range(1, n_tables + 1)],
        "capacity": [2, 2, 2, 2, 4, 4, 4, 4, 4, 4, 6, 6, 6, 2, 2, 4, 4, 6],
        "area": ["Indoor"] * 12 + ["Outdoor"] * 6
    })

    start = pd.Timestamp("2026-10-01")
    dates = start + pd.to_timedelta(rng.integers(0, 30, n_orders), unit="D")
    hours = rng.choice([10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21],
                       size=n_orders,
                       p=[.025, .04, .12, .13, .08, .045, .035, .06, .12, .14, .12, .085])
    minutes = rng.integers(0, 60, n_orders)
    order_dates = pd.to_datetime(dates) + pd.to_timedelta(hours, unit="h") + pd.to_timedelta(minutes, unit="m")

    branch_ids = rng.choice(branches["branch_id"], n_orders, p=[.42, .33, .25])
    channels = rng.choice(["Dine-in", "Takeaway", "Delivery"], n_orders, p=[.55, .25, .20])
    prep = np.clip(rng.normal(17, 5, n_orders) + np.where(hours >= 18, 3, 0), 5, 45).round().astype(int)
    statuses = np.where(rng.random(n_orders) < .94, "Completed", "Cancelled")
    discounts = rng.choice([0, 0.05, 0.10, 0.15], n_orders, p=[.68, .16, .12, .04])
    payment = rng.choice(["Cash", "QRIS", "Debit", "Credit"], n_orders, p=[.18, .48, .22, .12])

    orders = pd.DataFrame({
        "order_id": [f"ORD{i:05d}" for i in range(1, n_orders + 1)],
        "order_date": order_dates,
        "branch_id": branch_ids,
        "table_id": [rng.choice(tables.table_id) if c == "Dine-in" else "N/A" for c in channels],
        "channel": channels,
        "status": statuses,
        "prep_time_min": prep,
        "delayed": prep > 25,
        "discount_rate": discounts,
        "payment_method": payment,
    })

    item_rows = []
    for _, order in orders.iterrows():
        count = int(rng.choice([1, 2, 3, 4], p=[.24, .43, .25, .08]))
        selected = rng.choice(menu["menu_id"], size=count, replace=False)
        for mid in selected:
            m = menu.loc[menu.menu_id == mid].iloc[0]
            qty = int(rng.choice([1, 1, 1, 2, 2, 3]))
            item_rows.append({
                "order_id": order.order_id, "menu_id": mid, "quantity": qty,
                "unit_price": int(m.selling_price), "food_cost": int(m.food_cost),
                "line_revenue": int(m.selling_price * qty),
                "line_cost": int(m.food_cost * qty)
            })
    order_items = pd.DataFrame(item_rows)
    totals = order_items.groupby("order_id")["line_revenue"].sum()
    orders["subtotal"] = orders.order_id.map(totals).fillna(0).astype(int)
    orders["total_amount"] = (orders.subtotal * (1 - orders.discount_rate)).round().astype(int)

    themes = ["Rasa enak", "Pelayanan cepat", "Tempat nyaman", "Harga terjangkau",
              "Pesanan terlambat", "Porsi sesuai", "Minuman segar"]
    feedback = pd.DataFrame({
        "feedback_id": [f"F{i:05d}" for i in range(1, n_orders + 1)],
        "order_id": orders.order_id,
        "rating": rng.choice([1, 2, 3, 4, 5], n_orders, p=[.04, .07, .16, .38, .35]),
        "theme": rng.choice(themes, n_orders),
        "review_text": rng.choice([
            "Rasanya enak dan akan kembali", "Pelayanan cukup cepat",
            "Tempat nyaman untuk makan", "Pesanan datang agak terlambat",
            "Harga sesuai dengan kualitas", "Porsi dan minuman memuaskan"
        ], n_orders)
    })

    inventory = pd.DataFrame([
        ("I01", "Beras", "kg", 38, 12, 18000),
        ("I02", "Ayam", "kg", 16, 8, 42000),
        ("I03", "Daging sapi", "kg", 9, 6, 135000),
        ("I04", "Cabai", "kg", 7, 5, 48000),
        ("I05", "Susu", "liter", 12, 6, 22000),
        ("I06", "Teh", "pack", 14, 5, 16000),
        ("I07", "Kentang", "kg", 11, 5, 19000),
        ("I08", "Pisang", "sisir", 8, 4, 26000),
    ], columns=["item_id", "item_name", "unit", "stock_qty", "minimum_stock", "unit_cost"])
    inventory["stock_status"] = np.where(inventory.stock_qty <= inventory.minimum_stock, "Kritis", "Aman")

    orders.to_csv(out / "orders.csv", index=False)
    order_items.to_csv(out / "order_items.csv", index=False)
    menu.to_csv(out / "menu_cost.csv", index=False)
    inventory.to_csv(out / "inventory.csv", index=False)
    tables.to_csv(out / "tables.csv", index=False)
    feedback.to_csv(out / "feedback.csv", index=False)
    branches.to_csv(out / "branches.csv", index=False)
    return {"orders": orders, "order_items": order_items, "menu_cost": menu,
            "inventory": inventory, "tables": tables, "feedback": feedback,
            "branches": branches}

if __name__ == "__main__":
    data = generate_data()
    print("Dataset berhasil dibuat:")
    for name, frame in data.items():
        print(f"- {name}: {len(frame):,} baris")
