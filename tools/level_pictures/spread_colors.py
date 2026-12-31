"""Pushes the arrow colours of every picture level apart, so "same colour" is seen at a glance.

A picture used to give its arrows near-equal shades (three greys on the elephant). This moves
each level's arrow colours ("p" in data/level_art.txt) just far enough from each other, to the
nearest bright colours in INKS, and leaves the finished picture ("c") alone. Which arrow has which
colour index does not change, so neither does the difficulty.

Run after make_data.py / add_500_700.py:  python tools/level_pictures/spread_colors.py
Levels that are already fine are not touched, so running it twice changes nothing.
"""
import json
import math
import os
import re
from multiprocessing import Pool

DATA = os.path.join(os.path.dirname(__file__), "..", "..", "data", "level_art.txt")
WANT = {2: 0.2, 3: 0.165, 4: 0.15, 5: 0.145, 6: 0.14}   # smallest gap allowed, by number of colours
W = (0.8, 1.3, 1.3)        # hue tells two arrows apart better than lightness (they are shaded)


def _lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def to_lab(h):
    r, g, b = [_lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)]
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s]


# Bright, clean colours that all look good as an arrow, on the light and on the dark board.
INKS = {h: to_lab(h) for h in (
    "f43f3f dc1f26 9b1220 ff7a66 fb6f87 e11d48 9f1245 f673b8 e8348f b5176b ffa3d1 "
    "ff8a1f ea580c a33b10 ffb020 d97706 8a4b14 facc15 b8860b a3e02f 5fa30f "
    "4ade80 1fbf5b 15803d 2dd4bf 0d9488 125e59 7dd3fc 2fb6f5 0284c7 60a5fa 2563eb 1e40af "
    "a9b8ff 6366f1 3730a3 c4b0fd 8b5cf6 5b21b6 dba0ff a94df5 7e22ce "
    "c2cbdc 8fa6cf 5f7698 3a4a66 b96a3a 7a4528 f2c078").split()}


def gap(x, y):
    return math.sqrt(sum((w * (i - j)) ** 2 for w, i, j in zip(W, x, y)))


def smallest(p):
    return min((gap(a, b) for i, a in enumerate(p) for b in p[:i]), default=9.0)


def spread(hexes):
    """The nearest bright colours that are all clearly different from each other."""
    home = [to_lab(h) for h in hexes]
    if all(h in INKS for h in hexes):
        return hexes   # done before
    near = []
    for i, q in enumerate(home):
        k = 3.0 if i == 0 else 1.0   # the picture's main colour stays the truest
        cost = sorted((k * math.dist(q, lab) ** 2, h) for h, lab in INKS.items())
        near.append(cost[:22])
    want = WANT.get(len(hexes), 0.0)
    while True:
        best = [9e9, None]

        def pick(i, taken, total):
            if total >= best[0]:
                return
            if i == len(near):
                best[:] = [total, list(taken)]
                return
            for cost, h in near[i]:
                if total + cost >= best[0]:
                    break
                if all(gap(INKS[h], INKS[t]) >= want for t in taken):
                    pick(i + 1, taken + [h], total + cost)

        pick(0, [], 0.0)
        if best[1]:
            return best[1]
        want -= 0.01


def main():
    with open(DATA, encoding="utf8", newline="") as f:
        raw = f.read()
    data = json.loads(raw)
    keys = sorted({tuple(r["p"]) for r in data.values()})
    with Pool(max(1, min(6, (os.cpu_count() or 2) - 2))) as pool:
        done = dict(zip(keys, pool.map(spread, [list(k) for k in keys], chunksize=8)))
    changed = 0

    def swap(m):   # only the "p" lists change, so the file keeps its one-level-per-line form
        nonlocal changed
        old = json.loads(m.group(1))
        new = done[tuple(old)]
        changed += new != old
        return '"p":' + json.dumps(new, separators=(",", ":"))

    raw = re.sub(r'"p":(\[[^\]]*\])', swap, raw)
    gaps = sorted((smallest([to_lab(h) for h in r["p"]]), k) for k, r in json.loads(raw).items())
    print("levels changed: %d of %d, smallest gaps now: %s" % (changed, len(data), gaps[:3]))
    with open(DATA, "w", encoding="utf8", newline="") as f:
        f.write(raw)


if __name__ == "__main__":
    main()
