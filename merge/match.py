from __future__ import annotations

import csv
import re
from pathlib import Path

from rapidfuzz import fuzz, process

THRESHOLD = 85

NAMES_FILE = Path(__file__).parent.parent / "product_names.csv"


def load_names(path: Path = NAMES_FILE) -> list[tuple[str, str]]:
    with open(path) as f:
        rows = [(r["as_written"], r["standard_name"]) for r in csv.DictReader(f)]
    return sorted(rows, key=lambda r: -len(r[0]))


NAMES = load_names()

SIZE = re.compile(r"(\d+)\s*(kg|gm|g|ltr|l|ml)\b", re.I)
COUNT = re.compile(r"(?:pack of\s*(\d+)|(\d+)\s*x\s*\d)", re.I)
TO_BASE = {"kg": ("g", 1000), "gm": ("g", 1), "g": ("g", 1), "ltr": ("ml", 1000), "l": ("ml", 1000), "ml": ("ml", 1)}


def pack(desc: str) -> tuple[int, str, int] | None:
    m = SIZE.search(desc)
    if not m:
        return None
    unit, factor = TO_BASE[m.group(2).lower()]
    c = COUNT.search(desc)
    count = int(c.group(1) or c.group(2)) if c else 1
    return int(m.group(1)) * factor, unit, count


def words(desc, use_names=False):
    s = SIZE.sub(" ", desc.lower())
    s = COUNT.sub(" ", s)
    s = re.sub(r"[^a-z ]", " ", s)
    s = " ".join(w for w in s.split() if w != "x")
    if use_names:
        for old, new in NAMES:
            s = re.sub(rf"\b{old}\b", new, s)
    return s


# step 1 = just fuzzy, 2 = + pack size, 3 = + names dictionary
def match_pairs(left, right, step):
    lk = [words(d, step >= 3) if step >= 2 else d.lower() for d in left.description]
    rk = [words(d, step >= 3) if step >= 2 else d.lower() for d in right.description]
    lp = [pack(d) for d in left.description]
    rp = [pack(d) for d in right.description]
    scores = process.cdist(lk, rk, scorer=fuzz.token_sort_ratio, score_cutoff=THRESHOLD)
    pairs = []
    for i, j in zip(*scores.nonzero()):
        if step >= 2 and lp[i] != rp[j]:
            continue
        pairs.append((int(i), int(j), float(scores[i, j])))
    best, used = [], set()
    for i, j, s in sorted(pairs, key=lambda p: -p[2]):
        if i not in {b[0] for b in best} and j not in used:
            best.append((i, j, s))
            used.add(j)
    return [(i, j) for i, j, _ in best]
