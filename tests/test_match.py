import pandas as pd

from merge.match import match_pairs, pack, words


def test_pack_units_and_multipacks():
    assert pack("Toor Dal 1 KG") == (1000, "g", 1)
    assert pack("Toor Dal 1000gm") == (1000, "g", 1)
    assert pack("Mango Drink Pack of 6 (200 ml)") == (200, "ml", 6)
    assert pack("Buttermilk 6x200ml") == (200, "ml", 6)
    assert pack("Sunflower Oil 5L") == (5000, "ml", 1)


def test_product_names_dictionary():
    assert words("CHAI PATTI SHUDHKHET 500 G", use_names=True) == "tea powder shudhkhet"
    assert words("Desi Farm Flattened Rice 1000gm", use_names=True) == "desi farm poha"


def _df(names):
    return pd.DataFrame({"description": names})


def test_different_pack_sizes_not_matched():
    left, right = _df(["Rasoi Plus Tea Powder 500gm"]), _df(["TEA POWDER RASOI PLUS 1 KG"])
    assert match_pairs(left, right, step=1) == [(0, 0)]       # the bug
    assert match_pairs(left, right, step=3) == []             # the fix


def test_local_name_matched_with_dictionary():
    left, right = _df(["Ghar Ka Tea Powder 1kg"]), _df(["Ghar Ka Chai Patti 1000gm"])
    assert match_pairs(left, right, step=2) == []
    assert match_pairs(left, right, step=3) == [(0, 0)]
