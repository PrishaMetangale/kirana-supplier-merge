"""Match items across three supplier price lists, build one item list with a
mapping table, and find the cheapest supplier per item.

    python generate_price_lists.py
    python run_merge.py
"""
from __future__ import annotations

from itertools import combinations
from pathlib import Path

import pandas as pd

from merge.match import match_pairs, pack

ROOT = Path(__file__).parent
DATA = ROOT / "data"
OUT = ROOT / "output"
SUPPLIERS = {"Patel Wholesale": "patel_wholesale.csv", "Mumbai Traders": "mumbai_traders.csv",
             "Shree Agencies": "shree_agencies.xlsx"}


def load() -> pd.DataFrame:
    frames = []
    for sup, f in SUPPLIERS.items():
        path = DATA / f
        df = pd.read_excel(path, dtype={"supplier_code": str}) if path.suffix == ".xlsx" \
            else pd.read_csv(path, dtype={"supplier_code": str})
        frames.append(df.assign(supplier=sup))
    return pd.concat(frames, ignore_index=True)


def cluster(n: int, pairs: list[tuple[int, int]]) -> list[int]:
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in pairs:
        parent[find(a)] = find(b)
    return [find(i) for i in range(n)]


def run_step(df: pd.DataFrame, step: int) -> list[tuple[int, int]]:
    pairs = []
    for a, b in combinations(SUPPLIERS, 2):
        left, right = df[df.supplier == a], df[df.supplier == b]
        pairs += [(left.index[i], right.index[j]) for i, j in match_pairs(left, right, step)]
    return pairs


def main() -> None:
    df = load()
    key = pd.read_csv(DATA / "answer_key.csv", dtype={"supplier_code": str})
    df = df.merge(key, on=["supplier", "supplier_code"], how="left")
    true_pairs = {(i, j) for i, j in combinations(df.index, 2)
                  if df.item_id[i] == df.item_id[j] and df.supplier[i] != df.supplier[j]}
    print(f"{len(df):,} rows from {len(SUPPLIERS)} suppliers; {df.item_id.nunique()} real items; "
          f"{len(true_pairs):,} true cross-supplier matches\n")

    labels = None
    for step, name in [(1, "1. fuzzy match on the full name"), (2, "2. + same pack size and count"),
                       (3, "3. + product-name dictionary")]:
        pairs = {tuple(sorted(p)) for p in run_step(df, step)}
        tp = len(pairs & true_pairs)
        wrong = pairs - true_pairs
        print(f"{name:34} matches {len(pairs):>4}  precision {tp / len(pairs):6.1%}  "
              f"recall {tp / len(true_pairs):6.1%}")
        for i, j in list(wrong)[:2]:
            print(f"     wrong: {df.description[i]!r:42} = {df.description[j]!r}")
        labels = cluster(len(df), list(pairs))

    df["item_key"] = labels
    n_items = df.item_key.nunique()
    print(f"\nItem list: {len(df):,} supplier rows -> {n_items} items")

    # one item list + mapping table + cheapest supplier
    df["pack"] = df.description.map(pack)
    first = df.sort_values("supplier").groupby("item_key").first()
    prices = df.pivot_table(index="item_key", columns="supplier", values="price_inr", aggfunc="min")
    items = first[["description"]].rename(columns={"description": "item"}).join(prices)
    items["suppliers"] = prices.notna().sum(axis=1)
    items["cheapest"] = prices.idxmin(axis=1)
    items.insert(0, "item_no", range(1, len(items) + 1))
    OUT.mkdir(exist_ok=True)
    items.to_csv(OUT / "item_list.csv", index=False)
    mapping = df[["supplier", "supplier_code", "description", "item_key"]].merge(
        items[["item_no"]], left_on="item_key", right_index=True).drop(columns="item_key")
    mapping.sort_values(["item_no", "supplier"]).to_csv(OUT / "supplier_item_mapping.csv", index=False)

    # what does it save? items all three suppliers carry, one of each
    common = items[items.suppliers == 3]
    single = {s: common[s].sum() for s in SUPPLIERS}
    best_single = min(single, key=single.get)
    mixed = common[list(SUPPLIERS)].min(axis=1).sum()
    print(f"Items all 3 suppliers carry: {len(common)}. One of each costs "
          + ", ".join(f"{s} Rs {v:,.0f}" for s, v in single.items()))
    print(f"Buying each from its cheapest supplier: Rs {mixed:,.0f} "
          f"({1 - mixed / single[best_single]:.1%} less than the cheapest single supplier, {best_single})")
    print(f"\nWrote output/item_list.csv ({len(items)} items) and supplier_item_mapping.csv ({len(mapping)} rows)")


if __name__ == "__main__":
    main()
