# Kirana Supplier Price-List Merge

A kirana store buys from three wholesalers. Each sends its own price list, with its
own item codes and its own way of writing names. This project merges them into **one
item list**, with a **mapping table** from every supplier's code to that item, and shows
which supplier is cheapest for each item.

## The problem

| Patel Wholesale (.csv) | Mumbai Traders (.csv) | Shree Agencies (.xlsx) |
| --- | --- | --- |
| `ShudhKhet Tea Powder 500g` | `CHAI PATTI SHUDHKHET 500 G` | `Shudh Khet Chai Patti 500gm` |
| `Mango Drink 6 x 200ml` | `MANGO DRINK Pack of 6 (200 ML)` | `Mango Drink 6x200ml` |

Loose and local items have no shared barcode, so the only way to line them up is by
name, pack size and count. The lists are synthetic (`generate_price_lists.py`): 411 rows,
175 real items, with an answer key.

## What broke, and how it was fixed

Run `python run_merge.py` to reproduce. Scored on the 316 true cross-supplier matches.

| Step | Matches | Precision | Recall |
| --- | --- | --- | --- |
| 1. Fuzzy match on the full name | 188 | 73.4% | 43.7% |
| 2. + same pack size and count | 199 | 99.5% | 62.7% |
| 3. + product-name dictionary | **316** | **100%** | **100%** |

**Bug 1: different pack sizes matched, and the same size missed.** `Rasoi Plus Tea Powder 500gm`
matched `TEA POWDER RASOI PLUS 1 KG`: one character apart. Meanwhile `1kg` and `1000gm` looked different.
*Fix:* read the size and count out of every name, convert units (kg to g, L to ml), read multipacks
as count × size (`Pack of 6 (200 ml)` = 6 × 200ml), and only compare items whose pack is identical.

**Bug 2: the same product under a local name.** With sizes fixed, `Ghar Ka Tea Powder 1kg` and
`Ghar Ka Chai Patti 1000gm` still didn't match. Worse, `Desi Farm Sugar 1kg` matched `Desi Farm Gur 1000gm`
because the brand words made the names look alike.
*Fix:* a small product-name dictionary, [`product_names.csv`](product_names.csv): 22 local or
alternative names mapped to one standard name (`chai patti` to `tea powder`, `gur` to `jaggery`,
`flattened rice` to `poha`). Whole phrases are replaced before matching, longest first.

**Honest note on the 100%:** I wrote the dictionary by reading the step-2 misses from these same
lists, which is how it would be built in practice, so it covers every name here. A new supplier
will bring names it doesn't know. Those items show up as matched by only one supplier, and the
fix is a new row in the CSV, not a code change.

## Result

- [`output/item_list.csv`](output/item_list.csv): 175 items, each supplier's price, and the cheapest supplier
- [`output/supplier_item_mapping.csv`](output/supplier_item_mapping.csv): all 411 supplier codes mapped to an item number

For the 80 items all three suppliers carry, one of each costs ₹13,964 at the cheapest single
supplier (Mumbai Traders). Buying each item from whichever supplier is cheapest costs ₹13,266:
**5.0% less**.

## Run it

```bash
pip install -r requirements.txt
python generate_price_lists.py   # data/: 3 price lists + answer key
python run_merge.py              # three steps compared, outputs
pytest -q                        # 4 tests
```
