# Kirana supplier price list merge

A kirana store buys from 3 wholesalers and each one sends its own price list, with its own item codes and its own way of writing names. This merges them into one item list, maps every supplier code to an item, and shows who's cheapest for each item.

| Patel Wholesale (.csv) | Mumbai Traders (.csv) | Shree Agencies (.xlsx) |
| --- | --- | --- |
| `ShudhKhet Tea Powder 500g` | `CHAI PATTI SHUDHKHET 500 G` | `Shudh Khet Chai Patti 500gm` |
| `Mango Drink 6 x 200ml` | `MANGO DRINK Pack of 6 (200 ML)` | `Mango Drink 6x200ml` |

There's no shared barcode for loose / local items so the only way to match is name, pack size and count. The lists are synthetic (`generate_price_lists.py`): 411 rows, 175 actual items, with an answer key.

## matching

Scored on the 316 true cross-supplier matches:

| | matches | precision | recall |
| --- | --- | --- | --- |
| fuzzy match on full name | 188 | 73.4% | 43.7% |
| + same pack size and count | 199 | 99.5% | 62.7% |
| + product name dictionary | 316 | 100% | 100% |

Fuzzy matching alone paired `Rasoi Plus Tea Powder 500gm` with `TEA POWDER RASOI PLUS 1 KG` (one character apart) but missed `1kg` vs `1000gm`. So now size and count are read out of every name, units converted (kg -> g, L -> ml), multipacks read as count x size, and only items with the same pack get compared.

That still missed local names: `Ghar Ka Tea Powder 1kg` vs `Ghar Ka Chai Patti 1000gm`. And `Desi Farm Sugar 1kg` matched `Desi Farm Gur 1000gm` because the brand words are the same. Fixed with a small dictionary, [product_names.csv](product_names.csv): 22 local names mapped to one standard name (chai patti -> tea powder, gur -> jaggery, flattened rice -> poha). Longest phrases replaced first.

The 100% is a bit flattering. I built the dictionary by reading the misses from these same lists, so it covers every name here. A new supplier will have names it doesn't know, those items will show up as matched by only one supplier and the fix is adding a row to the csv.

## result

- `output/item_list.csv` - 175 items, each supplier's price, cheapest supplier
- `output/supplier_item_mapping.csv` - all 411 supplier codes -> item number

For the 80 items all 3 suppliers carry, buying one of each from the cheapest single supplier (Mumbai Traders) costs ₹13,964. Buying each item from whoever is cheapest for it costs ₹13,266, about 5% less.

## run

```bash
pip install -r requirements.txt
python generate_price_lists.py
python run_merge.py
pytest -q
```
