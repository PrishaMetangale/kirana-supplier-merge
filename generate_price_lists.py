"""Generate price lists from three wholesale suppliers to one kirana store.

Each supplier sells many of the same items but writes them its own way:
  * own item codes (no shared barcode on loose and local items)
  * names: "ShudhKhet Toor Dal 1kg" / "TOOR DAL SHUDHKHET 1 KG" / "Shudh Khet Tur Dal 1000g"
  * units: kg vs g, L vs ml, multipacks "6 x 200ml" / "Pack of 6 (200 ml)"
  * one supplier sends .xlsx, two send .csv

The traps: the same item in different pack sizes (500g vs 1kg), multipacks
vs singles, and branded vs loose versions of the same product.

`item_id` in data/answer_key.csv is used only for scoring.

    python generate_price_lists.py   -> data/
"""
from __future__ import annotations

import random
from pathlib import Path

import pandas as pd

SEED = 5
OUT = Path(__file__).parent / "data"

BRANDS = ["ShudhKhet", "Rasoi Plus", "Sona Fields", "Ghar Ka", "Desi Farm", "loose"]
# product, unit, sizes, price per unit-of-base (Rs per kg or per L), alt spellings
PRODUCTS = [
    ("Toor Dal", "g", [500, 1000], 160, ["Tur Dal", "Arhar Dal"]),
    ("Moong Dal", "g", [500, 1000], 140, ["Mung Dal"]),
    ("Chana Dal", "g", [500, 1000], 95, []),
    ("Basmati Rice", "g", [1000, 5000], 120, ["Basmati Chawal"]),
    ("Sona Masoori Rice", "g", [1000, 5000, 10000], 65, ["Sona Masuri Rice"]),
    ("Wheat Atta", "g", [1000, 5000, 10000], 45, ["Chakki Atta", "Whole Wheat Flour"]),
    ("Besan", "g", [500, 1000], 110, ["Gram Flour"]),
    ("Sugar", "g", [1000, 5000], 46, ["Shakkar"]),
    ("Poha", "g", [500, 1000], 70, ["Flattened Rice"]),
    ("Sunflower Oil", "ml", [1000, 5000], 150, ["Sunflower Refined Oil"]),
    ("Groundnut Oil", "ml", [1000, 5000], 190, ["Peanut Oil"]),
    ("Mustard Oil", "ml", [1000], 170, ["Sarson Oil"]),
    ("Turmeric Powder", "g", [100, 200, 500], 260, ["Haldi Powder"]),
    ("Red Chilli Powder", "g", [100, 200, 500], 320, ["Lal Mirch Powder"]),
    ("Coriander Powder", "g", [100, 200, 500], 220, ["Dhaniya Powder"]),
    ("Garam Masala", "g", [50, 100], 700, []),
    ("Tea Powder", "g", [250, 500, 1000], 420, ["Chai Patti"]),
    ("Salt", "g", [1000], 25, ["Iodised Salt"]),
    ("Jaggery", "g", [500, 1000], 80, ["Gur"]),
    ("Peanuts", "g", [500, 1000], 140, ["Moongphali"]),
    ("Buttermilk", "ml", [200, 500], 50, ["Chaas"]),
    ("Mango Drink", "ml", [200, 600, 1200], 90, []),
]
MULTIPACK = {"Buttermilk": [6], "Mango Drink": [6, 12]}


def size_text(rng, qty, unit, style):
    if style == "a":
        return f"{qty // 1000}kg" if unit == "g" and qty >= 1000 and qty % 1000 == 0 else \
               f"{qty // 1000}L" if unit == "ml" and qty >= 1000 and qty % 1000 == 0 else f"{qty}{unit}"
    if style == "b":
        return (f"{qty // 1000} KG" if unit == "g" and qty % 1000 == 0 else
                f"{qty // 1000} LTR" if unit == "ml" and qty % 1000 == 0 else f"{qty} {unit.upper()}")
    return f"{qty}{'gm' if unit == 'g' else 'ml'}"


def item_name(rng, brand, product, alts, qty, unit, count, style):
    name = rng.choice([product] + alts) if style != "a" else product
    b = "" if brand == "loose" else brand
    if style == "b":
        base = f"{name.upper()} {b.upper()}".strip()
    elif style == "c":
        base = f"{b.replace('Khet', ' Khet').replace('Plus', ' Plus')} {name}".strip()
        base = " ".join(base.split())
    else:
        base = f"{b} {name}".strip()
    if brand == "loose":
        base += rng.choice([" (Loose)", " Loose", " - loose"]) if style != "a" else " Loose"
    size = size_text(rng, qty, unit, style)
    if count > 1:
        return f"{base} {rng.choice([f'{count} x {size}', f'Pack of {count} ({size})', f'{count}x{size}'])}"
    return f"{base} {size}"


def main() -> None:
    rng = random.Random(SEED)
    items = []
    for product, unit, sizes, rate, alts in PRODUCTS:
        for brand in rng.sample(BRANDS, rng.randint(2, 5)):
            for qty in sizes:
                for count in [1] + MULTIPACK.get(product, []):
                    items.append(dict(item_id=len(items) + 1, product=product, alts=alts, brand=brand,
                                      qty=qty, unit=unit, count=count,
                                      base_price=rate * qty / 1000 * count * (0.85 if brand == "loose" else 1)))

    OUT.mkdir(exist_ok=True)
    key = []
    for sup, style, ext in [("Patel Wholesale", "a", "csv"), ("Mumbai Traders", "b", "csv"), ("Shree Agencies", "c", "xlsx")]:
        rows = []
        for it in items:
            if rng.random() > 0.75:      # each supplier carries ~75% of items
                continue
            code = {"a": f"PW{len(rows) + 1001}", "b": f"MT-{rng.randint(10000, 99999)}", "c": f"{len(rows) + 1:05d}"}[style]
            rows.append({"supplier_code": code,
                         "description": item_name(rng, it["brand"], it["product"], it["alts"],
                                                  it["qty"], it["unit"], it["count"], style),
                         "price_inr": round(it["base_price"] * rng.uniform(0.9, 1.12), 0)})
            key.append(dict(supplier=sup, supplier_code=code, item_id=it["item_id"]))
        df = pd.DataFrame(rows)
        path = OUT / f"{sup.lower().replace(' ', '_')}.{ext}"
        df.to_excel(path, index=False) if ext == "xlsx" else df.to_csv(path, index=False)
        print(f"{sup:16} {len(df):>4} items -> {path.name}")
    pd.DataFrame(key).to_csv(OUT / "answer_key.csv", index=False)
    print(f"{len(items)} real items")


if __name__ == "__main__":
    main()
